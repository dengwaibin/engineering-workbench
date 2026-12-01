// 路由行为回归：同时验证面板内置路由（67 条 engineering）与宿主全库路由（302+ 条）。
//
//   node test-routing.cjs
//
// 两层路由的分工：
//   面板 route()  → 只匹配 engineering-*，用于专家编排与离线兜底
//   宿主 routeSkills() → 覆盖全部层（engineering/ddc/persona/meta/huashu），用于全库检索
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('node:url');

const SRC = path.join(__dirname, 'client.js');
const src = fs.readFileSync(SRC, 'utf8');

function extractArray(name) {
  const start = src.indexOf('const ' + name + ' = [');
  if (start < 0) throw new Error('not found: ' + name);
  const open = src.indexOf('[', start);
  let depth = 0;
  let end = -1;
  for (let i = open; i < src.length; i++) {
    const ch = src[i];
    if (ch === '[') depth++;
    else if (ch === ']') { depth--; if (depth === 0) { end = i; break; } }
  }
  return eval(src.slice(open, end + 1));
}

function extractRouting() {
  const startMark = '/* Routing ';
  const start = src.indexOf(startMark);
  if (start < 0) throw new Error('routing block not found');
  const begin = src.lastIndexOf('/* ---', start);
  const endMark = '/* Styles ';
  const end = src.indexOf(endMark, start);
  if (end < 0) throw new Error('styles marker not found');
  const block = src.slice(begin, src.lastIndexOf('/* ---', end));
  return block;
}

const SKILLS = extractArray('SKILLS');
const ROLES = extractArray('ROLES');
const routingSrc = extractRouting();

// Evaluate the routing block in a scope that also has SKILLS/ROLES.
// 注意：这个作用域里没有工厂体内的其他函数，所以重名冲突检测交给 lint-scope.cjs；
// 这里只负责算法行为回归。
const runner = new Function(
  'SKILLS', 'ROLES',
  routingSrc + '\n return { route, matchKeywords, keywordWeight, normText };'
);
const { route } = runner(SKILLS, ROLES);

/* ---------------- 面板内置路由（原有用例） ---------------- */

// ---- old algorithm (flat counter, instruction + project name mixed) ----
function oldScore(text, keywords) {
  const q = String(text || '').toLowerCase();
  return (keywords || []).reduce((n, k) => (q.indexOf(String(k).toLowerCase()) >= 0 ? n + 1 : n), 0);
}
function oldRoute(text) {
  const sh = SKILLS.map((s) => ({ s, n: oldScore(text, s.keywords) })).filter((x) => x.n > 0).sort((a, b) => b.n - a.n);
  return (sh.length ? sh : [{ s: SKILLS[0], n: 0 }]).slice(0, 3).map((x) => x.s.id);
}

const CASES = [
  ['用 BIM 建模技能把车库机电模型建好并做碰撞检查', null],
  ['编制二期车库的施工组织设计，包含施工部署与主要方案', null],
  ['整理本项目图纸会审问题清单，按专业分类', null],
  ['根据当前进度偏差分析对总工期的影响并给出纠偏方案', null],
  ['把业主需求拆成技术规格与任务票，再按票派工', null],
  ['编制危大工程安全管控清单与隐患排查整改台账', null],
  ['查施工管理手册关于工期考核的条款并引用章节页码', null],
  ['图纸转三维，出 GLB 在线查看模型', null],
  ['做 BIM 碰撞检查', { name: '安全文明工地项目', phase: '安全文明施工', note: '' }],
  ['编制物资需求总计划与进场验收台账', null],
  ['把当前积压问题按专业与优先级分诊派单', null],
  ['对已完成的任务做复盘，总结经验教训', null],
];

