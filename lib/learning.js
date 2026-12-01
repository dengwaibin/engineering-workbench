/**
 * 选择策略的学习层：让「自动选择技能/专家」不再是写死的清单。
 *
 * 为什么要有这一层（三个判断，都来自实际踩到的坑）：
 *   1. 面板原先在 client.js 里写死 67 条技能 + 35 位专家，用纯关键词打分，
 *      一条都没命中时退回 SKILLS[0]——于是永远显示「已为你选好 3 个技能 · 3 位专家」。
 *      那不是推荐，是装饰。用户问的第一句话是「它凭什么替我选」，这一层就是回答。
 *   2. 成败必须回流。旧实现只记「被路由 / 被执行」（skill-usage.jsonl），
 *      从不记结果，所以进化 triage 永远只能看到「从未命中」。
 *   3. 预设应当是**会长大的工作流**：一句和上次相似的指令，应该直接复用
 *      上次跑成的那套步骤（模板），而不是每次从零重新猜。
 *
 * 数据落在 ~/.dsh/engineering-workbench/selection-learning.json，纯 JSON，可手改、可删。
 * 这个文件坏了不能让面板挂：所有读盘都是 try/catch + 兜底空状态。
 */

import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'

const FILE_NAME = 'selection-learning.json'
const EVENT_CAP = 240
const TEMPLATE_CAP = 80

/** 学习库路径。env DSH_ENGINEERING_LEARNING 可改（测试用）。 */
export function learningFile() {
  if (process.env.DSH_ENGINEERING_LEARNING) return process.env.DSH_ENGINEERING_LEARNING
  return path.join(os.homedir(), '.dsh', 'engineering-workbench', FILE_NAME)
}

function emptyStore() {
  return { version: 1, updatedAt: 0, skills: {}, roles: {}, templates: [], events: [] }
}

/** 读学习库。任何异常都退化为空状态——学习不是刚需，不能挡住主流程。 */
export function loadLearning() {
  try {
    const raw = fs.readFileSync(learningFile(), 'utf8')
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object') return emptyStore()
    return {
      version: 1,
      updatedAt: Number(parsed.updatedAt) || 0,
      skills: parsed.skills && typeof parsed.skills === 'object' ? parsed.skills : {},
      roles: parsed.roles && typeof parsed.roles === 'object' ? parsed.roles : {},
      templates: Array.isArray(parsed.templates) ? parsed.templates : [],
      events: Array.isArray(parsed.events) ? parsed.events : [],
    }
  } catch {
    return emptyStore()
  }
}

/** 写学习库（原子替换）。 */
export function saveLearning(store) {
  const file = learningFile()
  try {
    fs.mkdirSync(path.dirname(file), { recursive: true })
    store.updatedAt = Date.now()
    if (store.templates.length > TEMPLATE_CAP) {
      store.templates = store.templates.slice().sort((a, b) => (b.lastAt || 0) - (a.lastAt || 0)).slice(0, TEMPLATE_CAP)
    }
    if (store.events.length > EVENT_CAP) store.events = store.events.slice(-EVENT_CAP)
    const tmp = file + '.tmp'
    fs.writeFileSync(tmp, JSON.stringify(store, null, 2), 'utf8')
    fs.renameSync(tmp, file)
    return true
  } catch {
    return false
  }
}

/**
 * 任务词袋（与 skills.js 的 tokenize 同口径，但不 import 它——
 * skills.js 要 import 本文件取权重，反向 import 会成环）。
 */
export function termsOf(text) {
  const q = String(text || '').toLowerCase()
  const out = []
  const seen = new Set()
  const push = (t) => {
    if (!t || seen.has(t)) return
    seen.add(t)
    out.push(t)
  }
  for (const w of q.split(/[^a-z0-9_-]+/)) if (w.length >= 2) push(w)
  for (const run of q.match(/[一-龥]+/g) || []) {
    if (run.length <= 2) { push(run); continue }
    for (let n = 4; n >= 2; n--) {
      for (let i = 0; i + n <= run.length; i++) push(run.slice(i, i + n))
    }
  }
  return out
}

