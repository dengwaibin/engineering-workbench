/**
 * 历史会话读取层。
 *
 * 面板原来的问题：它只会「往新会话里派发」，看不见用户已有的对话——
 * 换个窗口就要把上下文重新贴一遍。这一层把「这台机器上到底有哪些对话」
 * 和「某个对话里说了什么」变成面板能直接取的数据。
 *
 * 两条读取通道，先权威后原始：
 *   1. ctx.sessionQuery —— DSH 自己的会话查询服务，版本无关，是首选；
 *   2. 直接解析 session.v4.jsonl.zstd —— 冷会话（没有 live 后端）时
 *      sessionQuery 未必给得出内容，而文件永远在。
 * 文件格式是「一个 JSONL 记录一个 zstd 帧」的多帧拼接，整块解压只能拿到
 * 第一帧（表现为「只有一行 session 头」），必须按魔数切帧逐帧解。
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import zlib from 'node:zlib'

export const SESSIONS_ROOT = path.join(os.homedir(), '.dsh', 'sessions')
const SESSION_FILE = 'session.v4.jsonl.zstd'
const ZSTD_MAGIC = [0x28, 0xb5, 0x2f, 0xfd]

/** 会话清单缓存：面板刷新一次列表要 stat 几十个目录，别每次都重扫。 */
const LIST_TTL_MS = 15000
let listCache = { at: 0, value: null }

/* ------------------------------------------------------------------ */
/* zstd 多帧解码                                                       */
/* ------------------------------------------------------------------ */

function hasZstd() {
  return typeof zlib.zstdDecompressSync === 'function'
}

function magicOffsets(buf) {
  const hits = []
  for (let i = 0; i + 4 <= buf.length; i++) {
    if (buf[i] === ZSTD_MAGIC[0] && buf[i + 1] === ZSTD_MAGIC[1] &&
        buf[i + 2] === ZSTD_MAGIC[2] && buf[i + 3] === ZSTD_MAGIC[3]) hits.push(i)
  }
  return hits
}

/**
 * 把一个会话文件解成事件对象数组。
 * @returns {Array<{type?: string, seq?: number, time?: number, data?: any}>}
 */
export function decodeSessionFile(buf) {
  const out = []
  if (!buf || buf.length === 0) return out
  if (!hasZstd()) return out

  const starts = magicOffsets(buf)
  if (starts.length === 0) return out
  for (let i = 0; i < starts.length; i++) {
    const from = starts[i]
    const to = i + 1 < starts.length ? starts[i + 1] : buf.length
    let text = ''
    try {
      text = zlib.zstdDecompressSync(buf.subarray(from, to)).toString('utf8')
    } catch { continue /* 损坏帧跳过，其余照读 */ }
    for (const line of text.split('\n')) {
      const trimmed = line.trim()
      if (!trimmed) continue
      try {
        const parsed = JSON.parse(trimmed)
        if (parsed && typeof parsed === 'object') out.push(parsed)
      } catch { /* 非 JSON 行忽略 */ }
    }
  }
  return out
}

/* ------------------------------------------------------------------ */
/* 超时保护                                                            */
/* ------------------------------------------------------------------ */

/**
 * sessionQuery 的某些读法会「永不返回」（它内部要等一个 prepare 完成的信号，
 * 冷会话永远等不到）。面板是同步 HTTP 请求，绝不能陪着它一起挂——
 * 超时即放弃，退回文件通道。
 */
function withTimeout(promise, ms, fallback) {
  return new Promise((resolve) => {
    let settled = false
    const timer = setTimeout(() => {
      if (settled) return
      settled = true
      resolve(fallback)
    }, ms)
    Promise.resolve(promise).then((value) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      resolve(value)
    }, () => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      resolve(fallback)
    })
  })
}

/* ------------------------------------------------------------------ */
/* 会话索引：sessionId → 文件                                          */
/* ------------------------------------------------------------------ */

function readSessionFileMap() {
  const map = new Map()
  let dirs = []
  try { dirs = fs.readdirSync(SESSIONS_ROOT) } catch { return map }
  for (const workspace of dirs) {
    const workspaceDir = path.join(SESSIONS_ROOT, workspace)
    let entries = []
    try { entries = fs.readdirSync(workspaceDir, { withFileTypes: true }) } catch { continue }
    for (const entry of entries) {
      if (!entry.isDirectory()) continue
      const file = path.join(workspaceDir, entry.name, SESSION_FILE)
      let stat = null
      try { stat = fs.statSync(file) } catch { continue }
      if (!stat || !stat.isFile()) continue
      map.set(entry.name, { file, mtimeMs: stat.mtimeMs, bytes: stat.size })
    }
  }
  return map
}

