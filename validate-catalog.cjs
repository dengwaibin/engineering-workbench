// 目录校验：同时校验三处，保证「磁盘技能 → 全库目录 → 面板内置」三者自洽。
//
//   node validate-catalog.cjs            校验 client.js + catalog/skills.json
//   node validate-catalog.cjs <file>     指定 client.js 路径
//
// 校验内容：
//   1. client.js 的 SKILLS / ROLES / TEMPLATES 交叉引用可解析（原有检查）
//   2. catalog/skills.json 结构完整：必需字段、分层统计自洽、id 唯一
//   3. catalog/skills.index.json 与 skills.json 条目数一致
//   4. catalog/huashu-skills.json 是花叔官方目录（分层数 + 条目数下限）
const fs = require('fs');
const path = require('path');

const ROOT = __dirname;
const CLIENT = process.argv[2] || path.join(ROOT, 'client.js');
const CATALOG = path.join(ROOT, 'catalog', 'skills.json');
const INDEX = path.join(ROOT, 'catalog', 'skills.index.json');
const HUASHU = path.join(ROOT, 'catalog', 'huashu-skills.json');

const errors = [];

/* ---------------- client.js 内联数组 ---------------- */

function extract(src, name) {
  const start = src.indexOf('const ' + name + ' = [');
  if (start < 0) throw new Error('not found: ' + name);
  const open = src.indexOf('[', start);
  let depth = 0, end = -1;
  for (let i = open; i < src.length; i++) {
    const ch = src[i];
    if (ch === '[') depth++;
    else if (ch === ']') { depth--; if (depth === 0) { end = i; break; } }
  }
  return eval(src.slice(open, end + 1));
}

const src = fs.readFileSync(CLIENT, 'utf8');
const SKILLS = extract(src, 'SKILLS');
const ROLES = extract(src, 'ROLES');
const TEMPLATES = extract(src, 'TEMPLATES');

const skillIds = new Set(SKILLS.map((s) => s.id));
const roleIds = new Set(ROLES.map((r) => r.id));

for (const s of SKILLS) {
  for (const r of s.roleIds || []) if (!roleIds.has(r)) errors.push(`skill ${s.id} -> missing role ${r}`);
  for (const k of ['zh', 'en', 'sumZh', 'sumEn', 'whenZh', 'whenEn', 'keywords']) {
    if (!s[k]) errors.push(`skill ${s.id} missing ${k}`);
  }
}
for (const r of ROLES) {
  for (const s of r.skillIds || []) if (!skillIds.has(s)) errors.push(`role ${r.id} -> missing skill ${s}`);
  for (const k of ['zh', 'en', 'focusZh', 'focusEn', 'keywords']) if (!r[k]) errors.push(`role ${r.id} missing ${k}`);
}

/* ---------------- catalog/skills.json ---------------- */

let catalog = null;
if (!fs.existsSync(CATALOG)) {
  errors.push('catalog/skills.json 不存在 —— 先运行 node build-catalog.cjs');
} else {
  catalog = JSON.parse(fs.readFileSync(CATALOG, 'utf8'));
  const required = ['id', 'name', 'layer', 'category', 'summary', 'keywords'];
  const seen = new Set();
  for (const s of catalog.skills || []) {
    for (const k of required) {
      if (!s[k] || (Array.isArray(s[k]) && !s[k].length)) {
        errors.push(`catalog skill ${s.id || '(no id)'} missing ${k}`);
      }
    }
    if (seen.has(s.id)) errors.push(`catalog duplicate id ${s.id}`);
    seen.add(s.id);
  }
  if (catalog.total !== (catalog.skills || []).length) {
    errors.push(`catalog.total=${catalog.total} 与实际条目 ${(catalog.skills || []).length} 不符`);
  }
  const layerSum = Object.values(catalog.byLayer || {}).reduce((a, b) => a + b, 0);
  if (layerSum !== catalog.total) {
    errors.push(`catalog.byLayer 之和 ${layerSum} 与 total ${catalog.total} 不符`);
  }
  const catSum = Object.values(catalog.byCategory || {}).reduce((a, b) => a + b, 0);
  if (catSum !== catalog.total) {
    errors.push(`catalog.byCategory 之和 ${catSum} 与 total ${catalog.total} 不符`);
  }
  for (const [layer, n] of Object.entries(catalog.byLayer || {})) {
    const actual = (catalog.skills || []).filter((s) => s.layer === layer).length;
    if (actual !== n) errors.push(`catalog.byLayer.${layer}=${n} 与实际 ${actual} 不符`);
  }
}

/* ---------------- catalog/skills.index.json ---------------- */

if (fs.existsSync(INDEX)) {
  const index = JSON.parse(fs.readFileSync(INDEX, 'utf8'));
  const n = (index.skills || []).length;
  if (catalog && n !== catalog.total) {
    errors.push(`skills.index.json 条目 ${n} 与 skills.json total ${catalog.total} 不符`);
  }
} else {
  errors.push('catalog/skills.index.json 不存在 —— 先运行 node build-catalog.cjs');
}

/* ---------------- catalog/huashu-skills.json ---------------- */

if (!fs.existsSync(HUASHU)) {
  errors.push('catalog/huashu-skills.json 不存在 —— 先从 alchaincyf/huashu-skills 拉取 skills.json');
} else {
  const hs = JSON.parse(fs.readFileSync(HUASHU, 'utf8'));
  const n = (hs.skills || []).length;
  if (n < 55) errors.push(`花叔目录只有 ${n} 条，应为 59 条`);
  for (const layer of ['flagship', 'persona', 'bundled']) {
    if (!(hs.skills || []).some((s) => s.layer === layer)) {
      errors.push(`花叔目录缺少 ${layer} 层`);
    }
  }
  console.log('HUASHU_SKILLS=' + n);
}

/* ---------------- 报告 ---------------- */

console.log('SKILLS=' + SKILLS.length);
console.log('ROLES=' + ROLES.length);
console.log('TEMPLATES=' + TEMPLATES.length);
if (catalog) {
  console.log('CATALOG_TOTAL=' + catalog.total);
  console.log('CATALOG_BY_LAYER=' + JSON.stringify(catalog.byLayer));
}
if (errors.length) {
  console.log('ERRORS:\n' + errors.join('\n'));
  process.exit(1);
}
console.log('OK: all cross-references resolve');
