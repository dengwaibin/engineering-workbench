/**
 * 面板 ↔ 宿主 的 HTTP 通道（webServer 路由族）。
 *
 * 为什么走 HTTP 而不是别的：面板跑在浏览器半区，宿主跑在 Node 半区，
 * 两侧之间没有共享内存，只有 webServer 注册的路由能把宿主的数据
 * （全量技能目录、技能正文、知识库）交给面板。
 *
 * 做法照抄 @linxin666/dsh-client-ui-skill-explorer 的成熟做法：
 *   - 宿主注册 { kind:'exact', path, handler }，面板用同源 fetch 取
 *   - 路径在宿主侧是根绝对（/api/...），在面板侧是文档相对（api/...），
 *     因为 harness 用 <base href="./"> 部署子路径
 *   - 每条路由都过信任栅栏：只允许 loopback 直连（或配对设备的 cookie），
 *     带 X-Forwarded-For / CF-Connecting-IP 的一律拒绝
 */
import { buildCatalog, readSkillBody, routeSkills, skillsRoot } from './skills.js'
import { appendKb, listKb, readKb, searchKb, writeKb } from './kb.js'
import { listSessions, readTranscript } from './sessions.js'
import { findTemplate, loadLearning, rememberFeedback, learningReport, resetLearning } from './learning.js'
import { createRun, getRun, listRuns, updateStep, archiveRun, evolveTriage,
  saveWorkflow, listWorkflows, getWorkflow, deleteWorkflow, createRunFromWorkflow,
  skillUsageStats,
} from './dispatch.js'
import { config as llmWikiConfig, run as llmWikiRun } from './llmwiki.js'

/** 路由路径（宿主侧根绝对；面板侧去掉前导斜杠）。 */
export const ROUTES = {
  catalog: '/api/engineering-workbench/catalog',
  detail: '/api/engineering-workbench/detail',
  route: '/api/engineering-workbench/route',
  kbList: '/api/engineering-workbench/kb/list',
  kbSearch: '/api/engineering-workbench/kb/search',
  kbRead: '/api/engineering-workbench/kb/read',
  kbWrite: '/api/engineering-workbench/kb/write',
  huashuManifest: '/api/engineering-workbench/huashu/manifest',
  huashuInstall: '/api/engineering-workbench/huashu/install',
  // 调度台执行体：任务拆解 → 步骤推进 → 确认归档
  dispatchCreate: '/api/engineering-workbench/dispatch/create',
  dispatchGet: '/api/engineering-workbench/dispatch/get',
  dispatchStep: '/api/engineering-workbench/dispatch/step',
  dispatchArchive: '/api/engineering-workbench/dispatch/archive',
  // 达尔文进化 triage
  evolveScan: '/api/engineering-workbench/evolve/scan',
  // 技能使用率（白痴指数诊断）
  skillUsage: '/api/engineering-workbench/skill/usage',
  // 选择策略：先预览（凭什么选），再回流成败（学到的反馈）
  routePreview: '/api/engineering-workbench/route/preview',
  learnReport: '/api/engineering-workbench/learn/report',
  learnFeedback: '/api/engineering-workbench/learn/feedback',
  learnReset: '/api/engineering-workbench/learn/reset',
  // 工作流沉淀 + 员工（人物视角）
  wfSave: '/api/engineering-workbench/workflow/save',
  wfList: '/api/engineering-workbench/workflow/list',
  wfRun: '/api/engineering-workbench/workflow/run',
  wfDelete: '/api/engineering-workbench/workflow/delete',
  // 历史会话：把已有对话接进面板，直接在面板里接着聊
  sessions: '/api/engineering-workbench/sessions',
  sessionEvents: '/api/engineering-workbench/sessions/events',
  // 企业级 LLM-Wiki：对接 dsh-llm-wiki 内嵌引擎
  llmwikiConfig: '/api/engineering-workbench/llmwiki/config',
  llmwikiStats: '/api/engineering-workbench/llmwiki/stats',
  llmwikiSearch: '/api/engineering-workbench/llmwiki/search',
  llmwikiRead: '/api/engineering-workbench/llmwiki/read',
  llmwikiGraph: '/api/engineering-workbench/llmwiki/graph',
  llmwikiEval: '/api/engineering-workbench/llmwiki/eval',
  llmwikiQuery: '/api/engineering-workbench/llmwiki/query',
  llmwikiErrorbook: '/api/engineering-workbench/llmwiki/errorbook',
  llmwikiValidate: '/api/engineering-workbench/llmwiki/validate',
  llmwikiFix: '/api/engineering-workbench/llmwiki/fix',
  llmwikiIngest: '/api/engineering-workbench/llmwiki/ingest',
  /* [设计读图工作台] CAD 桥接：真实调 Python 内核读 DXF 精确坐标 */
  cadRead: '/api/engineering-workbench/cad/read',
  cadMeasure: '/api/engineering-workbench/cad/measure',
  fileList: '/api/engineering-workbench/files/list',
}