/* ------------------------------------------------------------------ */
/* 事件 → 面板要的「一条消息」                                          */
/* ------------------------------------------------------------------ */

/**
 * 会话里会混进上下文注入块（system-reminder / untrusted-memory / 记忆快照），
 * 它们在文件里是「用户消息」，但用户从没打过这些字。列表与正文都先剥掉，
 * 剥完为空就整条不要——否则面板里一半条目会是一模一样的提醒。
 */
const INJECTED_BLOCK = /<(system-reminder|untrusted-memory|acp-system|context-refresh)>[\s\S]*?<\/\1>/gi

export function stripInjected(text) {
  const raw = String(text == null ? '' : text)
  if (!raw) return ''
  const trimmedStart = raw.trimStart()
  if (WHOLE_MESSAGE_MARKERS.some((marker) => trimmedStart.startsWith(marker))) return ''
  const withoutBlocks = raw
    .replace(INJECTED_BLOCK, ' ')
    /* 代理插进来的消息定位标记（<acp tokens="63" ...>m05846</acp>），
       用户在界面上从没见过它。 */
    .replace(/<acp[^>]*>[\s\S]*?<\/acp>/gi, ' ')
  const kept = withoutBlocks
    .split('\n')
    .filter((line) => !isMachineLine(line))
    .join('\n')
  return kept.replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim()
}

/**
 * 逐行判断「这句是不是机器自己加的」。
 *
 * 会话文件里有一整类 user/message：用户一个字都没打，只有时间采样、
 * 时区声明、耗时统计。它们混在对话流里就是噪音——真实会话里
 * 547 条用户消息有一大半是这种。剥掉之后剩下的才是「人说的话」。
 */
