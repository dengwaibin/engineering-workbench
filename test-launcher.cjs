/**
 * 第六轮回归守卫：插件退成启动器（renderDispatchChat 不再自绘对话气泡）。
 * 用结构化源码断言，避免命中测试自身注释（老坑）。
 * 用法：node test-launcher.cjs（有问题退出码 1）
 */
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const src = fs.readFileSync(path.join(__dirname, 'client.js'), 'utf8')

const problems = []
const ok = (cond, label) => {
  if (cond) console.log('  ✓ ' + label)
  else { problems.push(label); console.log('  ✗ ' + label) }
}
const no = (cond, label) => ok(!cond, label)

console.log('【第六轮 · 插件退成启动器】')

// 1. 步骤流看板卡在位
ok(/const runCard = \(item\)/.test(src), 'runCard 步骤卡渲染函数已定义')
ok(/ewb-dy-runcard/.test(src), '步骤卡 class ewb-dy-runcard（CSS + 渲染）都在')
ok(/runs\.map\(\(item\) => runCard\(item\)\)/.test(src), 'stream 只渲染步骤卡')
ok(/const stream = runs\.length/.test(src), 'stream 数据源是 runs（步骤流）而非会话 messages')

// 2. 自绘对话气泡层已砍（renderDispatchChat 的三个局部变量）
no(/const msgs = \(dyData/.test(src), 'renderDispatchChat 不再读 dyData.messages 渲染气泡')
no(/const bubble = \(m, i\)/.test(src), 'bubble 真会话气泡函数已删')
no(/const runMsg = \(item\)/.test(src), 'runMsg assistant 气泡外壳已删（改 runCard）')

// 3. 关键说明注释在位（防止将来误回退）
ok(/对话全交 harness 原生窗口/.test(src), '留下"对话全交 harness 原生窗口"说明注释')

// 4. 空状态文案改成"自动开局"（中英各一处）
for (const k of ['dyHintTitle', 'dyHintSub']) {
  const count = (src.match(new RegExp('\\b' + k + ':', 'g')) || []).length
  ok(count === 2, '词条 ' + k + ' 中英各一处（实测 ' + count + '）')
}
ok(/说一句话，自动开局/.test(src), '中文空状态文案已更新')
ok(/auto start/.test(src), '英文空状态文案已更新')

// 5. 步骤流/归档/配置区/左列会话仍在（没误伤）
ok(/archiveReadyRun/.test(src), '归档函数仍在')
ok(/const stepRow = \(s, i\)/.test(src), '步骤行渲染仍在')
ok(/ewb-dy-sessions/.test(src), '左列历史会话仍在')
ok(/revealInNativeChat\(result\.sessionId\)/.test(src), '派发后切回原生对话链路未被误伤')

console.log('')
if (problems.length) {
  console.log('发现 ' + problems.length + ' 个问题:')
  for (const p of problems) console.log('  ✗ ' + p)
  process.exit(1)
}
console.log('✓ 启动器守卫通过')