/** 交集/并集。用它衡量「这次的任务」和「学到的模板」像不像。 */
export function jaccard(a, b) {
  const A = new Set(a || [])
  const B = new Set(b || [])
  if (!A.size || !B.size) return 0
  let inter = 0
  for (const x of A) if (B.has(x)) inter++
  return inter / (A.size + B.size - inter)
}

function bucket(store, kind) {
  return kind === 'role' ? store.roles : store.skills
}

function recOf(store, kind, id) {
  const b = bucket(store, kind)
  return b && b[id] ? b[id] : null
}

function ensureRec(store, kind, id) {
  const b = bucket(store, kind)
  if (!b[id]) {
    b[id] = { tries: 0, wins: 0, losses: 0, manual: 0, lastAt: 0, terms: [] }
  }
  return b[id]
}

/** 成功率（拉普拉斯平滑）：0 次记录时是 0.5，不是 0 也不是 1。 */
function rateOf(rec) {
  if (!rec) return 0.5
  const wins = (rec.wins || 0) + (rec.manual || 0) * 0.5
  const losses = rec.losses || 0
  return (wins + 1) / (wins + losses + 2)
}

/**
 * 学习权重：把「历史表现」折成乘数，乘在关键词得分上。
 *
 * 设计取舍：
 *   - 只调 ±25%（0.75..1.25），反馈不足时向 1 收缩。关键词命中仍是主判据，
 *     学习只在「两个都命中」时决定谁先谁后——避免几轮随机结果把好技能压死。
 *   - 手动指定（用户在面板上钉住的）算半次成功，比自动路由的弱，但仍算数。
 */
export function learnWeight(store, kind, id, terms) {
  const rec = recOf(store, kind, id)
  if (!rec) return { mult: 1, tries: 0, rate: 0.5, wins: 0, losses: 0 }
  const rate = rateOf(rec)
  const tries = (rec.wins || 0) + (rec.losses || 0)
  const k = Math.min(1, tries / 3)
  let mult = 1 + (0.75 + 0.5 * rate - 1) * k
  // 同一个技能在这类任务上被用过：任务词越像，越可信。
  const sim = jaccard(terms || [], rec.terms || [])
  if (sim > 0) mult *= 1 + 0.08 * Math.min(1, sim * 3)
  mult = Math.max(0.6, Math.min(1.4, mult))
  return { mult, tries, rate, wins: rec.wins || 0, losses: rec.losses || 0 }
}

/** 一句话说清「为什么选它」——面板上要能显示，不许只说「智能匹配」。 */
export function pickReason(store, kind, id, hits) {
  const w = learnWeight(store, kind, id, [])
  const parts = []
  if (hits && hits.length) parts.push('命中 ' + hits.slice(0, 3).join('、'))
  if (w.tries > 0) {
    parts.push('近 ' + w.tries + ' 次 ' + Math.round(w.rate * 100) + '% 成')
  } else {
    parts.push('尚无战绩')
  }
  if (w.mult > 1.02) parts.push('权重上调')
  else if (w.mult < 0.98) parts.push('权重下调')
  return parts.join(' · ')
}

/**
 * 给一批候选乘上学习权重并附上解释。
 * items 需要 {id, score, hits}；返回同序重排后的新数组（不改原对象）。
 */
export function applyWeights(store, kind, items, terms) {
  return (items || [])
    .map((it) => {
      const w = learnWeight(store, kind, it.id, terms)
      return {
        ...it,
        baseScore: it.score,
        score: it.score * w.mult,
        weight: Number(w.mult.toFixed(3)),
        samples: w.tries,
        successRate: Number(w.rate.toFixed(3)),
        why: pickReason(store, kind, it.id, it.hits),
      }
    })
    .sort((a, b) => b.score - a.score || a.id.localeCompare(b.id))
}

/**
 * 找可复用的模板：这次的任务和以前跑成的那一轮足够像，就直接照那套步骤走。
 * 失败率高的模板自动降级（不删——留着还能看它是怎么错的）。
 */
