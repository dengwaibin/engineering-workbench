/**
 * 全量技能目录（Host 半区实时扫描）。
 *
 * 三层合一：
 *   - engineering-* 本机工程技能（67）
 *   - ddc-*       DDC 开源技能库（231，MIT）
 *   - persona/meta 人物视角与技能工坊（4）
 *   - huashu-*    花叔技能库（装上的就并入，没装的作为「可安装」候选）
 *
 * 借鉴花叔 skills.json 的做法：机器可读目录是一等公民，
 * Agent 先查目录精确��位，再决定读哪份 SKILL.md 全文。
 */
import {
  existsSync, readFileSync, readdirSync, statSync,
} from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { activeConcepts, scoreConcept } from './bilingual.js'
import { loadLearning, learnWeight, termsOf, pickReason } from './learning.js'

export const LAYERS = {
  engineering: '本机工程技能',
  ddc: 'DDC 开源技能库',
  persona: '人物视角',
  meta: '技能工坊',
  huashu: '花叔技能库',
}

export function skillsRoot() {
  const override = process.env.DSH_SKILLS_DIR
  return override ? override : join(homedir(), '.dsh', 'skills')
}

/** 解析 SKILL.md 的 frontmatter。 */
export function parseFrontmatter(content) {
  const clean = content.replace(/^\uFEFF/, '')
  const m = /^---\r?\n([\s\S]*?)\r?\n---/.exec(clean)
  const meta = {}
  let body = clean
  if (m) {
    body = clean.slice(m[0].length)
    const lines = m[1].split(/\r?\n/)
    for (let i = 0; i < lines.length; i++) {
      const kv = /^([A-Za-z_][\w-]*)\s*:\s*(.*)$/.exec(lines[i])
      if (!kv) continue
      const key = kv[1]
      let v = kv[2].trim()
      // 块标量：| / > （人物技能与部分 DDC 技能用多行描述，不处理会整段丢失）
      if (v === '|' || v === '>' || v === '|-' || v === '>-' || v === '|+' || v === '>+') {
        const buf = []
        let j = i + 1
        for (; j < lines.length; j++) {
          const ln = lines[j]
          if (!ln.trim()) { buf.push(''); continue }
          if (/^\s/.test(ln)) { buf.push(ln.replace(/^\s{1,}/, '')); continue }
          break
        }
        i = j - 1
        meta[key] = buf.join('\n').trim()
        continue
      }
      v = v.replace(/^["']|["']$/g, '')
      if (v.startsWith('[') && v.endsWith(']')) {
        v = v.slice(1, -1).split(',').map((x) => x.trim().replace(/^["']|["']$/g, '')).filter(Boolean)
      }
      meta[key] = v
    }
  }
  return { meta, body }
}

/**
 * 从描述里抽出「触发词」——技能作者自己写死的调用信号。
 * 人物视角技能几乎全靠这句话触发（「用秋叶的视角」「用张小龙的视角」），
 * 不抽出来，路由就只会命中泛用词而选错技能。
 */
function extractTriggers(description, whenToUse) {
  const src = [description, whenToUse].filter(Boolean).join(' ')
  const out = []
  const push = (t) => {
    const s = String(t || '').trim()
    if (s.length >= 2 && s.length <= 30 && !out.includes(s)) out.push(s)
  }
  const re = /[「『【"“]([^」』】"”]{2,30})[」』】"”]/g
  let m
  while ((m = re.exec(src))) push(m[1])
  // 「当用户提到 X 时使用」「触发：X」
  for (const mm of src.matchAll(/(?:提到|触发|触发词)[：:]?\s*([^\s，。；;]{2,24})/g)) push(mm[1])
  return out.slice(0, 12)
}

function layerOf(dirName) {
  if (dirName.startsWith('engineering-')) return 'engineering'
  if (dirName.startsWith('ddc-')) return 'ddc'
  /* [人物视角] 本机一百多个蒸馏人物都叫 xxx-…-perspective。
     以前这里只写死秋叶和张小龙两个，其余全归 other ——
     于是「自动从蒸馏人员里选人」的池子里只剩那两个表达/产品顾问。
     凡是 -perspective 结尾的都算人物视角；带工程岗位段的是工程人物。 */
  if (/-perspective$/.test(dirName)) return 'persona'
  if (dirName === 'nuwa-skill' || dirName === 'find-skills') return 'meta'
  if (dirName.startsWith('huashu-')) return 'huashu'
  return 'other'
}

/**
 * 花叔技能的层级：目录名来自仓库名（munger-skill / naval-skill…），
 * 光看目录名分不出旗舰与人物视角，一律靠安装时写进 .huashu-skill-meta.json 的 layer。
 * manifest 里的 layer 是权威来源（flagship / persona / bundled）。
 */
function huashuLayer(meta) {
  const raw = String((meta && meta.layer) || '').trim().toLowerCase()
  if (raw === 'persona') return 'persona'
  if (raw === 'flagship' || raw === 'bundled') return 'huashu'
  return ''
}

function categoryOf(dirName, layer, meta, huashuMeta) {
  if (layer === 'ddc') {
    const w = String(meta.whenToUse || '')
    const m = /（领域：([^·）]+)·/.exec(w) || /领域：([^·）]+)/.exec(w)
    return { category: 'DDC 开源技能库', domain: m ? m[1].trim() : '' }
  }
  if (layer === 'engineering') {
    const map = {
      'engineering-project-routing': '总调度与制度',
      'engineering-orchestration': '总调度与制度',
      'engineering-plan-orchestrate': '总调度与制度',
      'engineering-plan-docx': '总调度与制度',
      'engineering-project-planning': '策划与进度',
      'engineering-schedule': '策划与进度',
      'engineering-schedule-quantity-reconcile': '策划与进度',
      'engineering-production-management': '策划与进度',
      'engineering-bim-modeling': '技术与深化',
      'engineering-cad-drafting': '技术与深化',
      'engineering-modeling': '技术与深化',
      'engineering-drawing-review': '技术与深化',
      'engineering-design-management': '技术与深化',
      'engineering-quality': '质量与安全',
      'engineering-safety-hse': '质量与安全',
      'engineering-testing-inspection': '质量与安全',
      'engineering-cost-change': '造价与合同',
      'engineering-tender-contract': '造价与合同',
      'engineering-claims-change-control': '造价与合同',
      'engineering-finance-capital': '造价与合同',
      'engineering-documents': '资料与归档',
      'engineering-materials-supply-chain': '现场与物资',
      'engineering-subcontract-labor': '现场与物资',
      'engineering-digital-construction': 'BIM与数字化',
      'engineering-ddc-bridge': 'BIM与数字化',
      'engineering-software-bridge': 'BIM与数字化',
      'engineering-modeling-x': 'BIM与数字化',
      'engineering-context-budget': '方法与效率',
      'engineering-minimal-fix': '方法与效率',
      'engineering-systematic-debugging': '方法与效率',
      'engineering-verification': '方法与效率',
      'engineering-delivery-gate': '方法与效率',
      'engineering-prompt-optimizer': '方法与效率',
      'engineering-guided-dialogue': '方法与效率',
      'engineering-grill': '方法与效率',
      'engineering-idea-refine': '方法与效率',
      'engineering-writing-for-agents': '方法与效率',
      'engineering-task-board': '方法与效率',
      'engineering-dispatch-parallel-agents': '方法与效率',
      'engineering-planning-workflow': '方法与效率',
      'engineering-wayfinder': '方法与效率',
      'engineering-context-budget-2': '方法与效率',
      'engineering-continuous-learning': '学习与复盘',
      'engineering-retro': '学习与复盘',
      'engineering-skill-creator': '学习与复盘',
      'engineering-skill-stocktake': '学习与复盘',
      'engineering-teach': '学习与复盘',
      'engineering-user-perspective': '学习与复盘',
      'engineering-handoff': '交付与交接',
      'engineering-subagent-driven': '交付与交接',
      'engineering-review': '交付与交接',
      'engineering-knowledge-ops': '交付与交接',
      'engineering-workplace': '交付与交接',
    }
    return { category: map[dirName] || '工程方法', domain: '工程管理' }
  }
  if (layer === 'persona') return { category: '人物视角', domain: '思维视角' }
  if (layer === 'meta') return { category: '技能工坊', domain: '技能工程' }
  if (layer === 'huashu') {
    const cat = (huashuMeta && huashuMeta.category) || ''
    return {
      category: cat || '花叔技能库',
      domain: (huashuMeta && huashuMeta.repo ? huashuMeta.repo.replace('alchaincyf/', '') : '') || '通用生产力',
    }
  }
  return { category: '其他', domain: '' }
}

const STOP = new Set([
  '需要', '使用', '通过', '进行', '一个', '可以', '以及', '或者', '这个', '那个',
  'when', 'use', 'the', 'and', 'with', 'for', 'that', 'this', 'from', 'into',
])

function deriveKeywords(meta, body) {
  const out = []
  const push = (w) => {
    const t = String(w || '').trim().toLowerCase()
    if (!t) return
    if (/^[\u4e00-\u9fa5]{2,6}$/.test(t) || /^[a-z0-9][a-z0-9-]{2,}$/.test(t)) {
      if (!STOP.has(t) && !out.includes(t)) out.push(t)
    }
  }
  const src = [meta.whenToUse, meta.description, meta.name].filter(Boolean).join(' ')
  for (const chunk of src.split(/[、，,;；。/（）()\[\]·|\n]+/)) {
    const c = chunk.trim()
    if (!c) continue
    if (/^[\u4e00-\u9fa5]{2,6}$/.test(c)) push(c)
    else {
      const parts = c.split(/\s+/)
      for (const p of parts) {
        const t = p.replace(/[^\w-]/g, '')
        if (t.length >= 3) push(t)
      }
    }
  }
  // 触发词权重最高——它们是技能作者写死的调用信号
  for (const t of extractTriggers(meta.description, meta.whenToUse)) {
    const s = t.toLowerCase()
    if (!out.includes(s)) out.unshift(s)
  }
  return out.slice(0, 16)
}

/**
 * 技能目录里的文件数（含 SKILL.md 与引用资源）。
 * 资源库里要显示「这条技能带几个文件」——用户据此判断值不值得点开引用。
 * 只数两层、单目录上限 500，避免为一个大仓库拖住目录扫描。
 */
function countFiles(dir, depth = 2) {
  let n = 0
  let names = []
  try { names = readdirSync(dir) } catch { return 0 }
  for (const name of names) {
    if (name === 'node_modules' || name === '.git') continue
    const full = join(dir, name)
    let st
    try { st = statSync(full) } catch { continue }
    if (st.isFile()) { n += 1; continue }
    if (st.isDirectory() && depth > 0) n += countFiles(full, depth - 1)
  }
  return n
}

function readMetaJson(dir) {
  const p = join(dir, '.huashu-skill-meta.json')
  if (!existsSync(p)) return null
  try {
    return JSON.parse(readFileSync(p, 'utf8'))
  } catch {
    return null
  }
}

/** 扫描本机已装技能。 */
export function scanLocalSkills(root) {
  const base = root || skillsRoot()
  if (!existsSync(base)) return []
  let names = []
  try {
    names = readdirSync(base)
  } catch {
    return []
  }
  const out = []
  for (const name of names) {
    const dir = join(base, name)
    let st
    try { st = statSync(dir) } catch { continue }
    if (!st.isDirectory()) continue
    const skillMd = join(dir, 'SKILL.md')
    if (!existsSync(skillMd)) continue
    let raw = ''
    try { raw = readFileSync(skillMd, 'utf8') } catch { continue }
    const { meta, body } = parseFrontmatter(raw)
    const huashuMeta = readMetaJson(dir)
    const layer = huashuLayer(huashuMeta) || layerOf(name)
    const { category, domain } = categoryOf(name, layer, meta, huashuMeta)
    out.push({
      id: name,
      name: meta.name || name,
      layer,
      category,
      domain: huashuMeta && huashuMeta.repo ? huashuMeta.repo.replace('alchaincyf/', '') : domain,
      summary: (meta.description || String(body).replace(/\s+/g, ' ').trim()).slice(0, 160),
      whenToUse: meta.whenToUse || '',
      keywords: deriveKeywords(meta, body),
      triggers: extractTriggers(meta.description, meta.whenToUse),
      installed: true,
      path: skillMd,
      size: st.size,
      /* [文件数] 资源库里每条技能都标出带几个文件，方便判断引用成本。 */
      files: countFiles(dir),
      repo: huashuMeta ? huashuMeta.repo : null,
      commit: huashuMeta ? huashuMeta.commit : null,
    })
  }
  return out
}

/** 读某个技能的 SKILL.md 全文（去 frontmatter）。 */
export function readSkillBody(id, root) {
  const base = root || skillsRoot()
  const skillMd = join(base, id, 'SKILL.md')
  if (!existsSync(skillMd)) return null
  const raw = readFileSync(skillMd, 'utf8')
  const { meta, body } = parseFrontmatter(raw)
  return {
    id,
    name: meta.name || id,
    description: meta.description || '',
    whenToUse: meta.whenToUse || '',
    body: body.length > 60000 ? body.slice(0, 60000) : body,
    truncated: body.length > 60000,
    size: body.length,
    path: skillMd,
  }
}

/**
 * 把本地已装技能与花叔目录合并（未装的作为「可安装」候选）。
 */
export function buildCatalog(opts = {}) {
  const local = scanLocalSkills(opts.root)
  const installedIds = new Set(local.map((s) => s.id))
  const catalog = local.slice()
  const available = []

  const manifest = opts.manifest
  if (manifest && Array.isArray(manifest.skills)) {
    for (const entry of manifest.skills) {
      if (installedIds.has(entry.name)) continue
      available.push({
        id: entry.name,
        name: entry.name,
        layer: entry.layer === 'persona' ? 'persona' : 'huashu',
        category: entry.category || '花叔技能库',
        domain: entry.repo || '',
        summary: entry.summary || '',
        whenToUse: '',
        keywords: entry.keywords || [],
        installed: false,
        repo: 'alchaincyf/' + (entry.repo || 'huashu-skills'),
        subdir: entry.subdir || null,
        version: entry.version || '',
        path: null,
      })
    }
  }
  return { local, available, all: catalog.concat(available) }
}

/* ── 蒸馏人物的岗位口径 ────────────────────────────────────────────
   本机有一百多个人物视角技能，命名是「人名-岗位-流派-perspective」。
   用户要的是「不自己选人，系统按这句话自动从蒸馏人物里挑」，
   所以这里按业务口径把指令归到岗位族，再从人物技能里选对应岗位的人。

   why 的依据必须能说清：选它是因为「这句话属于质量管理口」，
   不是因为「id 看起来像」。 */
/* 强口径：一句话里出现这些词，业务归属就定了，不再往下比。
   教训：'施工组织设计…并排出月度进度计划' 会被「进度计划」抢成计划管理；
   '投标报价对比…分包便宜' 会被「分包」抢成施工管理；
   '竣工资料缺什么' 会被「竣工」抢成施工管理。
   把最特异的说法提到最前面判，抢词问题就没有了。 */
const STRONG_CAT = [
  { cat: 'tech', zh: '技术管理', re: /施工组织设计|专项施工方案|施工方案|技术方案|危大工程方案|深化设计|图纸会审|技术交底/ },
  /* 安全要先于资料判：「隐患排查台账」的主体是排查，不是台账。 */
  { cat: 'safety', zh: '安全管理', re: /危大工程|隐患排查|安全管控|应急预案|作业许可|HSE|职业健康|安全清单/ },
  { cat: 'docs', zh: '资料归档', re: /竣工资料|归档|组卷|资料目录|内业|竣工图|移交资料/ },
  { cat: 'commercial', zh: '商务管理', re: /投标报价|报价对比|标书|清单计价|结算|索赔|签证|变更估价/ },
  { cat: 'quality', zh: '质量管理', re: /试块|不合格品|检验批|实测实量|通病|创优|样板引路|见证取样/ },
]

const POST_CAT = [
  { cat: 'quality', zh: '质量管理',
    re: /质量|创优|检验批|检验|试验|试块|实测实量|通病|QC|样板|首件|不合格/,
    posts: /quality|ishikawa|crosby|deming|juran|taguchi|shewhart|testing-engineer/ },
  { cat: 'safety', zh: '安全管理',
    re: /安全|职业健康|应急|隐患|危险源|HSE|绿色施工|环保|环境|碳|能耗|排放/,
    posts: /safety-worker|hse-manager|heinrich|reason-|leveson|kletz|hollnagel|rachelcarson|pauloneill/ },
  { cat: 'commercial', zh: '商务管理',
    re: /商务|成本|结算|变更|索赔|签证|合同|计价|清单|标价|报价|投标|创效|法务/,
    posts: /commercial-manager|legal-counsel|inamori|rogerfisher/ },
  { cat: 'finance', zh: '财务资金',
    re: /资金|财务|融资|税务|保函|汇票|核算|关账|预算/,
    posts: /finance-manager|damodaran|warrenbuffett|robertkaplan/ },
  { cat: 'material', zh: '物资设备',
    re: /物资|材料|采购|供应链|分供商|供应商|进场验收|库存|限额领料|机械设备/,
    posts: /procurement-manager|material-worker|ohno|sheffi|kraljic|machine-worker|nakajima/ },
  { cat: 'planning', zh: '计划管理',
    /* 「施工组织设计」里也有「组织」，不能被计划口抢走；先给技术口更强的信号。 */
    re: /工期|进度计划|总进度|四级计划|关键线路|节点控制|进度纠偏|计划编制|策划书|里程碑/,
    posts: /planning-manager|goldratt|gantt|petersenge|elonmusk/ },
  { cat: 'construction', zh: '施工管理',
    re: /施工|生产|劳务|分包|实名制|现场|收尾|竣工|移交|作业面|流水/,
    posts: /production-manager|construction-worker|labor-worker|ballard|gilbreth|gantt|shingo|ford|taylor|samwalton|liliangilbreth/ },
  { cat: 'tech', zh: '技术管理',
    re: /施工组织设计|技术|方案|交底|设计|深化|图纸|会审|测量|复核|BIM|建模|工程量|算量/,
    posts: /chief-engineer|design-manager|installation-engineer|civil-engineer|surveying-engineer|decoration-engineer|maoyisheng|lintongyan|andreu|terzaghi|miles-|carlgauss|eiffel|smeaton|brunel|telford|hadid|rams|scarpa|calatrava|starck|edison|michaelporter/ },
  { cat: 'docs', zh: '资料归档',
    re: /资料|归档|组卷|台账|移交|档案|内业|竣工图|见证记录/,
    posts: /archive-worker|schellenberg|buckland|ranganathan|claudeshannon/ },
  { cat: 'admin', zh: '综合事务',
    re: /综合|办公|行政|党群|后勤|信息化|沟通|协调|征拆/,
    posts: /general-admin|henrifayol|party-secretary|barnard|mortondeutsch|norbertwiener/ },
  { cat: 'pm', zh: '工程管理',
    re: /项目|总承包|履约|统筹|汇报|决策|海外|国际|FIDIC|退税|属地/,
    posts: /(^|-)pm(-|$)|pm-|pm-systematic|project-manager|zhantianyou|haroldkerzner|jeffbezos|jimcollins|sloan|richardbranson|commander/ },
]

/* 岗位英文 → 中文岗位名。命名里的岗位段就这几类，认不出来就原样显示。 */
const POST_ZH = {
  pm: '项目经理',
  'quality-manager': '质量总监',
  'quality-worker': '质量员',
  'quality-director': '质量总监',
  'testing-engineer': '试验工程师',
  'safety-worker': '安全员',
  'hse-manager': '安全总监',
  'commercial-manager': '商务造价经理',
  'finance-manager': '财务资金经理',
  'procurement-manager': '采购物资经理',
  'material-worker': '材料员',
  'machine-worker': '机械员',
  'planning-manager': '计划经理',
  'production-manager': '生产经理',
  'construction-worker': '施工员',
  'labor-worker': '劳务员',
  'standard-worker': '标准员',
  'chief-engineer': '项目总工',
  'design-manager': '设计经理',
  'installation-engineer': '安装工程师',
  'civil-engineer': '土建工程师',
  'surveying-engineer': '测量工程师',
  'decoration-engineer': '装饰工程师',
  'archive-worker': '资料员',
  'general-admin': '综合管理员',
  'party-secretary': '项目书记',
  'demolition-coordinator': '征拆协调',
  'information-engineer': '信息工程师',
  commander: '指挥长',
}

/**
 * 把一个蒸馏人物技能解析成「人名 · 岗位」。
 * 依据是 SKILL.md 的 description：「詹天佑（Jeme Tien Yow）的视角——以真人内核审视pm岗位。」
 * 解析不出来就退回 id 的美化版——不编人名。
 */
export function personaLabel(skill) {
  const summary = String((skill && (skill.summary || skill.description)) || '')
  const id = String((skill && skill.id) || '')
  let person = ''
  const m = /^([^（(，,。]{2,16})[（(]/.exec(summary)
  if (m) person = m[1].trim()
  let post = ''
  const p = /审视\s*([A-Za-z][A-Za-z-]*)\s*岗位/.exec(summary)
  if (p) post = POST_ZH[p[1].toLowerCase()] || p[1]
  if (!post && id) {
    const seg = id.replace(/-perspective$/, '').split('-')
    for (let i = seg.length - 1; i >= 0; i--) {
      const two = [seg[i - 1], seg[i]].filter(Boolean).join('-')
      if (POST_ZH[two]) { post = POST_ZH[two]; break }
      if (POST_ZH[seg[i]]) { post = POST_ZH[seg[i]]; break }
    }
  }
  if (person && post) return person + ' · ' + post
  if (person) return person
  return post || id
}

/* 命名里的岗位段。只有认得出岗位的才算「工程岗位人物」——
   秋叶是表达顾问、孙宇晨是营销视角，它们不是工地上的岗位，
   混进来选人等于胡说，必须挡在门外。 */
const POST_SEGMENTS = Object.keys(POST_ZH).sort((a, b) => b.length - a.length)

/**
 * 从人物技能 id 里认出岗位段；认不出返回 ''。
 * id 形如 maoyisheng-chief-engineer-systematic-perspective / zhantianyou-pm-perspective。
 */
export function postOfSkill(skill) {
  const id = String((skill && skill.id) || '').replace(/-perspective$/, '')
  for (const seg of POST_SEGMENTS) {
    /* 整段匹配：前后必须是 - 或边界，避免 pm 命中 pm-systematic 以外的杂串。 */
    if (new RegExp('(^|-)' + seg.replace(/[-]/g, '\\-') + '(-|$)').test(id)) return seg
  }
  return ''
}

/** 这句话属于哪个业务口径；认不出返回 null。 */
export function categoryOfInstruction(text) {
  const q = String(text || '')
  for (const c of STRONG_CAT) if (c.re.test(q)) return c
  for (const c of POST_CAT) if (c.re.test(q)) return c
  return null
}

/**
 * 自动挑蒸馏人物：按业务口径 → 该岗位族的人物技能 → 体系管控派优先。
 *
 * 用户原话：「不设置口径，自动从技能库和蒸馏人员中选择人员。」
 * 所以这里不问用户要谁，而是从一百多个人物技能里按这句话自己挑。
 * 挑 2 个：一个主责岗位，一个相邻岗位（跨专业才有第二个人）。
 *
 * @param {string} instruction 用户原话
 * @param {Array} catalog 全量技能目录
 * @param {{limit?:number, exclude?:string[]}} opts
 * @returns {{personas:Array, category:object|null, why:string}}
 */
export function pickPersonas(instruction, catalog, opts = {}) {
  const limit = Math.max(1, Math.min(3, Number(opts.limit) || 2))
  const exclude = new Set(opts.exclude || [])
  const all = Array.isArray(catalog) ? catalog : []

  /* ① 只留「工程岗位人物」：id 里必须认得出岗位段。
     秋叶（表达）、孙宇晨（营销）、张小龙（产品）这些是思维顾问，不是工地岗位，
     混进来选人等于胡说——所以先按岗位段筛掉。 */
  const pool = all
    .filter((s) => s && s.layer === 'persona' && s.installed !== false && !exclude.has(s.id))
    .map((s) => ({ skill: s, post: postOfSkill(s) }))
    .filter((x) => x.post)

  const cat = categoryOfInstruction(instruction)
  if (!pool.length) return { personas: [], category: null, why: '本机没有可用的工程岗位人物技能' }

  /* ② 按口径挑同岗位族的人；口径没认出来或该族没人，就退回项目经理族——
     工程任务总有一个项目经理能接，不会没人。 */
  /* 口径可能来自 STRONG_CAT（只有 cat/zh，没有 posts），岗位族一律回 POST_CAT 取。 */
  const fam = cat ? (POST_CAT.find((x) => x.cat === cat.cat) || null) : null
  const inCat = (cat && fam && fam.posts) ? pool.filter((x) => fam.posts.test(String(x.skill.id || ''))) : []
  const pmPool = pool.filter((x) => ['pm', 'commander'].indexOf(x.post) >= 0)
  const candidates = inCat.length ? inCat : pmPool.length ? pmPool : pool

  /* ③ 同族内排序：体系管控派优先（项目定稿用 -systematic-），
     同派再看岗位是否就是这句话的主责岗位，最后按 id 稳定排序。 */
  const rank = (x) => {
    const id = String(x.skill.id || '')
    let r = 0
    if (/-systematic-/.test(id)) r += 0
    else if (/-perspective$/.test(id)) r += 1
    else r += 2
    if (/-pioneer-|-lean-/.test(id)) r += 1
    return r
  }
  /* 去重：高德拉特可能有 -systematic- 和普通两版，同一个人只要一个视角，
     否则「人员」里会出现两行写着同一个名字。 */
  const seenPerson = new Set()
  const chosen = []
  for (const x of candidates.slice().sort((a, b) => rank(a) - rank(b) || String(a.skill.id).localeCompare(String(b.skill.id)))) {
    const label = personaLabel(x.skill)
    const person = String(label).split(' · ')[0]
    if (seenPerson.has(person)) continue
    seenPerson.add(person)
    chosen.push(x)
    if (chosen.length >= limit) break
  }

  const personas = chosen.map((x) => ({
    id: x.skill.id,
    name: x.skill.name || x.skill.id,
    label: personaLabel(x.skill),
    post: POST_ZH[x.post] || x.post,
    postKey: x.post,
    layer: x.skill.layer,
    category: x.skill.category,
    why: cat && inCat.length
      ? '这句话属于「' + cat.zh + '」，选该口的 ' + (POST_ZH[x.post] || x.post) + ' 视角'
      : '没有更贴的岗位族，用项目经理视角兜底',
  }))

  return {
    personas,
    category: cat ? { id: cat.cat, zh: cat.zh } : null,
    why: personas.length
      ? (cat && inCat.length
          ? '按「' + cat.zh + '」自动选了 ' + personas.map((p) => p.label).join('、')
          : '未识别明确口径，按项目经理视角兜底：' + personas.map((p) => p.label).join('、'))
      : '这句话没匹配到合适的人物岗位，按业务分类自己判断',
  }
}

/** 按关键词打分。query 是用户原话，用于整串匹配触发词。 */
function scoreSkill(skill, terms, query, concepts) {
  const hay = [
    skill.name, skill.summary, skill.whenToUse, skill.category, skill.domain,
    (skill.keywords || []).join(' '),
  ].join(' ').toLowerCase()
  let score = 0
  const hits = []
  for (const t of terms) {
    if (!hay.includes(t)) continue
    hits.push(t)
    score += t.length >= 4 ? 6 : t.length >= 3 ? 4 : t.length === 2 ? 3 : 2
    if ((skill.keywords || []).some((k) => k.toLowerCase() === t)) score += 3
    if (skill.name.toLowerCase().includes(t)) score += 4
  }
  // 触发词命中权重最高：技能作者写死的调用信号（如「用秋叶的视角」）。
  // 必须拿用户原话去匹配——n-gram 切不出这种整串。
  const q = String(query || '').toLowerCase()
  if (q) {
    for (const tr of skill.triggers || []) {
      const t = String(tr).toLowerCase()
      if (t.length >= 2 && q.includes(t)) {
        hits.push(tr)
        score += 12
        break
      }
    }
  }
  // 概念桥：指令激活的概念 × 技能正文命中的词干。
  // 这是让英文口径的 DDC 技能能被中文指令选中的关键一步。
  // kind 加权：用户要的是「做什么」（工程量/投标/算量），不是「针对什么」
  //（塔吊/机电/图纸）。同时激活动作与对象时，动作权重上浮、对象权重下沉。
  const hasTask = (concepts || []).some((c) => c.kind === 'task')
  const conceptHits = []
  for (const c of concepts || []) {
    let s = scoreConcept(hay, c)
    if (s > 0 && hasTask) s = Math.round(s * (c.kind === 'task' ? 1.25 : 0.8))
    if (s > 0) {
      score += s
      conceptHits.push(c.id)
    }
  }
  return { score, hits: [...new Set(hits)], concepts: conceptHits }
}

/**
 * 把一句中文指令切成可检索的词：
 *   - ASCII 词直接按空格切
 *   - 中文串按 2–4 字滑窗切 n-gram（中文没有空格，整句匹配必然落空）
 */
export function tokenize(query) {
  const q = String(query || '').toLowerCase()
  const terms = []
  const seen = new Set()
  const push = (t) => {
    if (!t || seen.has(t)) return
    seen.add(t)
    terms.push(t)
  }
  // ASCII 词
  for (const w of q.split(/[^a-z0-9_-]+/)) {
    if (w.length >= 2) push(w)
  }
  // 中文 n-gram
  const cjkRuns = q.match(/[一-龥]+/g) || []
  for (const run of cjkRuns) {
    if (run.length === 1) { push(run); continue }
    if (run.length === 2) { push(run); continue }
    for (let n = 4; n >= 2; n--) {
      for (let i = 0; i + n <= run.length; i++) push(run.slice(i, i + n))
    }
  }
  return terms
}

/**
 * 技能路由：给一句指令，返回最该用的技能。
 * 规则完全由指令文本决定（项目上下文不参与打分），保证可复现。
 */
export function routeSkills(instruction, opts = {}) {
  const q = String(instruction || '').trim()
  const catalog = opts.catalog || buildCatalog(opts).all
  const terms = tokenize(q)
  const concepts = activeConcepts(q)
  const scored = []
  for (const skill of catalog) {
    if (skill.installed === false && !opts.includeUnavailable) continue
    const { score, hits, concepts: conceptHits } = scoreSkill(skill, terms, q, concepts)
    if (score > 0) scored.push({ skill, score, hits, concepts: conceptHits })
  }
  // 学习权重：关键词命中是主判据，历史战绩只在「都命中」时决定谁先谁后。
  // opts.learning === false 可关掉（治理脚本、测试要可复现的输出）。
  const learn = opts.learning === false ? null : (opts.learning || loadLearning())
  const learnTerms = learn ? termsOf(q) : []
  const ranked = scored.map((r) => {
    if (!learn) return r
    const w = learnWeight(learn, 'skill', r.skill.id, learnTerms)
    return {
      ...r,
      baseScore: r.score,
      score: r.score * w.mult,
      weight: Number(w.mult.toFixed(3)),
      samples: w.tries,
      successRate: Number(w.rate.toFixed(3)),
    }
  })
  ranked.sort((a, b) => b.score - a.score || a.skill.id.localeCompare(b.skill.id))
  const top = ranked.slice(0, Number(opts.limit) || 6)
  const total = scored.length
  const best = top[0]

  /* 自动选人：一句话 → 业务口径 → 蒸馏人物。用户不再自己挑口径与人员。
     必须在 dispatch 之前算好——dispatch.persona 兜底要用 auto.personas；
     放后面会 TDZ（Cannot access 'auto' before initialization）。
     [第四轮·P0-1] opts.exclude 是用户在回执条上 × 掉的人物 id，透传给
     pickPersonas 让它换人——否则剔除只是删了另一份数据，重选结果不变。 */
  const auto = pickPersonas(q, catalog, { limit: 2, exclude: opts.exclude })

  // 调度计划：把候选拆成「人物视角 / 主技能 / 辅助技能」并给出执行顺序。
  // 人物视角优先——加载后以第一人称回应，再执行主技能；这样一句话既能调用
  // 全部技能，也能调用人物视角，而不会只给一个扁平的候选列表。
  const personaItems = top.filter((r) => r.skill.layer === 'persona')
  const normalItems = top.filter((r) => r.skill.layer !== 'persona')
  const order = [
    ...personaItems.slice(0, 1).map((r) => r.skill.id),
    ...normalItems.slice(0, 2).map((r) => r.skill.id),
    ...normalItems.slice(2, 5).map((r) => r.skill.id),
  ]
  const dispatch = {
    /* 路由没命中人物技能时，用自动选人的结果兜底——保证「人员」这一栏永远有人，
       而不是因为关键词没命中就空着。 */
    persona: (personaItems.length
      ? personaItems.slice(0, 2).map((r) => r.skill.id)
      : auto.personas.map((p) => p.id)),
    primary: normalItems.slice(0, 2).map((r) => r.skill.id),
    supporting: normalItems.slice(2, 5).map((r) => r.skill.id),
    order,
  }

  return {
    instruction: q,
    total,
    confidence: best ? Math.min(1, best.score / 30) : 0,
    personas: auto.personas,
    personaCategory: auto.category,
    personaWhy: auto.why,
    concepts: concepts.map((c) => c.id),
    dispatch,
    items: top.map((r) => ({
      id: r.skill.id,
      name: r.skill.name,
      layer: r.skill.layer,
      category: r.skill.category,
      domain: r.skill.domain,
      summary: r.skill.summary,
      installed: r.skill.installed !== false,
      score: r.score,
      hits: r.hits.slice(0, 8),
      concepts: r.concepts,
      // 三个「凭什么」字段：面板必须能显示理由，不许只说「智能匹配」。
      weight: r.weight === undefined ? 1 : r.weight,
      samples: r.samples || 0,
      successRate: r.successRate === undefined ? 0.5 : r.successRate,
      why: learn ? pickReason(learn, 'skill', r.skill.id, r.hits) : (r.hits.slice(0, 3).join('、') || '无命中'),
    })),
    note: best
      ? '调度计划：' + (dispatch.persona.length
        ? '先加载人物视角 ' + dispatch.persona[0] + ' 以第一人称回应，再 ' : '') +
        '按顺序用 ' + dispatch.primary.concat(dispatch.supporting).join('、') +
        '；需要完整做法再查 eng_skill_detail。'
      : '没有命中任何技能关键词，考虑用 eng_kb_search 查历史沉淀，或换更具体的说法。',
  }
}

/** 目录统计。 */
export function catalogStats(catalog) {
  const byLayer = {}
  const byCategory = {}
  for (const s of catalog.all) {
    byLayer[s.layer] = (byLayer[s.layer] || 0) + 1
    byCategory[s.category] = (byCategory[s.category] || 0) + 1
  }
  return {
    installed: catalog.local.length,
    available: catalog.available.length,
    total: catalog.all.length,
    byLayer,
    byCategory,
  }
}
