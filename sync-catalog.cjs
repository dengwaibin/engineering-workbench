// 技能目录漂移巡检：比对「磁盘技能目录」「全库目录 catalog/skills.json」「面板内置 SKILLS」三处。
//
// 用法：
//   node sync-catalog.cjs                 只报告漂移
//   node sync-catalog.cjs --emit          额外写出 catalog-diff.js（含自动派生的缺失条目）
//   node sync-catalog.cjs --skills <dir>  指定技能根目录（默认取 DSH_HOME/skills）
//
// 三层关系：
//   磁盘 ~/.dsh/skills/*/SKILL.md   ← 真源，302+ 条
//   catalog/skills.json             ← 全库目录（构建期产物，含全部层）
//   client.js 的 SKILLS 数组        ← 面板内置的 67 条 engineering 技能（离线兜底 + 专家编排用）
//
// 设计约束：脚本只读磁盘、只写 catalog-diff.js，绝不直接改 client.js ——
// 新增技能的 keywords/roleIds 仍需人工确认语义，自动派生只给起点。
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { pathToFileURL } = require('node:url');

const ROOT = process.argv.includes('--skills')
  ? path.resolve(process.argv[process.argv.indexOf('--skills') + 1])
  : path.join(os.homedir(), '.dsh', 'skills');
const CLIENT = path.join(__dirname, 'client.js');
const CATALOG = path.join(__dirname, 'catalog', 'skills.json');
const EMIT = process.argv.includes('--emit');

/* ------------------------------------------------------------------ */
/* 解析 client.js 的 SKILLS 数组                                       */
/* ------------------------------------------------------------------ */

