/**
 * 花叔技能库（alchaincyf/huashu-skills）安装器。
 *
 * 照花叔 README《给 AI Agent 的协议》实现：
 *   1. 定位：机器可读目录 skills.json（含 repo / subdir / layer / category / keywords）
 *   2. 安装：subdir=null → git clone 独立仓库；subdir 非空 → clone 后复制子目录
 *   3. 留痕：写 .huashu-skill-meta.json（repo / subdir / commit / installed_at / last_checked）
 *   4. 验证：SKILL.md 存在即成功
 *   5. 选型：需求模糊时给候选，不默装（本模块返回候选，由调用方决定）
 *
 * DSH 技能发现路径：用户级 ~/.dsh/skills/<name>/SKILL.md，
 * 项目级 <project>/.dsh/skills/<name>/SKILL.md。
 */
import { spawnSync } from 'node:child_process'
import {
  existsSync, readFileSync, writeFileSync, mkdirSync, rmSync, cpSync, readdirSync,
} from 'node:fs'
import { homedir } from 'node:os'
import { join, dirname } from 'node:path'

export const MANIFEST_REPO = 'alchaincyf/huashu-skills'
export const MANIFEST_URL =
  'https://api.github.com/repos/alchaincyf/huashu-skills/contents/skills.json'

/** 默认跳过：macOS 专属、体量失控、非 skill。 */
export const DEFAULT_SKIP = ['huashu-mac-use', 'huashu-bird-sticker']

const CLONE_TIMEOUT_MS = 300000

function run(cmd, args, timeout = 60000) {
  return spawnSync(cmd, args, {
    encoding: 'utf8',
    timeout,
    windowsHide: true,
    shell: false,
    env: { ...process.env, GIT_TERMINAL_PROMPT: '0' },
  })
}

/**
 * 删目录，但容忍「目录被 git 进程占着」这类 EPERM。
 * 失败就再试几次（git 退出后句柄才真正释放），最后仍然失败也只记一条，不抛。
 */
function safeRemove(dir, attempts = 4) {
  for (let i = 0; i < attempts; i++) {
    try {
      if (!existsSync(dir)) return true
      rmSync(dir, { recursive: true, force: true, maxRetries: 3, retryDelay: 300 })
      return !existsSync(dir)
    } catch {
      sleepMs(600 * (i + 1))
    }
  }
  return !existsSync(dir)
}

/** 同步等一小会儿（本机没有 sleep 的同步版本，Atomics.wait 可以顶）。 */
function sleepMs(ms) {
  try {
    const sab = new SharedArrayBuffer(4)
    Atomics.wait(new Int32Array(sab), 0, 0, ms)
  } catch {
    /* Atomics 不可用就跳过等待 */
  }
}

/** 网络类错误的特征：连不上 / 断流 / 超时 / RPC 失败。 */
const TRANSIENT_HINTS = [
  'failed to connect', 'recv failure', 'connection was reset', 'connection timed out',
  'curl 28', 'early eof', 'rpc failed', 'could not connect', 'timed out',
  'operation timed out', 'connection closed', 'unexpected disconnect',
]

function isTransient(text) {
  const t = String(text || '').toLowerCase()
  return TRANSIENT_HINTS.some((h) => t.includes(h))
}

/**
 * 带退避重试地跑一件事。本机到 github 的直连经常半路断流，
 * 重试 2–3 次通常就成了（实测单次失败率相当高）。
 */
function withRetry(label, fn, attempts = 3) {
  let last = null
  for (let i = 0; i < attempts; i++) {
    if (i > 0) sleepMs(1500 * i)
    let res
    try {
      res = fn()
    } catch (err) {
      last = { ok: false, error: String((err && err.message) || err) }
      if (!isTransient(last.error)) break
      continue
    }
    if (res && res.ok) return res
    last = res
    if (!isTransient(res && res.error)) break
  }
  return last || { ok: false, error: `${label} 失败` }
}

export function defaultTargetRoot() {
  return join(homedir(), '.dsh', 'skills')
}

function manifestSkills(manifest) {
  if (Array.isArray(manifest)) return manifest
  if (Array.isArray(manifest && manifest.skills)) return manifest.skills
  return []
}

