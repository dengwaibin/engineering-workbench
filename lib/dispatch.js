/**
 * lib/dispatch.js —— 调度台执行体：任务拆解、人物理解层、步骤执行、归档。
 *
 * 设计定位（甲方对话式自动执行）：
 *   甲方（用户）说一句任务描述 → 调度台先选一个人物视角「理解需求、想清怎么解」
 *   → 拆成有序可交付步骤（每步绑定一个技能）→ 执行者（Agent）逐步推进并回写
 *   中间产物 → 全部完成后只确认一次归档，产物自动进共享记忆 + 知识库。
 *
 * 运行态落盘在 ~/.dsh/engineering-workbench/runs/，面板可轮询 getRun 看过程。
 */

import { routeSkills } from './skills.js'
import {
  loadLearning, findTemplate, rememberPick, rememberOutcome, rememberTemplate,
} from './learning.js'
import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'

/** 运行态根目录（与知识库同级）。 */
export function runsRoot() {
  return process.env.DSH_ENGINEERING_RUNS_HOME ||
    path.join(os.homedir(), '.dsh', 'engineering-workbench', 'runs')
}

/** 简单 id：时间戳 + 随机段。 */
function newId(prefix = 'run') {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`
}

/** 读一个 run 的 JSON；不存在返回 null。 */
function readRunFile(id) {
  const file = path.join(runsRoot(), `${id}.json`)
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch {
    return null
  }
}

/** 写一个 run 的 JSON（原子：先写临时再 rename）。 */
function writeRunFile(run) {
  const dir = runsRoot()
  fs.mkdirSync(dir, { recursive: true })
  const file = path.join(dir, `${run.id}.json`)
  const tmp = `${file}.tmp`
  fs.writeFileSync(tmp, JSON.stringify(run, null, 2), 'utf8')
  fs.renameSync(tmp, file)
}

/** 列出最近 run（倒序），limit 默认 20。 */
export function listRuns(limit = 20) {
  const dir = runsRoot()
  let files = []
  try {
    files = fs.readdirSync(dir).filter((f) => f.endsWith('.json'))
  } catch {
    return []
  }
  const runs = files
    .map((f) => {
      try { return JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')) } catch { return null }
    })
    .filter(Boolean)
    .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0))
  return runs.slice(0, limit).map((r) => summarizeRun(r))
}

/** 精简版 run（列表用，不带大段 artifact）。 */
function summarizeRun(run) {
  return {
    id: run.id,
    instruction: run.instruction,
    persona: run.persona || null,
    status: run.status,
    stepCount: (run.steps || []).length,
    doneCount: (run.steps || []).filter((s) => s.status === 'done').length,
    createdAt: run.createdAt,
    updatedAt: run.updatedAt,
  }
}

/**
 * 拆解任务：把一句指令拆成有序步骤。
 *
 * @param instruction 任务描述
 * @param catalog buildCatalog() 的结果（含全库技能）
 * @param opts { persona?, maxSteps? }
 *   - persona：显式指定人物视角 id；不传则从 routeSkills 的 dispatch.persona 取
 *   - maxSteps：最多拆几步，默认 6
 * @returns { persona, dispatch, steps }
 *   steps 每项：{ id, title, skillId, skillName, deliverable, status:'pending', output:'', artifacts:[] }
 */
/**
 * [修复] 步骤标题中文化。
 * ddc 层的 summary 是英文原文，直接拼进「步骤 N：」会造成中英混排、现场看不懂。
 * 取值优先级：中文 summary > 中文 domain（分类）+ 技能名 > 原文截断。
 */
function cnStepLabel(s, fallbackId) {
  const id = fallbackId || ''
  const norm = (v) => String(v == null ? '' : v).replace(/\s+/g, ' ').trim()
  const hasCjk = (v) => /[\u4e00-\u9fff]/.test(norm(v))
  // 技能 id/名做人读化：ddc-critical-path-analyzer -> Critical path analyzer
  const humanize = (raw) => {
    const bare = norm(raw).replace(/^ddc-/, '').replace(/^engineering-/, '')
    if (!bare) return ''
    return bare.charAt(0).toUpperCase() + bare.slice(1).replace(/-/g, ' ')
  }
  const summary = norm(s && s.summary)
  // ① 中文摘要最准，直接用
  if (hasCjk(summary)) return summary
  // ② 摘要英文（ddc 层）：用「中文域 · 技能名」，否则同域多步标题会一模一样
  const domain = norm(s && s.domain)
  const skill = humanize((s && s.name) || id)
  if (hasCjk(domain)) return skill ? domain + ' · ' + skill : domain
  // ③ 再退：whenToUse 中文
  const when = norm(s && s.whenToUse)
  if (hasCjk(when)) return when.slice(0, 30)
  // ④ 最后：技能名 + 英文摘要截断
  return (skill || norm(id)) + (summary ? '（' + summary.slice(0, 36) + '）' : '')
}

export function decomposeTask(instruction, catalog, opts = {}) {
  const maxSteps = Math.max(1, Math.min(12, opts.maxSteps || 6))
  const skills = skillList(catalog)
  const byId = new Map(skills.map((s) => [s.id, s]))

  // ⓪ 先问一句：以前是不是跑过一件差不多的事？
  // 这是「预设应当是不断进化的工作流」的落地——不是写死清单，而是从跑成的那一轮长出来。
  // 相似度够高就直接照那套步骤走；失败率高的模板在 findTemplate 里已被降级跳过。
  const learnStore = opts.learning || loadLearning()
  const reuse = opts.reuseTemplate === false ? null : findTemplate(learnStore, instruction)
  if (reuse) {
    const tplSteps = (reuse.template.steps || [])
      .filter((st) => st && st.skillId && byId.has(st.skillId))
      .slice(0, maxSteps)
    if (tplSteps.length) {
      const steps = tplSteps.map((st, i) => {
        const s = byId.get(st.skillId) || {}
        recordSkillUsage(st.skillId, { event: 'routed', via: 'template' })
        return {
          id: newId('step'),
          title: st.title || `步骤 ${i + 1}：${cnStepLabel(s, st.skillId)}`,
          skillId: st.skillId,
          skillName: s.name || st.skillId,
          deliverable: st.deliverable || `用 ${s.name || st.skillId} 产出该步骤的可交付成果`,
          status: 'pending',
          output: '',
          artifacts: [],
          why: '复用上次跑通的步骤（相似度 ' + Math.round(reuse.similarity * 100) + '%）',
        }
      })
      rememberPick({ text: instruction, ids: steps.map((s) => s.skillId), source: 'template' })
      return {
        persona: reuse.template.persona || null,
        needPersona: false,
        dispatch: {
          persona: reuse.template.persona ? [reuse.template.persona] : [],
          primary: steps.slice(0, 2).map((s) => s.skillId),
          supporting: steps.slice(2).map((s) => s.skillId),
          order: steps.map((s) => s.skillId),
        },
        steps,
        reused: {
          templateId: reuse.template.id,
          similarity: reuse.similarity,
          successRate: reuse.successRate,
          uses: reuse.template.uses || 0,
        },
      }
    }
  }

  // 选技能：走 routeSkills（复用概念桥 + n-gram 打分，已叠加学习权重）。
  let routed = null
  try {
    routed = routeSkills(instruction, { catalog, limit: maxSteps + 2 })
  } catch (e) {
    routed = { items: [], dispatch: { persona: [], primary: [], supporting: [], order: [] }, note: '' }
  }

  const order = (routed.dispatch && Array.isArray(routed.dispatch.order)) ? routed.dispatch.order : []
  const personaList = (routed.dispatch && Array.isArray(routed.dispatch.persona)) ? routed.dispatch.persona : []
  const primary = (routed.dispatch && Array.isArray(routed.dispatch.primary)) ? routed.dispatch.primary : []
  const supporting = (routed.dispatch && Array.isArray(routed.dispatch.supporting)) ? routed.dispatch.supporting : []

  // 人物视角（理解层）：按需触发，不是默认必经关卡。
  // 马斯克诊断：明确任务（如「算这个基坑的工程量」）不需要先让人物想一遍怎么解，
  // 直接执行。只有当路由置信度低（需求含糊、多义）或用户显式指定时，才启用人物理解层。
  // 明确任务为含糊任务买单，是浪费。
  const confidence = Number(routed.confidence || 0)
  const needPersona = !!opts.persona || confidence < 0.45
  let persona = null
  if (needPersona) {
    persona = opts.persona || personaList[0] || null
  }

  // 按 order 把技能排进步骤；order 缺的用 primary+supporting 兜底。
  const orderedIds = order.filter((id) => id && skills.some((s) => s.id === id))
  if (orderedIds.length < maxSteps) {
    for (const id of [...primary, ...supporting]) {
      if (!orderedIds.includes(id) && skills.some((s) => s.id === id)) orderedIds.push(id)
    }
  }

  const steps = orderedIds.slice(0, maxSteps).map((id, i) => {
    const s = byId.get(id) || {}
    // 记录路由命中：这个技能被选中进入拆解。
    recordSkillUsage(s.id || id, { event: 'routed' })
    return {
      id: newId('step'),
      title: `步骤 ${i + 1}：${cnStepLabel(s, id)}`,
      skillId: s.id || id,
      skillName: s.name || s.id || id,
      deliverable: `用 ${s.name || s.id} 产出该步骤的可交付成果`,
      status: 'pending',
      output: '',
      artifacts: [],
      // 「凭什么选它」：证据来自路由此刻的命中与历史战绩，面板直接显示。
      why: ((routed.items || []).find((it) => it.id === (s.id || id)) || {}).why || '',
    }
  })

  // 至少留一个步骤（没匹配到技能时，给一个「按指令直接产出」的兜底步）。
  if (!steps.length) {
    steps.push({
      id: newId('step'),
      title: '步骤 1：按指令直接产出',
      skillId: '',
      skillName: '（无匹配技能，直接执行）',
      deliverable: '按任务描述直接产出可交付成果',
      status: 'pending',
      output: '',
      artifacts: [],
    })
  }

  // 记下这一轮选了谁——后面成败回流才知道该给谁加分、给谁扣分。
  rememberPick({ text: instruction, ids: steps.map((s) => s.skillId).filter(Boolean), source: 'keyword' })

  return {
    persona,
    needPersona,
    dispatch: routed.dispatch || { persona: [], primary: [], supporting: [], order: [] },
    steps,
    confidence,
    reused: null,
  }
}

/**
 * 目录形状归一。
 *
 * dispatch.js 的函数既可能被传「技能数组」，也可能被传 buildCatalog() 的结果
 * { local, available, all }。早期代码一律按 catalog.skills 读，而 buildCatalog()
 * 从不返回 skills 字段——形状对不上时静默拿到空数组，症状是「拆解选不出技能」
 * 「使用率全 0」「进化扫描 0 个」。这里统一兜住各种形状。
 */
export function skillList(catalog) {
  if (Array.isArray(catalog)) return catalog
  if (!catalog || typeof catalog !== 'object') return []
  if (Array.isArray(catalog.skills)) return catalog.skills
  if (Array.isArray(catalog.all)) return catalog.all
  if (Array.isArray(catalog.local)) return catalog.local
  return []
}

/**
 * 创建一个 run：拆解 + 落盘。
 * @returns { run } 完整 run（含 steps）
 */
export function createRun({ instruction, persona, projectRoot, catalog, maxSteps }) {
  const decomp = decomposeTask(instruction, catalog, { persona, maxSteps })
  const now = Date.now()
  const run = {
    id: newId('run'),
    instruction: String(instruction || '').trim(),
    persona: decomp.persona,
    projectRoot: projectRoot || '',
    dispatch: decomp.dispatch,
    steps: decomp.steps,
    status: 'running',
    createdAt: now,
    updatedAt: now,
    archived: null,
  }
  writeRunFile(run)
  return run
}

/** 取一个 run 的完整状态（面板轮询用）。 */
export function getRun(id) {
  return readRunFile(id)
}

/**
 * 更新某一步：执行者回写状态、产出、中间产物。
 * @param runId
 * @param stepId
 * @param patch { status:'running'|'done'|'failed', output, artifact? {title,body,path} }
 */
export function updateStep(runId, stepId, patch = {}) {
  const run = readRunFile(runId)
  if (!run) return { ok: false, error: 'run 不存在：' + runId }
  const step = (run.steps || []).find((s) => s.id === stepId)
  if (!step) return { ok: false, error: 'step 不存在：' + stepId }

  if (patch.status) step.status = patch.status
  if (typeof patch.output === 'string') step.output = patch.output
  if (patch.artifact) {
    step.artifacts = step.artifacts || []
    step.artifacts.push(patch.artifact)
  }
  // 记录技能执行：这一步真正跑完了，技能产生了成果。
  // 这是进化的执行反馈来源——测的是「跑出来好不好」，不是「说明书写得好不好」。
  if (step.skillId && (patch.status === 'done' || patch.status === 'failed')) {
    recordSkillUsage(step.skillId, { event: 'executed', runId, stepId })
    // 成败回流：单步结果即时记一次。这是「按每次任务的成败自我调整」的最小闭环——
    // 不必等到整轮归档，一步跑挂了，下一步选择就该变。
    // outcomeLogged 保证同一步只计一次：归档时会跳过已经回流过的步（否则一轮算两遍，
    // 权重会被单轮结果放大，学习曲线变成自欺）。
    if (!step.outcomeLogged) {
      rememberOutcome({ runId, steps: [step] })
      step.outcomeLogged = true
    }
  }
  run.updatedAt = Date.now()

  // 全部步骤 done → 自动进入 awaiting_archive，等待甲方确认归档。
  const steps = run.steps || []
  if (steps.every((s) => s.status === 'done')) {
    run.status = 'awaiting_archive'
  } else if (steps.some((s) => s.status === 'failed')) {
    run.status = 'failed'
  } else {
    run.status = 'running'
  }
  writeRunFile(run)
  return { ok: true, run: summarizeRun(run), step }
}

/**
 * 归档：把整轮产物写进共享记忆（全局库）+ 知识库（项目库）。
 * 甲方只需确认这一次。
 * @param runId
 * @param artifact { title, body, tags, source, scope, projectRoot }
 * @param writeKb writeKb 函数（由 index.js 注入，避免 dispatch 反向依赖 kb 的具体路径）
 */
export function archiveRun(runId, artifact, writeKb) {
  const run = readRunFile(runId)
  if (!run) return { ok: false, error: 'run 不存在：' + runId }
  // [重构] 归档门禁：只有全部步骤跑完才允许归档，挡住半成品/失败轮被写进知识库并沉淀成坏模板。
  if (run.status !== 'awaiting_archive') {
    return { ok: false, error: '须全部步骤 done 进入 awaiting_archive 后才能归档（当前：' + run.status + '）' }
  }
  if (typeof writeKb !== 'function') return { ok: false, error: 'writeKb 未注入' }

  const scope = String(artifact.scope || 'all')
  const tagList = String(artifact.tags || '')
    .split(/[,，]/).map((x) => x.trim()).filter(Boolean)

  const results = []
  const scopes = scope === 'all' ? ['global', 'project'] : [scope]
  for (const s of scopes) {
    if (s === 'project' && !(artifact.projectRoot || run.projectRoot)) continue
    const res = writeKb({
      title: artifact.title,
      body: artifact.body,
      source: artifact.source || `eng_dispatch run ${runId}`,
      tags: tagList,
      scope: s,
      projectRoot: artifact.projectRoot || run.projectRoot,
    })
    results.push({ scope: s, ok: res.ok, path: res.path, error: res.error })
  }

  run.archived = { at: Date.now(), results }
  run.status = results.some((r) => r.ok) ? 'archived' : 'archive_failed'
  run.updatedAt = Date.now()
  writeRunFile(run)

  // 整轮成败回流 + 「预设长成模板」：归档通过的这一轮，下一次相似任务可直接复用。
  // 先建模板（wins/losses 归 0），再记结果（rememberOutcome 会把胜负记到对应模板上），
  // 避免同一轮被计两次。
  if (run.status === 'archived') {
    // [重构] 显式传 success，让模板 wins 真正累加；原来冻结在 0/0，"坏模板自动降级"是死代码。
    rememberTemplate({ text: run.instruction, steps: run.steps || [], persona: run.persona, success: true })
    const fresh = (run.steps || []).filter((s) => !s.outcomeLogged)
    if (fresh.length) {
      rememberOutcome({ runId, steps: fresh, archived: true })
      for (const s of fresh) s.outcomeLogged = true
      writeRunFile(run)
    } else {
      // 每一步在执行时已即时回流过，这里只补记「整轮」维度的结果（模板命中与否）。
      rememberOutcome({ runId, steps: [], archived: true })
    }
  } else {
    const fresh = (run.steps || []).filter((s) => !s.outcomeLogged)
    rememberOutcome({ runId, steps: fresh, archived: false })
    if (fresh.length) {
      for (const s of fresh) s.outcomeLogged = true
      writeRunFile(run)
    }
  }

  return { ok: run.status === 'archived', run: summarizeRun(run), results }
}

/* ------------------------------------------------------------------ */
/* 达尔文进化 triage：技能结构评分，按加权短板排序，给出进化待办。        */
/* 深度优化（paired judge、git 分支、人审）由 Agent 按 darwin-skill 协议跑， */
/* 这里只做 triage 粗排：哪些技能最该先进化。                          */
/* ------------------------------------------------------------------ */

/**
 * 给一个技能打结构分（0-10，模仿 darwin-skill 的 9 维 rubric 的粗粒度版）。
 * 评分维度（权重归一）：
 *   frontmatter 完整、工作流清晰、有失败模式、有检查点、可执行具体、有反例。
 * 只读 SKILL.md 文本，不跑子 agent。
 * @returns { score, gaps:[{dim,weight,score}] }
 */
export function scoreSkillStructure(skillMdText) {
  const text = String(skillMdText || '')
  const has = (re) => re.test(text)
  const dims = [
    { dim: 'frontmatter', weight: 0.2, ok: has(/^---\s*$/m) && has(/^(name|description)\s*:/m) },
    { dim: 'workflow', weight: 0.2, ok: has(/步骤|流程|##\s*(步骤|流程|工作流|Step)/i) },
    { dim: 'failure', weight: 0.15, ok: has(/失败|异常|风险|踩坑|兜底|error|失败模式/i) },
    { dim: 'checkpoint', weight: 0.1, ok: has(/检查|验收|验证|门禁|确认|checkpoint|verify/i) },
    { dim: 'specificity', weight: 0.2, ok: has(/```|命令|运行|执行|示例|example|用法/i) || text.length > 800 },
    { dim: 'counterexample', weight: 0.15, ok: has(/不要|避免|禁止|反例|不适用|SKIP|不要/i) },
  ]
  const scored = dims.map((d) => ({ dim: d.dim, weight: d.weight, score: d.ok ? 10 : 0 }))
  const score = Math.round(scored.reduce((a, d) => a + d.weight * d.score, 0))
  const gaps = scored.filter((d) => d.score < 10)
    .map((d) => ({ dim: d.dim, weight: d.weight, gap: Math.round(d.weight * (10 - d.score) / 10 * 10) / 10 }))
    .sort((a, b) => b.gap - a.gap)
  return { score, gaps }
}

