/**
 * LLM-Wiki 引擎桥（工程管理面板用）。
 *
 * 面板要展示企业级 LLM-Wiki 的 stats / search / query / graph / eval /
 * import，真正的实现都在 dsh-llm-wiki 插件内嵌的 Python 引擎里。本模块
 * 负责：①探测引擎目录与 wikiPath（不硬编码用户路径）；②安全 spawn
 * `python -m llm_wiki --wiki <wikiPath> <cmd> --json`；③把 stdout 的 JSON
 * 结果交回路由层。
 *
 * 只读命令（stats/search/read/graph/eval）不需要 LLM；query/import 需要，
 * 端点/L 凭据从 profile cordis.patch.yml 的 llm-wiki config 读取。
 */

import { spawn } from 'node:child_process'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { homedir, tmpdir } from 'node:os'

const DEFAULT_TIMEOUT = {
  stats: 30_000,
  search: 30_000,
  read: 30_000,
  graph: 30_000,
  eval: 30_000,
  errorbook: 30_000,
  validate: 30_000,
  fix: 180_000,     // --finalize 触发多轮 LLM 修复
  query: 120_000,   // ReAct 多轮 LLM
  import: 180_000,  // 渲染 + 算法1 编译（多轮 LLM）
}

function profilesRoot() {
  if (process.env.DSH_HOME) {
    // DSH_HOME 可能是 profile 根本身，也可能是 ~/.dsh
    return existsSync(join(process.env.DSH_HOME, 'profiles'))
      ? join(process.env.DSH_HOME, 'profiles')
      : process.env.DSH_HOME
  }
  return join(homedir(), '.dsh', 'profiles')
}