const MACHINE_LINE = [
  /^Time sampled while preparing\b/i,
  /^Browser time zone for this request:/i,
  /^Elapsed since the preceding step context:/i,
  /^Elapsed since the preceding model-visible message:/i,
  /^\[model changed:/i,
  /^\[cwd: resolvedFrom=/,
  /^\[Notice: /,
  /^\[save-token #/,
  /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/,
]

/**
 * 整条消息都是机器写的注入，一个字都不用留。
 * 典型是记忆插件每个 turn 灌进来的快照——会话文件里它就是一条
 * user/message，界面上从来没显示过。
 */
const WHOLE_MESSAGE_MARKERS = [
  'MNEMON RUNTIME MEMORY SNAPSHOT',
  'MNEMON SCOPED RUNTIME MEMORY PROTOCOL',
  'MNEMON VIEW ROUTES',
  '【灵枢最近记忆】',
  '以下是与你这次请求可能相关的记忆摘要',
  '<hindsight_pages>',
]

function isMachineLine(line) {
  const trimmed = String(line || '').trim()
  if (!trimmed) return false
  return MACHINE_LINE.some((re) => re.test(trimmed))
}

function textOfUser(event) {
  const data = event && event.data
  const content = data && data.content
  if (!Array.isArray(content)) return ''
  return stripInjected(content.filter((p) => p && p.type === 'text' && typeof p.text === 'string')
    .map((p) => p.text).join('\n'))
}

function textOfAssistant(event) {
  const data = event && event.data
  const message = data && data.message
  const content = message && message.content
  if (!Array.isArray(content)) return ''
  return content.filter((p) => p && p.type === 'text' && typeof p.text === 'string')
    .map((p) => p.text).join('\n').trim()
}

function toolNamesOf(event) {
  const data = event && event.data
  const message = data && data.message
  const content = message && message.content
  if (!Array.isArray(content)) return []
  return content.filter((p) => p && p.type === 'tool-call' && p.name).map((p) => String(p.name))
}

/**
 * 把一个事件转成面板可渲染的一条。
 * user 取 data.content，assistant 取 data.message.content —— 两者形状不同。
 */
function toMessage(event) {
  if (!event || typeof event.type !== 'string') return null
  if (event.type === 'user/message') {
    const text = textOfUser(event)
    if (!text) return null
    return { role: 'user', text, time: Number(event.time) || 0, seq: Number(event.seq) || 0 }
  }
  if (event.type === 'assistant/message') {
    const text = textOfAssistant(event)
    /* 只有工具调用、没有一句文字的消息不进对话流：那属于执行过程，
       不是「对话」。工具名挂在有文字的那条下面，够交代了。 */
    if (!text) return null
    return {
      role: 'assistant',
      text,
      tools: toolNamesOf(event),
      time: Number(event.time) || 0,
      seq: Number(event.seq) || 0,
    }
  }
  return null
}

function firstUserText(events) {
  for (const event of events) {
    if (event && event.type === 'user/message') {
      const text = textOfUser(event)
      if (text) return text
    }
  }
  return ''
}

function shortTitle(text, max = 48) {
  const flat = String(text || '').replace(/\s+/g, ' ').trim()
  if (!flat) return ''
  const chars = Array.from(flat)
  return chars.length <= max ? flat : chars.slice(0, max).join('') + '…'
}

/**
 * 只为了列表服务：从文件里拿到 header 和「第一句用户说的话」就停。
 *
 * 不能对整个文件解压——本机 150 个会话，有的单个 70 万字节、400 多帧，
 * 列表一次全解会卡好几秒。用户的第一句话几乎总在开头几十帧内，
 * 所以只扫文件前 192KB、最多 80 帧；扫不到就标 truncated，交给调用方决定。
 */
const SCAN_BYTES = 512 * 1024
const SCAN_FRAMES = 220

function scanHeaderAndTitle(buf) {
  const out = { header: null, title: '', truncated: false }
  if (!buf || buf.length === 0 || !hasZstd()) return out
  const window = buf.length > SCAN_BYTES ? buf.subarray(0, SCAN_BYTES) : buf
  const starts = magicOffsets(window)
  if (starts.length === 0) return out
  out.truncated = window.length < buf.length || starts.length > SCAN_FRAMES
  const cap = Math.min(starts.length, SCAN_FRAMES)
  for (let i = 0; i < cap; i++) {
    const from = starts[i]
    const to = i + 1 < starts.length ? starts[i + 1] : window.length
    let text = ''
    try { text = zlib.zstdDecompressSync(window.subarray(from, to)).toString('utf8') } catch { continue }
    for (const line of text.split('\n')) {
      const trimmed = line.trim()
      if (!trimmed) continue
      let record = null
      try { record = JSON.parse(trimmed) } catch { continue }
      if (!record || typeof record !== 'object') continue
      if (!out.header && record.type === 'session') out.header = record
      if (record.type === 'user/message') {
        const text = textOfUser(record)
        if (text) { out.title = text; out.truncated = false; return out }
      }
    }
  }
  return out
}

/* ------------------------------------------------------------------ */
/* 对外：会话清单                                                      */
/* ------------------------------------------------------------------ */

function sessionQueryOf(ctx) {
  try {
    if (ctx && typeof ctx.get === 'function') return ctx.get('sessionQuery', false)
  } catch { /* 未注入 */ }
  return null
}

/** 用 sessionQuery 拿标题快照（比翻文件快，且版本无关）。 */
async function titlesFromQuery(sq, ids) {
  const map = new Map()
  if (!sq || typeof sq.readTitleSnapshots !== 'function' || ids.length === 0) return map
  try {
    const results = await withTimeout(sq.readTitleSnapshots(ids), 800, null)
    for (const result of results || []) {
      if (!result || result.status !== 'fulfilled') continue
      const title = result.value && result.value.title
      if (title && title.title) map.set(result.sessionId, String(title.title))
    }
  } catch { /* 快照不可用就走文件名/首句兜底 */ }
  return map
}

/**
 * 列出本机所有带 transcript 的会话，按「最近活动」倒序。
 * @returns {Promise<Array<{sessionId,title,updatedAt,createdAt,cwd,agentPreset,origin,bytes}>>}
 */
export async function listSessions(ctx, options = {}) {
  const now = Date.now()
  const limit = Math.max(1, Math.min(500, Number(options.limit) || 200))
  const fresh = options.fresh === true
  if (!fresh && listCache.value && now - listCache.at < LIST_TTL_MS) {
    return filterSessions(listCache.value, options, limit)
  }

  const files = readSessionFileMap()
  const ids = Array.from(files.keys())
  const sq = sessionQueryOf(ctx)
  /* 标题快照与文件扫描并行：快照慢（冷会话等不到 prepare 信号，要等超时）
     就不该挡着文件那条路先把活干完。 */
  const titlePromise = titlesFromQuery(sq, ids)

  const rows = []
  for (const sessionId of ids) {
    const meta = files.get(sessionId)
    let scan = { header: null, title: '' }
    try {
      scan = scanHeaderAndTitle(fs.readFileSync(meta.file))
    } catch { continue }
    const header = scan.header

    const title = shortTitle(scan.title) || ''
    const origin = (header && (header.origin === 'subagent' || header.delegationDepth > 0)) ? 'subagent' : 'user'

    rows.push({
      sessionId,
      title,
      untitled: !title,
      updatedAt: Math.round(meta.mtimeMs),
      createdAt: Number(header && header.createdAt) || 0,
      cwd: (header && header.cwd) || '',
      parentSession: (header && header.parentSession) || '',
      agentPreset: (header && header.agentPreset) || '',
      origin,
      bytes: meta.bytes,
    })
  }

  rows.sort((a, b) => b.updatedAt - a.updatedAt)
  listCache = { at: now, value: rows }
  const titleMap = await titlePromise
  if (titleMap.size > 0) {
    /* 快照标题比「第一句话」更准，拿到了就替换。 */
    for (const row of rows) {
      const better = titleMap.get(row.sessionId)
      if (better) { row.title = String(better); row.untitled = false }
    }
  }
  return filterSessions(rows, options, limit)
}

/**
 * 缓存的是全量行，过滤放到缓存之后——否则「显示子代理」这个开关
 * 会被前一次「不显示」的缓存结果卡住。
 */
function filterSessions(rows, options, limit) {
  let out = rows
  /* 子代理会话默认不进列表：这台机器 150 个会话里 101 个是子代理，
     混在一起用户根本找不到自己说过话的那条。 */
  if (options.includeSubagents !== true) out = out.filter((row) => row.origin !== 'subagent')
  if (options.hideUntitled !== false) out = out.filter((row) => !!row.title)
  if (options.cwd) out = out.filter((row) => row.cwd === String(options.cwd))
  return out.slice(0, limit)
}

/* ------------------------------------------------------------------ */
/* 对外：单个会话的对话正文                                             */
/* ------------------------------------------------------------------ */

/** 先问 sessionQuery（版本无关），失败再读文件。 */
async function eventsFromQuery(sq, sessionId) {
  if (!sq) return null
  for (const method of ['readSurface', 'readSession']) {
    if (typeof sq[method] !== 'function') continue
    try {
      const snapshot = await withTimeout(sq[method](sessionId), 2500, null)
      const events = snapshot && snapshot.events
      if (Array.isArray(events) && events.length > 0) return events
    } catch { /* 换下一个通道 */ }
  }
  return null
}

/**
 * 读一个会话的对话正文（只保留用户与助手的文字，工具调用只留名字）。
 * @returns {Promise<{ok, sessionId, title, messages, hasMore, source, truncated}>}
 */
export async function readTranscript(ctx, sessionId, options = {}) {
  const id = String(sessionId || '').trim()
  if (!id) return { ok: false, error: 'expected { sessionId }' }
  const limit = Math.max(1, Math.min(400, Number(options.limit) || 60))

  const sq = sessionQueryOf(ctx)
  let events = await eventsFromQuery(sq, id)
  let source = events ? 'sessionQuery' : ''

  if (!events) {
    const files = readSessionFileMap()
    const meta = files.get(id)
    if (!meta) return { ok: false, error: 'session not found: ' + id }
    try {
      events = decodeSessionFile(fs.readFileSync(meta.file))
      source = 'file'
    } catch (error) {
      return { ok: false, error: 'read session failed: ' + (error && error.message) }
    }
  }

  const header = events.find((event) => event && event.type === 'session') || null
  const all = []
  for (const event of events) {
    const message = toMessage(event)
    if (message) all.push(message)
  }
  all.sort((a, b) => (a.time - b.time) || (a.seq - b.seq))

  const slice = all.slice(-limit)
  const title = shortTitle(firstUserText(events))

  return {
    ok: true,
    sessionId: id,
    title,
    cwd: (header && header.cwd) || '',
    agentPreset: (header && header.agentPreset) || '',
    total: all.length,
    hasMore: all.length > slice.length,
    source,
    messages: slice,
  }
}