/**
 * 进化 triage：扫描全库技能，综合**结构分**与**执行反馈**排序，返回最该进化的待办。
 *
 * 马斯克诊断：结构分只测「说明书写得好不好」（有没有检查点、失败模式），
 * 但说明书与成品是两回事。真正该进化的是**跑出来不好**的技能。
 * 因此这里把执行反馈（命中率、执行失败率）并入排序：
 *   - 从未被执行、结构分又低 → 死重候选（该删，不是该进化）
 *   - 被执行但执行失败率高 → 最该进化（跑出来不好，优先改）
 *   - 结构分低但从没被路由到 → 优先级低（先解决命中率，再谈优化）
 *
 * @param catalog buildCatalog() 结果
 * @param opts { readSkillBody, limit } readSkillBody(id, root) 由外部注入读正文
 * @returns { scanned, total, ranked:[{id,name,layer,score,gaps,execution,priority,reason}] }
 */
export function evolveTriage(catalog, opts = {}) {
  const readSkillBody = opts.readSkillBody
  const limit = Math.min(50, opts.limit || 20)
  const skills = skillList(catalog)
  const root = opts.root

  // 取执行反馈（使用率统计）。
  const usage = skillUsageStats(catalog).items
  const usageById = new Map(usage.map((u) => [u.id, u]))

  const ranked = []
  for (const s of skills) {
    let text = ''
    try {
      if (typeof readSkillBody === 'function') text = readSkillBody(s.id, root)
    } catch { text = '' }
    if (!text && s.summary) text = s.summary
    const { score, gaps } = scoreSkillStructure(text)

    const u = usageById.get(s.id) || { routed: 0, executed: 0, hits: 0, status: 'cold' }
    // 执行失败率：被执行但 status 是 done 的比例反推（executed 里 done 占比）。
    // 这里用 hits 与 executed 的关系做粗判：executed 越多且结构分低，越该进化。
    const execution = {
      routed: u.routed,
      executed: u.executed,
      hits: u.hits,
      status: u.status,
    }

    // 优先级计算：执行反馈 + 结构分的合成。
    // - 被执行过（executed>0）且结构分低：跑出来不好 → 最高优先级（真正要改）
    // - 从未执行但结构分低：可能只是没被路由到 → 次优先（先解决命中）
    // - 结构分高且被执行：好技能，不进进化待办
    let priority = score
    let reason = '结构分低'
    if (u.executed > 0) {
      // 被执行过：执行反馈权重更高
      priority = Math.round(score * 0.4 + (10 - Math.min(10, u.executed)) * 0.6)
      reason = u.executed >= 3 ? '执行多次但结构弱，跑出来不好' : '执行过但结构弱'
    } else if (u.routed > 0) {
      priority = Math.round(score * 0.7 + 3)
      reason = '被路由到但未执行，结构待补'
    } else {
      priority = Math.round(score * 0.85 + 1)
      reason = '从未命中，结构低，死重候选'
    }

    ranked.push({
      id: s.id,
      name: s.name,
      layer: s.layer,
      score,
      gaps,
      execution,
      priority,
      reason,
    })
  }
  // 按 priority 升序（越该先进化在前）；同分按执行次数降序（跑过多次的优先改）。
  ranked.sort((a, b) => a.priority - b.priority || (b.execution.executed - a.execution.executed))
  return {
    scanned: ranked.length,
    total: ranked.length,
    ranked: ranked.slice(0, limit),
  }
}

