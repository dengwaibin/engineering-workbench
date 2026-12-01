// 工程管理调度台 —— 机器可读技能目录生成器
//
// 用法：
//   node build-catalog.cjs                  扫描 ~/.dsh/skills，写出 <脚本目录>/catalog
//   node build-catalog.cjs --skills <dir>   指定技能根目录（默认 ~/.dsh/skills）
//   node build-catalog.cjs --out <dir>      指定输出目录（默认 <脚本目录>/catalog）
//
// 产出：
//   catalog/skills.json         完整目录（每条含 whenToUse 原文与 source）
//   catalog/skills.index.json   轻量索引（供面板秒开：去掉 whenToUse 与 source）
//
// 设计约束：
//   - 只读技能目录，只写输出目录，绝不修改技能目录本身。
//   - CommonJS + Node 内置模块，无任何第三方依赖。
//   - frontmatter 解析与中文关键词派生规则与 sync-catalog.cjs 保持一致
//     （同一套 parseFrontmatter / deriveKeywords 语义，不另起炉灶）。
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');

/* ------------------------------------------------------------------ */
/* 命令行参数                                                          */
/* ------------------------------------------------------------------ */

function argValue(flag) {
  const i = process.argv.indexOf(flag);
  if (i < 0) return null;
  const v = process.argv[i + 1];
  if (v === undefined || v.startsWith('--')) return null;
  return v;
}

if (process.argv.includes('--help') || process.argv.includes('-h')) {
  console.log('用法: node build-catalog.cjs [--skills <dir>] [--out <dir>]');
  console.log('  --skills <dir>  技能根目录，默认 ' + path.join(os.homedir(), '.dsh', 'skills'));
  console.log('  --out <dir>     输出目录，默认 <脚本所在目录>/catalog');
  process.exit(0);
}

const SKILLS_ROOT = path.resolve(argValue('--skills') || path.join(os.homedir(), '.dsh', 'skills'));
const OUT_DIR = path.resolve(argValue('--out') || path.join(__dirname, 'catalog'));

/* ------------------------------------------------------------------ */
/* frontmatter 解析（与 sync-catalog.cjs 同一套规则）                    */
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
      const text = collected.join(' ').trim();
      if (key === 'name') out.name = text || undefined;
      if (key === 'description') out.description = text || undefined;
      if (key === 'whenToUse') out.whenToUse = text || undefined;
      continue;
    }
    if (key === 'name') out.name = unquote(rest);
    if (key === 'description') out.description = unquote(rest);
    if (key === 'whenToUse') out.whenToUse = unquote(rest);
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* 中文关键词派生（与 sync-catalog.cjs 同一套规则，作为起点）             */
/* ------------------------------------------------------------------ */

const STOPWORDS = new Set([
  '的', '与', '和', '及', '或', '在', '按', '对', '为', '由', '把', '被', '将', '并', '等',
  '当', '涉及', '进行', '以及', '其中', '以上', '以下', '相关', '有关', '通过', '使用',
  '需要', '应', '可', '可按', '根据', '按照', '依据', '时', '后', '前', '中', '内', '上',
  'the', 'and', 'or', 'for', 'with', 'when', 'use', 'using', 'this', 'that', 'from'
]);