function extractArray(src, name) {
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

/* ------------------------------------------------------------------ */
/* frontmatter 解析（支持 YAML 块标量，与 lib/skills.js 保持一致）      */
/* ------------------------------------------------------------------ */

function unquote(value) {
  const v = value.trim();
  if (v.length >= 2 && ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'")))) return v.slice(1, -1);
  return v;
}

function parseFrontmatter(content) {
  // Strip a UTF-8 BOM: Windows editors (and PowerShell's -Encoding UTF8) often
  // emit one, which would otherwise sit in front of the opening fence.
  const text = String(content).replace(/^﻿/, '');
  const match = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text);
  if (!match) return {};
  const out = {};
  const lines = match[1].split(/\r?\n/);
  for (let i = 0; i < lines.length; i++) {
    const kv = /^([a-zA-Z][\w-]*):\s*(.*)$/.exec(lines[i]);
    if (!kv) continue;
    const key = kv[1];
    const rest = kv[2].trim();
    if (rest === '') continue;
    if (/^[|>][-+]?$/.test(rest)) {
      const collected = [];
      for (let j = i + 1; j < lines.length; j++) {
        const line = lines[j];
        if (line === '' || /^\s/.test(line)) collected.push(line.trim());
        else break;
      }
      const block = collected.join(' ').trim();
      if (key === 'name') out.name = block || undefined;
      if (key === 'description') out.description = block || undefined;
      if (key === 'whenToUse') out.whenToUse = block || undefined;
      continue;
    }
    if (key === 'name') out.name = unquote(rest);
    if (key === 'description') out.description = unquote(rest);
    if (key === 'whenToUse') out.whenToUse = unquote(rest);
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* 从中文描述自动派生候选关键词                                        */
/* ------------------------------------------------------------------ */

const STOPWORDS = new Set([
  '的', '与', '和', '及', '或', '在', '按', '对', '为', '由', '把', '被', '将', '并', '等',
  '当', '涉及', '进行', '以及', '其中', '以上', '以下', '相关', '有关', '通过', '使用',
  '需要', '应', '可', '可按', '根据', '按照', '依据', '时', '后', '前', '中', '内', '上',
  'the', 'and', 'or', 'for', 'with', 'when', 'use', 'using', 'this', 'that', 'from'
]);

function tokenize(text) {
  return String(text || '')
    .replace(/[《》「」『』“”"'‘’（）()[\]{},，。、；;：:！!？?·\-—_/\\|]/g, ' ')
    .split(/\s+/)
    .map((t) => t.trim())
    .filter(Boolean);
}

/**
 * 派生候选关键词：取 2–6 字的中文片段与英文小写词，去掉停用词，去重并按长度降序。
 * 只是起点 —— 语义优先级仍需人工确认。
 */
function deriveKeywords(description, whenToUse) {
  const seen = new Set();
  const out = [];
  for (const raw of tokenize(description + ' ' + (whenToUse || ''))) {
    const token = raw.toLowerCase();
    if (!token || STOPWORDS.has(token)) continue;
    const len = token.replace(/[^a-z0-9一-龥]/g, '').length;
    if (len < 2 || len > 6) continue;
    if (seen.has(token)) continue;
    seen.add(token);
    out.push(raw);
  }
  return out.slice(0, 14);
}

/** 从描述里截一句作为 zh 摘要（client.js 的 sumZh）。 */
function summarize(description) {
  const first = String(description || '').split(/[。；;]/)[0].trim();
  return first.length > 60 ? first.slice(0, 60) : first;
}

/* ------------------------------------------------------------------ */
/* 扫描磁盘（全部层）                                                  */
/* ------------------------------------------------------------------ */

function scanDisk() {
  const found = [];
  let entries;
  try {
    entries = fs.readdirSync(ROOT, { withFileTypes: true });
  } catch (e) {
    console.error('无法读取技能根目录: ' + ROOT + ' — ' + e.message);
    process.exit(2);
  }
  for (const entry of entries) {
    if (!entry.isDirectory()) continue;
    const name = entry.name;
    const file = path.join(ROOT, name, 'SKILL.md');
    if (!fs.existsSync(file)) continue;
    let content;
    try {
      content = fs.readFileSync(file, 'utf8');
    } catch (e) {
      found.push({ dir: name, error: e.message });
      continue;
    }
    const fm = parseFrontmatter(content);
    found.push({
      dir: name,
      file,
      fmName: fm.name,
      description: fm.description || '',
      whenToUse: fm.whenToUse || '',
      isEngineering: name.startsWith('engineering-'),
      hasFrontmatter: Object.keys(fm).length > 0
    });
  }
  return found;
}

/* ------------------------------------------------------------------ */
/* 已知别名：目录名与 frontmatter name 合法不一致的情况                    */
/* ------------------------------------------------------------------ */

/* nuwa-skill 目录来自 GitHub 仓库名，frontmatter 里声明的正式名是 huashu-nuwa。
   DSH 按 frontmatter name 加载，所以两者不一致是正常的，不算漂移。 */
const KNOWN_ALIASES = {
  'nuwa-skill': 'huashu-nuwa',
};

function isExpectedAlias(dir, fmName) {
  return KNOWN_ALIASES[dir] === fmName;
}

/* ------------------------------------------------------------------ */
/* 主流程                                                              */
/* ------------------------------------------------------------------ */

const disk = scanDisk();
const diskIds = new Set(disk.map((d) => d.dir));
const src = fs.readFileSync(CLIENT, 'utf8');
const SKILLS = extractArray(src, 'SKILLS');
const panelIds = new Set(SKILLS.map((s) => s.id));

let catalog = null;
if (fs.existsSync(CATALOG)) {
  catalog = JSON.parse(fs.readFileSync(CATALOG, 'utf8'));
}
const catalogIds = new Set((catalog && catalog.skills ? catalog.skills : []).map((s) => s.id));

const catalogMissing = [];   // 磁盘有、目录无
const catalogStale = [];     // 目录有、磁盘无
const nameMismatch = [];
const noSummary = [];
const panelMissing = [];    // engineering 磁盘有、面板无
const panelStale = [];      // 面板有、磁盘无

for (const item of disk) {
  if (item.error) { console.log('  ! ' + item.dir + '  读取失败: ' + item.error); continue; }
  if (!catalogIds.has(item.dir)) catalogMissing.push(item);
  if (item.fmName && item.fmName !== item.dir && !isExpectedAlias(item.dir, item.fmName)) {
    nameMismatch.push({ dir: item.dir, fmName: item.fmName });
  }
  if (item.isEngineering) {
    if (!panelIds.has(item.dir)) {
      panelMissing.push(item);
    } else {
      const entry = SKILLS.find((s) => s.id === item.dir);
      if (entry && (!entry.sumZh || !entry.sumEn)) noSummary.push(item.dir);
    }
  }
}

for (const id of catalogIds) if (!diskIds.has(id)) catalogStale.push(id);
for (const id of panelIds) if (!diskIds.has(id)) panelStale.push(id);

console.log('技能根目录 : ' + ROOT);
console.log('磁盘技能   : ' + disk.length + '（其中 engineering ' +
  disk.filter((d) => d.isEngineering).length + '）');
console.log('全库目录   : ' + (catalog ? catalog.skills.length + '（total=' + catalog.total + '）' : '缺失'));
console.log('面板 SKILLS: ' + SKILLS.length);
console.log('');

console.log('【磁盘有、目录无】需重跑 node build-catalog.cjs：' + catalogMissing.length);
for (const m of catalogMissing) console.log('  + ' + m.dir + '  — ' + summarize(m.description));

console.log('\n【目录有、磁盘无】技能已卸载或改名：' + catalogStale.length);
for (const s of catalogStale) console.log('  - ' + s);

console.log('\n【engineering 磁盘有、面板无】需登记到 client.js SKILLS：' + panelMissing.length);
for (const m of panelMissing) console.log('  + ' + m.dir + '  — ' + summarize(m.description));

console.log('\n【面板有、磁盘无】建议清理 client.js：' + panelStale.length);
for (const s of panelStale) console.log('  - ' + s);

if (nameMismatch.length) {
  console.log('\n【目录名与 frontmatter name 不一致】');
  for (const n of nameMismatch) console.log('  ! ' + n.dir + '  frontmatter 写的是 ' + n.fmName);
}

if (noSummary.length) {
  console.log('\n【缺 zh/en 摘要】');
  for (const n of noSummary) console.log('  · ' + n);
}

const clean = !catalogMissing.length && !catalogStale.length && !panelMissing.length
  && !panelStale.length && !nameMismatch.length;
if (clean) console.log('\nOK: 磁盘技能、全库目录、面板内置三者一致。');

if (EMIT && (catalogMissing.length || panelMissing.length)) {
  const lines = [
    '// 由 sync-catalog.cjs --emit 自动生成。新增技能的 keywords/roleIds 为派生起点，',
    '// 语义优先级需人工确认后再合并进 client.js 的 SKILLS 数组。',
    'const SYNCED_SKILLS = ['
  ];
  for (const m of panelMissing) {
    const keywords = deriveKeywords(m.description, m.whenToUse);
    const sum = summarize(m.description);
    lines.push('  {');
    lines.push('    id: ' + JSON.stringify(m.dir) + ',');
    lines.push('    zh: ' + JSON.stringify(m.dir.replace(/^engineering-/, '')) + ', en: ' + JSON.stringify(m.dir.replace(/^engineering-/, '')) + ',');
    lines.push('    sumZh: ' + JSON.stringify(sum) + ', sumEn: ' + JSON.stringify(sum) + ',');
    lines.push('    whenZh: ' + JSON.stringify(m.whenToUse || sum) + ', whenEn: ' + JSON.stringify(m.whenToUse || sum) + ',');
    lines.push('    keywords: [' + keywords.map((k) => JSON.stringify(k)).join(', ') + '],');
    lines.push('    roleIds: []');
    lines.push('  },');
  }
  lines.push('];');
  lines.push('');
  lines.push('module.exports = { SYNCED_SKILLS };');
  const out = path.join(__dirname, 'catalog-diff.js');
  fs.writeFileSync(out, lines.join('\n'), 'utf8');
  console.log('\n已写出: ' + out + '（' + panelMissing.length + ' 条待确认）');
}

// 用 exitCode 而不是 process.exit：后者会截断管道 stdout，
// 而夜间巡检靠 execFileSync 捕获这段输出当失败明细。
process.exitCode = clean ? 0 : 1;