let pass = 0, fail = 0;
console.log('指令'.padEnd(34) + ' | 新算法 Top1'.padEnd(30) + '置信度 | 旧算法 Top1');
console.log('-'.repeat(120));
for (const [text, project] of CASES) {
  const rec = route(text, project);
  const old = oldRoute(text + ' ' + (project ? project.name + ' ' + project.note : ''));
  const flag = rec.skills[0].id === old[0] ? ' ' : '↑';
  if (rec.skills[0].id === old[0]) pass++; else fail++;
  console.log(
    text.slice(0, 32).padEnd(34) +
    ' | ' + rec.skills.map((s) => s.id.replace('engineering-', '')).join('>').padEnd(27) +
    ' | ' + String(rec.confidence).padStart(3) + '%' +
    ' | ' + old.map((s) => s.replace('engineering-', '')).join('>') + flag
  );
}
console.log('-'.repeat(120));
console.log('same top-1 as old: ' + pass + ' / ' + CASES.length + '   changed: ' + fail);

// ---- project isolation assertion ----
const bim = route('做 BIM 碰撞检查', { name: '安全文明工地项目', phase: '安全文明施工', note: '' });
const bimNoProject = route('做 BIM 碰撞检查', null);
console.log('\n项目隔离: 带项目名 Top1=' + bim.skills[0].id + '  不带项目名 Top1=' + bimNoProject.skills[0].id);
console.log('  -> 项目名未把安全技能顶上来: ' + (bim.skills[0].id === 'engineering-bim-modeling' ? 'PASS' : 'FAIL'));

// ---- specificity assertion ----
const specificity = route('编制施工组织设计', null);
console.log(' specificity: 施工组织设计 -> ' + specificity.skills.map((s) => s.id).join(', '));
console.log('  -> 施工方案类技能居首: ' + (specificity.skills[0].id === 'engineering-construction-plan' ? 'PASS' : 'FAIL'));

/* ---------------- 宿主全库路由 ---------------- */

(async () => {
  const skills = await import(pathToFileURL(path.join(__dirname, 'lib', 'skills.js')).href);
  let bad = 0;
  const ok = (cond, label, extra) => {
    if (cond) console.log('  ✓ ' + label);
    else { bad++; console.log('  ✗ ' + label + (extra ? ' → ' + extra : '')); }
  };

  console.log('\n【宿主全库路由】');
  const catalog = skills.scanLocalSkills();
  ok(catalog.length >= 300, '全库技能 ≥300，实际 ' + catalog.length);

  const HOST_CASES = [
    ['帮我做一份进度计划并做关键线路分析', ['ddc-critical-path-analyzer', 'engineering-schedule']],
    ['从 BIM 模型里提取工程量清单', ['ddc-qto-report', 'ddc-ifc-qto-extraction']],
    ['做个投标报价对比分析', ['ddc-bid-analysis-comparator', 'ddc-estimate-builder']],
    ['用秋叶的视角看看这个方案', ['qiuye-perspective']],
    ['用张小龙的视角体检这个插件界面', ['zhangxiaolong-perspective']],
    ['计算塔吊基础的工程量', ['ddc-cwicr-takeoff-helper', 'ddc-qto-report']],
  ];
  for (const [text, expect] of HOST_CASES) {
    const r = skills.routeSkills(text, { limit: 6 });
    const ids = r.items.map((i) => i.id);
    const hit = expect.some((e) => ids.includes(e));
    ok(hit, '「' + text.slice(0, 18) + '」命中 ' + expect[0],
      '实际 ' + ids.slice(0, 4).join(','));
  }

  const empty = skills.routeSkills('', { limit: 5 });
  ok(empty.items.length === 0, '空指令不产生命中', String(empty.items.length));

  const persona = skills.routeSkills('用秋叶的视角看看这个方案', { limit: 6 });
  ok(persona.items[0] && persona.items[0].id === 'qiuye-perspective',
    '人物视角排在首位', persona.items[0] && persona.items[0].id);

  console.log(bad === 0 ? '\nOK: 两层路由均通过' : '\n✗ ' + bad + ' 项失败');
  process.exitCode = bad === 0 ? 0 : 1;
})();