function tokenize(text) {
  return String(text || '')
    .replace(/[《》「」『』“”"'‘’（）()\[\]{},，。、；;：:！!？?·\-—_/\\|]/g, ' ')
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
    const len = token.replace(/[^a-z0-9一-鿿]/g, '').length;
    if (len < 2 || len > 6) continue;
    if (seen.has(token)) continue;
    seen.add(token);
    out.push(raw);
  }
  return out.slice(0, 14);
}

/* ------------------------------------------------------------------ */
/* 分类体系                                                            */
/* ------------------------------------------------------------------ */

// engineering 层 12 类中文分类（顺序即面板展示顺序）
const ENGINEERING_CATEGORIES = [
  '总调度与制度', '策划与进度', '技术与深化', '质量与安全', '造价与合同', '资料与归档',
  '现场与物资', 'BIM与数字化', '方法与效率', '学习与复盘', '交付与交接', '其他'
];

// engineering 技能 → { category, domain }；domain 为专业分类（与 category 不同轴）
const ENGINEERING_MAP = {
  'bim-modeling':             { category: 'BIM与数字化', domain: '数字建造' },
  'brainstorming':            { category: '技术与深化', domain: '施工技术' },
  'cad-drafting':             { category: '技术与深化', domain: '施工技术' },
  'cad-reading':              { category: '技术与深化', domain: '施工技术' },
  'claims-change-control':    { category: '造价与合同', domain: '商务合约' },
  'construction-plan':        { category: '技术与深化', domain: '施工技术' },
  'context-budget':           { category: '方法与效率', domain: '知识方法' },
  'continuous-learning':      { category: '学习与复盘', domain: '知识沉淀' },
  'cost-change':              { category: '造价与合同', domain: '商务合约' },
  'ddc-bridge':               { category: 'BIM与数字化', domain: '数字建造' },
  'deep-research':            { category: '方法与效率', domain: '知识方法' },
  'delivery-gate':            { category: '交付与交接', domain: '交付验收' },
  'design-management':        { category: '总调度与制度', domain: '项目管理' },
  'digital-construction':     { category: 'BIM与数字化', domain: '数字建造' },
  'dispatch-parallel-agents': { category: '总调度与制度', domain: '项目管理' },
  'documents':                { category: '资料与归档', domain: '资料档案' },
  'domain-modeling':          { category: '其他', domain: '知识方法' },
  'drawing-review':           { category: '技术与深化', domain: '施工技术' },
  'embodied-carbon':          { category: '质量与安全', domain: '绿色低碳' },
  'finance-capital':          { category: '造价与合同', domain: '商务合约' },
  'green-building':           { category: '质量与安全', domain: '绿色低碳' },
  'grill':                    { category: '方法与效率', domain: '知识方法' },
  'guided-dialogue':          { category: '方法与效率', domain: '知识方法' },
  'handoff':                  { category: '交付与交接', domain: '交付验收' },
  'idea-refine':              { category: '方法与效率', domain: '知识方法' },
  'knowledge-ops':            { category: '学习与复盘', domain: '知识沉淀' },
  'manual-reference':         { category: '总调度与制度', domain: '项目管理' },
  'materials-supply-chain':   { category: '现场与物资', domain: '物资劳务' },
  'measurement':              { category: '技术与深化', domain: '施工技术' },
  'meeting-report':           { category: '总调度与制度', domain: '项目管理' },
  'minimal-fix':              { category: '方法与效率', domain: '知识方法' },
  'modeling':                 { category: 'BIM与数字化', domain: '数字建造' },
  'orchestration':            { category: '总调度与制度', domain: '项目管理' },
  'overseas':                 { category: '总调度与制度', domain: '海外工程' },
  'plan-docx':                { category: '技术与深化', domain: '施工技术' },
  'plan-orchestrate':         { category: '方法与效率', domain: '知识方法' },
  'planning-workflow':        { category: '方法与效率', domain: '知识方法' },
  'production-management':    { category: '策划与进度', domain: '进度策划' },
  'project-planning':         { category: '策划与进度', domain: '进度策划' },
  'project-routing':          { category: '总调度与制度', domain: '项目管理' },
  'prompt-optimizer':         { category: '方法与效率', domain: '知识方法' },
  'quality':                  { category: '质量与安全', domain: '质量安全' },
  'retro':                    { category: '学习与复盘', domain: '知识沉淀' },
  'review':                   { category: '交付与交接', domain: '交付验收' },
  'risk-management':          { category: '质量与安全', domain: '质量安全' },
  'safety-hse':               { category: '质量与安全', domain: '质量安全' },
  'schedule':                 { category: '策划与进度', domain: '进度策划' },
  'schedule-quantity-reconcile': { category: '策划与进度', domain: '进度策划' },
  'skill-creator':            { category: '学习与复盘', domain: '知识沉淀' },
  'skill-stocktake':          { category: '学习与复盘', domain: '知识沉淀' },
  'software-bridge':          { category: 'BIM与数字化', domain: '数字建造' },
  'spec-tickets':             { category: '交付与交接', domain: '交付验收' },
  'strategic-compact':        { category: '方法与效率', domain: '知识方法' },
  'subagent-driven':          { category: '总调度与制度', domain: '项目管理' },
  'subcontract-labor':        { category: '现场与物资', domain: '物资劳务' },
  'systematic-debugging':     { category: '方法与效率', domain: '知识方法' },
  'task-board':               { category: '策划与进度', domain: '进度策划' },
  'tdd':                      { category: '质量与安全', domain: '质量安全' },
  'teach':                    { category: '学习与复盘', domain: '知识沉淀' },
  'technology-innovation':    { category: '技术与深化', domain: '技术创新' },
  'tender-contract':          { category: '造价与合同', domain: '商务合约' },
  'testing-inspection':       { category: '质量与安全', domain: '质量安全' },
  'triage':                   { category: '总调度与制度', domain: '项目管理' },
  'user-perspective':         { category: '总调度与制度', domain: '项目管理' },
  'verification':             { category: '交付与交接', domain: '交付验收' },
  'wayfinder':                { category: '方法与效率', domain: '知识方法' },
  'writing-for-agents':       { category: '总调度与制度', domain: '项目管理' }
};

const PERSONA_SKILLS = { 'qiuye-perspective': '秋叶', 'zhangxiaolong-perspective': '张小龙' };
const META_SKILLS = { 'nuwa-skill': '女娲造人', 'find-skills': '技能发现' };

// 花叔技能装进技能根目录时，目录名取自仓库名（munger-skill / naval-skill …），
// 不都以 huashu- 开头，光看目录名分不出层级 —— 层级一律读安装时写的
// .huashu-skill-meta.json 里的 layer（flagship / persona / bundled）。
const HUASHU_META_FILE = '.huashu-skill-meta.json';

function readHuashuMeta(dir) {
  try {
    const raw = fs.readFileSync(path.join(SKILLS_ROOT, dir, HUASHU_META_FILE), 'utf8');
    const obj = JSON.parse(raw);
    return obj && typeof obj === 'object' ? obj : null;
  } catch (e) {
    return null;
  }
}

function huashuLayer(meta) {
  const raw = String((meta && meta.layer) || '').trim().toLowerCase();
  if (raw === 'persona') return 'persona';
  if (raw === 'flagship' || raw === 'bundled') return 'huashu';
  return '';
}

// frontmatter 描述为英文的技能：给出中文摘要，避免摘要栏出现半截英文
const MANUAL_SUMMARY = {
  'find-skills': '发现并安装可用的 Agent 技能：当用户问「怎么做某事」「找个技能」「能不能扩展能力」时使用。'
};

const LAYER_ORDER = ['engineering', 'ddc', 'persona', 'huashu', 'meta'];
const CATEGORY_ORDER = ENGINEERING_CATEGORIES.concat(['DDC 开源技能库', '人物视角', '花叔技能库', '技能工坊']);

/* ------------------------------------------------------------------ */
/* 文本工具                                                            */
/* ------------------------------------------------------------------ */

// 去掉 ddc whenToUse 末尾的「（领域：X · 来源 DDC 开源技能库）」
function stripDomainTail(text) {
  return String(text || '')
    .replace(/[（(]\s*领域\s*[：:][^）)]*[）)]\s*$/g, '')
    .trim();
}