function gapSum(item) {
  return (item.gaps || []).reduce((a, g) => a + (g.gap || 0), 0)
}

/* ------------------------------------------------------------------ */
/* 技能使用率追踪（马斯克「白痴指数」诊断）                              */
/* 记录每个技能被真正用到（路由命中 + 步骤执行）的次数，算出命中率。    */
/* 从未命中的技能是死重——它们拖慢路由、挤占注意力，却从不产生成果。    */
/* ------------------------------------------------------------------ */

/** 使用率日志路径（与 runs/workflows 同级）。 */
export function usageLogPath() {
  return process.env.DSH_ENGINEERING_USAGE_LOG ||
    path.join(os.homedir(), '.dsh', 'engineering-workbench', 'skill-usage.jsonl')
}

/** 追加一条使用记录（JSONL，一行一条，原子追加）。 */
export function recordSkillUsage(skillId, rec = {}) {
  if (!skillId) return
  const entry = {
    skill: String(skillId),
    runId: rec.runId || '',
    stepId: rec.stepId || '',
    event: rec.event || 'routed', // routed（被路由选中）/ executed（步骤执行回写）
    at: Date.now(),
  }
  try {
    fs.mkdirSync(path.dirname(usageLogPath()), { recursive: true })
    fs.appendFileSync(usageLogPath(), JSON.stringify(entry) + '\n', 'utf8')
  } catch { /* 使用率日志失败不阻塞主流程 */ }
}

