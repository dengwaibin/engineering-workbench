/**
 * 渲染冒烟测试：在 Node 里把 Workbench 组件真跑一遍渲染。
 *
 * 为什么需要它：
 *   - node --check 只查语法，查不出「引用尚未声明的变量」（TDZ）、
 *     「词条缺失」这类问题——它们会让面板整块空白；
 *   - 路由测试只跑纯函数，碰不到渲染树。
 * 这里用最小 React 桩把组件渲染成描述对象，再检查关键结构与文案是否真出现。
 *
 * 用法：node test-render.cjs   （有问题则退出码 1）
 */
'use strict'

const fs = require('node:fs')
const path = require('node:path')

const FILE = path.join(__dirname, 'client.js')
const src = fs.readFileSync(FILE, 'utf8')

/* ================= 取工厂体 ================= */
const factoryOpen = src.indexOf('factory(require) {')
if (factoryOpen < 0) throw new Error('factory body not found')
let depth = 0
let factoryEnd = -1
for (let i = factoryOpen + 'factory(require) {'.length - 1; i < src.length; i++) {
  const ch = src[i]
  if (ch === '{') depth++
  else if (ch === '}') { depth--; if (depth === 0) { factoryEnd = i; break } }
}
if (factoryEnd < 0) throw new Error('factory body unbalanced')
const body = src.slice(factoryOpen, factoryEnd + 1).slice('factory(require) {'.length, -1)

const lastReturn = body.lastIndexOf('\n    return {')
if (lastReturn < 0) throw new Error('factory return not found')
const head = body.slice(0, lastReturn)
const capture = '\n    return { Workbench, makeT, TEXT };'

/* ================= React 桩 =================
   关键点：hook 槽位和游标必须分开复位。
   只清槽位不复位游标 → 第二次渲染全部落到新槽位，读到的还是默认值，
   测试就会「自己骗自己」：明明改了 sideOpen，渲染出来却还是收起态。 */
let slots = []
let cursor = 0
const clearSlots = () => { slots = []; cursor = 0 }
const rewind = () => { cursor = 0 }

const react = {
  createElement: (type, props, ...children) => ({
    type,
    props: props || {},
    children: children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false),
  }),
  useState: (init) => {
    const i = cursor++
    if (i >= slots.length) slots[i] = typeof init === 'function' ? init() : init
    const set = (v) => { slots[i] = typeof v === 'function' ? v(slots[i]) : v }
    return [slots[i], set]
  },
  useEffect: () => undefined,
  useLayoutEffect: () => undefined,
  useMemo: (fn) => fn(),
  useRef: (v) => ({ current: v }),
  useCallback: (fn) => fn,
}

/* localStorage 桩：没它组件会走 catch 分支刷屏报错，掩盖真问题。 */
const store = new Map()
const windowStub = {
  localStorage: {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  },
  location: { href: 'http://127.0.0.1/' },
  fetch: () => Promise.reject(new Error('offline in test')),
  setTimeout: () => 0,
  clearTimeout: () => {},
  addEventListener: () => {},
  removeEventListener: () => {},
}

const problems = []

let api
try {
  const runner = new Function('require', 'window', head + capture)
  api = runner((id) => (id === 'react' ? react : {}), windowStub)
} catch (e) {
  problems.push('工厂体求值失败: ' + e.message)
}
if (!api) {
  console.log('✗ ' + problems.join('\n'))
  process.exit(1)
}

/* ================= 词表自检 ================= */
const zhKeys = new Set(Object.keys(api.TEXT.zh))
const enKeys = new Set(Object.keys(api.TEXT.en))
const used = new Set()
for (const m of src.matchAll(/\bt\('([A-Za-z][\w]*)'\)/g)) used.add(m[1])
for (const k of used) {
  if (!zhKeys.has(k)) problems.push('词条缺失（zh）: ' + k)
  if (!enKeys.has(k)) problems.push('词条缺失（en）: ' + k)
}

/* ================= 字典绑定 ================= */
const localeStub = {
  register: () => () => {},
  bind: () => (key) => (api.TEXT.zh[key] != null ? api.TEXT.zh[key] : key),
  subscribe: () => () => {},
  getLocale: () => ({ active: 'zh-CN' }),
}
try {
  api.makeT({ get: (n) => (n === 'locale' ? localeStub : null), effect: (fn) => { try { fn() } catch (e) {} } })
} catch (e) {
  problems.push('makeT 失败: ' + e.message)
}