// 从 ddc whenToUse 里取中文领域名
function extractDomain(text) {
  const m = /[（(]\s*领域\s*[：:]\s*([^·）)]*)/.exec(String(text || ''));
  if (!m) return '';
  return m[1].trim();
}

function firstSentence(text) {
  const s = String(text || '').replace(/\s+/g, ' ').trim();
  if (!s) return '';
  return s.split(/[。；;!！?？]/)[0].trim();
}

function clamp(text, max) {
  const s = String(text || '').trim();
  if (s.length <= max) return s;
  return s.slice(0, max - 1) + '…';
}

// 去掉尾巴上多余的「时」「。」等挂尾词
function trimTail(text) {
  return String(text || '').replace(/[\s时。；;，,、]+$/g, '').trim();
}

/* ------------------------------------------------------------------ */
/* 关键词                                                              */
/* ------------------------------------------------------------------ */

const CJK_RE = /[一-鿿]/;
const CJK_COUNT_RE = /[一-鿿]/g;

// 中文短语头部/尾部常见虚词，需要剥掉（只保留剥离后不伤词的保守集合）
const HEAD_NOISE = ['需要', '应当', '应该', '需要先', '需要做', '当', '若', '如', '请', '把', '被', '将', '要', '再', '先', '凡涉及', '在', '按', '从', '向', '用', '给'];
const TAIL_NOISE = ['时', '后', '前', '中', '内', '上', '下', '的', '了', '着', '过', '等', '等。', '等，', '时。', '时，', '时、', '约', '左右', '前后', '之一', '等等', '式的', '上的', '里的', '提到', '说到'];
// 量词开头（「个来源调研」这类碎片；「项」「名」不在此列——会伤到「项目」「人名」）
const HEAD_MEASURE = ['个', '份', '条', '种', '类', '组', '台', '套', '双', '位'];