/**
 * 算技能命中率（白痴指数诊断）。
 * @param catalog buildCatalog() 结果
 * @returns { stats, items:[{id,name,layer,hits,routed,executed,hitRate,status}] }
 *   status: hot（命中率高，主力）/ warm（偶尔命中）/ cold（从未命中，死重候选）
 */
export function skillUsageStats(catalog) {
  const skills = skillList(catalog)
  const counts = new Map() // skillId -> { routed, executed }
  let lines = []
  try {
    lines = fs.readFileSync(usageLogPath(), 'utf8').split('\n').filter(Boolean)
  } catch { /* 无日志文件 */ }
  for (const line of lines) {
    try {
      const rec = JSON.parse(line)
      if (!rec.skill) continue
      if (!counts.has(rec.skill)) counts.set(rec.skill, { routed: 0, executed: 0 })
      if (rec.event === 'executed') counts.get(rec.skill).executed += 1
      else counts.get(rec.skill).routed += 1
    } catch { /* 跳过坏行 */ }
  }
  const items = skills.map((s) => {
    const c = counts.get(s.id) || { routed: 0, executed: 0 }
    const hits = c.routed + c.executed
    const hitRate = hits > 0 ? Math.round((c.executed / hits) * 100) : 0
    let status = 'cold'
    if (hits >= 5) status = 'hot'
    else if (hits >= 1) status = 'warm'
    return {
      id: s.id, name: s.name, layer: s.layer,
      routed: c.routed, executed: c.executed, hits,
      hitRate, status,
    }
  })
  const total = items.length
  const cold = items.filter((i) => i.status === 'cold').length
  const warm = items.filter((i) => i.status === 'warm').length
  const hot = items.filter((i) => i.status === 'hot').length
  const stats = { total, hot, warm, cold, coldRate: total ? Math.round((cold / total) * 100) : 0 }
  // 按命中数降序，cold 的排最后（死重候选在末尾，便于一眼看到该删的）
  items.sort((a, b) => b.hits - a.hits || a.id.localeCompare(b.id))
  return { stats, items }
}