const JSON_HEADERS = {
  'content-type': 'application/json; charset=utf-8',
  'cache-control': 'no-store',
}

const MAX_BODY_BYTES = 1024 * 1024

/* ------------------------------------------------------------------ */
/* 信任栅栏                                                            */
/* ------------------------------------------------------------------ */

function isIPv4Loopback(v4) {
  const parts = v4.split('.')
  return parts.length === 4 && parts[0] === '127' && parts.every((p) => /^\d{1,3}$/.test(p) && Number(p) <= 255)
}

function isLoopbackAddress(address) {
  if (address === undefined || address === null) return false
  const normalized = String(address).toLowerCase()
  if (normalized === '::1') return true
  if (normalized.startsWith('::ffff:')) return isIPv4Loopback(normalized.slice(7))
  return isIPv4Loopback(normalized)
}

function isLoopbackHostname(hostname) {
  if (hostname === 'localhost' || hostname === '[::1]') return true
  return isIPv4Loopback(hostname)
}

/** 反向代理插在中间时，请求其实来自别的机器——一律拒绝。 */
function isProxiedRequest(request) {
  const headers = request.headers || {}
  return headers['cf-connecting-ip'] !== undefined || headers['x-forwarded-for'] !== undefined
}

/**
 * 只认 loopback 直连：socket 地址是 127/8 或 ::1、Host 头也是 loopback、
 * 没有代理头、没有跨站标记、Origin 与 Host 同源。
 */
export function isLoopbackRequest(request) {
  if (!request || !request.socket) return false
  if (!isLoopbackAddress(request.socket.remoteAddress)) return false
  if (isProxiedRequest(request)) return false
  const headers = request.headers || {}
  const host = headers.host
  if (typeof host !== 'string') return false
  let hostUrl
  try { hostUrl = new URL('http://' + host) } catch { return false }
  if (!isLoopbackHostname(hostUrl.hostname)) return false
  if (headers['sec-fetch-site'] === 'cross-site') return false
  const origin = headers.origin
  if (origin === undefined) return true
  try { return new URL(origin).host === hostUrl.host } catch { return false }
}

function lookupPairing(ctx) {
  if (ctx && typeof ctx.get === 'function') {
    try {
      const viaGet = ctx.get('remoteWebUiPairing', false)
      if (viaGet && typeof viaGet.isPairedDevice === 'function') return viaGet
    } catch { /* 未注入的服务：按「未配对」处理 */ }
  }
  return null
}

/** loopback 直连，或来自配对设备的合法 cookie。 */
export function isAllowed(ctx, request) {
  if (isLoopbackRequest(request)) return true
  const pairing = lookupPairing(ctx)
  if (!pairing) return false
  try { return pairing.isPairedDevice(request) === true } catch { return false }
}

/* ------------------------------------------------------------------ */
/* HTTP 小工具                                                         */
/* ------------------------------------------------------------------ */

function writeJson(res, status, body, headers = {}) {
  res.writeHead(status, { ...JSON_HEADERS, ...headers })
  res.end(JSON.stringify(body))
}

async function readJsonBody(req, { maxBytes = MAX_BODY_BYTES, objectOnly = true } = {}) {
  return new Promise((resolve) => {
    let size = 0
    const chunks = []
    let done = false
    const finish = (value) => { if (!done) { done = true; resolve(value) } }
    req.on('data', (chunk) => {
      size += chunk.length
      if (size > maxBytes) { finish(null); try { req.destroy() } catch { /* ignore */ } return }
      chunks.push(chunk)
    })
    req.on('end', () => {
      if (done) return
      const text = Buffer.concat(chunks).toString('utf8')
      if (!text.trim()) { finish({}); return }
      try {
        const parsed = JSON.parse(text)
        if (objectOnly && (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed))) { finish(null); return }
        finish(parsed)
      } catch { finish(null) }
    })
    req.on('error', () => finish(null))
  })
}