/**
 * 读取机器可读目录。优先本地文件，其次 GitHub API（raw 直连在本机 SSL 常失败）。
 */
export async function loadManifest(localPath) {
  if (localPath && existsSync(localPath)) {
    return { manifest: JSON.parse(readFileSync(localPath, 'utf8')), source: localPath }
  }
  const res = await fetch(MANIFEST_URL, {
    headers: {
      'User-Agent': 'dsh-engineering-workbench',
      Accept: 'application/vnd.github+json',
    },
  })
  if (!res.ok) throw new Error('拉取 skills.json 失败：HTTP ' + res.status)
  const payload = await res.json()
  const text = Buffer.from(payload.content || '', 'base64').toString('utf8')
  return { manifest: JSON.parse(text), source: MANIFEST_URL }
}

/** 把 SKILL.md frontmatter 里的 name 改成目标目录名（解决 huashu-design 同名冲突）。 */
function patchSkillName(skillMdPath, newName) {
  if (!existsSync(skillMdPath)) return false
  const raw = readFileSync(skillMdPath, 'utf8')
  const clean = raw.replace(/^\uFEFF/, '')
  const m = /^---\r?\n([\s\S]*?)\r?\n---/.exec(clean)
  if (!m) return false
  const fm = m[1]
  const out = fm.split(/\r?\n/).map((l) => (
    /^name\s*:/.test(l) ? 'name: ' + newName : l
  ))
  if (out.join('\n') === fm) return false
  writeFileSync(skillMdPath, clean.replace(fm, out.join('\n')), 'utf8')
  return true
}

function today() {
  return new Date().toISOString().slice(0, 10)
}

/**
 * 稀疏检出：只把需要的目录拉下来。
 *
 * 本机到 github 的整仓 clone 经常半路断流（实测 `git clone --depth 1` 报 early EOF，
 * tarball 下载也会截断在 9.5MB）。改用 blob:none + sparse-checkout 后，
 * 只传需要的那个目录，实测稳定。
 *
 * @param {string} repo GitHub 仓库名
 * @param {string[]} subdirs 需要的目录（相对仓库根），可多个
 */
function cloneSparse(repo, subdirs, dest) {
  const dirs = Array.isArray(subdirs) ? subdirs.filter(Boolean) : [subdirs].filter(Boolean)
  const url = `https://github.com/alchaincyf/${repo}.git`
  const clone = run(
    'git',
    ['clone', '--filter=blob:none', '--no-checkout', '--depth', '1', url, dest],
    CLONE_TIMEOUT_MS,
  )
  if (clone.status !== 0) {
    const msg = (clone.stderr || clone.stdout || 'git clone 失败').toString().trim()
    return { ok: false, error: msg }
  }
  const init = run('git', ['-C', dest, 'sparse-checkout', 'init', '--cone'])
  if (init.status !== 0) {
    const msg = (init.stderr || init.stdout || 'sparse-checkout init 失败').toString().trim()
    return { ok: false, error: msg }
  }
  const set = run('git', ['-C', dest, 'sparse-checkout', 'set', ...dirs])
  if (set.status !== 0) {
    const msg = (set.stderr || set.stdout || 'sparse-checkout set 失败').toString().trim()
    return { ok: false, error: msg }
  }
  const checkout = run('git', ['-C', dest, 'checkout'])
  if (checkout.status !== 0) {
    const msg = (checkout.stderr || checkout.stdout || 'git checkout 失败').toString().trim()
    return { ok: false, error: msg }
  }
  const rev = run('git', ['-C', dest, 'rev-parse', 'HEAD'])
  return { ok: true, commit: (rev.stdout || '').trim() }
}

/**
 * 稀疏检出（带重试）。
 * 本机到 github 经常半路断流，重试 2–3 次通常能成。
 */
function cloneSparseRetry(repo, subdirs, dest) {
  return withRetry(`clone ${repo}`, () => {
    safeRemove(dest)
    return cloneSparse(repo, subdirs, dest)
  })
}