// 过于空泛、单独没有检索价值的整句片段
const PHRASE_NOISE = new Set([
  '当', '时', '涉及', '指令', '需要', '情形', '情况', '场景', '用户', '优先', '用于',
  '适用', '以及', '相关', '有关', '本技能', '该技能', '内容', '以下', '以上', '一',
  '这个', '那个', '任何', '什么', '怎么', '如何', '我们', '他们', '可以', '这样', '那样',
  '基于', '用途', '提炼', '包括', '具体', '深入', '深入浅出', '份', '种', '类', '部分',
  '所有', '每个', '一些', '多个', '自动', '手动', '直接', '间接', '整个', '完整', '主要'
]);

// 英文停用词（描述多为英文句子，切词后需要过滤无意义的虚词与动词）
const EN_STOP = new Set([
  'the', 'a', 'an', 'and', 'or', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'with', 'from',
  'is', 'are', 'was', 'were', 'be', 'been', 'being', 'as', 'it', 'its', 'this', 'that',
  'these', 'those', 'they', 'them', 'their', 'there', 'here', 'we', 'us', 'our', 'you',
  'your', 'i', 'he', 'she', 'his', 'her', 'not', 'no', 'so', 'if', 'but', 'than', 'then',
  'into', 'via', 'per', 'such', 'all', 'each', 'every', 'any', 'more', 'most', 'other',
  'can', 'will', 'shall', 'may', 'must', 'should', 'would', 'could', 'do', 'does', 'did',
  'done', 'have', 'has', 'had', 'get', 'gets', 'got', 'make', 'makes', 'made', 'use',
  'used', 'uses', 'using', 'need', 'needs', 'help', 'helps', 'provide', 'provides',
  'support', 'supports', 'build', 'builds', 'generate', 'generates', 'manage', 'manages',
  'check', 'checks', 'create', 'creates', 'based', 'also', 'when', 'while', 'during',
  'before', 'after', 'above', 'below', 'up', 'down', 'out', 'off', 'over', 'under',
  'about', 'across', 'between', 'through', 'within', 'without', 'along', 'around',
  'what', 'which', 'who', 'whom', 'whose', 'how', 'why', 'where', 'whether'
]);