/* ================= 渲染工具 ================= */
const collect = (tree) => {
  const texts = []
  const classes = new Set()
  const walk = (node) => {
    if (node === null || node === undefined || node === false) return
    if (Array.isArray(node)) { node.forEach(walk); return }
    if (typeof node === 'string' || typeof node === 'number') { texts.push(String(node)); return }
    if (typeof node !== 'object') return
    if (node.props && typeof node.props.className === 'string') {
      /* className 可能是 'a b' 多类，拆开存，has('b') 才问得准。 */
      node.props.className.split(/\s+/).filter(Boolean).forEach((x) => classes.add(x))
    }
    if (node.children) node.children.forEach(walk)
  }
  walk(tree)
  return { texts, blob: texts.join(' ␟ '), classes }
}

/** 渲染一次；patch 是对 hook 槽位的就地修改（在渲染前置好）。 */
const render = (patch) => {
  clearSlots()
  api.Workbench()          // 第一遍：把每个 hook 的初值算出来
  if (patch) patch()
  rewind()                 // 游标归零，第二遍才读得到刚改过的槽位
  return api.Workbench()
}

/* 找 sideOpen 的 hook 槽位号。
   不能靠源码里 useState 的书写顺序数：组件里还调了 useLocaleTick()，
   它内部也吃一个 useState 槽，静态数出来的号会整体错位。
   这里用探测法——逐格置 true 渲染一次，看哪一格真把资源库打开。 */
const slotIndex = (() => {
  clearSlots()
  api.Workbench()
  const total = slots.length
  for (let i = 0; i < total; i++) {
    const saved = slots[i]
    slots[i] = true
    rewind()
    let hit = false
    try {
      hit = collect(api.Workbench()).classes.has('ewb-side')
    } catch (e) { hit = false }
    slots[i] = saved
    if (hit) return i
  }
  return -1
})()

const ok = (cond, label) => {
  if (cond) console.log('  ✓ ' + label)
  else { problems.push(label); console.log('  ✗ ' + label) }
}

/* ================= 首屏（资源库收起） ================= */
let closed = null
try {
  closed = collect(render())
} catch (e) {
  problems.push('首屏渲染抛错: ' + e.message)
}

if (closed) {
  console.log('【首屏 · 资源库收起】')
  ok(closed.classes.has('ewb-shell'), '主内容与资源库同处一行（.ewb-shell）')
  ok(closed.classes.has('ewb-main'), '主内容容器在（.ewb-main）')
  ok(closed.classes.has('ewb-dy-wrap'), '调度台是「左列会话 + 右列对话流」两栏')
  ok(closed.classes.has('ewb-dy-sessions'), '调度台含历史对话左列')
  ok(closed.classes.has('ewb-dy-main'), '调度台右列对话流在')
  ok(!closed.classes.has('ewb-side'), '资源库默认收起（无 .ewb-side）')
  ok(closed.blob.includes('资源库'), '页头有「资源库」入口')
  ok(closed.blob.includes('历史对话'), '左列标题是「历史对话」')
  ok(closed.classes.has('ewb-dy-cats'), '业务分类轴已渲染')
}

/* ================= 资源库展开 ================= */
let opened = null
if (slotIndex >= 0) {
  try {
    opened = collect(render(() => { slots[slotIndex] = true }))
  } catch (e) {
    problems.push('资源库展开态渲染抛错: ' + e.message)
  }
} else {
  problems.push('找不到 sideOpen 的 hook 槽位，无法验证展开态')
}

if (opened) {
  console.log('【资源库展开 · 并排不遮挡】')
  ok(opened.classes.has('ewb-side'), '资源库展开时 .ewb-side 在场')
  ok(opened.classes.has('ewb-main'), '展开时主内容仍在同一行（并排，不是浮层）')
  ok(opened.blob.includes('资源库 ·'), '资源库标题渲染')
  ok(opened.blob.includes('技能库') && opened.blob.includes('工作流'), '技能库/工作流页签在')
  ok(/\d+\s*文件/.test(opened.blob), '条目上出现「N 文件」计数')
  ok(opened.blob.includes('引用'), '条目上有「引用」按钮')
}

/* ================= 报告 ================= */
console.log('')
if (problems.length) {
  console.log('发现 ' + problems.length + ' 个问题:')
  for (const p of problems) console.log('  ✗ ' + p)
  process.exit(1)
}
console.log('✓ 渲染冒烟通过（sideOpen 槽位 #' + slotIndex + '）')
