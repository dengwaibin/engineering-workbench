/**
 * 中英概念桥：把中文工程术语与 DDC / 花叔技能的英文词汇接上。
 *
 * 背景（实测）：
 *   DDC 231 个技能的 description 主体是英文（"Generate Quantity Take-Off (QTO) reports…"），
 *   中文指令切出来的 n-gram 永远命中不了英文摘要；
 *   而 engineering-* 67 个技能描述是中文，「工程量」「BIM」这类词在中文摘要里反复出现，
 *   结果中文工程术语天然偏向 engineering 层，DDC 技能永远排不进来。
 *
 * 做法：维护一组「概念」（中文触发词 ↔ 英文词干）。
 *   路由时先用指令原文激活概念，再看每个技能正文命中了该概念的多少词干：
 *     - 命中 primary 词干（专业专有词，如 qto / bid / critical-path）→ 强证据
 *     - 命中 secondary 词干（泛用词，如 volumes / comparator）→ 弱证据
 *     - 命中中文词条 → 中方技能（engineering-*、人物视角）也有份
 *   词干越具体越能区分同领域内的技能，所以 primary 权重高于 secondary。
 *
 * 设计约束：
 *   - 概念的中文触发词要「无歧义」。像「设计」这种词在「施工组织设计」里是噪声，
 *     所以不出现在 design 概念的触发词里（工程侧靠自己的中文关键词处理）。
 *   - 同一语义别在两个概念里重复（碳/能耗、机电/暖通已拆开），否则会重复加分。
 *
 * 与 python/software_bridge.py 里的 ZH_EN_TERMS 是同一套思路：
 * 那份是给「软件能力检索」用的扁平映射，这份是给「技能路由」用的分域概念表。
 */