/**
 * 独立仓库（没有 subdir）的克隆。
 *
 * 先试普通浅克隆；本机到 github 的直连经常半路断流（early EOF），
 * 断了就退回「blob:none + 延迟取 blob」的路子，传输方式不同，往往能成。
 */
function cloneRepo(repo, dest) {
  const url = `https://github.com/alchaincyf/${repo}.git`
  const plain = run('git', ['clone', '--depth', '1', url, dest], CLONE_TIMEOUT_MS)
  if (plain.status === 0) {
    const rev = run('git', ['-C', dest, 'rev-parse', 'HEAD'])
    return { ok: true, commit: (rev.stdout || '').trim() }
  }
  const plainErr = (plain.stderr || plain.stdout || 'git clone 失败').toString().trim()

  safeRemove(dest)
  const filtered = run(
    'git',
    ['clone', '--filter=blob:none', '--depth', '1', url, dest],
    CLONE_TIMEOUT_MS,
  )
  if (filtered.status !== 0) {
    const msg = (filtered.stderr || filtered.stdout || plainErr).toString().trim()
    return { ok: false, error: msg }
  }
  const rev = run('git', ['-C', dest, 'rev-parse', 'HEAD'])
  return { ok: true, commit: (rev.stdout || '').trim() }
}

/** 独立仓库克隆（带重试）。 */
function cloneRepoRetry(repo, dest) {
  return withRetry(`clone ${repo}`, () => {
    safeRemove(dest)
    return cloneRepo(repo, dest)
  })
}

/**
 * tarball 兜底：git clone 在本机到 github 的直连上经常断流，
 * codeload.github.com 的 tar.gz 走的是另一条 CDN 路径，实测更稳。
 *
 * 两个坑（都踩过）：
 *   1. 默认分支不统一：有的是 master，有的是 main，404 就意味着分支名错了，
 *      先用 GitHub API 取 default_branch，别猜。
 *   2. 解包出的顶层目录名是 <repo>-<branch>，用 --strip-components=1 去掉；
 *      仓库里含中文路径的子文件在 Windows tar 下会报 "Invalid empty pathname"，
 *      这是 tar 的警告，SKILL.md 本身仍能解出来，不影响安装。
 *
 * @returns {{ok:true,commit:string}|{ok:false,error:string}}
 */
function cloneTarball(repo, dest) {
  const api = run(
    'curl',
    ['-s', '--connect-timeout', '15', '--max-time', '30',
      `https://api.github.com/repos/alchaincyf/${repo}`],
    40000,
  )
  if (api.status !== 0) {
    return { ok: false, error: 'GitHub API 请求失败' }
  }
  let branch = 'master'
  try {
    const d = JSON.parse(api.stdout || '{}')
    if (d.default_branch) branch = d.default_branch
  } catch {
    /* API 响应异常就用 master 试 */
  }

  const url = `https://codeload.github.com/alchaincyf/${repo}/tar.gz/refs/heads/${branch}`
  const tgz = join(dest, '..', `${repo}-${branch}.tar.gz`)
  mkdirSync(dirname(tgz), { recursive: true })
  const dl = run(
    'curl',
    ['-sL', '--retry', '3', '--retry-delay', '2',
      '--connect-timeout', '15', '--max-time', '300', '-o', tgz, url],
    320000,
  )
  if (dl.status !== 0 || !existsSync(tgz)) {
    return { ok: false, error: 'tarball 下载失败' }
  }
  const out = run('tar', ['xzf', tgz, '-C', dest, '--strip-components=1'], 120000)
  safeRemove(tgz)
  // tar 在仓库含中文路径时会返回非零并打 warning，但关键文件（SKILL.md）通常仍写出。
  // 这里不把退出码当唯一判据：只要 dest 下解出了文件就算成功，是否完整由后续的
  // SKILL.md / 子目录检查兜底（仓库根没有 SKILL.md 的技能，其 SKILL.md 在子目录里）。
  if (!existsSync(dest) || readdirSync(dest).length === 0) {
    safeRemove(dest)
    return { ok: false, error: 'tarball 解包失败' }
  }
  // tarball 没有 commit 概念，用下载时间记一笔
  return { ok: true, commit: `tarball:${branch}` }
}

