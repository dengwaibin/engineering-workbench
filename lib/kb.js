/**
 * 工程知识库（共享记忆层）。
 *
 * 照花叔 huashu-research / huashu-info-search 的做法：
 *   - 先建文件再搜索，每搜一轮增量存一轮
 *   - 每条沉淀都标注来源与时间，文件名 `[主题]-[时间].md`
 *   - 全局库（跨项目共享）+ 项目库（项目内沉淀）两层
 *
 * 全局库默认：~/.dsh/engineering-workbench/knowledge_base/
 * 项目库默认：<project>/.dsh/knowledge_base/
 */
import {
  existsSync, readFileSync, writeFileSync, mkdirSync, readdirSync, statSync, appendFileSync,
} from 'node:fs'
import { homedir } from 'node:os'
import { sep,  join, resolve, basename } from 'node:path'

export const GLOBAL_KB_DIR = join(homedir(), '.dsh', 'engineering-workbench', 'knowledge_base')
export const KB_DIR_NAME = 'knowledge_base'

const MAX_BODY = 200000

function ensureDir(dir) {
  mkdirSync(dir, { recursive: true })
  return dir
}

/** 全局共享库目录（可被 DSH_ENGINEERING_KB_HOME 覆盖）。 */
export function globalKbDir() {
  const override = process.env.DSH_ENGINEERING_KB_HOME
  return override ? resolve(override) : GLOBAL_KB_DIR
}

/** 项目级库目录：<project>/.dsh/knowledge_base */
export function projectKbDir(projectRoot) {
  if (!projectRoot) return null
  return join(resolve(projectRoot), '.dsh', KB_DIR_NAME)
}

/** 把范围参数解析成实际目录列表。 */
export function resolveKbDirs(scope, projectRoot) {
  const dirs = []
  if (!scope || scope === 'all' || scope === 'global') {
    dirs.push({ scope: 'global', dir: globalKbDir() })
  }
  if (scope === 'project' || scope === 'all') {
    const p = projectKbDir(projectRoot)
    if (p) dirs.push({ scope: 'project', dir: p })
  }
  return dirs
}