export function findTemplate(store, text, opts = {}) {
  const terms = termsOf(text)
  const minSim = Number(opts.minSim) || 0.5
  let best = null
  for (const tpl of store.templates || []) {
    if (!tpl || !Array.isArray(tpl.steps) || !tpl.steps.length) continue
    const rate = rateOf({ wins: tpl.wins || 0, losses: tpl.losses || 0 })
    if ((tpl.losses || 0) >= 2 && rate < 0.4) continue
    const sim = jaccard(terms, tpl.terms || [])
    if (sim < minSim) continue
    const rank = sim * (0.6 + 0.4 * rate)
    if (!best || rank > best.rank) best = { tpl, sim, rank, rate }
  }
  if (!best) return null
  return { template: best.tpl, similarity: Number(best.sim.toFixed(3)), successRate: Number(best.rate.toFixed(3)) }
}

function pushEvent(store, ev) {
  store.events.push({ t: Date.now(), ...ev })
}

/**
 * 记一次「选了什么」。source 区分三种来路，后面复盘才知道是关键词赢的还是模板赢的。
 */
export function rememberPick(opts = {}) {
  const store = loadLearning()
  const terms = termsOf(opts.text || '')
  const kind = opts.kind === 'role' ? 'role' : 'skill'
  const ids = Array.isArray(opts.ids) ? opts.ids : []
  for (const id of ids) {
    const rec = ensureRec(store, kind, id)
    rec.tries = (rec.tries || 0) + 1
    rec.lastAt = Date.now()
    // 记住「这类任务」长什么样：下次相似任务给一点点加成。
    if (terms.length) {
      const merged = new Set([...(rec.terms || []), ...terms.slice(0, 24)])
      rec.terms = [...merged].slice(-40)
    }
  }
  pushEvent(store, { kind: 'pick', source: opts.source || 'keyword', ids, text: String(opts.text || '').slice(0, 240) })
  saveLearning(store)
  return store
}

/**
 * 记一次「结果」。这是整个闭环最关键的一步：
 * 没有它，面板只能统计「谁被选中过」，永远不知道「谁真的管用」。
 */
export function rememberOutcome(opts = {}) {
  const store = loadLearning()
  const steps = Array.isArray(opts.steps) ? opts.steps : []
  const skillIds = []
  for (const st of steps) {
    const id = st && (st.skillId || st.id)
    if (!id) continue
    skillIds.push(id)
    const rec = ensureRec(store, 'skill', id)
    rec.lastAt = Date.now()
    if (st.status === 'done') rec.wins = (rec.wins || 0) + 1
    else if (st.status === 'failed') rec.losses = (rec.losses || 0) + 1
  }
  // 模板成败：这一轮的步骤和某个模板吻合，就把结果记到那个模板头上。
  const archived = opts.archived === true
  const anyFailed = steps.some((st) => st && st.status === 'failed')
  const key = skillIds.join('>')
  if (key) {
    for (const tpl of store.templates || []) {
      const tplKey = (tpl.steps || []).map((s) => s.skillId || s.id).filter(Boolean).join('>')
      if (tplKey !== key) continue
      tpl.lastAt = Date.now()
      tpl.uses = (tpl.uses || 0) + 1
      if (archived && !anyFailed) tpl.wins = (tpl.wins || 0) + 1
      else if (anyFailed) tpl.losses = (tpl.losses || 0) + 1
      break
    }
  }
  pushEvent(store, {
    kind: 'outcome',
    runId: opts.runId || '',
    archived,
    failed: anyFailed,
    ids: skillIds,
  })
  saveLearning(store)
  return store
}

/**
 * 记一次人工反馈：用户把某个推荐剔掉、或钉住某个技能。
 * 剔除是最干净的负样本——它不需要等到任务跑完。
 */
export function rememberFeedback(opts = {}) {
  const store = loadLearning()
  const kind = opts.kind === 'role' ? 'role' : 'skill'
  const dropped = Array.isArray(opts.dropped) ? opts.dropped : []
  const kept = Array.isArray(opts.kept) ? opts.kept : []
  for (const id of dropped) {
    const rec = ensureRec(store, kind, id)
    rec.losses = (rec.losses || 0) + 1
    rec.tries = (rec.tries || 0) + 1
    rec.lastAt = Date.now()
  }
  for (const id of kept) {
    const rec = ensureRec(store, kind, id)
    rec.manual = (rec.manual || 0) + 1
    rec.lastAt = Date.now()
  }
  pushEvent(store, { kind: 'feedback', kind2: kind, dropped, kept })
  saveLearning(store)
  return store
}