/** 独立仓库 tarball 兜底（带重试）。 */
function cloneTarballRetry(repo, dest) {
  return withRetry(`tarball ${repo}`, () => {
    safeRemove(dest)
    return cloneTarball(repo, dest)
  })
}

/**
 * 安装单个技能。
 * @param {{name:string,repo?:string,subdir?:string}} entry
 * @param {{targetRoot?:string,skip?:string[],tmpRoot?:string,repoCache?:Map}} opts
 *        repoCache：同一次批量安装里，同一 repo 只 clone 一次，多个 subdir 共用
 * @returns {{name:string,status:'installed'|'exists'|'skipped'|'failed',path?:string,error?:string}}
 */
export function installSkill(entry, opts = {}) {
  const targetRoot = opts.targetRoot || defaultTargetRoot()
  const name = entry.name
  const dir = join(targetRoot, name)

  if (opts.skip && opts.skip.includes(name)) {
    return { name, status: 'skipped', note: '按要求跳过' }
  }
  if (existsSync(join(dir, 'SKILL.md'))) {
    return { name, status: 'exists', path: dir }
  }

  mkdirSync(targetRoot, { recursive: true })

  const repo = entry.repo || 'huashu-skills'
  const subdir = entry.subdir || null
  let commit = ''

  try {
    if (!subdir) {
      const cloned = cloneRepoRetry(repo, dir)
      if (!cloned.ok) {
        // git clone 断流时，用 codeload tarball 兜底（走的是另一条 CDN 路径，更稳）
        const tball = cloneTarballRetry(repo, dir)
        if (!tball.ok) {
          safeRemove(dir)
          return { name, status: 'failed', error: `${cloned.error}；tarball 兜底：${tball.error}` }
        }
        commit = tball.commit
      } else {
        commit = cloned.commit
      }
    } else {
      // 本机到 github 的整仓 clone 容易半路断流（early EOF / 传输超时），
      // 而「稀疏检出」只拉需要的目录，实测稳定得多。
      const cache = opts.repoCache || new Map()
      let shared = cache.get(repo)
      if (!shared) {
        const tmpRoot = opts.tmpRoot || join(homedir(), '.dsh', 'cache', 'huashu-src')
        mkdirSync(tmpRoot, { recursive: true })
        const tmp = join(tmpRoot, `${repo}-${Date.now()}`)
        const cloned = cloneSparseRetry(repo, [subdir], tmp)
        if (!cloned.ok) {
          safeRemove(tmp)
          // 稀疏检出断流时，用 tarball 兜底：整仓下载解包，再取子目录
          const tball = cloneTarballRetry(repo, tmp)
          if (!tball.ok) {
            return { name, status: 'failed', error: `${cloned.error}；tarball 兜底：${tball.error}` }
          }
          commit = tball.commit
        } else {
          commit = cloned.commit
        }
        shared = { root: tmp, commit, subdirs: new Set([subdir]) }
        cache.set(repo, shared)
      } else {
        // 同一个 repo 已经 clone 过了，缺的目录再补一次稀疏检出
        const add = run('git', ['-C', shared.root, 'sparse-checkout', 'add', subdir])
        if (add.status !== 0) {
          const msg = (add.stderr || add.stdout || 'sparse-checkout add 失败').toString().trim()
          return { name, status: 'failed', error: msg.slice(0, 400) }
        }
        shared.subdirs.add(subdir)
      }
      commit = shared.commit
      const src = join(shared.root, subdir)
      if (!existsSync(src)) {
        return { name, status: 'failed', error: `子目录不存在：${subdir}` }
      }
      cpSync(src, dir, { recursive: true })
      patchSkillName(join(dir, 'SKILL.md'), name)
    }

    if (!existsSync(join(dir, 'SKILL.md'))) {
      safeRemove(dir)
      return { name, status: 'failed', error: '安装后未找到 SKILL.md' }
    }

    writeFileSync(
      join(dir, '.huashu-skill-meta.json'),
      JSON.stringify({
        name,
        repo: 'alchaincyf/' + repo,
        subdir,
        commit,
        layer: entry.layer || '',
        category: entry.category || '',
        installed_at: today(),
        last_checked: today(),
      }, null, 2) + '\n',
      'utf8',
    )
    return { name, status: 'installed', path: dir, commit }
  } catch (err) {
    return { name, status: 'failed', error: String((err && err.message) || err) }
  }
}