function queryParam(url, name) {
  const value = url.searchParams.get(name)
  return value === undefined || value === null || value === '' ? undefined : value
}

/** 技能 id 只允许安全的名字形状，避免 ../ 之类的路径穿越。 */
function isSafeSkillId(id) {
  return typeof id === 'string' && /^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$/.test(id) && !id.includes('..')
}

function toBool(v) {
  return v === '1' || v === 'true' || v === true
}

/* ------------------------------------------------------------------ */
/* 路由工厂                                                            */
/* ------------------------------------------------------------------ */

/**
 * 造出整族路由。
 *
 * @param ctx 宿主上下文（用于信任栅栏里的配对服务）
 * @param deps { getCatalog, getManifest, logger }
 */
export function makeRoutes(ctx, deps = {}) {
  const logger = deps.logger || { warn: (e) => console.warn('[engineering-workbench]', e) }

  /** 取全量目录（宿主实时扫描 + 花叔目录合并）。 */
  const getCatalog = async () => {
    if (deps.getCatalog) return deps.getCatalog()
    const manifest = deps.getManifest ? await deps.getManifest() : null
    return buildCatalog({ manifest })
  }

  const guard = (req, res, method) => {
    if (!isAllowed(ctx, req)) {
      writeJson(res, 403, { error: 'forbidden: loopback-only' })
      return false
    }
    if (req.method !== method) {
      writeJson(res, 405, { error: `method not allowed: ${req.method}` })
      return false
    }
    return true
  }

  const fail = (res, error) => {
    logger.warn(error)
    writeJson(res, 500, { error: error instanceof Error ? error.message : String(error) })
  }

  return [
    /* 全量技能目录：面板技能库视图与路由的共同数据源 */
    {
      kind: 'exact',
      path: ROUTES.catalog,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const catalog = await getCatalog()
          const layer = queryParam(url, 'layer')
          const category = queryParam(url, 'category')
          const q = (queryParam(url, 'query') || '').toLowerCase()
          const limit = Number(queryParam(url, 'limit')) || 1000
          let items = catalog.all
          if (layer) items = items.filter((s) => s.layer === layer)
          if (category) items = items.filter((s) => s.category === category)
          if (q) {
            // 空格分隔成多个词，全部命中才算匹配（中文正文无空格，整串 includes 会落空）。
            const terms = q.split(/\s+/).filter(Boolean)
            items = items.filter((s) => {
              const hay = [s.id, s.name, s.summary, s.whenToUse, s.category, s.domain,
                (s.keywords || []).join(' '), (s.triggers || []).join(' ')]
                .filter(Boolean).join(' ').toLowerCase()
              return terms.every((term) => hay.includes(term))
            })
          }
          const byLayer = {}
          const byCategory = {}
          /* 未安装的花叔技能磁盘上没有文件，不能按 1 计入——那会把「可安装」算成已有。 */
          let totalFiles = 0
          for (const s of catalog.all) {
            byLayer[s.layer] = (byLayer[s.layer] || 0) + 1
            byCategory[s.category] = (byCategory[s.category] || 0) + 1
            if (s.installed !== false) totalFiles += (s.files || 1)
          }
          writeJson(res, 200, {
            total: catalog.all.length,
            installed: catalog.local.length,
            available: catalog.available.length,
            /* [文件数] 技能库里到底有多少个文件——不是「多少个技能」。 */
            totalFiles,
            byLayer,
            byCategory,
            root: skillsRoot(),
            items: items.slice(0, limit).map((s) => ({
              id: s.id,
              name: s.name,
              layer: s.layer,
              category: s.category,
              domain: s.domain,
              summary: String(s.summary || '').slice(0, 200),
              whenToUse: String(s.whenToUse || '').slice(0, 300),
              keywords: (s.keywords || []).slice(0, 16),
              triggers: (s.triggers || []).slice(0, 12),
              installed: s.installed !== false,
              files: s.installed === false ? 0 : (s.files || 1),
              size: s.size || 0,
              repo: s.repo || null,
            })),
            truncated: items.length > limit,
          })
        } catch (error) { fail(res, error) }
      },
    },

    /* 单个技能正文：面板点开某张卡片时读 */
    {
      kind: 'exact',
      path: ROUTES.detail,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const id = queryParam(url, 'id')
          if (!isSafeSkillId(id)) {
            writeJson(res, 400, { error: 'expected ?id=<safe skill id>' })
            return
          }
          const detail = readSkillBody(id)
          if (!detail) {
            writeJson(res, 404, { error: '未安装该技能：' + id })
            return
          }
          writeJson(res, 200, detail)
        } catch (error) { fail(res, error) }
      },
    },

    /* 技能路由：面板把一句指令交给宿主算 */
    {
      kind: 'exact',
      path: ROUTES.route,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const instruction = queryParam(url, 'instruction') || ''
          if (!instruction.trim()) {
            writeJson(res, 400, { error: 'expected ?instruction=<text>' })
            return
          }
          const catalog = await getCatalog()
          const result = routeSkills(instruction, {
            catalog: catalog.all,
            limit: Number(queryParam(url, 'limit')) || 6,
            includeUnavailable: toBool(queryParam(url, 'includeUnavailable')),
          })
          writeJson(res, 200, result)
        } catch (error) { fail(res, error) }
      },
    },

    /* 知识库列表 */
    {
      kind: 'exact',
      path: ROUTES.kbList,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const result = listKb({
            scope: queryParam(url, 'scope') || 'all',
            projectRoot: queryParam(url, 'projectRoot'),
            limit: Number(queryParam(url, 'limit')) || 100,
          })
          writeJson(res, 200, result)
        } catch (error) { fail(res, error) }
      },
    },

    /* 知识库检索 */
    {
      kind: 'exact',
      path: ROUTES.kbSearch,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const query = queryParam(url, 'query') || ''
          if (!query.trim()) {
            writeJson(res, 400, { error: 'expected ?query=<text>' })
            return
          }
          const result = searchKb(query, {
            scope: queryParam(url, 'scope') || 'all',
            projectRoot: queryParam(url, 'projectRoot'),
            limit: Number(queryParam(url, 'limit')) || 30,
          })
          writeJson(res, 200, result)
        } catch (error) { fail(res, error) }
      },
    },

    /* 知识库读全文 */
    {
      kind: 'exact',
      path: ROUTES.kbRead,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const path = queryParam(url, 'path')
          if (!path) {
            writeJson(res, 400, { error: 'expected ?path=<knowledge file>' })
            return
          }
          const result = readKb(path, {
            scope: queryParam(url, 'scope') || 'all',
            projectRoot: queryParam(url, 'projectRoot'),
          })
          writeJson(res, result.ok ? 200 : 404, result)
        } catch (error) { fail(res, error) }
      },
    },

    /* 写知识库：新建一条，或追加一段 */
    {
      kind: 'exact',
      path: ROUTES.kbWrite,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body) {
            writeJson(res, 400, { error: 'invalid JSON body' })
            return
          }
          const action = body.action === 'append' ? 'append' : 'write'
          let result
          if (action === 'append') {
            if (!body.path) {
              writeJson(res, 400, { error: 'append 需要 path' })
              return
            }
            result = appendKb(String(body.path), String(body.body || ''), {
              scope: body.scope || 'all',
              projectRoot: body.projectRoot,
            })
          } else {
            result = writeKb({
              title: body.title,
              body: body.body,
              source: body.source || 'panel',
              tags: body.tags || [],
              scope: body.scope || 'global',
              projectRoot: body.projectRoot,
            })
          }
          writeJson(res, result.ok ? 200 : 400, result)
        } catch (error) { fail(res, error) }
      },
    },

    /* 花叔技能库目录（含本机安装状态） */
    {
      kind: 'exact',
      path: ROUTES.huashuManifest,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const manifest = deps.getManifest ? await deps.getManifest() : null
          const catalog = await getCatalog()
          const installedIds = new Set(catalog.local.map((s) => s.id))
          const entries = manifest && Array.isArray(manifest.skills) ? manifest.skills : []
          const layers = {}
          for (const e of entries) layers[e.layer] = (layers[e.layer] || 0) + 1
          writeJson(res, 200, {
            total: entries.length,
            byLayer: layers,
            updated: manifest ? manifest.updated || '' : '',
            items: entries.map((e) => ({
              name: e.name,
              layer: e.layer,
              category: e.category || '',
              summary: e.summary || '',
              keywords: e.keywords || [],
              repo: e.repo || 'huashu-skills',
              subdir: e.subdir || null,
              version: e.version || '',
              installed: installedIds.has(e.name),
            })),
          })
        } catch (error) { fail(res, error) }
      },
    },

    /* 花叔技能安装：真正 clone 到 ~/.dsh/skills，写安装留痕 */
    {
      kind: 'exact',
      path: ROUTES.huashuInstall,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body) {
            writeJson(res, 400, { error: 'invalid JSON body' })
            return
          }
          const only = Array.isArray(body.only) ? body.only.map(String) : []
          if (!only.length) {
            writeJson(res, 400, { error: 'expected { only: [skillName] }' })
            return
          }
          if (!deps.installSkills) {
            writeJson(res, 501, { error: '安装能力未注入' })
            return
          }
          const result = await deps.installSkills({
            only,
            skip: Array.isArray(body.skip) ? body.skip.map(String) : undefined,
            targetRoot: body.targetRoot ? String(body.targetRoot) : undefined,
          })
          writeJson(res, result && result.failed ? 200 : 200, result)
        } catch (error) { fail(res, error) }
      },
    },

    /* 调度台执行体：任务拆解（POST，面板提交一句任务描述） */
    {
      kind: 'exact',
      path: ROUTES.dispatchCreate,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body || !body.instruction) {
            writeJson(res, 400, { error: 'expected { instruction: <text> }' })
            return
          }
          const catalog = await getCatalog()
          const run = createRun({
            instruction: String(body.instruction).trim(),
            persona: body.persona ? String(body.persona) : undefined,
            projectRoot: body.projectRoot ? String(body.projectRoot) : undefined,
            catalog: catalog.all,
            maxSteps: Number(body.maxSteps) || 6,
          })
          writeJson(res, 200, {
            runId: run.id,
            instruction: run.instruction,
            persona: run.persona || null,
            status: run.status,
            steps: run.steps,
          })
        } catch (error) { fail(res, error) }
      },
    },

    /* 调度台执行体：读取运行态（GET，面板轮询过程） */
    {
      kind: 'exact',
      path: ROUTES.dispatchGet,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const id = queryParam(url, 'id')
          if (!id) {
            writeJson(res, 400, { error: 'expected ?id=<runId>' })
            return
          }
          const run = getRun(id)
          if (!run) {
            writeJson(res, 404, { error: 'run 不存在：' + id })
            return
          }
          writeJson(res, 200, run)
        } catch (error) { fail(res, error) }
      },
    },

    /* 调度台执行体：推进某一步（POST，回写状态/产出/中间产物） */
    {
      kind: 'exact',
      path: ROUTES.dispatchStep,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body || !body.runId || !body.stepId) {
            writeJson(res, 400, { error: 'expected { runId, stepId, status }' })
            return
          }
          const res2 = updateStep(String(body.runId), String(body.stepId), {
            status: body.status ? String(body.status) : 'running',
            output: body.output ? String(body.output) : undefined,
            artifact: body.artifact || undefined,
          })
          if (!res2.ok) {
            writeJson(res, 404, { error: res2.error })
            return
          }
          writeJson(res, 200, { ok: true, run: res2.run, step: res2.step })
        } catch (error) { fail(res, error) }
      },
    },

    /* 调度台执行体：确认归档（POST，产物自动进共享记忆 + 知识库） */
    {
      kind: 'exact',
      path: ROUTES.dispatchArchive,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body || !body.runId) {
            writeJson(res, 400, { error: 'expected { runId, artifact }' })
            return
          }
          const result = archiveRun(String(body.runId), body.artifact || {}, writeKb)
          if (!result.ok && result.error) {
            writeJson(res, 404, { error: result.error })
            return
          }
          writeJson(res, 200, { ok: result.ok, run: result.run, results: result.results })
        } catch (error) { fail(res, error) }
      },
    },

    /* 达尔文进化 triage：扫描全库技能，返回最该进化的待办（GET） */
    {
      kind: 'exact',
      path: ROUTES.evolveScan,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const catalog = await getCatalog()
          const result = evolveTriage(catalog.all, {
            readSkillBody,
            root: skillsRoot(),
            limit: Number(queryParam(url, 'limit')) || 20,
          })
          writeJson(res, 200, result)
        } catch (error) { fail(res, error) }
      },
    },

    /* 技能使用率体检（GET）：马斯克「白痴指数」——谁真在用、谁是死重 */
    {
      kind: 'exact',
      path: ROUTES.skillUsage,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const catalog = await getCatalog()
          const usage = skillUsageStats(catalog)
          const layer = String(queryParam(url, 'layer') || '').trim()
          const status = String(queryParam(url, 'status') || '').trim()
          const limit = Math.max(1, Math.min(200, Number(queryParam(url, 'limit')) || 30))
          let items = usage.items
          if (layer) items = items.filter((i) => i.layer === layer)
          if (status) items = items.filter((i) => i.status === status)
          writeJson(res, 200, { stats: usage.stats, items: items.slice(0, limit) })
        } catch (error) { fail(res, error) }
      },
    },

    /* 选择预览：给一句指令，宿主算「该选谁 + 凭什么」（POST）
     * 面板以前自己算关键词（写死 67 条、没命中退回 SKILLS[0]），所以永远
     * 「已为你选好 3 个技能 · 3 位专家」。这里改成宿主算、面板只显示理由。 */
    {
      kind: 'exact',
      path: ROUTES.routePreview,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          const text = String((body && body.text) || '').trim()
          if (!text) {
            writeJson(res, 400, { error: 'expected { text }' })
            return
          }
          const store = loadLearning()
          const catalog = await getCatalog()
          const limit = Math.max(1, Math.min(12, Number(body.limit) || 5))
          /* [第四轮·P0-1] 用户在回执条上 × 掉的人物 id 随请求带回来，
             透传给 routeSkills→pickPersonas，让重选真的换人（负样本即时生效）。 */
          const exclude = Array.isArray(body.exclude)
            ? body.exclude.map((x) => String(x)).filter(Boolean)
            : []
          const routed = routeSkills(text, { catalog: catalog.all, limit, learning: store, exclude })
          const reuse = findTemplate(store, text)
          const report = learningReport()
          const items = routed.items.map((it) => ({
            id: it.id,
            name: it.name,
            layer: it.layer,
            summary: it.summary,
            score: Number(Number(it.score).toFixed(2)),
            baseScore: Number(Number(it.baseScore === undefined ? it.score : it.baseScore).toFixed(2)),
            weight: it.weight === undefined ? 1 : it.weight,
            samples: it.samples || 0,
            successRate: it.successRate === undefined ? 0.5 : it.successRate,
            why: it.why || '',
            hits: it.hits || [],
          }))
          writeJson(res, 200, {
            text,
            total: routed.total,
            confidence: routed.confidence,
            concepts: routed.concepts,
            items,
            dispatch: routed.dispatch,
            persona: (routed.dispatch.persona || [])[0] || null,
            /* [自动选人] 用户不再自己挑口径与人员：这里把「这句话属于哪条业务线、
               系统替你选了哪几位蒸馏人物、凭什么」一次给全，面板照着显示即可。 */
            personas: routed.personas || [],
            personaCategory: routed.personaCategory || null,
            personaWhy: routed.personaWhy || '',
            reuse: reuse
              ? {
                  templateId: reuse.template.id,
                  similarity: reuse.similarity,
                  successRate: reuse.successRate,
                  uses: reuse.template.uses || 0,
                  steps: (reuse.template.steps || []).map((s) => s.skillId),
                }
              : null,
            learning: { samples: report.samples, templates: report.templateCount },
            note: routed.note,
          })
        } catch (error) { fail(res, error) }
      },
    },

    /* 学习报告：谁在涨、谁在掉、有几个模板（GET） */
    {
      kind: 'exact',
      path: ROUTES.learnReport,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          writeJson(res, 200, learningReport())
        } catch (error) { fail(res, error) }
      },
    },

    /* 人工反馈：用户在面板上剔掉/钉住某个推荐（POST）。
     * 剔除是最干净的负样本——不用等任务跑完就知道这个选择不对。 */
    {
      kind: 'exact',
      path: ROUTES.learnFeedback,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body || (!body.dropped && !body.kept)) {
            writeJson(res, 400, { error: 'expected { kind, dropped?, kept? }' })
            return
          }
          rememberFeedback({
            kind: body.kind === 'role' ? 'role' : 'skill',
            dropped: Array.isArray(body.dropped) ? body.dropped.map(String) : [],
            kept: Array.isArray(body.kept) ? body.kept.map(String) : [],
            text: body.text,
          })
          writeJson(res, 200, { ok: true, report: learningReport() })
        } catch (error) { fail(res, error) }
      },
    },

    /* 重置学习（POST）：学歪了要能一键回到零，回到纯关键词。 */
    {
      kind: 'exact',
      path: ROUTES.learnReset,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          writeJson(res, 200, { ok: true, report: resetLearning() })
        } catch (error) { fail(res, error) }
      },
    },

    /* 工作流沉淀：把已完成的 run 存成可复用工作流（POST） */
    {
      kind: 'exact',
      path: ROUTES.wfSave,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body || !body.runId) {
            writeJson(res, 400, { error: 'expected { runId }' })
            return
          }
          const result = saveWorkflow(String(body.runId), {
            name: body.name, description: body.description, tags: body.tags,
          })
          if (!result.ok) {
            writeJson(res, 404, { error: result.error })
            return
          }
          writeJson(res, 200, { ok: true, workflow: result.workflow })
        } catch (error) { fail(res, error) }
      },
    },

    /* 工作流列表（GET） */
    {
      kind: 'exact',
      path: ROUTES.wfList,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          writeJson(res, 200, { workflows: listWorkflows(Number(queryParam(url, 'limit')) || 50) })
        } catch (error) { fail(res, error) }
      },
    },

    /* 用工作流创建任务（POST） */
    {
      kind: 'exact',
      path: ROUTES.wfRun,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body || !body.workflowId) {
            writeJson(res, 400, { error: 'expected { workflowId }' })
            return
          }
          const result = createRunFromWorkflow(
            String(body.workflowId), body.instruction, body.projectRoot,
          )
          if (!result.ok) {
            writeJson(res, 404, { error: result.error })
            return
          }
          writeJson(res, 200, {
            ok: true, runId: result.run.id, steps: result.run.steps,
            persona: result.run.persona, workflow: result.run.workflow,
          })
        } catch (error) { fail(res, error) }
      },
    },

    /* 删除工作流（POST） */
    {
      kind: 'exact',
      path: ROUTES.wfDelete,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req, { maxBytes: MAX_BODY_BYTES, objectOnly: true })
          if (!body || !body.workflowId) {
            writeJson(res, 400, { error: 'expected { workflowId }' })
            return
          }
          const result = deleteWorkflow(String(body.workflowId))
          if (!result.ok) {
            writeJson(res, 500, { error: result.error })
            return
          }
          writeJson(res, 200, { ok: true })
        } catch (error) { fail(res, error) }
      },
    },

    /* 历史会话清单（GET）：updatedAt 倒序，默认不含子代理会话 */
    {
      kind: 'exact',
      path: ROUTES.sessions,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const sessions = await listSessions(ctx, {
            fresh: toBool(queryParam(url, 'fresh')),
            includeSubagents: toBool(queryParam(url, 'subagents')),
            hideUntitled: queryParam(url, 'untitled') === '1' ? false : true,
            cwd: String(queryParam(url, 'cwd') || ''),
            limit: Math.max(1, Math.min(500, Number(queryParam(url, 'limit')) || 200)),
          })
          writeJson(res, 200, { sessions, total: sessions.length })
        } catch (error) { fail(res, error) }
      },
    },

    /* 单个会话的对话正文（GET ?id=session-xxx&limit=60） */
    {
      kind: 'exact',
      path: ROUTES.sessionEvents,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const sessionId = String(queryParam(url, 'id') || '').trim()
          if (!sessionId) {
            writeJson(res, 400, { error: 'expected ?id=<sessionId>' })
            return
          }
          const result = await readTranscript(ctx, sessionId, {
            limit: Math.max(1, Math.min(400, Number(queryParam(url, 'limit')) || 60)),
          })
          if (!result.ok) {
            writeJson(res, 404, result)
            return
          }
          writeJson(res, 200, result)
        } catch (error) { fail(res, error) }
      },
    },

    /* ---------------------------------------------------------------- */
    /* 企业级 LLM-Wiki：面板直连内嵌 Python 引擎                          */
    /* ---------------------------------------------------------------- */

    /* 引擎/wikiPath 状态：面板据此显示「就绪 / 待配置」 */
    {
      kind: 'exact',
      path: ROUTES.llmwikiConfig,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try { writeJson(res, 200, llmWikiConfig()) }
        catch (error) { fail(res, error) }
      },
    },

    /* 通用 LLM-Wiki 命令路由：stats/search/read/graph/eval/query/validate/fix/errorbook/ingest（11 工具全对齐） */
    ...[
      ['llmwikiStats', 'stats'],
      ['llmwikiSearch', 'search'],
      ['llmwikiRead', 'read'],
      ['llmwikiGraph', 'graph'],
      ['llmwikiEval', 'eval'],
      ['llmwikiQuery', 'query'],
      ['llmwikiValidate', 'validate'],
      ['llmwikiFix', 'fix'],
      ['llmwikiErrorbook', 'errorbook'],
      ['llmwikiIngest', 'ingest'],
    ].map(([routeKey, command]) => ({
      kind: 'exact',
      path: ROUTES[routeKey],
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const args = {
            q: queryParam(url, 'q') || queryParam(url, 'query'),
            query: queryParam(url, 'query'),
            paths: queryParam(url, 'paths') || queryParam(url, 'path'),
            file: queryParam(url, 'file'),
            limit: Number(queryParam(url, 'limit')) || undefined,
            finalize: toBool(queryParam(url, 'finalize')),
          }
          const result = await llmWikiRun(command, args)
          writeJson(res, result.ok ? 200 : 502, result)
        } catch (error) { fail(res, error) }
      },
    })),

    /* [设计读图工作台] CAD 精确读图：调宿主注入的 callBridge 走 Python 内核。
       铁律：坐标 100% 来自 DXF 原始值，视觉只做辅助。 */
    {
      kind: 'exact',
      path: ROUTES.cadRead,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req)
          if (!body || !body.path) { writeJson(res, 400, { error: '缺少 path' }); return }
          if (!deps.callBridge) { writeJson(res, 502, { ok: false, error: '桥接未就绪' }); return }
          const r = await deps.callBridge({ op: 'dxf_read', path: body.path, max_entities: Number(body.max_entities) || 4000 })
          writeJson(res, r && r.ok ? 200 : 502, r)
        } catch (error) { fail(res, error) }
      },
    },
    {
      kind: 'exact',
      path: ROUTES.cadMeasure,
      handler: async (req, res) => {
        if (!guard(req, res, 'POST')) return
        try {
          const body = await readJsonBody(req)
          if (!body || !body.path) { writeJson(res, 400, { error: '缺少 path' }); return }
          if (!deps.callBridge) { writeJson(res, 502, { ok: false, error: '桥接未就绪' }); return }
          const r = await deps.callBridge({ op: 'dxf_measure', path: body.path })
          writeJson(res, r && r.ok ? 200 : 502, r)
        } catch (error) { fail(res, error) }
      },
    },
    /* 图纸文件清单：在指定目录下找 DWG/DXF/IFC（只读文件名，不解析内容）。 */
    {
      kind: 'exact',
      path: ROUTES.fileList,
      handler: async (req, res) => {
        if (!guard(req, res, 'GET')) return
        try {
          const url = new URL(req.url || '/', 'http://x')
          const dir = queryParam(url, 'dir')
          if (!dir) { writeJson(res, 400, { error: '缺少 dir' }); return }
          const fs = await import('node:fs/promises')
          const pathMod = await import('node:path')
          let entries = []
          try {
            const dirents = await fs.readdir(dir, { withFileTypes: true })
            entries = dirents.filter((d) => d.isFile() && /\.(dwg|dxf|ifc)$/i.test(d.name))
              .map((d) => {
                const nm = d.name.toLowerCase()
                return { name: d.name, path: pathMod.join(dir, d.name),
                  kind: nm.endsWith('.dxf') ? 'dxf' : nm.endsWith('.dwg') ? 'dwg' : 'ifc' }
              })
              .sort((a, b) => a.name.localeCompare(b.name))
          } catch (e) {
            writeJson(res, 200, { ok: true, files: [], error: String(e && e.message || e) }); return
          }
          writeJson(res, 200, { ok: true, dir, files: entries })
        } catch (error) { fail(res, error) }
      },
    },
  ]
}