function slugify(text) {
  return String(text || '')
    .replace(/[\\/:*?"<>|]/g, '')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 60) || 'note'
}

function stamp(date) {
  return date.toISOString().replace(/[-:]/g, '').replace(/\..+/, '').replace('T', '-')
}

function parseFrontmatter(text) {
  const clean = text.replace(/^\uFEFF/, '')
  const m = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/.exec(clean)
  if (!m) return { meta: {}, body: clean }
  const meta = {}
  for (const line of m[1].split(/\r?\n/)) {
    const kv = /^([A-Za-z_][\w-]*)\s*:\s*(.*)$/.exec(line)
    if (!kv) continue
    let v = kv[2].trim().replace(/^["']|["']$/g, '')
    if (v.startsWith('[') && v.endsWith(']')) {
      v = v.slice(1, -1).split(',').map((x) => x.trim().replace(/^["']|["']$/g, '')).filter(Boolean)
    }
    meta[kv[1]] = v
  }
  return { meta, body: clean.slice(m[0].length) }
}

function readEntries(dir, scope, rootDir) {
  if (!existsSync(dir)) return []
  const root = rootDir || dir
  const out = []
  let names = []
  try {
    names = readdirSync(dir)
  } catch {
    return []
  }
  for (const name of names) {
    const full = join(dir, name)
    let st
    try { st = statSync(full) } catch { continue }
    if (st.isDirectory()) {
      /* 编译型 wiki 骨架：递归读子目录；跳过隐藏目录、依赖与附件目录。 */
      if (name.startsWith('.') || name === 'node_modules' || name === 'assets') continue
      out.push(...readEntries(full, scope, root))
      continue
    }
    if (!st.isFile() || !name.endsWith('.md')) continue
    let raw = ''
    try { raw = readFileSync(full, 'utf8') } catch { continue }
    const { meta, body } = parseFrontmatter(raw)
    /* section = 相对 KB 根的一级目录（wiki/raw/legacy/drafts，根层为 ''）。 */
    const rel = full.slice(root.length)
    const parts = rel.split(/[\\/]/).filter(Boolean)
    const section = parts.length > 1 ? parts[0] : ''
    /* kind = 显式 meta.type/meta.kind 优先，否则按二级目录推断。 */
    let kind = meta.type || meta.kind || ''
    if (!kind) {
      const sub = parts.length > 1 ? parts[1] : ''
      const KIND_BY_SUB = { concepts: 'concept', entities: 'entity', methods: 'method',
        summaries: 'summary', comparisons: 'comparison', analysis: 'analysis',
        queries: 'query', sources: 'source' }
      kind = KIND_BY_SUB[sub] || (section === 'wiki' ? 'note' : 'log')
    }
    out.push({
      scope,
      name,
      title: meta.title || name.replace(/\.md$/, ''),
      path: full,
      size: st.size,
      mtime: st.mtime.toISOString(),
      tags: meta.tags || meta.keywords || '',
      source: meta.source || '',
      section,
      kind,
      meta,
      body,
      files: 1,
      excerpt: body.replace(/\s+/g, ' ').slice(0, 240),
    })
  }
  return out
}

/** 列出知识库条目。 */
export function listKb(opts = {}) {
  const dirs = resolveKbDirs(opts.scope || 'all', opts.projectRoot)
  let items = []
  for (const d of dirs) {
    items = items.concat(readEntries(d.dir, d.scope))
  }
  items.sort((a, b) => (a.mtime < b.mtime ? 1 : -1))
  const total = items.length
  const limit = Number(opts.limit) || 100
  const totalFiles = items.reduce((n, it) => n + (it.files || 1), 0)
  return {
    items: items.slice(0, limit).map((it) => ({
      scope: it.scope, name: it.name, title: it.title, path: it.path,
      size: it.size, mtime: it.mtime, tags: it.tags, source: it.source,
      section: it.section || '', kind: it.kind || '',
      files: it.files || 1, excerpt: it.excerpt,
    })),
    total, totalFiles, truncated: total > limit, dirs: dirs.map((d) => d.dir),
  }
}

function scoreEntry(entry, terms) {
  const title = entry.title.toLowerCase()
  const body = entry.body.toLowerCase()
  const tags = String(entry.tags).toLowerCase()
  let score = 0
  const hits = []
  for (const t of terms) {
    let s = 0
    if (title.includes(t)) s += 6
    if (tags.includes(t)) s += 4
    const count = body.split(t).length - 1
    if (count > 0) s += Math.min(count, 5)
    if (s > 0) hits.push(t)
    score += s
  }
  return { score, hits }
}

/**
 * 检索知识库。默认同时搜全局库与项目库。
 */
export function searchKb(query, opts = {}) {
  const raw = String(query || '').trim()
  if (!raw) return { query: raw, items: [], total: 0 }
  const terms = raw.toLowerCase().split(/[\s,，、;；]+/).filter(Boolean)
  const dirs = resolveKbDirs(opts.scope || 'all', opts.projectRoot)
  let items = []
  for (const d of dirs) {
    for (const e of readEntries(d.dir, d.scope)) {
      const { score, hits } = scoreEntry(e, terms)
      if (score > 0) {
        items.push({
          scope: e.scope,
          name: e.name,
          title: e.title,
          path: e.path,
          mtime: e.mtime,
          tags: e.tags,
          source: e.source,
          score,
          hits,
          files: e.files || 1,
          size: e.size,
          excerpt: e.excerpt,
        })
      }
    }
  }
  items.sort((a, b) => b.score - a.score || (a.mtime < b.mtime ? 1 : -1))
  const total = items.length
  const limit = Number(opts.limit) || 20
  return { query: raw, items: items.slice(0, limit), total, truncated: total > limit }
}

/** 读单条全文。 */
export function readKb(pathOrName, opts = {}) {
  const dirs = resolveKbDirs(opts.scope || 'all', opts.projectRoot)
  for (const d of dirs) {
    const candidate = pathOrName.includes('/') || pathOrName.includes('\\')
      ? resolve(pathOrName)
      : join(d.dir, pathOrName.endsWith('.md') ? pathOrName : pathOrName + '.md')
    // [重构] 路径栅栏：绝对路径必须落在本条 KB 目录内，防目录穿越读/写全盘文件。
    if (pathOrName.includes('/') || pathOrName.includes('\\')) {
      const rootAbs = resolve(d.dir)
      const rc = resolve(candidate)
      if (rc !== rootAbs && !rc.startsWith(rootAbs + sep)) continue
    }
    if (existsSync(candidate)) {
      const raw = readFileSync(candidate, 'utf8')
      const { meta, body } = parseFrontmatter(raw)
      return {
        ok: true, path: candidate, scope: d.scope, meta,
        body: body.length > MAX_BODY ? body.slice(0, MAX_BODY) : body,
        truncated: body.length > MAX_BODY,
      }
    }
  }
  return { ok: false, error: '知识库中未找到：' + pathOrName }
}

/**
 * 写入一条知识（花叔式：文件名 `[主题]-[时间].md`，标注来源与时间）。
 *
 * @param {{title:string, body:string, source?:string, tags?:string[]|string,
 *          scope?:'global'|'project', projectRoot?:string, append?:boolean}} input
 */
export function writeKb(input) {
  const title = String(input.title || '').trim()
  const body = String(input.body || '')
  if (!title) return { ok: false, error: 'title 不能为空' }
  if (!body.trim()) return { ok: false, error: 'body 不能为空' }

  const scope = input.scope === 'project' ? 'project' : 'global'
  const dir = scope === 'project'
    ? projectKbDir(input.projectRoot)
    : globalKbDir()
  if (!dir) return { ok: false, error: '项目库需要提供 projectRoot' }
  ensureDir(dir)

  const now = new Date()
  const file = `${slugify(title)}-${stamp(now)}.md`
  const full = join(dir, file)
  const tagLine = Array.isArray(input.tags)
    ? input.tags.join(', ')
    : String(input.tags || '')

  const front = [
    '---',
    `title: ${title}`,
    `created: ${now.toISOString()}`,
    `source: ${input.source || 'manual'}`,
    `tags: ${tagLine}`,
    '---',
    '',
  ].join('\n')

  if (input.append && existsSync(full)) {
    appendFileSync(full, '\n\n' + body.trim() + '\n', 'utf8')
    return { ok: true, path: full, scope, appended: true }
  }

  writeFileSync(full, front + body.trim() + '\n', 'utf8')
  return { ok: true, path: full, scope, appended: false }
}

/**
 * 增量追加到某条知识（对应花叔「每搜一轮存一轮」）。
 */
export function appendKb(pathOrName, chunk, opts = {}) {
  const found = readKb(pathOrName, opts)
  if (!found.ok) return found
  const now = new Date()
  const head = `\n\n## 增量补充 ${now.toISOString().slice(0, 19).replace('T', ' ')}\n\n`
  appendFileSync(found.path, head + String(chunk || '').trim() + '\n', 'utf8')
  return { ok: true, path: found.path, scope: found.scope, appended: true }
}

/** 知识库概况。 */
export function kbStats(opts = {}) {
  const dirs = resolveKbDirs(opts.scope || 'all', opts.projectRoot)
  const parts = dirs.map((d) => {
    const items = readEntries(d.dir, d.scope)
    return {
      scope: d.scope,
      dir: d.dir,
      count: items.length,
      bytes: items.reduce((a, b) => a + b.size, 0),
      latest: items.length ? items[0].mtime : null,
    }
  })
  return {
    total: parts.reduce((a, b) => a + b.count, 0),
    scopes: parts,
    exists: parts.some((p) => p.count > 0),
  }
}

export { basename }
