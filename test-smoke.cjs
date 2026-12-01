/**
 * 冒烟测试：直接调用插件内部模块，验证技能目录 / 路由 / 知识库 / 安装器可用。
 * 运行：node test-smoke.cjs
 */
const path = require('node:path')
const { pathToFileURL } = require('node:url')

const lib = (n) => pathToFileURL(path.join(__dirname, 'lib', n)).href

;(async () => {
  const skills = await import(lib('skills.js'))
  const kb = await import(lib('kb.js'))
  const installer = await import(lib('huashu-installer.js'))

  let fails = 0
  const ok = (cond, label, extra) => {
    if (cond) console.log('  ✓ ' + label)
    else { fails++; console.log('  ✗ ' + label + (extra ? ' → ' + extra : '')) }
  }

  console.log('【技能目录】')
  const local = skills.scanLocalSkills()
  ok(local.length >= 300, '扫描到本机技能 ≥300 个，实际 ' + local.length)
  const layers = {}
  local.forEach((s) => { layers[s.layer] = (layers[s.layer] || 0) + 1 })
  ok(layers.engineering >= 67, 'engineering 层至少 67 个，实际 ' + layers.engineering)
  ok(layers.ddc === 231, 'ddc 层 231 个，实际 ' + layers.ddc)
  ok((layers.persona || 0) >= 2, 'persona 层 ≥2 个，实际 ' + layers.persona)
  ok(local.every((s) => s.id && s.layer && s.summary), '每条都有 id/layer/summary')

  console.log('【技能详情】')
  const body = skills.readSkillBody('engineering-schedule')
  ok(body && body.body.length > 500, '读到 engineering-schedule 正文 ' + (body ? body.body.length : 0) + ' 字符')
  ok(!skills.readSkillBody('no-such-skill-xyz'), '不存在的技能返回 null')

  console.log('【技能路由】')
  const r1 = skills.routeSkills('帮我做一份进度计划并做关键线路分析', { catalog: local })
  ok(r1.items.length > 0, '进度计划 → 命中 ' + r1.items.length + ' 个')
  ok(r1.items[0].id.includes('schedule') || r1.items[0].id.includes('critical') ||
     r1.items[0].id.includes('ddc-'), 'Top1 合理：' + r1.items[0].id)
  const r2 = skills.routeSkills('用秋叶的视角看看这个方案', { catalog: local })
  ok(r2.items.some((i) => i.id.includes('qiuye')), '人物视角可被路由到：' + r2.items.map((i) => i.id).join(','))
  const r3 = skills.routeSkills('算量并生成QTO报告', { catalog: local })
  ok(r3.items.length > 0, '算量 → 命中 ' + r3.items.length + ' 个')
  const r4 = skills.routeSkills('', { catalog: local })
  ok(r4.items.length === 0, '空指令不命中')

  console.log('【知识库】')
  const tmpProj = path.join(require('node:os').tmpdir(), 'engkb-test-' + Date.now())
  const w = kb.writeKb({
    title: '测试沉淀-塔吊基础计算',
    body: '塔吊基础按 12m 桩径灌注桩计算，混凝土 C35，桩端持力层为强风化泥岩。\n结论：单桩承载力 820kN。',
    source: 'smoke-test',
    tags: '塔吊,基础,计算',
    scope: 'project',
    projectRoot: tmpProj,
  })
  ok(w.ok, '写入项目库：' + (w.path || w.error))
  const found = kb.searchKb('塔吊 基础', { scope: 'all', projectRoot: tmpProj })
  ok(found.total >= 1, '检索命中 ' + found.total + ' 条')
  const rd = kb.readKb(w.path, { scope: 'all', projectRoot: tmpProj })
  ok(rd.ok && rd.body.includes('820kN'), '读回正文正确')
  const st = kb.kbStats({ scope: 'all', projectRoot: tmpProj })
  ok(st.total >= 1, '统计条目 ' + st.total)
  require('node:fs').rmSync(tmpProj, { recursive: true, force: true })

  console.log('【花叔安装器】')
  const { manifest, source } = await installer.loadManifest(
    path.join(__dirname, 'catalog', 'huashu-skills.json'))
  const skillsArr = manifest.skills || []
  ok(skillsArr.length >= 55, '目录载入 ' + skillsArr.length + ' 条，来源 ' + source)
  const withSub = skillsArr.filter((s) => s.subdir)
  ok(withSub.length >= 20, '含子目录的技能 ' + withSub.length + ' 个')
  const rec = await installer.recommendSkills('Excel 数据分析', {
    manifestPath: path.join(__dirname, 'catalog', 'huashu-skills.json'),
  })
  ok(rec.length > 0 && rec.length <= 3, '推荐候选 ' + rec.length + ' 个：' + rec.map((r) => r.name).join(','))
  const dry = await installer.installHuashuSkills({
    manifestPath: path.join(__dirname, 'catalog', 'huashu-skills.json'),
    dryRun: true,
  })
  ok(dry.picked.length > 0, 'dryRun 计划 ' + dry.picked.length + ' 项')
  ok(dry.picked.every((p) => p.action === 'install' || p.action === 'skip'), 'dryRun 每项都有动作')

  console.log('')
  if (fails) {
    console.log('✗ ' + fails + ' 项未通过')
    process.exit(1)
  }
  console.log('✓ 全部通过')
})().catch((e) => {
  console.error('✗ 冒烟测试异常：', e && e.stack || e)
  process.exit(1)
})
