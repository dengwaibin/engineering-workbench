// 筑业资料通 host 半片：/api/engineering-workbench/zy-doc/* 接口。
// 原独立插件 dsh-zy-doc 的后端，现并入 @local/engineering-workbench。
// 命令走白名单 + spawnSync（不经 shell），无注入面；鉴权与工程插件其它路由统一走 isAllowed。
import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { isAllowed } from '../lib/routes.js'

const PY = 'C:\\Users\\dengw\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe'
const CLI = 'C:\\Users\\dengw\\.dsh\\skills\\zy-doc-full\\scripts\\zy_cli.py'

// zy_cli.py USAGE 中列出的全部命令（含 Office 导出）。
const ALLOWED = new Set([
  'proj-new', 'proj-list', 'proj-view', 'proj-close', 'proj-del',
  'unit-add', 'unit-del', 'unit-ren',
  'route', 'rule', 'tree-mount', 'tree-view', 'tree-gen',
  'file-import', 'file-list', 'file-view', 'file-del',
  'vol-add', 'vol-del', 'vol-ren', 'vol-move', 'vol-view', 'vol-group', 'vol-ungroup', 'vol-movefile',
  'cat-levels', 'cat-view', 'cat-set', 'fac-add', 'fac-list', 'fac-del',
  'check', 'export', 'pack',
  'doc-check', 'index', 'track', 'ledger',
  'docx', 'xlsx',
])

function json(res, status, body) {
  res.setHeader('content-type', 'application/json; charset=utf-8')
  res.setHeader('cache-control', 'no-store')
  res.statusCode = status
  res.end(JSON.stringify(body))
}

async function readJson(req) {
  const chunks = []
  let size = 0
  for await (const chunk of req) {
    size += chunk.length
    if (size > 8_000_000) throw Object.assign(new Error('内容太大'), { status: 413 })
    chunks.push(chunk)
  }
  const raw = Buffer.concat(chunks)
  if (!raw.length) return {}
  try {
    return JSON.parse(raw.toString('utf8'))
  } catch {
    throw Object.assign(new Error('请求体不是合法 JSON'), { status: 400 })
  }
}

function run(argv) {
  if (!existsSync(PY)) throw new Error('未找到 DSH Python：' + PY)
  if (!existsSync(CLI)) throw new Error('未找到 zy_cli.py：' + CLI)
  const r = spawnSync(PY, [CLI, ...argv], {
    encoding: 'utf-8',
    timeout: 60000,
    maxBuffer: 8 * 1024 * 1024,
    env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
  })
  if (r.error) throw r.error
  const output = (r.stdout || '') + (r.stderr || '')
  if (r.status !== 0) {
    return { exit: r.status, output, note: '命令返回非零退出码' }
  }
  return { exit: 0, output }
}

async function route(req, res) {
  const url = new URL(req.url || '/', 'http://local')
  const path = url.pathname.replace(/^\/api\/engineering-workbench\/zy-doc\/?/, '')
  const method = req.method || 'GET'

  if (method === 'GET' && path === 'health') {
    return json(res, 200, { ok: true, data: { python: existsSync(PY), cli: existsSync(CLI), version: 'merged-v1', fq: 'engineering-workbench' } })
  }
  if (method === 'GET' && path === 'commands') {
    return json(res, 200, { ok: true, data: { commands: [...ALLOWED].sort() } })
  }
  if (method === 'POST' && path === 'cmd') {
    const body = await readJson(req)
    const argv = Array.isArray(body.argv) ? body.argv.map((x) => String(x)) : []
    if (argv.length === 0) return json(res, 400, { ok: false, error: 'argv 为空' })
    if (!ALLOWED.has(argv[0])) return json(res, 400, { ok: false, error: '命令不在白名单：' + argv[0] })
    try {
      return json(res, 200, { ok: true, data: run(argv) })
    } catch (err) {
      return json(res, 400, { ok: false, error: err.message })
    }
  }
  return json(res, 404, { ok: false, error: '未知接口' })
}

/** 由工程插件的 index.js 调用，挂 /api/engineering-workbench/zy-doc 前缀。 */
export function registerZyDocRoutes(ctx) {
  ctx.effect(() => ctx.webServer.register({
    kind: 'prefix',
    path: '/api/engineering-workbench/zy-doc',
    handler: async (req, res) => {
      try {
        if (!isAllowed(ctx, req)) {
          json(res, 403, { ok: false, error: 'forbidden: zy-doc' })
          return
        }
        await route(req, res)
      } catch (err) {
        if (res.headersSent) { res.end(); return }
        json(res, err.status || 500, { ok: false, error: err.message })
      }
    },
  }), 'engineering-workbench: zy-doc routes')
}

export default {
  inject: ['webServer', 'connection'],
  apply: registerZyDocRoutes,
}
