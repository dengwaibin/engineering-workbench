/**
 * 面板路由族冒烟测试：不启动真服务器，用假 req/res 打每条路由。
 *
 * 覆盖：信任栅栏（loopback 通过 / 外网拒绝）、目录、技能正文、路由、知识库增删查。
 */
const path = require('node:path')
const fs = require('node:fs')
const os = require('node:os')
const { Readable } = require('node:stream')
const { pathToFileURL } = require('node:url')

const root = __dirname
let pass = 0
let fail = 0

function check(name, cond, extra) {
  if (cond) { pass++; console.log('  ✓ ' + name) }
  else { fail++; console.log('  ✗ ' + name + (extra ? ' → ' + extra : '')) }
}

/** 造一个假的可读流请求（用真实 Readable，保证监听器注册后才收到数据）。 */
function makeReq(method, url, body, headers = {}) {
  const payload = body === undefined ? '' : JSON.stringify(body)
  const req = Readable.from(payload ? [Buffer.from(payload, 'utf8')] : [])
  req.method = method
  req.url = url
  req.headers = Object.assign({
    host: '127.0.0.1:54970',
    origin: 'http://127.0.0.1:54970',
    'sec-fetch-site': 'same-origin',
  }, headers)
  req.socket = { remoteAddress: '127.0.0.1' }
  return req
}

/** 造一个假响应，收集状态码与 JSON 体。 */
function makeRes() {
  const res = { status: 0, body: null }
  res.writeHead = (status) => { res.status = status }
  res.end = (payload) => { res.body = payload ? JSON.parse(payload) : null }
  return res
}

async function call(routes, pathKey, method, url, body, headers) {
  const route = routes.find((r) => r.path === pathKey)
  const res = makeRes()
  await route.handler(makeReq(method, url, body, headers), res)
  return res
}