function listProfileDirs() {
  try { return readdirSync(profilesRoot(), { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name) }
  catch { return [] }
}

/** 找到 dsh-llm-wiki 插件内嵌引擎目录（<plugin>/engine）。 */
export function findEngine() {
  if (process.env.LLM_WIKI_ENGINE && existsSync(join(process.env.LLM_WIKI_ENGINE, 'llm_wiki'))) {
    return process.env.LLM_WIKI_ENGINE
  }
  const candidates = []
  for (const profile of listProfileDirs()) {
    const base = join(profilesRoot(), profile)
    for (const sub of ['_local_packages', 'node_modules/@detpecca', 'node_modules/@local']) {
      const dir = join(base, sub)
      if (!existsSync(dir)) continue
      try {
        for (const name of readdirSync(dir)) {
          if (/^dsh-llm-wiki|^llm-wiki/.test(name)) {
            candidates.push(join(dir, name, 'engine'))
            candidates.push(join(dir, name, 'src', '..', 'engine'))
          }
        }
      } catch { /* unreadable */ }
    }
  }
  return candidates.find((p) => existsSync(join(p, 'llm_wiki', '__main__.py'))) || null
}

/** 从 profile cordis.patch.yml 的 llm-wiki 块里取 config 键值。 */
function readWikiConfig(profileDir) {
  const out = {}
  const patch = join(profileDir, 'cordis.patch.yml')
  if (!existsSync(patch)) return out
  try {
    const text = readFileSync(patch, 'utf8')
    const lines = text.split(/\r?\n/)
    let inBlock = false
    for (const line of lines) {
      if (/^- id:\s*['"]?llm-wiki['"]?\s*$/.test(line)) { inBlock = true; continue }
      if (inBlock && /^- /.test(line)) break
      if (!inBlock) continue
      const m = line.match(/^\s+([A-Za-z_][A-Za-z0-9_]*):\s*(.*?)\s*$/)
      if (!m) continue
      let v = m[2].trim()
      if ((v.startsWith("'") && v.endsWith("'")) || (v.startsWith('"') && v.endsWith('"'))) {
        v = v.slice(1, -1).replace(/''/g, "'")
      }
      out[m[1]] = v
    }
  } catch { /* ignore */ }
  return out
}

/** 汇总引擎 + python + wikiPath + LLM 环境；面板状态页展示。 */
export function config() {
  const engine = findEngine()
  let cfg = {}
  for (const profile of listProfileDirs()) {
    const c = readWikiConfig(join(profilesRoot(), profile))
    if (c.wikiPath) { cfg = { ...c, profile }; break }
  }
  const wikiPath = process.env.LLM_WIKI_PATH || cfg.wikiPath || null
  const python = process.env.BRIDGE_PYTHON || process.env.DSH_PYTHON || process.env.LLM_WIKI_PYTHON || cfg.pythonPath || 'python'
  const baseUrl = process.env.LLM_WIKI_BASE_URL || cfg.llmWikiBaseUrl || ''
  const apiKey = process.env.LLM_WIKI_API_KEY || cfg.llmWikiApiKey || ''
  const model = process.env.LLM_WIKI_MODEL || cfg.llmWikiModel || ''
  return {
    ready: Boolean(engine && wikiPath),
    engine,
    wikiPath,
    python,
    profile: cfg.profile || null,
    llm: { baseUrl: baseUrl ? maskUrl(baseUrl) : '', hasKey: Boolean(apiKey), model },
    _env: { baseUrl, apiKey, model },
  }
}

function maskUrl(url) {
  try { const u = new URL(url); return u.protocol + '//' + u.host + u.pathname } catch { return url }
}

/** 跑一条引擎命令，返回解析后的 JSON 对象。 */
export function run(command, args = {}, signal) {
  const c = config()
  if (!c.ready) {
    return Promise.resolve({ ok: false, error: 'LLM-Wiki 引擎或 wikiPath 未找到', detail: c })
  }
  const cliArgs = ['-m', 'llm_wiki', '--wiki', c.wikiPath, command]
  switch (command) {
    case 'search':
      cliArgs.push(String(args.q || ''))
      if (args.limit) cliArgs.push('--limit', String(args.limit))
      break
    case 'read':
      cliArgs.push(...String(args.paths || '').split(/[,\s]+/).filter(Boolean))
      break
    case 'query':
      cliArgs.push(String(args.q || ''))
      break
    case 'import':
      cliArgs.push(String(args.file || ''))
      break
    default:
      break
  }
  if (args.finalize && command === 'fix') cliArgs.push('--finalize')
  cliArgs.push('--json')

  const env = { ...process.env }
  if (c._env.baseUrl) env.LLM_WIKI_BASE_URL = c._env.baseUrl
  if (c._env.apiKey) env.LLM_WIKI_API_KEY = c._env.apiKey
  if (c._env.model) env.LLM_WIKI_MODEL = c._env.model
  env.PYTHONIOENCODING = 'utf-8'

  const timeout = DEFAULT_TIMEOUT[command] || DEFAULT_TIMEOUT.stats
  return new Promise((resolve) => {
    const proc = spawn(c.python, cliArgs, { cwd: c.engine, env, windowsHide: true })
    let out = ''
    let err = ''
    let settled = false
    const finish = (payload) => { if (!settled) { settled = true; clearTimeout(timer); resolve(payload) } }
    const timer = setTimeout(() => {
      try { proc.kill() } catch {}
      finish({ ok: false, error: `引擎执行超时（${Math.round(timeout / 1000)}s）` })
    }, timeout)
    timer.unref?.()
    proc.stdout?.on('data', (chunk) => { out += String(chunk) })
    proc.stderr?.on('data', (chunk) => { err += String(chunk) })
    proc.on('error', (e) => finish({ ok: false, error: '无法启动 Python：' + String(e?.message || e) }))
    proc.on('close', (code) => {
      const line = out.trim().split(/\r?\n/).filter(Boolean).pop() || ''
      let data
      try { data = JSON.parse(line) }
      catch {
        finish({ ok: false, error: '引擎返回无法解析：' + (out || err || '(空)').slice(-500), exitCode: code })
        return
      }
      finish({ ok: true, command, data })
    })
    if (signal) signal.addEventListener?.('abort', () => { try { proc.kill() } catch {} })
  })
}