// 工程领域术语表（用于从长句里最长匹配抽出 2–6 字中文术语）
const TERM_LEXICON = [
  '施工组织设计', '专项施工方案', '技术交底', '危大工程', '应急预案', '安全隐患', '隐患排查',
  '质量管理', '质量通病', '质量控制', '检验批', '隐蔽验收', '实测实量', '见证取样', '材料进场',
  '进场验收', '见证', '复试', '试验', '检测', '计量设备', '检定', '标定',
  '进度计划', '总进度', '阶段计划', '月度计划', '周计划', '四级计划', '关键线路', '工期',
  '工期预警', '滞后', '纠偏', '赶工', '里程碑', '节点计划', '工程量', '产值', '进度款',
  '项目策划', '策划书', '实施计划', '项目计划', '施工计划', '生产计划', '资源配置',
  '成本管理', '成本核算', '目标成本', '造价', '算量', '组价', '计价', '清单计价', '定额',
  '工程量清单', '计量', '支付', '结算', '索赔', '签证', '变更', '变更签证', '签证单',
  '合同管理', '合同条款', '合同评审', '合同交底', '投标', '招标', '招标文件', '技术标',
  '商务标', '投标报价', '商务合约', '分包', '分包合同', '劳务', '实名制', '工资支付', '退场',
  '材料采购', '采购计划', '供应商', '分供商', '物资', '物资管理', '库存', '盘点', '限额领料',
  '材料调价', '价格指数', '运费', '进场台账', '验收台账', '损耗', '废料', '回收',
  '资料管理', '工程资料', '竣工资料', '归档', '组卷', '移交', '台账', '报验', '报审',
  '竣工图', '竣工验收', '交付验收', '交付', '交接', '收尾', '收口',
  '图纸会审', '图纸审查', '图纸管理', '深化设计', '深化出图', '专业碰撞', '碰撞检查',
  '净高分析', '管线综合', 'BIM建模', '模型精度', '模型交付', '竣工模型', '模型轻量化',
  '智慧工地', '数字化', '数据填报', '实名制管理', '塔吊监测', '视频监控', '环境监测',
  '扬尘', '噪声', '动火', '临电', '消防', '高处作业', '吊装', '脚手架', '模板支撑',
  '深基坑', '起重', '安全防护', '劳动防护', '个人防护', '安全教育', '安全交底',
  '施工测量', '放线', '定位', '标高', '垂直度', '沉降观测', '控制网', '基准点', '轴线',
  '技术复核', '施工方案', '施工工艺', '技术方案', '方案比选', '工法', '专利', '论文',
  'QC成果', '科技攻关', '双优化', '设计优化', '方案优化', '绿色建筑', '绿建',
  '绿色建材', 'LEED', '碳排放', '碳足迹', '隐含碳', '生命周期', '碳因子', 'EPD',
  '能耗', '光伏', '资金计划', '资金风险', '工程款', '分包付款', '融资', '担保', '税务',
  '回款', '资金链', '风险登记册', '风险分级', '风险评估', '风险预警', '安全管理', 'HSE',
  '应急管理', '事故调查', '事故处理', '成本纠偏', '偏差分析', '差异分析', '对账',
  '审计', '迎接检查', '廉洁', '合规', '标准手册', '标准化', '知识库', '知识沉淀',
  '复盘', '总结', '经验教训', '技能编制', '技能盘点', '技能库', '上下文', '压缩',
  '提示词', '指令', '派发', '编排', '专家', '子代理', '看板', '任务卡', '工单',
  '里程碑节点', '工程指令', '工程类指令', '专业', '交付物', '人员组合', '验收标准',
  '证据链', '复现', '根因', '排查', '工程量对账', '对账单', '进度对账', '产值对账',
  '甲供材', '认质认价', '限价', '询价', '比价', '招采', '分包策划', '履约考评',
  '交底', '施工图', '设计变更', '设计协调', '设计计划', '设计管理', 'EPC', '总承包',
  '项目管理', '总调度', '总控', '联审', '审核', '评审', '会审', '合议', '审查'
];

const TERM_SET = new Set(TERM_LEXICON);