async function main() {
  const { makeRoutes, ROUTES } = await import(pathToFileURL(path.join(root, 'lib', 'routes.js')).href)
  const { globalKbDir } = await import(pathToFileURL(path.join(root, 'lib', 'kb.js')).href)

  // 知识库测试写进临时目录，避免污染真实库
  const tmpKb = fs.mkdtempSync(path.join(os.tmpdir(), 'ewb-routes-'))
  process.env.DSH_ENGINEERING_KB_HOME = tmpKb

  const localManifest = JSON.parse(
    fs.readFileSync(path.join(root, 'catalog', 'huashu-skills.json'), 'utf8'),
  )
  const routes = makeRoutes({}, { getManifest: async () => localManifest })

  console.log('【路由族】')
  /* 条数会随功能增加，断言的是「数量和 ROUTES 声明一致、且没有重复路径」，
     不是某个写死的数字——写死只会每次加路由就红一次。 */
  const declared = Object.keys(ROUTES)
  check('注册条数与 ROUTES 声明一致', routes.length === declared.length, `${routes.length} / ${declared.length}`)
  check('没有重复注册的路由',
    new Set(routes.map((r) => r.path)).size === routes.length, String(routes.length))
  check('路由路径都以 /api/engineering-workbench/ 开头',
    routes.every((r) => r.path.startsWith('/api/engineering-workbench/')))

  console.log('【信任栅栏】')
  const listRes = await call(routes, ROUTES.catalog, 'GET', '/api/engineering-workbench/catalog')
  check('loopback 直连可读目录', listRes.status === 200, String(listRes.status))
  check('目录含已装技能', listRes.body && listRes.body.installed >= 300, listRes.body && String(listRes.body.installed))
  check('目录带 layer 统计', listRes.body && listRes.body.byLayer && listRes.body.byLayer.ddc > 200)

  const badRes = await call(routes, ROUTES.catalog, 'GET', '/api/engineering-workbench/catalog', undefined,
    { 'x-forwarded-for': '203.0.113.9' })
  check('带 X-Forwarded-For 被拒（403）', badRes.status === 403, String(badRes.status))

  const wrongHost = await call(routes, ROUTES.catalog, 'GET', '/api/engineering-workbench/catalog', undefined,
    { host: 'evil.example.com' })
  check('Host 头非 loopback 被拒（403）', wrongHost.status === 403, String(wrongHost.status))

  const crossSite = await call(routes, ROUTES.catalog, 'GET', '/api/engineering-workbench/catalog', undefined,
    { 'sec-fetch-site': 'cross-site' })
  check('跨站请求被拒（403）', crossSite.status === 403, String(crossSite.status))

  const wrongMethod = await call(routes, ROUTES.catalog, 'POST', '/api/engineering-workbench/catalog', {})
  check('方法不对被拒（405）', wrongMethod.status === 405, String(wrongMethod.status))

  console.log('【技能详情】')
  const detail = await call(routes, ROUTES.detail, 'GET', '/api/engineering-workbench/detail?id=engineering-schedule')
  check('能读 engineering-schedule 正文', detail.status === 200 && detail.body && detail.body.body.length > 100)
  const traversal = await call(routes, ROUTES.detail, 'GET', '/api/engineering-workbench/detail?id=../../etc/passwd')
  check('路径穿越 id 被拒（400）', traversal.status === 400, String(traversal.status))
  const missing = await call(routes, ROUTES.detail, 'GET', '/api/engineering-workbench/detail?id=not-installed-skill')
  check('未安装技能返回 404', missing.status === 404, String(missing.status))

  console.log('【技能路由】')
  const routed = await call(routes, ROUTES.route, 'GET',
    '/api/engineering-workbench/route?instruction=' + encodeURIComponent('帮我做一份进度计划并做关键线路分析'))
  check('路由命中 skills', routed.status === 200 && routed.body.items.length > 0)
  check('路由置信度 > 0', routed.body && routed.body.confidence > 0)
  const persona = await call(routes, ROUTES.route, 'GET',
    '/api/engineering-workbench/route?instruction=' + encodeURIComponent('用秋叶的视角看看这个方案'))
  check('人物视角能命中', persona.body.items.some((i) => i.id === 'qiuye-perspective'),
    persona.body.items.map((i) => i.id).join(','))

  console.log('【知识库】')
  const written = await call(routes, ROUTES.kbWrite, 'POST', '/api/engineering-workbench/kb/write', {
    title: '测试沉淀-进度纠偏',
    body: '进度滞后先查资源与工序衔接，再谈赶工。',
    tags: ['进度', '纠偏'],
    scope: 'global',
  })
  check('写入知识库成功', written.status === 200 && written.body.ok === true, JSON.stringify(written.body))
  const kbPath = written.body && written.body.path

  const searched = await call(routes, ROUTES.kbSearch, 'GET',
    '/api/engineering-workbench/kb/search?query=' + encodeURIComponent('进度 纠偏'))
  check('检索命中刚写的知识', searched.status === 200 && searched.body.items.length > 0,
    JSON.stringify(searched.body && searched.body.total))
  const listed = await call(routes, ROUTES.kbList, 'GET', '/api/engineering-workbench/kb/list')
  check('列表包含条目', listed.status === 200 && listed.body.items.length > 0)
  const readBack = await call(routes, ROUTES.kbRead, 'GET',
    '/api/engineering-workbench/kb/read?path=' + encodeURIComponent(kbPath))
  check('能读回全文', readBack.status === 200 && readBack.body.body.includes('赶工'))
  const appended = await call(routes, ROUTES.kbWrite, 'POST', '/api/engineering-workbench/kb/write', {
    action: 'append', path: kbPath, body: '增量补充：赶工方案要同时核算成本影响。',
  })
  check('增量追加成功', appended.status === 200 && appended.body.appended === true)
  const readAgain = await call(routes, ROUTES.kbRead, 'GET',
    '/api/engineering-workbench/kb/read?path=' + encodeURIComponent(kbPath))
  check('追加内容已落盘', readAgain.body.body.includes('增量补充'))

  console.log('【花叔目录】')
  const manifest = await call(routes, ROUTES.huashuManifest, 'GET', '/api/engineering-workbench/huashu/manifest')
  check('花叔目录可读', manifest.status === 200 && manifest.body.items.length >= 55,
    manifest.body && String(manifest.body.items.length))

  console.log('【花叔安装】')
  const noOnly = await call(routes, ROUTES.huashuInstall, 'POST', '/api/engineering-workbench/huashu/install', {})
  check('安装缺 only 参数被拒（400）', noOnly.status === 400, String(noOnly.status))
  const noInstall = makeRoutes({}, { getManifest: async () => localManifest })
  const noCap = await call(noInstall, ROUTES.huashuInstall, 'POST', '/api/engineering-workbench/huashu/install',
    { only: ['huashu-excel'] })
  check('未注入安装能力时返回 501', noCap.status === 501, String(noCap.status))

  fs.rmSync(tmpKb, { recursive: true, force: true })
  delete process.env.DSH_ENGINEERING_KB_HOME

  console.log('')
  console.log(fail === 0 ? `✓ 全部通过（${pass} 项）` : `✗ ${fail} 项失败（通过 ${pass}）`)
  process.exit(fail === 0 ? 0 : 1)
}

main().catch((e) => { console.error(e); process.exit(1) })
