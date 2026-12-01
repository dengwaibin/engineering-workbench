/**
 * scripts/check-client.cjs —— 面板静态体检。
 *
 * 面板是浏览器端模块，跑一次要开浏览器；这里把最容易出的三类错在构建期抓出来：
 *   1. 引用了不存在的常量（删了 TAB_LIST 却还有引用 → 运行时 ReferenceError，面板整页白屏）
 *   2. i18n key 缺失（zh/en 少一个 → 界面显示空白或 undefined）
 *   3. useState / useCallback 声明了但没用，或用了但没声明
 *
 * 用法：node scripts/check-client.cjs
 */
const fs = require('fs')
const path = require('path')

const root = path.join(__dirname, '..')
const src = fs.readFileSync(path.join(root, 'client.js'), 'utf8')
const problems = []

/* ------------------------------------------------------------------ */
/* 0. 剥掉字符串与注释                                                */
/*    技能目录里全是英文摘要（"BIM"、"QTO"），不剥掉就会当成标识符误报。 */
/* ------------------------------------------------------------------ */
function stripLiterals(text) {
  let out = ''
  let i = 0
  const n = text.length
  while (i < n) {
    const c = text[i]
    const c2 = text[i + 1]
    if (c === '/' && c2 === '/') {
      while (i < n && text[i] !== '\n') { out += ' '; i++ }
      continue
    }
    if (c === '/' && c2 === '*') {
      out += '  '; i += 2
      while (i < n && !(text[i] === '*' && text[i + 1] === '/')) {
        out += text[i] === '\n' ? '\n' : ' '
        i++
      }
      out += '  '; i += 2
      continue
    }
    if (c === "'" || c === '"' || c === '`') {
      const quote = c
      out += ' '; i++
      while (i < n) {
        if (text[i] === '\\') { out += '  '; i += 2; continue }
        if (text[i] === quote) { out += ' '; i++; break }
        out += text[i] === '\n' ? '\n' : ' '
        i++
      }
      continue
    }
    out += c
    i++
  }
  return out
}

const code = stripLiterals(src)

/* ------------------------------------------------------------------ */
/* 1. 常量引用：找出所有大写开头的标识符，检查是否有定义              */
/* ------------------------------------------------------------------ */
const definedConsts = new Set()
const constRe = /^\s*(?:const|let|var)\s+([A-Z][A-Za-z0-9_]*)\s*=/gm
let m
while ((m = constRe.exec(code))) definedConsts.add(m[1])

// 局部变量：解构 / 参数 / 回调参数里的短名不做穷举，只查我们关心的几个顶层常量
const KNOWN_BUILTINS = new Set([
  'Object', 'Array', 'String', 'Number', 'Boolean', 'Math', 'JSON', 'Date',
  'Promise', 'Map', 'Set', 'React', 'window', 'document', 'console',
  'Blob', 'URL', 'Error', 'TypeError', 'AbortController', 'fetch',
])

const usedIdents = new Map()
const useRe = /(?<![.\w$])([A-Z][A-Za-z0-9_]{2,})\s*(?:\(|\[|\.|,|\)|;|\?|:)/g
while ((m = useRe.exec(code))) {
  const name = m[1]
  if (KNOWN_BUILTINS.has(name)) continue
  if (!usedIdents.has(name)) usedIdents.set(name, m.index)
}

// 找出源码里所有真实定义点（含 import / function / class）
const defRe = /(?:^|\s)(?:import\s[^;]*?from\s*['"][^'"]+['"]|import\s*\{([^}]*)\}|function\s+([A-Za-z0-9_]+)|class\s+([A-Za-z0-9_]+)|const\s+([A-Za-z0-9_]+)|let\s+([A-Za-z0-9_]+)|var\s+([A-Za-z0-9_]+))/g
const allDefs = new Set()
while ((m = defRe.exec(code))) {
  const groups = m.slice(1).filter(Boolean)
  for (const g of groups) {
    for (const part of g.split(',')) {
      const name = part.trim().replace(/^.*\s+as\s+/, '')
      if (/^[A-Za-z_$][A-Za-z0-9_$]*$/.test(name)) allDefs.add(name)
    }
  }
}
// import 的具名成员
const importNamedRe = /import\s*\{([^}]*)\}\s*from/g
while ((m = importNamedRe.exec(code))) {
  for (const part of m[1].split(',')) {
    const name = part.trim().split(/\s+as\s+/).pop()
    if (name) allDefs.add(name)
  }
}

for (const [name, idx] of usedIdents) {
  if (allDefs.has(name) || definedConsts.has(name)) continue
  const line = code.slice(0, idx).split('\n').length
  problems.push(`未定义的大写标识符 ${name}（第 ${line} 行附近）`)
}

