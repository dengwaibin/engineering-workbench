/**
 * 第五轮回归守卫：接入 harness 原生对话（纯插件侧）。
 * 用结构化源码正则，避免命中测试自身的注释。
 * 用法：node test-native.cjs（有问题退出码 1）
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

console.log('【第五轮 · 接入 harness 原生对话】')

// 1. revealInNativeChat 函数存在，且两个宿主 API 都在用
ok(/const revealInNativeChat = useCallback/.test(src), 'revealInNativeChat 已定义')
ok(/uiWorkspace\.openSession\(\{ sessionId \}\)/.test(src), '调用 uiWorkspace.openSession 打开会话')
ok(/typeof layout\.selectPanel === 'function'/.test(src), '检测 layout.selectPanel 可用')
ok(/layout\.selectPanel\(null\)/.test(src), 'selectPanel(null) 切回原生对话面板')

// 2. 开关默认开（localStorage !== '0'）且持久化
ok(/getItem\('dsh\.ewb\.openNative'\) !== '0'/.test(src), '开关默认开')
ok(/setItem\('dsh\.ewb\.openNative'/.test(src), '开关偏好持久化')
ok(/const \[openNativeAfterDispatch, setOpenNativeAfterDispatch\] = useState/.test(src), '开关是受控 state')

// 3. 两条派发链路都调用了 reveal（常驻分支 + 新任务分支）
const revealCalls = (src.match(/revealInNativeChat\(/g) || []).length
ok(revealCalls >= 3, '常驻分支 + 新任务分支 + 手动入口都调用 reveal（实测 ' + revealCalls + ' 处）')
ok(/revealInNativeChat\(live\)/.test(src), '常驻会话追问投成功后切回原生')
ok(/revealInNativeChat\(result\.sessionId\)/.test(src), '新会话派发成功后切回原生')

// 4. 手动入口（force=true）无视开关
ok(/revealInNativeChat\(activeDyId, true\)/.test(src), '会话头手动「在原生对话打开」用 force 无视开关')

// 5. dispatch 依赖数组带上 reveal
ok(/update, revealInNativeChat\]\)/.test(src), 'dispatch 依赖数组含 revealInNativeChat')

// 6. 中英词条齐全（对象里 key 不带引号，用 \bkey: 匹配）
for (const k of ['nativeSwitchOn', 'nativeSwitchOff', 'nativeSwitchHint', 'openNative', 'nativeSwitched']) {
  const count = (src.match(new RegExp('\\b' + k + ':', 'g')) || []).length
  ok(count === 2, '词条 ' + k + ' 中英各一处（实测 ' + count + '）')
}

// 7. 没碰 asar 文件（本轮纯插件侧；注释里提到 asar 不算，只查真实文件访问）
ok(!/(readFile|writeFile|require\([^)]*asar|app\.asar)/.test(src), 'client.js 无 asar 文件读写（纯插件侧改造）')

console.log('')
if (problems.length) {
  console.log('发现 ' + problems.length + ' 个问题:')
  for (const p of problems) console.log('  ✗ ' + p)
  process.exit(1)
}
console.log('✓ 原生对话接入守卫通过')