/**
 * 批量安装。
 * @param {{only?:string[],skip?:string[],targetRoot?:string,dryRun?:boolean,manifestPath?:string}} opts
 */
export async function installHuashuSkills(opts = {}) {
  const { manifest, source } = await loadManifest(opts.manifestPath)
  const all = manifestSkills(manifest)
  const skip = opts.skip && opts.skip.length ? opts.skip.slice() : DEFAULT_SKIP.slice()
  const only = opts.only && opts.only.length ? opts.only : null

  let picked = all
  let missing = []
  if (only) {
    picked = all.filter((s) => only.includes(s.name) || only.includes(s.repo))
    missing = only.filter((n) => !picked.some((s) => s.name === n || s.repo === n))
    if (missing.length) {
      return { source, total: all.length, installed: [], missing, ok: 0, exists: 0, failed: 0, skipped: 0 }
    }
  }

  if (opts.dryRun) {
    return {
      source,
      dryRun: true,
      total: all.length,
      picked: picked.map((s) => ({
        name: s.name,
        layer: s.layer,
        category: s.category,
        repo: s.repo,
        subdir: s.subdir || null,
        action: skip.includes(s.name) ? 'skip' : 'install',
        summary: s.summary,
      })),
      installed: [],
    }
  }

  const installed = []
  const repoCache = new Map()
  for (const entry of picked) {
    installed.push(installSkill(entry, { ...opts, skip, repoCache }))
  }
  // 清理共享的稀疏检出临时目录
  for (const shared of repoCache.values()) {
    if (shared && shared.root) safeRemove(shared.root)
  }
  return {
    source,
    total: all.length,
    installed,
    ok: installed.filter((r) => r.status === 'installed').length,
    exists: installed.filter((r) => r.status === 'exists').length,
    failed: installed.filter((r) => r.status === 'failed').length,
    skipped: installed.filter((r) => r.status === 'skipped').length,
  }
}

/** 需求模糊时给 1–3 个候选（花叔协议第 5 条：不默装）。 */
export async function recommendSkills(query, opts = {}) {
  const { manifest } = await loadManifest(opts.manifestPath)
  const all = manifestSkills(manifest)
  const q = String(query || '').trim().toLowerCase()
  if (!q) {
    return all.slice(0, 3).map((s) => ({
      name: s.name, layer: s.layer, category: s.category, summary: s.summary, repo: s.repo,
    }))
  }
  const scored = []
  for (const s of all) {
    const hay = [s.name, s.category, s.summary, ...(s.keywords || [])].join(' ').toLowerCase()
    let score = 0
    for (const term of q.split(/[\s,，、]+/).filter(Boolean)) {
      if (hay.includes(term)) score += term.length >= 3 ? 3 : 2
    }
    if (score > 0) scored.push({ s, score })
  }
  scored.sort((a, b) => b.score - a.score)
  return scored.slice(0, 3).map(({ s }) => ({
    name: s.name, layer: s.layer, category: s.category, summary: s.summary, repo: s.repo,
  }))
}

/** 已装花叔系技能的统计。 */
export function skillDirStats(targetRoot) {
  const root = targetRoot || defaultTargetRoot()
  if (!existsSync(root)) return { root, total: 0, huashu: 0, layers: {} }
  const dirs = readdirSync(root, { withFileTypes: true }).filter((d) => d.isDirectory())
  let huashu = 0
  const layers = {}
  for (const d of dirs) {
    const meta = join(root, d.name, '.huashu-skill-meta.json')
    if (existsSync(meta)) {
      huashu++
      try {
        const j = JSON.parse(readFileSync(meta, 'utf8'))
        const l = j.layer || 'huashu'
        layers[l] = (layers[l] || 0) + 1
      } catch { /* meta 坏了就当普通技能 */ }
    }
  }
  return { root, total: dirs.length, huashu, layers }
}