/* ------------------------------------------------------------------ */
/* 工作流沉淀 + 员工（人物视角）管理                                    */
/* 常用需求跑成一轮后，把拆解模式存成工作流，下次直接复用；             */
/* 人物视角登记为「员工」，可分配给不同任务/工作流。                   */
/* ------------------------------------------------------------------ */

/** 工作流存储目录（与 runs 同级）。 */
export function workflowsRoot() {
  return process.env.DSH_ENGINEERING_WF_HOME ||
    path.join(os.homedir(), '.dsh', 'engineering-workbench', 'workflows')
}

function wfFile(id) {
  return path.join(workflowsRoot(), `${id}.json`)
}

function readWf(id) {
  try { return JSON.parse(fs.readFileSync(wfFile(id), 'utf8')) } catch { return null }
}

function writeWf(wf) {
  fs.mkdirSync(workflowsRoot(), { recursive: true })
  const tmp = `${wfFile(wf.id)}.tmp`
  fs.writeFileSync(tmp, JSON.stringify(wf, null, 2), 'utf8')
  fs.renameSync(tmp, wfFile(wf.id))
}

/**
 * 从一轮 run 沉淀成工作流：把 run 的拆解模式（步骤 + 技能 + 人物）存下来。
 * @param runId 已跑完（至少 awaiting_archive）的 run
 * @param meta { name, description, tags }
 * @returns { workflow } 工作流对象 { id, name, description, tags, steps, persona, sourceRun, createdAt }
 */