export const CONCEPTS = [
  {    kind: 'task',
    id: 'qto',
    zh: ['工程量', '算量', '工程量清单', '工程量统计', '工程量提取', '清单量', '取数'],
    primary: ['quantity', 'quantities', 'takeoff', 'take-off', 'qto', 'boq'],
    secondary: ['volume', 'volumes', 'area', 'count', 'counts', 'measurement'],
  },
  {    kind: 'task',
    id: 'bid',
    zh: ['投标', '报价', '评标', '比选', '标书', '投标文件', '商务标', '投标报价'],
    primary: ['bid', 'bids', 'bidding', 'tender', 'tenders'],
    secondary: ['proposal', 'proposals', 'comparator', 'comparison', 'evaluate', 'scoring'],
  },
  {    kind: 'task',
    id: 'cost',
    zh: ['造价', '成本', '费用', '预算', '清单计价', '结算', '决算', '组价'],
    primary: ['cost', 'costs', 'budget', 'pricing', 'estimate', 'estimates'],
    secondary: ['overhead', 'markup', 'rate', 'rates', 'variance'],
  },
  {    kind: 'task',
    id: 'schedule',
    zh: ['进度', '工期', '关键线路', '甘特', '赶工', '节点计划', '滞后'],
    primary: ['schedule', 'gantt', 'critical path', 'critical-path', 'milestone', 'timeline'],
    secondary: ['duration', 'float', 'delay', 'crashing', 'fast-tracking', 'look-ahead'],
  },
  {    kind: 'task',
    id: 'clash',
    zh: ['碰撞', '冲突', '净高', '管线综合', '碰撞检查', '碰撞分析'],
    primary: ['clash', 'clashes', 'collision', 'interference', 'conflict'],
    secondary: ['clearance', 'resolve', 'resolution', 'coordination'],
  },
  {    kind: 'object',
    id: 'bim',
    zh: ['BIM', '模型', '建模', '深化', '构件', '三维', ' IFC', '族'],
    primary: ['bim', 'ifc', 'revit', 'model', 'models', 'element', 'elements'],
    secondary: ['geometry', 'mesh', 'glb', '4d', 'lod', 'taxonomy', 'classif'],
  },
  {    kind: 'object',
    id: 'drawing',
    zh: ['图纸', 'CAD', '平面图', '节点图', '详图', '竣工图', '蓝图'],
    primary: ['drawing', 'drawings', 'dxf', 'dwg', 'cad', 'blueprint'],
    secondary: ['sheet', 'mark', 'markup', 'annotation', 'dimension', 'convert'],
  },
  {    kind: 'task',
    id: 'safety',
    zh: ['安全', '隐患', '危大工程', '防护', '事故', '安全生产', '应急预案'],
    primary: ['safety', 'hse', 'hazard', 'hazards', 'incident', 'ppe'],
    secondary: ['compliance', 'toolbox', 'emergency', 'permit', 'ppe'],
  },
  {    kind: 'task',
    id: 'quality',
    zh: ['质量', '缺陷', '整改', '检验', '不合格', '质量通病'],
    primary: ['quality', 'defect', 'defects', 'ncr', 'qc', 'nonconformance'],
    secondary: ['testing', 'sample', 'acceptance', 'verification', 'inspection'],
  },
  {    kind: 'object',
    id: 'labor',
    zh: ['劳务', '人工', '工人', '班组', '工资', '实名制', '用工'],
    primary: ['labor', 'labour', 'workforce', 'crew', 'worker', 'workers'],
    secondary: ['productivity', 'attendance', 'payroll', 'staffing', 'capacity'],
  },
  {    kind: 'object',
    id: 'material',
    zh: ['物资', '材料', '采购', '库存', '仓储', '限额领料', '供应商'],
    primary: ['material', 'materials', 'procurement', 'purchase', 'inventory', 'delivery'],
    secondary: ['supply', 'supplier', 'warehouse', 'stock', 'requisition'],
  },
  {    kind: 'object',
    id: 'equipment',
    zh: ['设备', '机械', '塔吊', '车辆', '机具', '租赁', '施工电梯'],
    primary: ['equipment', 'fleet', 'crane', 'vehicle', 'machinery', 'plant'],
    secondary: ['utilization', 'telematics', 'rental', 'maintenance', 'hire'],
  },
  {    kind: 'task',
    id: 'cash',
    zh: ['资金', '现金流', '付款', '回款', '融资', '进度款', '保修金'],
    primary: ['cash', 'cashflow', 'cash flow', 'payment', 'payments', 'financing'],
    secondary: ['retention', 'retainage', 'application', 'funding', 'disbursement'],
  },
  {    kind: 'task',
    id: 'contract',
    zh: ['合同', '条款', '索赔', '签证', '违约', '争议', '合同交底'],
    primary: ['contract', 'contracts', 'clause', 'clauses', 'claim', 'claims', 'change order'],
    secondary: ['dispute', 'liability', 'indemnity', 'notice', 'breach', 'legal'],
  },
  {    kind: 'object',
    id: 'carbon',
    zh: ['碳排', '碳足迹', '碳核算', '绿建', '绿色建筑', '双碳', '隐含碳'],
    primary: ['carbon', 'co2', 'leed', 'sustainability', 'embodied'],
    secondary: ['emission', 'emissions', 'footprint', 'green', 'scope'],
  },
  {    kind: 'object',
    id: 'energy',
    zh: ['能耗', '节能', '能源', '用能', '冷热负荷'],
    primary: ['energy', 'load', 'loads', 'envelope'],
    secondary: ['heating', 'cooling', 'simulation', 'zone', 'insulation'],
  },
  {    kind: 'object',
    id: 'data',
    zh: ['数据', '数据分析', '报表', '看板', '数据管道', '数据集'],
    primary: ['data', 'analytics', 'pipeline', 'etl', 'dashboard'],
    secondary: ['csv', 'json', 'xml', 'pandas', 'schema', 'lineage', 'profiling'],
  },
  {    kind: 'object',
    id: 'weather',
    zh: ['天气', '气象', '雨天', '高温', '风力', '降雨'],
    primary: ['weather', 'climate', 'rain', 'temperature'],
    secondary: ['forecast', 'historical', 'impact'],
  },
  {    kind: 'object',
    id: 'site',
    zh: ['现场', '无人机', '照片', '巡检', '进度监控', '航拍', '影像'],
    primary: ['site', 'drone', 'photo', 'photos', 'imagery', 'field'],
    secondary: ['survey', 'capture', 'recognition', 'phasing', 'sequencing'],
  },
  {    kind: 'object',
    id: 'mep',
    zh: ['机电', '暖通', '给排水', '电气', '通风', '消防', '暖通空调'],
    primary: ['mep', 'hvac', 'mechanical', 'electrical', 'plumbing', 'ventilation'],
    secondary: ['duct', 'pipe', 'sprinkler', 'fixture'],
  },
  {    kind: 'object',
    id: 'document',
    zh: ['文档', '资料', '归档', '竣工资料', '移交', '组卷', '报审'],
    primary: ['document', 'documents', 'documentation', 'archive', 'handover', 'closeout'],
    secondary: ['as-built', 'turnover', 'pdf', 'template', 'spec', 'submittal'],
  },
  {    kind: 'task',
    id: 'risk',
    zh: ['风险', '预测', '预警', '不确定性', '风险登记册'],
    primary: ['risk', 'risks', 'forecast', 'prediction', 'variance'],
    secondary: ['mitigation', 'probability', 'uncertainty', 'anomaly', 'scenario'],
  },
  {    kind: 'task',
    id: 'meeting',
    zh: ['会议', '纪要', '例会', '行动项', '周报', '月报'],
    primary: ['meeting', 'meetings', 'minutes'],
    secondary: ['agenda', 'action', 'decision', 'report'],
  },
  {    kind: 'task',
    id: 'automation',
    zh: ['自动化', '编排', '工作流', '机器人', '流程自动化', '批处理'],
    primary: ['automation', 'orchestration', 'workflow', 'robot', 'airflow', 'n8n'],
    secondary: ['dag', 'pipeline', 'trigger', 'batch'],
  },
  {    kind: 'object',
    id: 'design',
    zh: ['原型', '界面', '视觉', '幻灯片', '海报', '配色', '设计稿'],
    primary: ['design', 'prototype', 'slide', 'slides', 'visual', 'visualization'],
    secondary: ['html', 'layout', 'theme', 'render', 'export'],
  },
]