function splitPhrases(text) {
  const raw = String(text || '')
    .split(/[、，,。；;：:！!？?（）()「」『』“”"'｜|—－·／/\n\r\t]+|\s+/)
    .map((s) => s.trim())
    .filter(Boolean);
  // 「工程上的落地」这类带「的」的长片段：按「的」再切一刀，两侧都够长才切
  const out = [];
  for (const phrase of raw) {
    if (phrase.indexOf('的') < 0) { out.push(phrase); continue; }
    const parts = phrase.split('的').map((s) => s.trim()).filter(Boolean);
    if (parts.length < 2 || parts.some((p) => p.length < 2)) { out.push(phrase); continue; }
    for (const p of parts) out.push(p);
  }
  return out;
}

/** 剥掉中文短语的头尾虚词 */
function cleanCjkPhrase(s) {
  let t = String(s || '').trim();
  let changed = true;
  while (changed) {
    changed = false;
    for (const h of HEAD_NOISE) {
      if (t.length > h.length + 1 && t.startsWith(h)) { t = t.slice(h.length); changed = true; break; }
    }
    for (const tl of TAIL_NOISE) {
      if (t.length > tl.length + 1 && t.endsWith(tl)) { t = t.slice(0, t.length - tl.length); changed = true; break; }
    }
    for (const m of HEAD_MEASURE) {
      if (t.length > m.length + 1 && t.startsWith(m)) { t = t.slice(m.length); changed = true; break; }
    }
  }
  return t.trim();
}

/** 中文关键词规范化：必须 2–6 个汉字，且不含数字 */
function normalizeCjkKeyword(raw) {
  const s = cleanCjkPhrase(raw);
  if (!s) return '';
  if (/\d/.test(s)) return '';                // 纯数字或含数字的碎片不作为关键词
  const cjk = (s.match(CJK_COUNT_RE) || []).length;
  if (cjk < 2 || cjk > 6) return '';
  if (cjk !== s.length) return '';          // 混排词留给英文分支
  if (PHRASE_NOISE.has(s)) return '';
  // 含无意义虚词组合（如「的」「式」）的片段直接丢弃
  if (/^(的|式|地|得|了)/.test(s)) return '';
  return s;
}

/** 从长句里最长匹配抽出中文术语（2–6 字） */
function lexiconTerms(text) {
  const chars = Array.from(String(text || ''));
  const out = [];
  const seen = new Set();
  let i = 0;
  while (i < chars.length) {
    let hit = '';
    for (let len = Math.min(6, chars.length - i); len >= 2; len--) {
      const cand = chars.slice(i, i + len).join('');
      if (TERM_SET.has(cand)) { hit = cand; break; }
    }
    if (hit) {
      if (!seen.has(hit)) { seen.add(hit); out.push(hit); }
      i += hit.length;
    } else {
      i++;
    }
  }
  return out;
}

/** 英文短语：取 1–3 词连续窗口，剔除含停用词的窗口 */
function englishPhrases(text) {
  const parts = String(text || '').split(/[^A-Za-z0-9+#._-]+/).filter(Boolean);
  const out = [];
  for (let i = 0; i < parts.length; i++) {
    const head = parts[i].toLowerCase();
    if (EN_STOP.has(head)) continue;
    for (let len = Math.min(3, parts.length - i); len >= 1; len--) {
      const win = parts.slice(i, i + len);
      const low = win.map((w) => w.toLowerCase());
      if (low.some((w) => EN_STOP.has(w))) continue;
      const phrase = low.join(' ');
      if (phrase.length > 26) continue;
      if (/^\d+$/.test(phrase)) continue;
      out.push(phrase);
    }
  }
  return out;
}

/**
 * 关键词合成：
 *   1) whenToUse 的中文按顿号/逗号/空格切词（最贴近触发场景）→ 清洗头部/尾部虚词；
 *   2) 长句里的工程术语（术语表最长匹配）；
 *   3) description 里的中文术语与英文短语；
 *   4) 兜底用 sync-catalog.cjs 的 deriveKeywords 补位；
 *   5) 去重、英文小写、截断到 2–14 个。
 */
function buildKeywords(description, whenToUse, layer, id) {
  const cleanWhen = layer === 'ddc' ? stripDomainTail(whenToUse) : String(whenToUse || '');
  const candidates = [];

  // 1) whenToUse 中文切词
  for (const phrase of splitPhrases(cleanWhen)) candidates.push(phrase);
  // 2) whenToUse / description 中的术语表命中
  for (const t of lexiconTerms(cleanWhen)) candidates.push(t);
  for (const t of lexiconTerms(description)) candidates.push(t);
  // 3) description 中文切词
  for (const phrase of splitPhrases(description)) candidates.push(phrase);
  // 4) description 英文短语
  for (const p of englishPhrases(description)) candidates.push(p);
  // 5) 派生关键词兜底
  for (const kw of deriveKeywords(description, cleanWhen)) candidates.push(kw);

  const seen = new Set();
  const out = [];
  const push = (kw) => {
    if (!kw) return;
    const key = kw.toLowerCase();
    if (seen.has(key)) return;
    seen.add(key);
    out.push(kw);
  };

  for (const cand of candidates) {
    if (out.length >= 14) break;
    const s = String(cand || '').trim();
    if (!s) continue;
    if (CJK_RE.test(s)) {
      push(normalizeCjkKeyword(s));
    } else {
      // 英文（含缩写，如 bim / ifc / mep / cwicr）
      const low = s.toLowerCase().replace(/^[.]+|[.]+$/g, '');
      if (!/^[a-z0-9][a-z0-9+#._-]*(\s+[a-z0-9][a-z0-9+#._-]*)*$/.test(low)) continue;
      if (low.length < 2 || low.length > 26) continue;
      if (/^\d+$/.test(low)) continue;         // 纯数字（年份、数量）不作关键词
      if (EN_STOP.has(low)) continue;
      push(low);
    }
  }

  // 兜底：不足 2 个时，用技能 id 拆词补齐
  if (out.length < 2) {
    for (const part of String(id).split(/[-_]+/)) {
      const kw = CJK_RE.test(part) ? normalizeCjkKeyword(part) : part.toLowerCase();
      if (!kw) continue;
      const key = kw.toLowerCase();
      if (seen.has(key)) continue;
      seen.add(key);
      out.push(kw);
      if (out.length >= 2) break;
    }
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* 层 / 分类 / 来源                                                     */
/* ------------------------------------------------------------------ */

function layerOf(dir, huashuMeta) {
  const fromMeta = huashuLayer(huashuMeta);
  if (fromMeta) return fromMeta;
  if (dir.indexOf('engineering-') === 0) return 'engineering';
  if (dir.indexOf('ddc-') === 0) return 'ddc';
  if (Object.prototype.hasOwnProperty.call(PERSONA_SKILLS, dir)) return 'persona';
  if (Object.prototype.hasOwnProperty.call(META_SKILLS, dir)) return 'meta';
  if (dir.indexOf('huashu-') === 0) return 'huashu';
  return 'meta';
}

function categoryOf(layer, dir, huashuMeta) {
  if (layer === 'engineering') {
    const hit = ENGINEERING_MAP[dir.replace(/^engineering-/, '')];
    return hit ? hit.category : '其他';
  }
  if (layer === 'ddc') return 'DDC 开源技能库';
  if (layer === 'persona') return '人物视角';
  if (layer === 'huashu') return (huashuMeta && huashuMeta.category) || '花叔技能库';
  return '技能工坊';
}

function domainOf(layer, dir, whenToUse, huashuMeta) {
  if (layer === 'engineering') {
    const hit = ENGINEERING_MAP[dir.replace(/^engineering-/, '')];
    return hit ? hit.domain : '知识方法';
  }
  if (layer === 'ddc') return extractDomain(whenToUse) || 'BIM 与模型';
  if (layer === 'persona') return '人物视角';
  if (layer === 'huashu') {
    const repo = huashuMeta && huashuMeta.repo ? String(huashuMeta.repo).replace(/^alchaincyf\//, '') : '';
    return repo || '通用生产力';
  }
  return '技能工坊';
}

function sourceOf(layer) {
  if (layer === 'engineering') return 'local';
  if (layer === 'ddc') return 'ddc';
  if (layer === 'persona') return 'distilled';
  if (layer === 'huashu') return 'huashu';
  return 'meta';
}

function licenseOf(layer) {
  if (layer === 'ddc') return 'MIT';
  if (layer === 'huashu') return 'MIT';
  return '';
}

/* ------------------------------------------------------------------ */
/* 摘要                                                                */
/* ------------------------------------------------------------------ */

function summaryOf(layer, dir, description, whenToUse) {
  if (MANUAL_SUMMARY[dir]) return clamp(MANUAL_SUMMARY[dir], 80);
  if (layer === 'ddc') {
    return clamp(trimTail(stripDomainTail(whenToUse)), 80);
  }
  return clamp(firstSentence(description), 80);
}

/* ------------------------------------------------------------------ */
/* 扫描与构建                                                          */
/* ------------------------------------------------------------------ */

function scanSkills() {
  let entries;
  try {
    entries = fs.readdirSync(SKILLS_ROOT, { withFileTypes: true });
  } catch (e) {
    console.error('无法读取技能根目录: ' + SKILLS_ROOT + ' — ' + e.message);
    process.exit(2);
  }
  const found = [];
  for (const entry of entries) {
    if (!entry.isDirectory()) continue;
    const dir = entry.name;
    const file = path.join(SKILLS_ROOT, dir, 'SKILL.md');
    if (!fs.existsSync(file)) continue;
    let content;
    try {
      content = fs.readFileSync(file, 'utf8');
    } catch (e) {
      console.error('  ! ' + dir + ' 读取失败: ' + e.message);
      continue;
    }
    const fm = parseFrontmatter(content);
    found.push({
      dir: dir,
      file: file,
      fmName: fm.name || dir,
      description: fm.description || '',
      whenToUse: fm.whenToUse || ''
    });
  }
  return found;
}

function buildRecord(item) {
  const huashuMeta = readHuashuMeta(item.dir);
  const layer = layerOf(item.dir, huashuMeta);
  const category = categoryOf(layer, item.dir, huashuMeta);
  const domain = domainOf(layer, item.dir, item.whenToUse, huashuMeta);
  const summary = summaryOf(layer, item.dir, item.description, item.whenToUse);
  const keywords = buildKeywords(item.description, item.whenToUse, layer, item.dir);
  return {
    id: item.dir,
    name: item.fmName,
    layer: layer,
    category: category,
    domain: domain,
    summary: summary,
    whenToUse: item.whenToUse,
    keywords: keywords,
    source: {
      type: sourceOf(layer),
      path: item.file,
      license: licenseOf(layer)
    }
  };
}

function countBy(list, keyFn) {
  const out = {};
  for (const item of list) {
    const k = keyFn(item);
    out[k] = (out[k] || 0) + 1;
  }
  return out;
}

function orderedCounts(counts, order) {
  const out = {};
  for (const k of order) {
    if (counts[k]) out[k] = counts[k];
  }
  for (const k of Object.keys(counts).sort()) {
    if (!Object.prototype.hasOwnProperty.call(out, k)) out[k] = counts[k];
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* 主流程                                                              */
/* ------------------------------------------------------------------ */

const started = Date.now();

const scanned = scanSkills();
const records = scanned.map(buildRecord);

records.sort((a, b) => {
  const la = LAYER_ORDER.indexOf(a.layer);
  const lb = LAYER_ORDER.indexOf(b.layer);
  if (la !== lb) return la - lb;
  return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
});

const byLayerRaw = countBy(records, (r) => r.layer);
const byCategoryRaw = countBy(records, (r) => r.category);
const byLayer = orderedCounts(byLayerRaw, LAYER_ORDER);
const byCategory = orderedCounts(byCategoryRaw, CATEGORY_ORDER);

const catalog = {
  version: 1,
  generatedAt: new Date().toISOString(),
  total: records.length,
  byLayer: byLayer,
  byCategory: byCategory,
  skills: records
};

const index = {
  version: 1,
  generatedAt: catalog.generatedAt,
  total: records.length,
  byLayer: byLayer,
  byCategory: byCategory,
  skills: records.map((r) => ({
    id: r.id,
    name: r.name,
    layer: r.layer,
    category: r.category,
    domain: r.domain,
    summary: r.summary,
    keywords: r.keywords
  }))
};

fs.mkdirSync(OUT_DIR, { recursive: true });

const fullPath = path.join(OUT_DIR, 'skills.json');
const indexPath = path.join(OUT_DIR, 'skills.index.json');

fs.writeFileSync(fullPath, JSON.stringify(catalog, null, 2) + '\n', 'utf8');
fs.writeFileSync(indexPath, JSON.stringify(index, null, 2) + '\n', 'utf8');

const elapsed = Date.now() - started;

console.log('技能目录生成完成');
console.log('技能根目录 : ' + SKILLS_ROOT);
console.log('输出目录   : ' + OUT_DIR);
console.log('技能总数   : ' + catalog.total);
console.log('');
console.log('【各 layer 数量】');
for (const k of LAYER_ORDER) {
  console.log('  ' + k + ': ' + (byLayerRaw[k] || 0));
}
console.log('');
console.log('【各 category 数量（前 20）】');
const catEntries = Object.entries(byCategory).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
for (const [name, n] of catEntries.slice(0, 20)) {
  console.log('  ' + name + ' : ' + n);
}
if (catEntries.length > 20) console.log('  …（其余 ' + (catEntries.length - 20) + ' 类未显示）');
console.log('');
console.log('已写出: ' + fullPath);
console.log('已写出: ' + indexPath);
console.log('耗时: ' + elapsed + ' ms');
