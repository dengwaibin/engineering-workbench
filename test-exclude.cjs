// 第四轮·P0-1 回归：验证「剔除真的换人」——自动选人排除集端到端生效。
//
//   node test-exclude.cjs
//
// 覆盖三层：
//   ① pickPersonas(opts.exclude) 纯函数层：排除某人后不再出现在结果里
//   ② routeSkills(opts.exclude) 调度层：exclude 透传到 personas 与 dispatch.persona
//   ③ client.js 源码守卫：前端把 exclude 带上请求、回执 chip 调 dropPick('persona')
const fs = require('fs')
const path = require('path')
const { pathToFileURL } = require('node:url')

const DIR = __dirname
const problems = []
const ok = (cond, label) => {
  if (cond) console.log('  ✓ ' + label)
  else { problems.push(label); console.log('  ✗ ' + label) }
}

;(async () => {
  const sk = await import(pathToFileURL(path.join(DIR, 'lib', 'skills.js')).href)
  const catalog = sk.scanLocalSkills()
  const q = '整理这个月质量问题，做整改单和通病防治'

  /* ---------- ① pickPersonas 纯函数层 ---------- */
  console.log('【① pickPersonas 排除集】')
  const base = sk.pickPersonas(q, catalog, { limit: 2 })
  ok(base.personas.length >= 2, '基准选出至少 2 位专家（实际 ' + base.personas.length + '）')
  const first = base.personas[0]
  ok(!!first && !!first.id, '基准第一位有 id：' + (first && first.id))

  const excluded = sk.pickPersonas(q, catalog, { limit: 2, exclude: [first.id] })
  const ids = excluded.personas.map((p) => p.id)
  ok(ids.indexOf(first.id) < 0, '排除 ' + first.id + ' 后它不再出现（实际 ' + ids.join('、') + '）')
  ok(excluded.personas.length >= 1, '排除后仍有专家兜底（不会空）')
  ok(ids.some((id) => base.personas.slice(1).some((p) => p.id === id)), '排除后用原本的次选换上，真换人了')

  /* 排除全部再验一次：全排除应安全返回空，不崩 */
  const allIds = base.personas.map((p) => p.id)
  const allOut = sk.pickPersonas(q, catalog, { limit: 2, exclude: allIds })
  ok(Array.isArray(allOut.personas), '全部排除后仍返回数组（不抛错）')

  /* ---------- ② routeSkills 调度层 ---------- */
  console.log('【② routeSkills 透传 exclude】')
  const rBase = sk.routeSkills(q, { catalog, learning: false, limit: 6 })
  const p0 = (rBase.personas[0] || {}).id
  ok(!!p0, 'routeSkills 基准 personas 有 id：' + p0)
  const rEx = sk.routeSkills(q, { catalog, learning: false, limit: 6, exclude: [p0] })
  ok((rEx.personas || []).every((p) => p.id !== p0), 'routeSkills.exclude 生效：personas 不含被排除者')
  ok((rEx.dispatch.persona || []).every((id) => id !== p0 || (rBase.items || []).some((it) => it.id === id && it.layer === 'persona')),
    'dispatch.persona 兜底不会硬塞被排除者（除关键词命中技能外）')

  /* ---------- ③ client.js 源码守卫 ---------- */
  console.log('【③ 前端接线守卫】')
  const src = fs.readFileSync(path.join(DIR, 'client.js'), 'utf8')
  ok(/exclude:\s*excludedRef\.current/.test(src), 'routePreview 请求带上 exclude 排除集')
  ok(/setExcludedPersonas/.test(src) && /excludedRef\.current\s*=\s*next/.test(src), '剔除时写排除集并同步 ref')
  ok(/dropPick\('persona',\s*p\.id\)/.test(src), '自动选人 chip 的 × 调 dropPick( persona )')
  ok(/kind === 'persona'/.test(src), 'dropPick 对 persona 类型走排除集写入')
  ok(/ewb-dy-receipt-head/.test(src) && /setReceiptOpen/.test(src), '三条回执合并为可折叠行')
  ok(/startNewTask/.test(src) && /next\.dispatchSessionId = ''/.test(src), '＋新任务按钮清 dispatchSessionId')
  ok(/previewNonce/.test(src), '保留 nonce 作为 effect 单一重取源')

  console.log('')
  if (problems.length) {
    console.log('发现 ' + problems.length + ' 个问题:')
    problems.forEach((p) => console.log('  ✗ ' + p))
    process.exit(1)
  }
  console.log('✓ 剔除换人端到端回归通过')
})().catch((e) => { console.error(e); process.exit(1) })