function escapeRe(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/**
 * 短英文词干要求词边界，避免 'bid' 命中 'forbidden'、'cost' 命中 'construction'。
 */
function stemHit(hay, stem) {
  if (!stem) return false
  const s = stem.toLowerCase()
  if (/[\u4e00-\u9fa5]/.test(s)) return hay.includes(s)
  if (s.length <= 4) {
    return new RegExp('(^|[^a-z0-9])' + escapeRe(s) + '([^a-z0-9]|$)', 'i').test(hay)
  }
  return hay.includes(s)
}

/** 指令里激活了哪些概念（中文触发词 → 英文 primary → 英文 secondary）。 */
export function activeConcepts(query) {
  const q = String(query || '').toLowerCase()
  const out = []
  for (const c of CONCEPTS) {
    let on = false
    for (const s of c.zh) {
      if (q.includes(s.toLowerCase())) { on = true; break }
    }
    if (!on) {
      for (const s of c.primary) {
        if (stemHit(q, s)) { on = true; break }
      }
    }
    if (!on) {
      for (const s of c.secondary) {
        if (stemHit(q, s)) { on = true; break }
      }
    }
    if (on) out.push(c)
  }
  return out
}

/**
 * 技能正文命中某个概念的强度：
 *   primary   每命中一个 +10（最多 2 个）
 *   secondary 每命中一个 +4（最多 2 个）
 *   中文词条  每命中一个 +3（最多 1 个）—— 中方技能靠自己的中文描述拿这份分
 */
export function scoreConcept(hay, concept) {
  const h = String(hay || '').toLowerCase()
  let primary = 0
  let secondary = 0
  let zh = 0
  for (const s of concept.primary) if (stemHit(h, s)) primary++
  for (const s of concept.secondary) if (stemHit(h, s)) secondary++
  for (const s of concept.zh) if (h.includes(s.toLowerCase())) zh++
  if (!primary && !secondary && !zh) return 0
  return Math.min(2, primary) * 10 + Math.min(2, secondary) * 4 + Math.min(1, zh) * 3
}

/** 技能正文命中的概念 id 列表（调试与面板提示用）。 */
export function conceptsOf(hay, concepts) {
  const out = []
  for (const c of concepts) {
    if (scoreConcept(hay, c) > 0) out.push(c.id)
  }
  return out
}
