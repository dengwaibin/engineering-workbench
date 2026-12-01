/**
 * 第七轮回归守卫：工程任务挂到 harness 对话输入框（conversation.input.left）。
 * 两层：①结构化源码断言；②真渲染 ComposerEntry（抓 node --check 抓不到的
 *       TDZ / 未定义变量，比如组件在 factory 顶层引用 Workbench 内部才有的 personaName）。
 * 用法：node test-composer.cjs（有问题退出码 1）
 */
'use strict'
const fs = require('node:fs')
const path = require('node:path')

const FILE = path.join(__dirname, 'client.js')
const src = fs.readFileSync(FILE, 'utf8')

const problems = []
const ok = (cond, label) => {
  if (cond) console.log('  ✓ ' + label)
  else { problems.push(label); console.log('  ✗ ' + label) }
}
const no = (cond, label) => ok(!cond, label)

console.log('【第七轮 · 工程任务挂到对话输入框】')

/* ---------- 1. 结构守卫 ---------- */
ok(/ctx\.slots\.inject\('conversation\.input\.left'/.test(src), '注册到 conversation.input.left 槽位')
ok(/id: 'engineering-composer-entry'/.test(src), '槽位条目 id 唯一')
ok(/inject: \(sessionId\) => \(\{ sessionId \}\)/.test(src), 'inject 把 sessionId 传给组件')
ok(/function ComposerEntry\(props\)/.test(src), 'ComposerEntry 槽位组件已定义')
ok(/function fillComposerText\(ctx, sessionId, text\)/.test(src), '填入草稿的纯函数已定义')
ok(/input\.setDraft\(next\)/.test(src), '走宿主 input.setDraft 写草稿')
ok(/slash\/input-insert-text/.test(src), 'chip 草稿走 slash 插入通道')
ok(/snap\.phase === 'adjudicating' \|\| snap\.phase === 'submitting'/.test(src), '冻结提交相位不写入（不越权）')
no(/ctx\.slots\.inject\('conversation\.input\.left'[\s\S]*?remote\.session\.create/.test(src), '填入逻辑不建会话/不自动发送')
for (const k of ['composerLabel', 'composerTitle', 'composerCatTab', 'composerWfTab',
                 'composerFillCat', 'composerEmptyWf', 'composerSearchWf']) {
  const count = (src.match(new RegExp('\\b' + k + ':', 'g')) || []).length
  ok(count === 2, '词条 ' + k + ' 中英各一处（实测 ' + count + '）')
}
ok(/\.ewb-composer-pill\{/.test(src) && /\.ewb-composer-menu\{/.test(src), 'CSS pill + 下拉菜单样式在位')

/* ---------- 1b. 第八轮：不用滚轴（分类网格 + 工作流搜索） ---------- */
console.log('【第八轮 · 菜单不用滚轴】')
ok(/\.ewb-composer-grid\{/.test(src), 'CSS 分类网格容器在位')
ok(/grid-template-columns:repeat\(3,minmax\(0,1fr\)\)/.test(src), '分类网格 3 列平铺')
ok(/\.ewb-composer-list\.is-scroll\{/.test(src), 'CSS 仅工作流列表可滚（非整块菜单）')
ok(/\.ewb-composer-search\{/.test(src), 'CSS 搜索框在位')
ok(/className: 'ewb-composer-grid'/.test(src), '分类页用网格容器（非纵向 list）')
ok(/className: 'ewb-composer-list is-scroll'/.test(src), '工作流页列表带 is-scroll')
ok(/className: 'ewb-composer-search'/.test(src), '工作流页有搜索输入框')
ok(/workflows\.filter\(/.test(src), '工作流按搜索词过滤')
ok(/const qState = useState\(''\)/.test(src), '搜索词 state 已定义')

/* ---------- 1c. 第九轮：菜单限高 + 滚轴（保留网格+搜索） ---------- */
console.log('【第九轮 · 菜单限高+滚轴】')
ok(/\.ewb-composer-menu\{[^}]*max-height:min\(560px,60vh\)/.test(src), '菜单本体有高度上限 60vh')
ok(/\.ewb-composer-menu\{[^}]*overflow:auto/.test(src), '菜单本体超出时滚动')
ok(/\.ewb-composer-grid\{/.test(src), '第八轮分类网格仍保留（没退回去）')
ok(/\.ewb-composer-search\{/.test(src), '第八轮工作流搜索仍保留')
ok(/\.ewb-composer-list\.is-scroll\{/.test(src), '第八轮工作流列表局部滚仍保留')

/* personaName 是 Workbench 内部变量，ComposerEntry 在 factory 顶层看不到——
   抓它别再回退（真渲染那层也会实测抓到）。 */
const compStart = src.indexOf('function ComposerEntry(props)')
const compEnd = src.indexOf('function PanelIcon()', compStart)
const compBody = compStart >= 0 && compEnd > compStart ? src.slice(compStart, compEnd) : ''
no(/personaName\(/.test(compBody), 'ComposerEntry 内没有不可见的 personaName 引用')

/* ---------- 2. 真渲染 ComposerEntry ---------- */
const factoryOpen = src.indexOf('factory(require) {')
let depth = 0
let factoryEnd = -1
for (let i = factoryOpen + 'factory(require) {'.length - 1; i < src.length; i++) {
  const ch = src[i]
  if (ch === '{') depth++
  else if (ch === '}') { depth--; if (depth === 0) { factoryEnd = i; break } }
}
const body = src.slice(factoryOpen, factoryEnd + 1).slice('factory(require) {'.length, -1)
const lastReturn = body.lastIndexOf('\n    return {')
const head = body.slice(0, lastReturn)
const capture = '\n    return { ComposerEntry, fillComposerText, FLOW_CATS, TEXT };'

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
  useMemo: (fn) => fn(),
  useRef: (v) => ({ current: v }),
  useCallback: (fn) => fn,
}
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

const portalCalls = []
const reactDomStub = { createPortal: (child, container) => { portalCalls.push({ child, container }); return child; } }
const documentStub = { body: { __body: true }, addEventListener: () => {}, removeEventListener: () => {} }
let api = null
try {
  const runner = new Function('require', 'window', 'document', head + capture)
  api = runner((id) => (id === 'react' ? react : id === 'react-dom' ? reactDomStub : {}), windowStub, documentStub)
} catch (e) {
  problems.push('factory 求值失败: ' + e.message)
}

const collect = (tree) => {
  const texts = []
  const classes = []
  const walk = (n) => {
    if (n === null || n === undefined || n === false) return
    if (Array.isArray(n)) { n.forEach(walk); return }
    if (typeof n === 'string' || typeof n === 'number') { texts.push(String(n)); return }
    if (typeof n !== 'object') return
    if (n.props && typeof n.props.className === 'string') classes.push(n.props.className)
    if (n.children) n.children.forEach(walk)
  }
  walk(tree)
  return { blob: texts.join(' '), classes }
}

if (api) {
  const fakeCtx = {
    sessions: { scope: () => ({}) },
    get: () => undefined,
  }
  // 首屏（菜单收起）：不应抛错
  try {
    clearSlots()
    const tree = api.ComposerEntry({ __ctx: fakeCtx, sessionId: 's-1' })
    const c = collect(tree)
    ok(c.blob.includes('Eng') || c.blob.includes('工程'), '收起态渲染出小按钮（i18n 回退 Eng/工程），无 ReferenceError')
  } catch (e) {
    problems.push('收起态渲染抛错: ' + e.message)
  }
  // 展开 + 有工作流：真渲染工作流菜单（personaName 那种 bug 在这里必炸）
  try {
    clearSlots()
    api.ComposerEntry({ __ctx: fakeCtx, sessionId: 's-1' }) // 初值
    slots[0] = true                                        // isOpen = true
    slots[1] = [{ id: 'wf1', name: '图纸会审流程', persona: 'maoyisheng-chief-engineer', steps: [{ title: '会审' }] },
                { id: 'wf2', name: '进度计划编排', persona: 'goldratt-planning-manager', steps: [] }]
    slots[2] = 'wf'                                        // tab = 工作流
    slots[3] = ''                                          // wfQuery = 空
    rewind()
    const tree = api.ComposerEntry({ __ctx: fakeCtx, sessionId: 's-1' })
    const c = collect(tree)
    ok(c.blob.includes('图纸会审流程'), '工作流菜单渲染出工作流名（展开态无 ReferenceError）')
    ok(c.classes.some((x) => /ewb-composer-search/.test(x)), '工作流页真渲染出搜索框')
    ok(c.classes.some((x) => /is-scroll/.test(x)), '工作流页真渲染出可滚列表')
  } catch (e) {
    problems.push('展开态渲染抛错: ' + e.message)
  }
  // 分类页真渲染：应是 3 列网格，不是纵向 list
  try {
    clearSlots()
    api.ComposerEntry({ __ctx: fakeCtx, sessionId: 's-1' })
    slots[0] = true                                        // isOpen
    slots[1] = []                                          // workflows
    slots[2] = 'cat'                                       // tab = 分类
    slots[3] = ''                                          // wfQuery
    rewind()
    const tree = api.ComposerEntry({ __ctx: fakeCtx, sessionId: 's-1' })
    const c = collect(tree)
    ok(c.classes.some((x) => /ewb-composer-grid/.test(x)), '分类页真渲染出网格容器（不用滚）')
    ok(!c.classes.some((x) => /ewb-composer-list/.test(x)), '分类页不再有纵向列表')
  } catch (e) {
    problems.push('分类页渲染抛错: ' + e.message)
  }
  // 搜索过滤：wfQuery='图纸' 时应只剩图纸会审，不含进度计划
  try {
    clearSlots()
    api.ComposerEntry({ __ctx: fakeCtx, sessionId: 's-1' })
    slots[0] = true
    slots[1] = [{ id: 'wf1', name: '图纸会审流程' }, { id: 'wf2', name: '进度计划编排' }]
    slots[2] = 'wf'
    slots[3] = '图纸'                                      // wfQuery 命中第一个
    rewind()
    const tree = api.ComposerEntry({ __ctx: fakeCtx, sessionId: 's-1' })
    const c = collect(tree)
    ok(c.blob.includes('图纸会审流程') && !c.blob.includes('进度计划编排'), '搜索词过滤生效（打字秒选）')
  } catch (e) {
    problems.push('搜索过滤渲染抛错: ' + e.message)
  }
  // 填入逻辑单测：走 setDraft、不碰 create/prompt
  let drafted = null
  const ctx = {
    sessions: { scope: () => ({ emit: () => {} }) },
    get: () => ({
      input: {
        for: () => ({
          state: { getSnapshot: () => ({ phase: 'idle', draft: '', occurrences: [] }) },
          setDraft: (t) => { drafted = t },
        }),
      },
    }),
  }
  const wrote = api.fillComposerText(ctx, 's-1', '【任务】做一份进度计划')
  ok(wrote === true && drafted === '【任务】做一份进度计划', '空草稿填入 setDraft 成功（不建会话、不发送）')
  // 冻结相位拒写
  let drafted2 = null
  const ctx2 = {
    sessions: { scope: () => ({}) },
    get: () => ({
      input: {
        for: () => ({
          state: { getSnapshot: () => ({ phase: 'submitting', draft: '已有内容', occurrences: [] }) },
          setDraft: (t) => { drafted2 = t },
        }),
      },
    }),
  }
  const wrote2 = api.fillComposerText(ctx2, 's-1', '不该写进去')
  ok(wrote2 === false && drafted2 === null, '提交中相位拒写（fail-safe）')
}

/* ---------- 1d. 第十一轮：弹层 portal 到 body + fixed 定位 + z-index 1300 ---------- */
console.log('【第十一轮 · 弹层 portal 防裁剪】')
ok(/require\('react-dom'\)/.test(src), 'factory 顶部取 react-dom')
ok(/createPortal\(menu, document\.body\)/.test(src), '菜单 portal 到 document.body 避开槽位裁剪')
ok(/position: 'fixed', left: menuPos\.left, bottom: menuPos\.bottom, zIndex: 1300/.test(src), '菜单 fixed 定位 + z-index 1300（对齐 thinking-levels）')
ok(/\.ewb-composer-menu\{[^}]*z-index:1300/.test(src), 'CSS 弹层 z-index 从 80 提到 1300')
ok(/buttonRef\.current && buttonRef\.current\.getBoundingClientRect/.test(src), 'pill 挂 ref 用于算 fixed 坐标')
ok(/menuRef\.current && menuRef\.current\.contains/.test(src), '外部点击判断带 menuRef（portal 后 rootRef 已不含菜单）')

// 真渲染：展开态 createPortal 应以 document.body 为容器被调用
if (api) {
  try {
    const pctx = { sessions: { scope: () => ({}) }, get: () => undefined }
    portalCalls.length = 0
    clearSlots()
    api.ComposerEntry({ __ctx: pctx, sessionId: 's-1' })
    slots[0] = true; slots[1] = []; slots[2] = 'cat'; slots[3] = ''; slots[4] = { left: 500, bottom: 120 }
    rewind()
    api.ComposerEntry({ __ctx: pctx, sessionId: 's-1' })
    ok(portalCalls.length === 1 && portalCalls[0].container === documentStub.body, '展开态真渲染：菜单经 createPortal 挂到 body')
  } catch (e) {
    problems.push('portal 真渲染抛错: ' + e.message)
  }
}

console.log('')
if (problems.length) {
  console.log('发现 ' + problems.length + ' 个问题:')
  for (const p of problems) console.log('  ✗ ' + p)
  process.exit(1)
}
console.log('✓ 输入框槽位守卫通过')
