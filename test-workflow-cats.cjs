/**
 * 工作流归类测试：134 条工作流必须全部落到某个业务类别下，且关键条目归对。
 *
 * 为什么单独测：归类规则是纯文本匹配，改一个正则就可能把几十条挪错地方，
 * 而界面上只是「分组变了」，不看统计根本发现不了。这里把真实工作流拉出来
 * 逐条归类，再抽样断言几条必须归对的。
 *
 * 用法：node test-workflow-cats.cjs   （有问题则退出码 1）
 */
'use strict'

const fs = require('node:fs')
const path = require('node:path')
const { pathToFileURL } = require('node:url')

const FILE = path.join(__dirname, 'client.js')
const src = fs.readFileSync(FILE, 'utf8')

/* ---------------- 在真实工厂作用域里取 flowCatOf ---------------- */
const factoryOpen = src.indexOf('factory(require) {')
if (factoryOpen < 0) throw new Error('factory body not found')
let depth = 0
let factoryEnd = -1
for (let i = factoryOpen + 'factory(require) {'.length - 1; i < src.length; i++) {
  const ch = src[i]
  if (ch === '{') depth++
  else if (ch === '}') { depth--; if (depth === 0) { factoryEnd = i; break } }
}
const body = src.slice(factoryOpen, factoryEnd + 1).slice('factory(require) {'.length, -1)
const head = body.slice(0, body.lastIndexOf('\n    return {'))

const react = {
  createElement: () => ({}),
  useState: (v) => [typeof v === 'function' ? v() : v, () => {}],
  useEffect: () => undefined,
  useLayoutEffect: () => undefined,
  useMemo: (f) => f(),
  useRef: (v) => ({ current: v }),
  useCallback: (f) => f,
}
const windowStub = {
  localStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
  location: { href: 'http://x/' },
  fetch: () => Promise.reject(new Error('offline')),
  setTimeout: () => 0,
  clearTimeout: () => {},
  addEventListener: () => {},
  removeEventListener: () => {},
}
const api = new Function('require', 'window', head + '\n    return { FLOW_CATS, flowCatOf };')(
  (id) => (id === 'react' ? react : {}), windowStub)

const problems = []
const ok = (cond, label) => {
  if (cond) console.log('  ✓ ' + label)
  else { problems.push(label); console.log('  ✗ ' + label) }
}

/* ---------------- 拉真实工作流 ---------------- */
;(async () => {
  let wfs = []
  try {
    const dsp = await import(pathToFileURL(path.join(__dirname, 'lib', 'dispatch.js')).href)
    wfs = dsp.listWorkflows(500)
  } catch (e) {
    problems.push('读不到工作流：' + e.message)
  }

  console.log('【归类覆盖】共 ' + wfs.length + ' 条工作流')
  const valid = new Set(api.FLOW_CATS.map((f) => f.id))
  const bad = wfs.filter((w) => !valid.has(api.flowCatOf(w)))
  ok(bad.length === 0, '每条都落到已知业务类别' + (bad.length ? '（越界：' + bad.slice(0, 3).map((w) => w.name).join('、') + '）' : ''))

  const tally = {}
  for (const w of wfs) tally[api.flowCatOf(w)] = (tally[api.flowCatOf(w)] || 0) + 1
  console.log('【分布】')
  for (const f of api.FLOW_CATS.filter((x) => x.id !== 'all')) {
    console.log('  ' + String(f.zh).padEnd(6, '　') + ' ' + (tally[f.id] || 0))
  }

  /* 没有任何一条被硬塞进默认桶：落到「工程管理」的应该是个位数到十几条，
     如果超过一半，说明规则整体失效全落默认了。 */
  const pmRate = (tally.pm || 0) / Math.max(1, wfs.length)
  ok(pmRate < 0.35, '默认桶（工程管理）占比 ' + Math.round(pmRate * 100) + '% < 35%')

  /* ---------------- 关键条目必须归对 ---------------- */
  const find = (kw) => wfs.filter((w) => String(w.name || '').includes(kw))[0] || null
  const expect = [
    ['质量监督', 'quality'],
    ['安全部日常安全管控', 'safety'],
    ['物资设备采购', 'material'],
    ['财务部资金', 'finance'],
    ['商务计量', 'commercial'],
    ['设计经理全过程设计管理', 'tech'],
    ['劳务实名制', 'construction'],
    ['海外工程技术管理', 'overseas'],
    ['综合办公室', 'admin'],
    ['多级进度计划', 'planning'],
  ]
  console.log('【关键条目归对】')
  for (const [kw, cat] of expect) {
    const w = find(kw)
    if (!w) { problems.push('找不到工作流：' + kw); console.log('  ✗ 找不到 ' + kw); continue }
    const got = api.flowCatOf(w)
    ok(got === cat, kw + ' → ' + cat + (got === cat ? '' : '（实际 ' + got + '）'))
  }

  console.log('')
  if (problems.length) {
    console.log('发现 ' + problems.length + ' 个问题:')
    for (const p of problems) console.log('  ✗ ' + p)
    process.exit(1)
  }
  console.log('✓ 工作流归类通过')
})()