export function saveWorkflow(runId, meta = {}) {
  const run = readRunFile(runId)
  if (!run) return { ok: false, error: 'run 不存在：' + runId }
  const steps = (run.steps || []).map((s) => ({
    title: s.title,
    skillId: s.skillId,
    skillName: s.skillName,
    deliverable: s.deliverable,
  }))
  const wf = {
    id: newId('wf'),
    name: String(meta.name || run.instruction).slice(0, 80),
    description: String(meta.description || run.instruction),
    tags: String(meta.tags || '')
      .split(/[,，]/).map((x) => x.trim()).filter(Boolean),
    persona: run.persona || null,
    steps,
    sourceRun: runId,
    createdAt: Date.now(),
  }
  writeWf(wf)
  return { ok: true, workflow: wf }
}

/** 列出全部工作流（倒序，按创建时间）。 */
export function listWorkflows(limit = 50) {
  const dir = workflowsRoot()
  let files = []
  try { files = fs.readdirSync(dir).filter((f) => f.endsWith('.json')) } catch { return [] }
  return files
    .map((f) => { try { return JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')) } catch { return null } })
    .filter(Boolean)
    .sort((a, b) => (b.createdAt || 0) - (a.createdAt || 0))
    .slice(0, limit)
}

/** 取单个工作流。 */
export function getWorkflow(id) {
  return readWf(id)
}

/** 删除工作流。 */
export function deleteWorkflow(id) {
  try { fs.rmSync(wfFile(id), { force: true }); return { ok: true } } catch (e) { return { ok: false, error: e.message } }
}

/**
 * 基于工作流创建 run：直接复用已沉淀的拆解模式，不再重新路由。
 * @param wfId 工作流 id
 * @param instruction 本次任务的补充说明（可选，覆盖工作流默认指令）
 * @param projectRoot
 * @returns { run } 新建的 run（步骤来自工作流）
 */
export function createRunFromWorkflow(wfId, instruction, projectRoot) {
  const wf = readWf(wfId)
  if (!wf) return { ok: false, error: '工作流不存在：' + wfId }
  const now = Date.now()
  const run = {
    id: newId('run'),
    instruction: String(instruction || wf.description).trim(),
    persona: wf.persona || null,
    projectRoot: projectRoot || '',
    dispatch: {
      persona: wf.persona ? [wf.persona] : [],
      primary: [],
      supporting: [],
      order: [],
    },
    steps: (wf.steps || []).map((s) => ({
      id: newId('step'),
      title: s.title,
      skillId: s.skillId,
      skillName: s.skillName,
      deliverable: s.deliverable,
      status: 'pending',
      output: '',
      artifacts: [],
    })),
    status: 'running',
    createdAt: now,
    updatedAt: now,
    archived: null,
    workflow: wfId,
  }
  writeRunFile(run)
  return { ok: true, run }
}