/** 把一轮走通的拆解存成模板——「预设」就是从这里长出来的。 */
export function rememberTemplate(opts = {}) {
  const store = loadLearning()
  const steps = (Array.isArray(opts.steps) ? opts.steps : [])
    .map((s) => ({
      skillId: s.skillId || s.id || '',
      title: s.title || '',
      deliverable: s.deliverable || '',
    }))
    .filter((s) => s.skillId)
  if (!steps.length) return store
  const terms = termsOf(opts.text || '')
  const key = steps.map((s) => s.skillId).join('>')
  const exist = (store.templates || []).find(
    (t) => (t.steps || []).map((s) => s.skillId).join('>') === key
  )
  if (exist) {
    exist.lastAt = Date.now()
    exist.uses = (exist.uses || 0) + 1
    if (opts.success === true) exist.wins = (exist.wins || 0) + 1
    if (opts.success === false) exist.losses = (exist.losses || 0) + 1
    if (terms.length) exist.terms = [...new Set([...(exist.terms || []), ...terms.slice(0, 24)])].slice(-40)
  } else {
    store.templates.push({
      id: 'tpl-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 7),
      text: String(opts.text || '').slice(0, 240),
      terms,
      steps,
      persona: opts.persona || null,
      uses: 1,
      wins: opts.success === true ? 1 : 0,
      losses: opts.success === false ? 1 : 0,
      lastAt: Date.now(),
    })
  }
  pushEvent(store, { kind: 'template', key })
  saveLearning(store)
  return store
}

/** 面板「进化」段要看的数：谁在涨、谁在掉、有几个模板、样本多少。 */
export function learningReport() {
  const store = loadLearning()
  const rowsOf = (b) =>
    Object.entries(b || {}).map(([id, rec]) => {
      const rate = rateOf(rec)
      return {
        id,
        tries: (rec.wins || 0) + (rec.losses || 0),
        wins: rec.wins || 0,
        losses: rec.losses || 0,
        manual: rec.manual || 0,
        rate: Number(rate.toFixed(3)),
        weight: Number(learnWeight(store, 'skill', id, []).mult.toFixed(3)),
        lastAt: rec.lastAt || 0,
      }
    })
  const skills = rowsOf(store.skills)
  const roles = rowsOf(store.roles)
  const samples = skills.reduce((n, r) => n + r.tries, 0)
  const byWeight = (a, b) => b.weight - a.weight
  return {
    file: learningFile(),
    updatedAt: store.updatedAt || 0,
    samples,
    skills: {
      learned: skills.filter((r) => r.tries > 0).length,
      gainers: skills.filter((r) => r.tries > 0 && r.weight > 1.001).sort(byWeight).slice(0, 8),
      losers: skills.filter((r) => r.tries > 0 && r.weight < 0.999).sort(byWeight).slice(0, 8),
    },
    roles: {
      learned: roles.filter((r) => r.tries > 0).length,
      rows: roles.sort(byWeight).slice(0, 8),
    },
    templates: (store.templates || [])
      .slice()
      .sort((a, b) => (b.wins || 0) - (a.wins || 0) || (b.lastAt || 0) - (a.lastAt || 0))
      .slice(0, 10)
      .map((t) => ({
        id: t.id,
        text: t.text || '',
        uses: t.uses || 0,
        wins: t.wins || 0,
        losses: t.losses || 0,
        rate: Number(rateOf({ wins: t.wins || 0, losses: t.losses || 0 }).toFixed(3)),
        steps: (t.steps || []).map((s) => s.skillId),
        lastAt: t.lastAt || 0,
      })),
    templateCount: (store.templates || []).length,
    recent: (store.events || []).slice(-12).reverse(),
  }
}

/** 清空学习结果（保留文件本身）。用户觉得学歪了要能一键回到零。 */
export function resetLearning() {
  saveLearning(emptyStore())
  return learningReport()
}
