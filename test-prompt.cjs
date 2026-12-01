/**
 * 派发指令测试：正文里不许出现【项目】【三项必备】【五道放行】，且该有的还得有。
 *
 * 为什么值得单独测：这句话是每次派活都拼一次的，删多了缺技能缺交付要求，
 * 删少了用户又会被三屏套话糊住。它以前埋在组件的 useMemo 里，只能靠人肉眼看；
 * 现在抽成纯函数 buildDispatchPrompt，这里直接喂参数断言。
 *
 * 用法：node test-prompt.cjs   （有问题则退出码 1）
 */
'use strict'

const fs = require('node:fs')
const path = require('node:path')

const FILE = path.join(__dirname, 'client.js')
const src = fs.readFileSync(FILE, 'utf8')

/* 取工厂体 */
const factoryOpen = src.indexOf('factory(require) {')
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
  setTimeout: () => 0, clearTimeout: () => {}, addEventListener: () => {}, removeEventListener: () => {},
}
const api = new Function('require', 'window', head + '\n    return { buildDispatchPrompt, optimizeInstruction, TEXT, VIEWS };')(
  (id) => (id === 'react' ? react : {}), windowStub)

const problems = []
const ok = (cond, label) => {
  if (cond) console.log('  ✓ ' + label)
  else { problems.push(label); console.log('  ✗ ' + label) }
}

/* ---------------- 中文派发正文 ---------------- */
console.log('【中文派发正文】')
const zh = api.TEXT.zh
const p1 = api.buildDispatchPrompt(zh, {
  task: '把二期车库的施工组织设计做出来',
  category: '【业务分类】技术管理——按这一类业务的口径组织答案，不必假装某个具体岗位。',
  view: api.VIEWS[0] || null,
  lang: 'zh',
  skills: ['engineering-construction-plan', 'engineering-schedule'],
  roles: ['项目总工', '计划工程师'],
})

ok(!p1.includes('【项目】'), '不含【项目】')
ok(!p1.includes('【三项必备】'), '不含【三项必备】')
ok(!p1.includes('【五道放行】'), '不含【五道放行】')
ok(!/责任人（具体岗位/.test(p1), '不含三项必备的正文说明')
ok(!/设计放行/.test(p1), '不含五道放行的逐道说明')
ok(p1.startsWith('【任务】'), '以【任务】开头')
ok(p1.includes('把二期车库的施工组织设计做出来'), '任务原文在')
ok(p1.includes('【业务分类】'), '业务分类在')
ok(p1.includes('【技能】') && p1.includes('engineering-schedule'), '技能在')
ok(p1.includes('【人员】'), '人员在')
ok(p1.includes('【交付】'), '交付要求在')
ok(p1.includes('【要求】'), '要求段在')

console.log('\n--- 实际正文 ---')
console.log(p1)
console.log('--- 共 ' + p1.split('\n').length + ' 行 / ' + p1.length + ' 字 ---')

/* ---------------- 英文 ---------------- */
console.log('\n【English】')
const en = api.buildDispatchPrompt(api.TEXT.en, {
  task: 'Produce the method statement for basement 2',
  category: '[Business category] Technical - answer in this business line.',
  view: null, lang: 'en',
  skills: ['engineering-construction-plan'], roles: ['Chief engineer'],
})
ok(!en.includes('[Project]'), 'no [Project]')
ok(!/Mandatory on every deliverable/.test(en), 'no mandatory-three section')
ok(!/Five releases/.test(en), 'no five-releases section')
ok(en.startsWith('[Task]'), 'starts with [Task]')
ok(en.includes('[Deliverable]'), 'deliverable present')

/* ---------------- 边界：没有技能/人员时不留空壳标题 ---------------- */
console.log('\n【空输入边界】')
const bare = api.buildDispatchPrompt(zh, { task: '看一下这个方案', lang: 'zh' })
ok(!bare.includes('【技能】'), '没有技能就不留空的【技能】标题')
ok(!bare.includes('【人员】'), '没有人员就不留空的【人员】标题')
ok(bare.includes('【任务】') && bare.includes('【交付】'), '任务与交付仍在')

/* ---------------- 源码里不该再有人拼这三段 ---------------- */
console.log('\n【源码守卫】')
ok(!/L\.promptMustHave/.test(src), '源码不再引用 promptMustHave')
ok(!/L\.promptRelease/.test(src), '源码不再引用 promptRelease')
ok(!/L\.promptProject/.test(src), '源码不再引用 promptProject')
/* 续聊曾把同一批话（三项要素/五道放行）每轮再拼一次，用户也说了不要。 */
ok(!/FOLLOWUP_GUARD/.test(src), '续聊不再拼「常驻约束」前缀')
/* 注释里提到「因为用户不要了」是允许的，这里只查会被拼进正文的字符串字面量。 */
ok(!/'[^'\n]*五道放行[^'\n]*'/.test(src), '源码里已无「五道放行」字面量')
ok(!/'[^'\n]*三项必备[^'\n]*'/.test(src), '源码里已无「三项必备」字面量')

/* ---------------- 提示词自动优化（第三轮新增） ---------------- */
console.log('\n【提示词自动优化】')
const o1 = api.optimizeInstruction('帮我编制施工组织设计', 'zh')
ok(o1.optimized.indexOf('帮我') < 0, '去掉口语填充「帮我」')
ok(o1.optimized.indexOf('编制施工组织设计') >= 0, '专业内容保留')
const o2 = api.optimizeInstruction('编制施工组织设计。要有进度计划。要有安全措施。', 'zh')
ok(o2.optimized.indexOf('要求：') >= 0, '多分句归到「要求」')
ok(o2.notes.length >= 1, '给出优化说明')
ok(api.optimizeInstruction('', 'zh').optimized === '', '空输入不崩')
ok(api.optimizeInstruction('make the schedule', 'en').optimized === 'make the schedule', '英文短句原样通过')

/* ---------------- 第三轮前端改动源码守卫 ---------------- */
console.log('\n【不设口径 · 自动选人 · 取消独立历史对话界面】')
ok(!/\bvalue:\s*viewId\b/.test(src), '口径下拉 value=viewId 已删')
ok(!/persona:\s*viewId/.test(src), 'dispatch 不再传 persona=viewId')
ok(/view:\s*null/.test(src), '提示词口径固定为 null')
ok(/preview\.personas/.test(src), '自动选人取自 preview.personas')
ok(/\bewb-dy-opt\b/.test(src) && /\bewb-dy-auto\b/.test(src), '优化预览条 + 自动选人回执都在')
ok(!/!showDispatch\s*\?\s*renderChatPane/.test(src), '主屏不再有独立历史对话分支')
ok(!/setPane\('chat'\)/.test(src), '不再切到独立 chat 界面')

console.log('')
if (problems.length) {
  console.log('发现 ' + problems.length + ' 个问题:')
  for (const p of problems) console.log('  ✗ ' + p)
  process.exit(1)
}
console.log('✓ 派发指令通过')