/* ------------------------------------------------------------------ */
/* 2. i18n key 完整性：TEXT.zh 与 TEXT.en 的 key 必须一一对应          */
/* ------------------------------------------------------------------ */
const textStart = src.indexOf('const TEXT')
const textEnd = src.indexOf('\n};', textStart)
const textBlock = src.slice(textStart, textEnd)

/* TEXT 块的语言层缩进不固定（在不同封装层里可能是 2/4/6 空格），
   这里先量出 zh / en 两个语言块的起止，再按各自内部键的缩进收集。 */
function langBlock(lang) {
  const re = new RegExp('^(\\s*)' + lang + ':\\s*\\{', 'm')
  const hit = re.exec(textBlock)
  if (!hit) return null
  const indent = hit[1].length
  const start = hit.index + hit[0].length
  // 到同缩进的下一个语言块为止
  const rest = textBlock.slice(start)
  const nextRe = new RegExp('^\\s{' + indent + '}\\s*\\}', 'm')
  const next = nextRe.exec(rest)
  return { body: next ? rest.slice(0, next.index) : rest, indent }
}

function collectKeys(lang) {
  const blk = langBlock(lang)
  if (!blk) return null
  const keys = new Set()
  const keyRe = new RegExp('^\\s{' + (blk.indent + 2) + '}([A-Za-z0-9_]+)\\s*:', 'gm')
  let mm
  while ((mm = keyRe.exec(blk.body))) keys.add(mm[1])
  return keys
}

const zhKeys = collectKeys('zh')
const enKeys = collectKeys('en')
if (!zhKeys || !enKeys) {
  problems.push('TEXT 里找不到 zh / en 语言块')
} else {
  for (const k of zhKeys) if (!enKeys.has(k)) problems.push(`i18n 缺英文：${k}`)
  for (const k of enKeys) if (!zhKeys.has(k)) problems.push(`i18n 缺中文：${k}`)
}

/* ------------------------------------------------------------------ */
/* 3. useState / useCallback 声明-使用一致性                          */
/* ------------------------------------------------------------------ */
const declaredHooks = new Set()
const hookRe = /const\s*\[\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\]\s*=\s*useState/g
while ((m = hookRe.exec(src))) {
  declaredHooks.add(m[1])
  declaredHooks.add(m[2])
}
const cbRe = /const\s+([A-Za-z0-9_]+)\s*=\s*useCallback/g
while ((m = cbRe.exec(src))) declaredHooks.add(m[1])

// 查找 useEffect / useMemo / 其他 hook 的具名声明
const memoRe = /const\s+([A-Za-z0-9_]+)\s*=\s*(?:useMemo|useRef|useEffect)/g
while ((m = memoRe.exec(src))) declaredHooks.add(m[1])

// 只出现一次 = 只有声明没有使用 → 死代码
for (const name of declaredHooks) {
  const hits = (src.match(new RegExp('\\b' + name + '\\b', 'g')) || []).length
  if (hits <= 1) problems.push(`声明后未使用：${name}（死代码）`)
}

/* ------------------------------------------------------------------ */
/* 4. 关键结构存在性                                                   */
/* ------------------------------------------------------------------ */
const REQUIRED = [
  ['SIDE_TABS', '侧边抽屉六个页签定义'],
  ['renderStepFlow', '竖向步骤流渲染'],
  ['archiveReadyRun', '归档主按钮处理'],
  ['saveWorkflow', '沉淀为工作流'],
  ['loadWorkflows', '工作流列表加载'],
  ['scanEvolve', '进化 triage 加载'],
  ['scanUsage', '使用率体检加载'],
  ['skillUsage', '使用率 API 常量'],
  ['wfSave', '工作流 API 常量'],
  ['dispatchArchive', '归档 API 常量'],
]
for (const [name, desc] of REQUIRED) {
  if (!new RegExp('\\b' + name + '\\b').test(src)) {
    problems.push(`缺少 ${name}（${desc}）`)
  }
}

// 抽屉六段都要有渲染分支
for (const seg of ['skills', 'kb', 'huashu', 'workflow', 'evolve', 'usage']) {
  if (!new RegExp("sideTab\\s*===\\s*'" + seg + "'").test(src)) {
    problems.push(`抽屉缺 ${seg} 段的渲染分支`)
  }
}

// TAB_LIST 应该已被删除（砍成一屏）
if (/\bTAB_LIST\b/.test(src)) {
  problems.push('TAB_LIST 还在源码里：四页签砍成一屏后应删除该常量与全部引用')
}

/* ------------------------------------------------------------------ */
if (problems.length) {
  console.log('面板静态体检：发现 ' + problems.length + ' 个问题')
  problems.forEach((p) => console.log('  ✗ ' + p))
  process.exit(1)
}
console.log('面板静态体检通过：常量引用、i18n 键、抽屉六段、步骤流与归档链路齐全')
