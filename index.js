/**
 * Host half of the engineering workbench bundle.
 *
 * 除了保留原有两行 Loader 配置（preset-engineering / engineering-workbench），
 * 这里还注册一组「工程软件桥接」工具，让 Agent 真的能操作工程软件与开源生态：
 *
 *   eng_software_capabilities —— 本机装了哪些工程软件、能用哪些开源库
 *   eng_find_asset            —— 检索品茗节点详图（DWG）、技术交底模板（RTF）、筑业归档目录
 *   eng_cad_draw              —— 用 ezdxf 直接生成 DXF 图纸（稳定，不依赖 AutoCAD）
 *   eng_cad_measure           —— DXF 精确测量：图层、线长、闭合面积、边界框
 *   eng_bim_read              —— 用 ifcopenshell 读 IFC：构件统计、楼层、房间面积
 *   eng_archive_dirs          —— 按筑业归档目录真实创建项目资料目录树
 *   eng_template_to_docx      —— 把品茗 RTF 交底模板转成可编辑 docx
 *   eng_cad_to_model          —— 读 CAD 图纸自动重建 3D（GLB+STL+离线 viewer+report）
 *
 * 设计原则：闭源软件（品茗/筑业）没有公开 API，只复用它们已安装的内容资产；
 * 真正的计算与产出走 GitHub 开源生态（ifcopenshell / ezdxf / shapely / networkx）。
 */
import { spawn } from 'node:child_process'
import { readFile, writeFile, rm, stat } from 'node:fs/promises'
import { existsSync, readFileSync } from 'node:fs'
import { tmpdir, homedir } from 'node:os'
import { join, dirname, isAbsolute, resolve as pathResolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { randomBytes } from 'node:crypto'
import {
  buildCatalog, catalogStats, readSkillBody, routeSkills, skillsRoot,
} from './lib/skills.js'
import {
  appendKb, kbStats, listKb, readKb, searchKb, writeKb,
} from './lib/kb.js'
import {
  installHuashuSkills, recommendSkills, skillDirStats,
} from './lib/huashu-installer.js'
import { makeRoutes } from './lib/routes.js'
import {
  createRun, getRun, listRuns, updateStep, archiveRun, evolveTriage,
  saveWorkflow, listWorkflows, getWorkflow, deleteWorkflow, createRunFromWorkflow,
  recordSkillUsage, skillUsageStats,
} from './lib/dispatch.js'
import { findTemplate, loadLearning, learningReport, resetLearning } from './lib/learning.js'

const TIMEOUT_MS = 180000

/** 就地标准化参数简写（与 dsh-tools 的 defineTool 同形，但自带 required 提升）。 */
function tool(def) {
  return {
    ...def,
    parameters: normalizeParams(def.parameters),
    output: def.output ? { ...def.output, schema: normalizeSchema(def.output.schema) } : def.output,
  }
}

function normalizeParams(params) {
  if (!params) return { type: 'object', properties: {} }
  if (params.type === 'object' && params.properties) return normalizeSchema(params)
  return normalizeSchema({ type: 'object', properties: params })
}

function normalizeSchema(schema) {
  if (Array.isArray(schema)) return schema.map(normalizeSchema)
  if (!schema || typeof schema !== 'object') return schema
  const out = { ...schema }
  if (out.type === 'object' && out.properties && typeof out.properties === 'object') {
    const props = {}
    const required = Array.isArray(out.required) ? [...out.required] : []
    for (const [key, val] of Object.entries(out.properties)) {
      const child = normalizeSchema(val)
      if (child && typeof child === 'object') {
        if (child.required === true) { delete child.required; if (!required.includes(key)) required.push(key) }
        else if (child.required === false) { delete child.required }
      }
      props[key] = child
    }
    out.properties = props
    out.required = required
  }
  if (out.items) out.items = normalizeSchema(out.items)
  return out
}

function bridgeScript() {
  if (process.env.BRIDGE_SCRIPT && existsSync(process.env.BRIDGE_SCRIPT)) return process.env.BRIDGE_SCRIPT
  return join(dirname(fileURLToPath(import.meta.url)), 'python', 'software_bridge.py')
}

function pythonExe() {
  return process.env.BRIDGE_PYTHON || process.env.DSH_PYTHON || 'python'
}

/** 调 Python 桥接内核；返回它的 JSON 结果。 */
function callBridge(request, signal) {
  return new Promise((resolve) => {
    const script = bridgeScript()
    if (!existsSync(script)) {
      resolve({ ok: false, error: '找不到桥接内核：' + script })
      return
    }
    const reqPath = join(tmpdir(), 'br_' + randomBytes(6).toString('hex') + '.json')
    writeFile(reqPath, JSON.stringify(request), 'utf8').then(() => {
      const proc = spawn(pythonExe(), [script, reqPath], { windowsHide: true })
      let out = ''
      let err = ''
      let settled = false
      const finish = (payload) => {
        if (settled) return
        settled = true
        rm(reqPath, { force: true }).catch(() => {})
        resolve(payload)
      }
      proc.stdout.on('data', (c) => { out += String(c) })
      proc.stderr.on('data', (c) => { err += String(c) })
      proc.on('error', (e) => finish({ ok: false, error: '无法启动 Python：' + String(e && e.message || e) }))
      proc.on('close', () => {
        const line = out.trim().split(/\r?\n/).filter(Boolean).pop() || ''
        try { finish(JSON.parse(line)) }
        catch { finish({ ok: false, error: '内核返回无法解析：' + (out || err || '(空)').slice(-600) }) }
      })
      const timer = setTimeout(() => {
        try { proc.kill() } catch {}
        finish({ ok: false, error: '桥接执行超时（' + Math.round(TIMEOUT_MS / 1000) + 's）' })
      }, TIMEOUT_MS)
      timer.unref?.()
      if (signal) {
        const onAbort = () => { try { proc.kill() } catch {}; finish({ ok: false, error: '已取消' }) }
        if (signal.aborted) onAbort()
        else signal.addEventListener('abort', onAbort, { once: true })
      }
    }).catch((e) => resolve({ ok: false, error: '写请求失败：' + String(e && e.message || e) }))
  })
}

async function mustExist(p, label) {
  const abs = isAbsolute(p) ? p : pathResolve(process.cwd(), p)
  try {
    const st = await stat(abs)
    if (!st.isFile()) throw new Error('不是文件')
    return abs
  } catch {
    throw new Error((label || '文件') + '不存在或不可读：' + abs)
  }
}

// ---------------------------------------------------------------- 工具

const capabilities = tool({
  name: 'eng_software_capabilities',
  description:
    '查本机装了哪些工程软件、能用哪些开源能力：品茗（节点详图 DWG / 技术交底 RTF 数量）、' +
    '筑业（归档目录模板）、AutoCAD，以及 ifcopenshell / ezdxf / shapely / networkx 是否就绪。' +
    '动手前先跑一次，避免基于猜测调用不存在的软件。',
  parameters: {},
  output: {
    schema: { type: 'object', properties: { text: { type: 'string', required: true } }, additionalProperties: false },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args, exec) {
    const r = await callBridge({ op: 'capabilities' }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    const lines = []
    lines.push('【闭源商业软件（无 API，只复用内容资产）】')
    lines.push('品茗：' + (d.pinming.root || '未安装'))
    if (d.pinming.root) {
      lines.push('  节点详图 DWG：' + d.pinming.dwg_details + ' 张')
      lines.push('  技术交底模板 RTF：' + d.pinming.rtf_templates + ' 套')
      lines.push('  详图分类：' + d.pinming.detail_categories.join('、'))
    }
    lines.push('筑业：' + (d.zhuye.root || '未安装'))
    if (d.zhuye.root) {
      lines.push('  归档目录模板：' + d.zhuye.names.join('、') + '（共 ' + d.zhuye.archive_templates + ' 套）')
    }
    lines.push('')
    lines.push('【开源工程生态（GitHub，纯 Python，可直接计算）】')
    Object.entries(d.opensource).forEach(([k, v]) => lines.push('  ' + k + '：' + (v ? '✓ 可用' : '✗ 未安装')))
    lines.push('')
    lines.push('【AutoCAD】' + (d.autocad.exe || '未找到'))
    lines.push('  ' + d.autocad.note)
    lines.push('')
    d.notes.forEach((n) => lines.push('· ' + n))
    return { text: lines.join('\n') }
  },
})

const findAsset = tool({
  name: 'eng_find_asset',
  description:
    '检索已装工程软件里的真实内容资产：品茗节点详图（DWG，可直接插入图纸）、' +
    '品茗技术交底模板（RTF，可转 docx 进方案）、筑业工程资料归档目录。' +
    '按关键词返回文件绝对路径，供后续插入、转换或建目录。',
  parameters: {
    kind: { type: 'string', description: '资产类型：detail（DWG 节点详图）/ template（RTF 交底模板）/ archive（归档目录）', required: true },
    query: { type: 'string', description: '关键词，如「脚手架」「临边防护」「模板」，留空则列出全部' },
    limit: { type: 'number', description: '返回条数，默认 20' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args, exec) {
    const r = await callBridge({
      op: 'search',
      kind: String(args.kind || ''),
      query: String(args.query || ''),
      limit: Number(args.limit) || 20,
    }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    if (!d.total) throw new Error('这套软件库里没有可检索的资产：' + d.label)
    const lines = [d.label + '：共 ' + d.total + ' 项，返回 ' + d.returned + ' 项']
    d.items.forEach((it, i) => {
      lines.push((i + 1) + '. ' + (it.category ? '[' + it.category + '] ' : '') + it.name)
      lines.push('   ' + it.path)
    })
    if (!d.items.length) lines.push('（没有匹配项，换个关键词试试）')
    return { text: lines.join('\n'), items: d.items }
  },
})

const cadDraw = tool({
  name: 'eng_cad_draw',
  description:
    '用开源 ezdxf 直接生成真实的 DXF 图纸文件（AutoCAD 可打开），带 A3 图框、图层和中文字体。' +
    '不依赖 AutoCAD 运行，稳定可重复。用于出布置图、示意图、节点图、标注图。',
  parameters: {
    out: { type: 'string', description: '输出 DXF 绝对路径', required: true },
    title: { type: 'string', description: '图框标题' },
    entities: { type: 'array', items: { type: 'object' }, description: '图元数组，见下：line/lwpolyline/text/circle/dim_linear', required: true },
    layers: { type: 'object', description: '图层名→颜色号，如 {"图形":3,"标注":4}；省略用默认四层' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        path: { type: 'string', required: true },
        entities: { type: 'number', required: true },
        text: { type: 'string', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 120000,
  isConcurrencySafe: () => false,
  async execute(args, exec) {
    if (!Array.isArray(args.entities) || !args.entities.length) throw new Error('entities 不能为空')
    const out = isAbsolute(args.out) ? args.out : pathResolve(process.cwd(), args.out)
    const r = await callBridge({
      op: 'dxf_draw', out, title: String(args.title || ''), entities: args.entities,
      layers: args.layers || undefined,
    }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    return {
      path: d.path,
      entities: d.entities,
      text: '已生成图纸：' + d.path + '\n图元 ' + d.entities + ' 个，图层：' + d.layers.join('、') +
            '\n文件大小 ' + (d.size / 1024).toFixed(1) + ' KB（AutoCAD 可直接打开）',
    }
  },
})

const cadMeasure = tool({
  name: 'eng_cad_measure',
  description:
    'DXF 精确测量：图层清单、各图层线长、闭合区域面积、图形边界框。' +
    '数值 100% 来自 DXF 原始坐标，不是视觉估算——可直接用于算量与核对。',
  parameters: {
    path: { type: 'string', description: 'DXF 文件路径', required: true },
  },
  output: {
    schema: {
      type: 'object',
      properties: { text: { type: 'string', required: true }, data: { type: 'object' } },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 90000,
  isConcurrencySafe: () => true,
  async execute(args, exec) {
    const p = await mustExist(String(args.path || ''), 'DXF 文件')
    const r = await callBridge({ op: 'dxf_measure', path: p }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    const lines = [
      '文件：' + d.file,
      '单位：' + d.units + '｜实体 ' + d.entity_count + ' 个｜图层 ' + d.layers.length + ' 个',
      '图层明细：' + Object.entries(d.layer_counts).map(([k, v]) => k + '=' + v).join('，'),
      '图层线长：' + (Object.keys(d.layer_lengths).length
        ? Object.entries(d.layer_lengths).map(([k, v]) => k + '=' + v).join('，') : '（无直线段）'),
    ]
    if (d.closed_areas && d.closed_areas.length) {
      lines.push('闭合区域 ' + d.closed_areas.length + ' 处，总面积 ' + d.total_area)
      d.closed_areas.slice(0, 10).forEach((a, i) => lines.push('  ' + (i + 1) + ') ' + a.layer + '：' + a.area))
    }
    if (d.extents) {
      lines.push('图形范围：' + d.extents.width + ' × ' + d.extents.height +
                 '（' + d.extents.min.join(',') + ' → ' + d.extents.max.join(',') + '）')
    }
    lines.push('※ ' + d.note)
    return { text: lines.join('\n'), data: d }
  },
})

const bimRead = tool({
  name: 'eng_bim_read',
  description:
    '用 ifcopenshell（OpenBIM 行业标准库）读取 IFC 模型：构件类型统计、楼层与标高、房间面积。' +
    '用于 BIM 模型校核、构件清点、楼层信息核对。',
  parameters: {
    path: { type: 'string', description: 'IFC 文件路径', required: true },
    ifc_type: { type: 'string', description: '只看某一类构件，如 IfcWall；省略则给总览' },
    limit: { type: 'number', description: '构件明细条数上限，默认 100' },
  },
  output: {
    schema: {
      type: 'object',
      properties: { text: { type: 'string', required: true }, data: { type: 'object' } },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 120000,
  isConcurrencySafe: () => true,
  async execute(args, exec) {
    const p = await mustExist(String(args.path || ''), 'IFC 文件')
    const ifcType = String(args.ifc_type || '')
    if (ifcType) {
      const r = await callBridge({ op: 'bim_elements', path: p, ifc_type: ifcType, limit: Number(args.limit) || 100 }, exec.signal)
      if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
      const d = r.data
      const lines = ['文件：' + d.file, '类型：' + d.ifc_type + '，返回 ' + d.returned + ' 个构件']
      d.elements.slice(0, 40).forEach((e, i) => {
        lines.push((i + 1) + '. ' + (e.name || '(无名)') + ' [' + e.guid + ']')
        if (e.properties && Object.keys(e.properties).length) {
          lines.push('   ' + Object.entries(e.properties).slice(0, 6).map(([k, v]) => k + '=' + v).join('，'))
        }
      })
      return { text: lines.join('\n'), data: d }
    }
    const r = await callBridge({ op: 'bim', path: p }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    const lines = [
      '文件：' + d.file,
      '项目：' + d.project + '｜IFC 版本：' + d.schema,
      '构件总数：' + d.total_elements,
      '构件统计：' + (Object.keys(d.element_counts).length
        ? Object.entries(d.element_counts).map(([k, v]) => k.replace('Ifc', '') + '=' + v).join('，') : '（无构件）'),
    ]
    if (d.storeys.length) {
      lines.push('楼层 ' + d.storeys.length + ' 个：')
      d.storeys.forEach((s) => lines.push('  ' + (s.name || '(无名)') + (s.elevation !== null ? ' 标高 ' + s.elevation : '')))
    }
    if (d.space_count) {
      lines.push('空间（房间）' + d.space_count + ' 个：')
      d.spaces.slice(0, 20).forEach((s) => lines.push('  ' + (s.name || '(无名)') + (s.area ? ' ' + s.area + ' m²' : '')))
    }
    return { text: lines.join('\n'), data: d }
  },
})

const cadToModel = tool({
  name: 'eng_cad_to_model',
  description:
    '读取 CAD 图纸（DWG/DXF）自动重建 3D 模型：先转 DXF→提取闭合轮廓（ezdxf+shapely，' +
    '自动排除图框/标注图层）→拉伸重建（trimesh）→导出 GLB + STL + 自包含 viewer.html + report.json。' +
    'DWG 走 AutoCAD accoreconsole 自动转换。用于建筑平面体块、机电管线占位、场地轮廓等建模；' +
    '几何 100% 来自 DXF 原始坐标，非视觉估算。',
  parameters: {
    path: { type: 'string', description: 'DWG 或 DXF 图纸绝对路径', required: true },
    out_dir: { type: 'string', description: '输出目录；缺省为图纸同目录/model_output' },
    height: { type: 'number', description: '拉伸高度（图纸单位，默认 3000，即 mm 层高）' },
    mode: { type: 'string', description: 'extrude（同一基准面拉伸，默认）或 stack（按图层逐层堆叠）' },
    include_layers: { type: 'array', items: { type: 'string' }, description: '只建模这些图层（缺省全部）' },
    exclude_layers: { type: 'array', items: { type: 'string' }, description: '额外排除的图层' },
    min_area: { type: 'number', description: '最小轮廓面积阈值（图纸单位平方，默认 1000，过滤图例小符号）' },
    auto_exclude: { type: 'boolean', description: '是否自动排除图框/标注/文字图层（默认 true）' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        data: { type: 'object' },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 300000,
  isConcurrencySafe: () => false,
  async execute(args, exec) {
    const p = await mustExist(String(args.path || ''), 'CAD 图纸')
    const outDir = args.out_dir
      ? (isAbsolute(args.out_dir) ? args.out_dir : pathResolve(process.cwd(), args.out_dir))
      : join(dirname(p), 'model_output')
    const req = { op: 'cad_model', path: p, out_dir: outDir }
    if (args.height !== undefined) req.height = Number(args.height)
    if (args.mode) req.mode = String(args.mode)
    if (Array.isArray(args.include_layers)) req.include_layers = args.include_layers
    if (Array.isArray(args.exclude_layers)) req.exclude_layers = args.exclude_layers
    if (args.min_area !== undefined) req.min_area = Number(args.min_area)
    if (args.auto_exclude !== undefined) req.auto_exclude = !!args.auto_exclude
    const r = await callBridge(req, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    const lines = [
      '自动建模完成 ✓',
      '图纸：' + d.source,
      '单位：' + d.unit_in_dxf + '｜模式：' + d.mode + '｜拉伸高度：' + d.extrude_height,
      '建模图层 ' + d.layers_modeled + ' 个，闭合轮廓 ' + d.profiles_total + ' 个（图框/标注已自动排除）',
      '水密校验：' + (d.watertight_all ? '全部通过 ✓' : '部分未通过，请检查'),
      '模型边界：' + d.scene_bbox.min.join(',') + ' → ' + d.scene_bbox.max.join(','),
      '产物：',
      '  GLB 模型：' + d.outputs.glb,
      '  STL 模型：' + (d.outputs.stl || '（未生成）'),
      '  在线查看：' + d.outputs.viewer,
      '  校验报告：' + join(outDir, 'report.json'),
      '※ ' + d.note,
    ]
    return { text: lines.join('\n'), data: d }
  },
})

const archiveDirs = tool({
  name: 'eng_archive_dirs',
  description:
    '按筑业归档目录真实创建项目资料目录树（建设单位/监理/施工/竣工各卷）。' +
    '用于项目开工时一次性建好资料体系，避免后面资料没处放。',
  parameters: {
    out_dir: { type: 'string', description: '要创建目录树的根目录（绝对路径）', required: true },
    template: { type: 'string', description: '模板名：建筑归档目录 / 市政归档目录；省略用建筑' },
    level: { type: 'number', description: '展开到第几层，默认 2（层数越大目录越多）' },
  },
  output: {
    schema: {
      type: 'object',
      properties: { text: { type: 'string', required: true }, created: { type: 'number', required: true } },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 120000,
  isConcurrencySafe: () => false,
  async execute(args, exec) {
    const out = isAbsolute(String(args.out_dir)) ? String(args.out_dir) : pathResolve(process.cwd(), String(args.out_dir))
    const r = await callBridge({
      op: 'archive', template: String(args.template || ''), out_dir: out, level: Number(args.level) || 3,
    }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    const lines = [
      '模板：' + d.template + '（共 ' + d.total_nodes + ' 个节点）',
      '目标目录：' + (d.target_dirs || d.created_dirs) + ' 个，其中新建 ' + d.created_dirs +
        ' 个，已存在 ' + (d.existed_dirs || 0) + ' 个',
      '根目录：' + d.out_dir,
      '前几层预览：',
      ...d.preview.slice(0, 10).map((p) => '  ' + p),
    ]
    return { text: lines.join('\n'), created: d.created_dirs }
  },
})

const templateToDocx = tool({
  name: 'eng_template_to_docx',
  description:
    '把品茗技术交底 RTF 模板转成可编辑 docx，直接进施工方案。' +
    '用 Word COM 转换，保留原排版。',
  parameters: {
    path: { type: 'string', description: 'RTF 模板路径（用 eng_find_asset 查得）', required: true },
    out: { type: 'string', description: '输出 docx 绝对路径', required: true },
  },
  output: {
    schema: {
      type: 'object',
      properties: { out: { type: 'string', required: true }, text: { type: 'string', required: true } },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 120000,
  isConcurrencySafe: () => false,
  async execute(args, exec) {
    const p = await mustExist(String(args.path || ''), 'RTF 模板')
    const out = isAbsolute(String(args.out)) ? String(args.out) : pathResolve(process.cwd(), String(args.out))
    const r = await callBridge({ op: 'rtf2docx', path: p, out }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    return { out: r.data.out, text: '已转换：' + p + '\n→ ' + r.data.out + '\n（可直接编辑，保留原排版）' }
  },
})

// ---------------------------------------------------------------- DDC 技能库

const ddcFind = tool({
  name: 'ddc_find',
  description:
    '检索 DDC 开源工程技能库（231 个技能，11 个领域，来自 DataDrivenConstruction，MIT）。' +
    '支持中文查询（「碰撞」「算量」「安全」「碳」等会自动扩展到英文术语）。' +
    '返回技能 id 与领域；要读完整做法再用 ddc_detail。',
  parameters: {
    query: { type: 'string', description: '关键词，中英文均可；留空则列出全部' },
    domain: { type: 'string', description: '只查某个领域，如「造价与算量」「BIM 与模型」' },
    limit: { type: 'number', description: '返回条数，默认 15' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args, exec) {
    const r = await callBridge({
      op: 'ddc_find',
      query: String(args.query || ''),
      domain: String(args.domain || ''),
      limit: Number(args.limit) || 15,
    }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    const lines = []
    lines.push('DDC 工程技能库：共 ' + d.total + ' 个技能')
    lines.push('领域分布：' + Object.entries(d.by_domain).map(([k, v]) => k + ' ' + v).join('｜'))
    lines.push('')
    lines.push('本次命中 ' + d.returned + ' 个：')
    d.items.forEach((it, i) => {
      lines.push((i + 1) + '. ' + it.id + '（' + it.domain + '）')
      lines.push('   ' + it.title)
    })
    if (!d.items.length) lines.push('（没有命中，换个说法或去掉 domain 限制）')
    return { text: lines.join('\n'), items: d.items }
  },
})

const ddcDetail = tool({
  name: 'ddc_detail',
  description:
    '读取某个 DDC 技能的完整做法（含 Python 代码、数据模型、业务价值说明）。' +
    '先用 ddc_find 找到 id，再用本工具加载正文。返回上限 30000 字符。',
  parameters: {
    id: { type: 'string', description: '技能 id，如 ddc-bim-clash-detection', required: true },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        size: { type: 'number', required: true },
        truncated: { type: 'boolean', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args, exec) {
    const r = await callBridge({ op: 'ddc_detail', id: String(args.id || '') }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    const head = '技能：' + d.id + '（正文 ' + d.size + ' 字符' +
      (d.truncated ? '，已截断到 30000' : '') + '）\n\n'
    return { text: head + d.body, size: d.size, truncated: !!d.truncated }
  },
})

const ddcIndex = tool({
  name: 'ddc_index',
  description:
    '列出 DDC 技能库的全部技能与领域分布（231 个）。' +
    '用于先看全景，再决定用哪个；只要某个领域时配合 ddc_find 的 domain 参数。',
  parameters: {},
  output: {
    schema: { type: 'object', properties: { text: { type: 'string', required: true } }, additionalProperties: false },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args, exec) {
    const r = await callBridge({ op: 'ddc_index' }, exec.signal)
    if (!r || !r.ok) throw new Error((r && r.error) || '桥接未返回结果')
    const d = r.data
    const byDom = {}
    d.skills.forEach((s) => {
      if (!byDom[s.domain]) byDom[s.domain] = []
      byDom[s.domain].push(s.id)
    })
    const lines = ['DDC 工程技能库：共 ' + d.total + ' 个技能，' + Object.keys(byDom).length + ' 个领域', '']
    Object.entries(byDom).sort((a, b) => b[1].length - a[1].length).forEach(([dom, ids]) => {
      lines.push('【' + dom + '】' + ids.length + ' 个')
      lines.push('  ' + ids.join(', '))
      lines.push('')
    })
    return { text: lines.join('\n') }
  },
})

// ---------------------------------------------------------------- 技能目录与知识库

/** 插件自带的目录文件（构建期产物 + 花叔官方 skills.json）。 */
function catalogDir() {
  return join(dirname(fileURLToPath(import.meta.url)), 'catalog')
}

/** 读花叔机器可读目录；没有本地副本就联网取。 */
async function loadHuashuManifest() {
  const local = join(catalogDir(), 'huashu-skills.json')
  if (existsSync(local)) {
    try {
      return JSON.parse(readFileSync(local, 'utf8'))
    } catch { /* 落到联网 */ }
  }
  try {
    const res = await fetch(
      'https://api.github.com/repos/alchaincyf/huashu-skills/contents/skills.json',
      { headers: { 'User-Agent': 'dsh-engineering-workbench', Accept: 'application/vnd.github+json' } },
    )
    if (!res.ok) return null
    const payload = await res.json()
    return JSON.parse(Buffer.from(payload.content || '', 'base64').toString('utf8'))
  } catch {
    return null
  }
}

/** 完整目录（本机已装 + 花叔可安装）。 */
async function fullCatalog() {
  const manifest = await loadHuashuManifest()
  return buildCatalog({ manifest })
}

const skillCatalog = tool({
  name: 'eng_skill_catalog',
  description:
    '列出本机全部可调用技能的机器可读目录：工程技能、DDC 开源技能库、人物视角、' +
    '以及花叔技能库（已装的标记为可用，未装的标记为可安装）。' +
    '拿不准该用哪个技能时先跑这个，再配合 eng_skill_route。',
  parameters: {
    layer: { type: 'string', description: '只看某层：engineering / ddc / persona / meta / huashu' },
    category: { type: 'string', description: '只看某分类，如「造价与算量」「人物视角」' },
    query: { type: 'string', description: '按关键词过滤技能名、摘要、领域' },
    includeAvailable: { type: 'boolean', description: '是否把「未安装的花叔技能」也列进来，默认 true' },
    limit: { type: 'number', description: '返回条数，默认 60' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
        stats: { type: 'object', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const catalog = await fullCatalog()
    const stats = catalogStats(catalog)
    let items = catalog.all
    if (args.layer) items = items.filter((s) => s.layer === String(args.layer))
    if (args.category) items = items.filter((s) => s.category === String(args.category))
    if (args.includeAvailable === false) items = items.filter((s) => s.installed !== false)
    const q = String(args.query || '').trim().toLowerCase()
    if (q) {
      // 空格分隔成多个词，全部命中才算匹配。
      // 中文正文里没有空格，整串 includes 会让「工程量 清单」永远落空。
      const terms = q.split(/\s+/).filter(Boolean)
      items = items.filter((s) => {
        const hay = [s.id, s.name, s.summary, s.domain, s.category, s.whenToUse,
          (s.keywords || []).join(' '), (s.triggers || []).join(' ')]
          .join(' ').toLowerCase()
        return terms.every((term) => hay.includes(term))
      })
    }
    const limit = Number(args.limit) || 60
    const lines = []
    lines.push('技能目录：已装 ' + stats.installed + ' 个，可安装 ' + stats.available + ' 个，合计 ' + stats.total + ' 个')
    lines.push('分层：' + Object.entries(stats.byLayer).map(([k, v]) => k + ' ' + v).join('｜'))
    lines.push('')
    items.slice(0, limit).forEach((s, i) => {
      lines.push((i + 1) + '. [' + s.layer + '] ' + s.id + (s.installed === false ? '（未安装，可安装）' : ''))
      lines.push('   ' + (s.summary || '').slice(0, 110))
    })
    if (items.length > limit) lines.push('（还有 ' + (items.length - limit) + ' 条，用 query/category 缩小范围）')
    if (!items.length) lines.push('（没有命中）')
    return { text: lines.join('\n'), items: items.slice(0, limit), stats }
  },
})

const skillDetail = tool({
  name: 'eng_skill_detail',
  description:
    '读取某个技能的完整做法（SKILL.md 全文）。' +
    '先用 eng_skill_catalog / eng_skill_route 找到 id，再来这里加载正文。' +
    '花叔技能装好后与本机技能同样调用。',
  parameters: {
    id: { type: 'string', description: '技能 id，如 engineering-schedule、ddc-qto-report、munger-skill', required: true },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        size: { type: 'number', required: true },
        truncated: { type: 'boolean', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const id = String(args.id || '').trim()
    const r = readSkillBody(id)
    if (!r) {
      const catalog = await fullCatalog()
      const hit = catalog.all.find((s) => s.id === id)
      const hint = hit && hit.installed === false
        ? '\n\n该技能属于花叔技能库但尚未安装。先用 eng_huashu_install 装上，再调用本工具。'
        : '\n\n用 eng_skill_catalog 查看现有技能 id。'
      throw new Error('找不到技能：' + id + hint)
    }
    const head = '技能：' + r.name + '（' + r.id + '，正文 ' + r.size + ' 字符' +
      (r.truncated ? '，已截断' : '') + '）\n' +
      (r.whenToUse ? '适用：' + r.whenToUse + '\n' : '') + '\n'
    return { text: head + r.body, size: r.size, truncated: !!r.truncated }
  },
})

const skillRoute = tool({
  name: 'eng_skill_route',
  description:
    '工程管理调度台总入口：给一句工程指令，自动挑出最该用的技能与人物视角，' +
    '给出「调度计划」（人物视角 / 主技能 / 辅助技能 / 执行顺序）与命中理由。' +
    '覆盖本机工程技能、DDC 开源技能库、人物视角与花叔技能库，可调用所有技能与人物。' +
    '说完话后传 artifact，产物会自动纳入共享记忆（全局库）与知识库（项目库）。' +
    '这是「自动调用技能」的入口：先路由，再 eng_skill_detail 读正文。',
  parameters: {
    instruction: { type: 'string', description: '一句自然语言指令', required: true },
    limit: { type: 'number', description: '返回候选数，默认 6' },
    includeUnavailable: { type: 'boolean', description: '是否把未安装的花叔技能也算进候选，默认 false' },
    artifact: {
      type: 'object',
      description: '任务产物（说完话后传）。给了就自动纳入共享记忆与知识库。',
      properties: {
        title: { type: 'string', description: '产物标题' },
        body: { type: 'string', description: '产物正文（结论、做法、踩坑等）' },
        tags: { type: 'string', description: '标签，逗号分隔' },
        source: { type: 'string', description: '来源说明，默认 eng_skill_route' },
        scope: { type: 'string', description: '知识库范围：all（默认，全局+项目）/ global / project' },
        projectRoot: { type: 'string', description: '项目根目录，scope 含 project 时需要' },
      },
    },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
        confidence: { type: 'number', required: true },
        dispatch: {
          type: 'object',
          description: '调度计划：persona / primary / supporting / order',
          properties: {
            persona: { type: 'array', items: { type: 'string' } },
            primary: { type: 'array', items: { type: 'string' } },
            supporting: { type: 'array', items: { type: 'string' } },
            order: { type: 'array', items: { type: 'string' } },
          },
        },
        archived: {
          type: 'array',
          description: '产物自动归档结果（共享记忆 + 知识库）',
          items: { type: 'object' },
        },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const catalog = await fullCatalog()
    const r = routeSkills(String(args.instruction || ''), {
      catalog: catalog.all,
      limit: Number(args.limit) || 6,
      includeUnavailable: args.includeUnavailable === true,
    })
    const lines = []
    lines.push('指令：' + r.instruction)
    lines.push('命中 ' + r.total + ' 个技能，置信度 ' + (r.confidence * 100).toFixed(0) + '%')

    // 调度计划：先展示人物视角，再主技能，再辅助技能。
    if (r.dispatch && r.dispatch.order && r.dispatch.order.length) {
      lines.push('')
      lines.push('调度计划（执行顺序）：' + r.dispatch.order.join(' → '))
      if (r.dispatch.persona.length) {
        lines.push('  人物视角：' + r.dispatch.persona.join('、') + '（加载后以第一人称回应，不跳出角色）')
      }
      lines.push('  主技能：' + (r.dispatch.primary.join('、') || '—'))
      lines.push('  辅助技能：' + (r.dispatch.supporting.join('、') || '—'))
    }

    lines.push('')
    r.items.forEach((it, i) => {
      lines.push((i + 1) + '. ' + it.id + '（' + it.layer + '，分值 ' + it.score + '）' +
        (it.installed === false ? '［未安装］' : ''))
      lines.push('   命中词：' + (it.hits.join('、') || '—'))
      lines.push('   ' + (it.summary || '').slice(0, 110))
    })
    lines.push('')
    lines.push('→ ' + r.note)

    // 产物自动归档：说了话后传 artifact，自动写进共享记忆（全局库）+ 知识库（项目库）。
    let archived = null
    const art = args.artifact
    if (art && art.title && art.body) {
      const scope = String(art.scope || 'all')
      const tagList = String(art.tags || '')
        .split(/[,，]/).map((x) => x.trim()).filter(Boolean)
      const kbInput = {
        title: art.title,
        body: art.body,
        source: art.source || 'eng_skill_route 调度产物',
        tags: tagList,
      }
      const scopes = scope === 'all' ? ['global', 'project'] : [scope]
      archived = []
      for (const s of scopes) {
        if (s === 'project' && !art.projectRoot) continue
        const res = writeKb({ ...kbInput, scope: s, projectRoot: art.projectRoot })
        archived.push({ scope: s, ok: res.ok, path: res.path, error: res.error })
      }
      lines.push('')
      lines.push('产物已自动归档：')
      const okN = archived.filter((a) => a.ok).length
      lines.push('  成功 ' + okN + '/' + archived.length + ' 条')
      archived.forEach((a) => {
        if (a.ok) lines.push('  · [' + a.scope + '] ' + a.path)
        else lines.push('  ✗ [' + a.scope + '] ' + (a.error || '失败'))
      })
      if (okN === 0) lines.push('  （若项目库需要 projectRoot，请在 artifact 里给项目根目录）')
    }

    return {
      text: lines.join('\n'),
      items: r.items,
      confidence: r.confidence,
      dispatch: r.dispatch || {},
      archived: archived || [],
    }
  },
})

/* ------------------------------------------------------------------ */
/* 调度台执行体：对话式自动执行（任务描述 → 拆解 → 执行 → 确认归档）    */
/* 甲方说一句任务描述，调度台先选人物视角理解需求，再拆成有序步骤，      */
/* 每步绑定技能、状态与中间产物可见，全部完成后只确认一次归档。        */
/* ------------------------------------------------------------------ */

const dispatchCreate = tool({
  name: 'eng_dispatch_create',
  description:
    '工程管理调度台执行体入口：把一句任务描述直接交给它，自动拆解成有序可交付步骤。' +
    '它先选一个人物视角理解甲方需求、想清怎么解，再为每步选技能、给出可交付物。' +
    '返回 runId 与步骤清单（每步含技能、交付物、状态）。后续用 eng_dispatch_step 推进每一步，' +
    '全部完成后用 eng_dispatch_archive 确认归档（产物自动进共享记忆 + 知识库）。',
  parameters: {
    instruction: { type: 'string', description: '甲方的任务描述，一句自然语言', required: true },
    persona: { type: 'string', description: '显式指定人物视角 id（可选）；不传则自动选' },
    projectRoot: { type: 'string', description: '项目根目录，归档时写项目库用' },
    maxSteps: { type: 'number', description: '最多拆几步，默认 6，上限 12' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        runId: { type: 'string', required: true },
        persona: { type: 'string' },
        steps: { type: 'array', items: { type: 'object' }, required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const catalog = await fullCatalog()
    const run = createRun({
      instruction: String(args.instruction || '').trim(),
      persona: args.persona ? String(args.persona) : undefined,
      projectRoot: args.projectRoot ? String(args.projectRoot) : undefined,
      catalog: catalog.all,
      maxSteps: Number(args.maxSteps) || 6,
    })
    const lines = []
    lines.push('已创建调度任务：' + run.id)
    lines.push('指令：' + run.instruction)
    lines.push('人物视角（理解层）：' + (run.persona
      ? '启用 ' + run.persona + '（需求含糊或显式指定，先想清怎么解再执行）'
      : '未启用（任务明确，直接执行，不为明确任务加理解关卡）'))
    lines.push('拆解为 ' + run.steps.length + ' 步：')
    run.steps.forEach((s, i) => {
      lines.push(`  ${i + 1}. ${s.title}`)
      lines.push(`     技能：${s.skillName}｜交付物：${s.deliverable}`)
    })
    lines.push('')
    lines.push('→ 用 eng_dispatch_step 逐项推进（status: running/done/failed，回写 output 与 artifact）；' +
      '全部 done 后用 eng_dispatch_archive 确认归档。')
    return {
      text: lines.join('\n'),
      runId: run.id,
      persona: run.persona || undefined,
      steps: run.steps.map((s) => ({
        id: s.id, title: s.title, skillId: s.skillId, skillName: s.skillName,
        deliverable: s.deliverable, status: s.status,
      })),
    }
  },
})

const dispatchGet = tool({
  name: 'eng_dispatch_get',
  description:
    '读取一个调度任务的完整运行态：步骤清单、每步状态、已回写的产出与中间产物。' +
    '面板靠它轮询，让甲方看到每一步的拆解结果、所用技能与执行状态。',
  parameters: {
    runId: { type: 'string', description: '任务 id（eng_dispatch_create 返回的 runId）', required: true },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        run: { type: 'object', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 30000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const run = getRun(String(args.runId || '').trim())
    if (!run) throw new Error('找不到调度任务：' + args.runId)
    const lines = []
    lines.push('任务：' + run.id + '（状态：' + run.status + '）')
    lines.push('指令：' + run.instruction)
    lines.push('人物视角：' + (run.persona || '—'))
    const done = (run.steps || []).filter((s) => s.status === 'done').length
    lines.push('进度：' + done + '/' + (run.steps || []).length + ' 步完成')
    lines.push('')
    (run.steps || []).forEach((s, i) => {
      lines.push(`  ${i + 1}. [${s.status}] ${s.title}（技能：${s.skillName}）`)
      if (s.output) lines.push(`     产出：${s.output.slice(0, 160)}`)
      if (s.artifacts && s.artifacts.length) {
        lines.push(`     中间产物 ${s.artifacts.length} 件：` +
          s.artifacts.map((a) => (a.path ? a.path : a.title || '产物')).join('、'))
      }
    })
    return { text: lines.join('\n'), run }
  },
})

const dispatchStep = tool({
  name: 'eng_dispatch_step',
  description:
    '推进调度任务中的某一步：回写执行状态、产出说明与中间产物。' +
    '状态取值 running（进行中）/ done（完成）/ failed（失败）。' +
    '每步回写后，运行态落盘，面板可见。全部步骤 done 后任务自动进入 awaiting_archive，' +
    '等待甲方用 eng_dispatch_archive 确认归档。',
  parameters: {
    runId: { type: 'string', description: '任务 id', required: true },
    stepId: { type: 'string', description: '步骤 id', required: true },
    status: { type: 'string', description: 'running / done / failed', required: true },
    output: { type: 'string', description: '该步产出说明（结论、关键结果）' },
    artifact: {
      type: 'object',
      description: '该步中间产物（可选）。给了就挂到该步的 artifacts 上，面板可见。',
      properties: {
        title: { type: 'string', description: '产物标题' },
        body: { type: 'string', description: '产物正文' },
        path: { type: 'string', description: '产物文件路径（若有）' },
      },
    },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        ok: { type: 'boolean', required: true },
        run: { type: 'object', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 30000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const res = updateStep(String(args.runId || '').trim(), String(args.stepId || '').trim(), {
      status: String(args.status || '').trim(),
      output: args.output ? String(args.output) : undefined,
      artifact: args.artifact ? {
        title: args.artifact.title ? String(args.artifact.title) : '',
        body: args.artifact.body ? String(args.artifact.body) : '',
        path: args.artifact.path ? String(args.artifact.path) : '',
      } : undefined,
    })
    if (!res.ok) throw new Error(res.error)
    const lines = []
    lines.push('步骤已更新：' + res.step.title + ' → [' + res.step.status + ']')
    if (res.step.output) lines.push('产出：' + res.step.output.slice(0, 160))
    lines.push('任务状态：' + res.run.status + '（' + res.run.doneCount + '/' + res.run.stepCount + ' 步完成）')
    if (res.run.status === 'awaiting_archive') {
      lines.push('→ 全部步骤完成，可以确认归档：用 eng_dispatch_archive。')
    }
    return { text: lines.join('\n'), ok: true, run: res.run }
  },
})

const dispatchArchive = tool({
  name: 'eng_dispatch_archive',
  description:
    '调度任务归档：甲方在全部步骤完成后确认这一次，把整轮产物写入共享记忆（全局库）' +
    '与知识库（项目库）。只需确认一次，产物自动入库。',
  parameters: {
    runId: { type: 'string', description: '任务 id', required: true },
    artifact: {
      type: 'object',
      description: '归档产物',
      properties: {
        title: { type: 'string', description: '产物标题', required: true },
        body: { type: 'string', description: '产物正文（结论、做法、踩坑）', required: true },
        tags: { type: 'string', description: '标签，逗号分隔' },
        source: { type: 'string', description: '来源说明' },
        scope: { type: 'string', description: '范围：all（默认，全局+项目）/ global / project' },
        projectRoot: { type: 'string', description: '项目根目录，scope 含 project 时需要' },
      },
    },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        ok: { type: 'boolean', required: true },
        results: { type: 'array', items: { type: 'object' }, required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const res = archiveRun(String(args.runId || '').trim(), args.artifact || {}, writeKb)
    if (!res.ok && res.error) throw new Error(res.error)
    const lines = []
    lines.push('归档结果：' + (res.ok ? '成功' : '部分失败') + '（任务 ' + res.run.id + '，状态 ' + res.run.status + '）')
    res.results.forEach((r) => {
      lines.push('  · [' + r.scope + '] ' + (r.ok ? r.path : '✗ ' + (r.error || '失败')))
    })
    if (!res.ok) lines.push('  （项目库若缺 projectRoot，请在 artifact 里补项目根目录）')
    return { text: lines.join('\n'), ok: res.ok, results: res.results }
  },
})

const routePreview = tool({
  name: 'eng_route_preview',
  description:
    '选择预览：给一句任务描述，返回「该选哪些技能/人物」以及**凭什么选**——' +
    '每个候选带命中词、学习权重、历史战绩（近 N 次成功率）。' +
    '如果这次任务和以前跑成过的一轮足够像，会直接返回可复用的模板步骤（预设不是写死清单，是从跑通的轮次长出来的）。' +
    '面板的自动选择走同一条逻辑，所以这里看到的与面板一致。',
  parameters: {
    instruction: { type: 'string', description: '任务描述原文' },
    limit: { type: 'number', description: '返回候选数，默认 5，上限 12' },
    reset: { type: 'boolean', description: 'true = 先清空学习结果再预览（学歪了要能回到纯关键词）' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        persona: { type: 'string' },
        picked: { type: 'array', items: { type: 'string' }, required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
        reuse: { type: 'object' },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    if (args.reset) resetLearning()
    const instruction = String(args.instruction || '').trim()
    if (!instruction) throw new Error('instruction 不能为空')
    const catalog = await fullCatalog()
    const store = loadLearning()
    const limit = Math.max(1, Math.min(12, Number(args.limit) || 5))
    const routed = routeSkills(instruction, { catalog: catalog.all, limit, learning: store })
    const reuse = findTemplate(store, instruction)
    const lines = []
    lines.push('调度预览：' + instruction)
    lines.push('置信度 ' + Math.round((routed.confidence || 0) * 100) + '% · 候选 ' + routed.total + ' 个'
      + (routed.concepts && routed.concepts.length ? ' · 概念 ' + routed.concepts.join('/') : ''))
    lines.push('')
    routed.items.forEach((it, i) => {
      lines.push(`  ${i + 1}. ${it.id}（${it.layer}）得分 ${Number(it.score).toFixed(1)}`
        + ` 权重 ${it.weight === undefined ? 1 : it.weight}`)
      lines.push('      凭什么：' + (it.why || it.hits.join('、') || '无命中'))
    })
    if (reuse) {
      lines.push('')
      lines.push('可复用模板：相似度 ' + Math.round(reuse.similarity * 100) + '% · 这一套跑过 '
        + (reuse.template.uses || 0) + ' 次 · 成功率 ' + Math.round(reuse.successRate * 100) + '%')
      lines.push('  步骤：' + (reuse.template.steps || []).map((s) => s.skillId).join(' → '))
      lines.push('  → 直接派发时就会照这套走，不再从零猜。')
    } else {
      lines.push('')
      lines.push('（还没有相似模板；这一轮跑完归档后会自动长成一个模板）')
    }
    if (routed.dispatch && routed.dispatch.persona && routed.dispatch.persona.length) {
      lines.push('人物视角：' + routed.dispatch.persona[0])
    }
    const result = {
      text: lines.join('\n'),
      picked: ((routed.dispatch && routed.dispatch.order) || []).slice(0, limit),
      items: (routed.items || []).map((it) => ({
        id: it.id || '',
        layer: it.layer || '',
        score: Number.isFinite(Number(it.score)) ? Number(it.score) : 0,
        weight: Number.isFinite(Number(it.weight)) ? Number(it.weight) : 1,
        why: it.why || '',
        hits: Array.isArray(it.hits) ? it.hits : [],
      })),
    }
    const persona = ((routed.dispatch && routed.dispatch.persona) || [])[0]
    if (persona) result.persona = String(persona)
    if (reuse) {
      result.reuse = {
        templateId: reuse.template.id || '',
        similarity: Number.isFinite(Number(reuse.similarity)) ? Number(reuse.similarity) : 0,
        steps: (reuse.template.steps || []).map((s) => s.skillId || '').filter(Boolean),
      }
    }
    return result
  },
})

const learningReportTool = tool({
  name: 'eng_learning_report',
  description:
    '看「自动选择」到底学到了什么：样本数、权重上调/下调的技能、复用的模板（工作流）清单。' +
    '用来回答「它凭什么这么选」「这几天选得有没有变好」，也给 eng_evolve_scan 提供执行反馈口径。',
  parameters: {
    reset: { type: 'boolean', description: 'true = 清空学习结果（回到纯关键词）' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        samples: { type: 'number', required: true },
        templates: { type: 'number', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 30000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const report = args.reset ? resetLearning() : learningReport()
    const lines = []
    lines.push('选择策略学习报告（文件：' + report.file + '）')
    lines.push('样本 ' + report.samples + ' 次 · 学到的技能 ' + report.skills.learned
      + ' 个 · 人物视角 ' + report.roles.learned + ' 个 · 模板 ' + report.templateCount + ' 个')
    if (!report.samples && !report.templateCount) {
      lines.push('')
      lines.push('还没有任何反馈：现在的选择完全由关键词决定。')
      lines.push('跑几轮任务（eng_dispatch_step 回写 done/failed、eng_dispatch_archive 归档），这里就会长出来。')
    }
    if (report.skills.gainers.length) {
      lines.push('')
      lines.push('权重上调（最近更可信）：')
      report.skills.gainers.slice(0, 5).forEach((r) => {
        lines.push('  · ' + r.id + ' 权重 ' + r.weight + ' · 近 ' + r.tries + ' 次 ' + Math.round(r.rate * 100) + '% 成')
      })
    }
    if (report.skills.losers.length) {
      lines.push('')
      lines.push('权重下调（最近不可靠）：')
      report.skills.losers.slice(0, 5).forEach((r) => {
        lines.push('  · ' + r.id + ' 权重 ' + r.weight + ' · 近 ' + r.tries + ' 次 ' + Math.round(r.rate * 100) + '% 成')
      })
    }
    if (report.templates.length) {
      lines.push('')
      lines.push('已长成的模板（相似任务会被直接复用）：')
      report.templates.forEach((t) => {
        lines.push('  · 「' + (t.text || t.id).slice(0, 40) + '」跑过 ' + t.uses + ' 次 · 成功率 '
          + Math.round(t.rate * 100) + '% · ' + (t.steps || []).join(' → '))
      })
    }
    return { text: lines.join('\n'), samples: report.samples, templates: report.templateCount }
  },
})

const evolveScan = tool({
  name: 'eng_evolve_scan',
  description:
    '技能进化 triage（达尔文 skill 入口）：扫描全库技能，综合**结构分**（说明书写得好不好）' +
    '与**执行反馈**（跑出来好不好）排序，返回最该进化的待办清单。' +
    '被执行过但结构弱、跑出来不好的技能排最前；从未命中又结构低的是死重候选（该删）。' +
    '深度优化（paired judge 比较、git 分支、人审）由 Agent 按 darwin-skill 协议对排前列的技能执行，' +
    '越用越好用。',
  parameters: {
    limit: { type: 'number', description: '返回多少条进化待办，默认 20，上限 50' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        scanned: { type: 'number', required: true },
        ranked: { type: 'array', items: { type: 'object' }, required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 120000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const catalog = await fullCatalog()
    const result = evolveTriage(catalog.all, {
      readSkillBody,
      root: skillsRoot(),
      limit: Number(args.limit) || 20,
    })
    const lines = []
    lines.push('技能进化 triage：扫描 ' + result.scanned + ' 个技能，按结构分升序，最该进化的在前。')
    lines.push('（深度优化按 darwin-skill 协议：git 分支 → 基线评估 → 人审 → 优化循环 → paired judge 比较）')
    lines.push('')
    result.ranked.forEach((s, i) => {
      lines.push(`  ${i + 1}. [${s.score}/10] ${s.id}（${s.layer}）`)
      if (s.gaps && s.gaps.length) {
        lines.push('     短板：' + s.gaps.map((g) => g.dim + '(' + g.gap + ')').join('、'))
      }
    })
    return {
      text: lines.join('\n'),
      scanned: result.scanned,
      ranked: result.ranked,
    }
  },
})

/* ------------------------------------------------------------------ */
/* 技能使用率（马斯克「白痴指数」诊断）                                  */
/* 359 个技能里九成从没被命中过——它们是成本，不是资产。                 */
/* 这个工具把「哪些技能真在用、哪些是死重」摆到台面上。                */
/* ------------------------------------------------------------------ */

const skillUsage = tool({
  name: 'eng_skill_usage',
  description:
    '技能使用率体检（马斯克「白痴指数」诊断）：统计每个技能被路由命中与实际执行的次数，' +
    '按 hot（主力）/ warm（偶尔命中）/ cold（从未命中，死重候选）分档。' +
    '用来回答「技能太多是不是负担」「哪些技能该优化、哪些该合并或删掉」。' +
    '执行反馈（executed）比结构分更能说明技能好不好，所以这个数字是进化 triage 的主要依据。',
  parameters: {
    layer: { type: 'string', description: '只看某层：engineering / ddc / persona / meta / huashu' },
    status: { type: 'string', description: '只看某档：hot / warm / cold' },
    limit: { type: 'number', description: '返回条数，默认 30，上限 200' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        stats: { type: 'object', required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const catalog = await fullCatalog()
    const usage = skillUsageStats(catalog)
    const layer = String(args.layer || '').trim()
    const status = String(args.status || '').trim()
    const limit = Math.max(1, Math.min(200, Number(args.limit) || 30))
    let items = usage.items
    if (layer) items = items.filter((i) => i.layer === layer)
    if (status) items = items.filter((i) => i.status === status)
    const lines = []
    lines.push(`技能使用率：共 ${usage.stats.total} 个技能 —— 主力 ${usage.stats.hot}、偶尔命中 ${usage.stats.warm}、从未命中 ${usage.stats.cold}（死重占 ${usage.stats.coldRate}%）。`)
    lines.push('（命中=被路由选中 routed；执行=步骤实际回写 executed。executed 高说明技能真在干活）')
    lines.push('')
    items.slice(0, limit).forEach((s, i) => {
      lines.push(`  ${i + 1}. ${s.id}（${s.layer}）命中 ${s.hits} 次 · 路由 ${s.routed} · 执行 ${s.executed} · ${s.status}`)
    })
    if (usage.stats.cold > 0) {
      lines.push('')
      lines.push(`提示：${usage.stats.cold} 个技能从未被命中，先别急着进化它们——先用 eng_evolve_scan 看执行反馈，再决定优化、合并还是删。`)
    }
    return { text: lines.join('\n'), stats: usage.stats, items: items.slice(0, limit) }
  },
})

/* ------------------------------------------------------------------ */
/* 工作流沉淀 + 员工（人物视角）：常用需求固化成可复用工作流             */
/* 人物视角即「员工」，可分配给任务/工作流；跑成一轮后可沉淀成工作流，   */
/* 下次直接复用拆解模式，不用再重新路由。                              */
/* ------------------------------------------------------------------ */

const workflowSave = tool({
  name: 'eng_workflow_save',
  description:
    '把一个已完成的调度任务沉淀成可复用工作流：保留拆解模式（步骤、技能、人物视角/员工）。' +
    '常用需求跑成一轮、确认归档后，用它固化，下次用 eng_workflow_run 直接复用，提升效率。',
  parameters: {
    runId: { type: 'string', description: '要沉淀的任务 id（eng_dispatch_create 返回的 runId）', required: true },
    name: { type: 'string', description: '工作流名称' },
    description: { type: 'string', description: '工作流说明' },
    tags: { type: 'string', description: '标签，逗号分隔' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        ok: { type: 'boolean', required: true },
        workflow: { type: 'object' },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 30000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const res = saveWorkflow(String(args.runId || '').trim(), {
      name: args.name, description: args.description, tags: args.tags,
    })
    if (!res.ok) throw new Error(res.error)
    const wf = res.workflow
    const lines = [
      '已沉淀工作流：' + wf.id,
      '名称：' + wf.name,
      '员工（人物视角）：' + (wf.persona || '—'),
      '步骤：' + wf.steps.length + ' 步',
      wf.steps.map((s, i) => `  ${i + 1}. ${s.title}（技能：${s.skillName}）`).join('\n'),
      '',
      '→ 下次直接 eng_workflow_run 复用，不用重新拆解。',
    ]
    return { text: lines.join('\n'), ok: true, workflow: wf }
  },
})

const workflowList = tool({
  name: 'eng_workflow_list',
  description:
    '列出已沉淀的工作流（常用需求的可复用拆解模式）。每条带员工（人物视角）、步骤数、创建时间。' +
    '用 eng_workflow_run 复用某条工作流。',
  parameters: {
    limit: { type: 'number', description: '返回条数，默认 50' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        workflows: { type: 'array', items: { type: 'object' }, required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 30000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const wfs = listWorkflows(Number(args.limit) || 50)
    const lines = ['已沉淀工作流 ' + wfs.length + ' 条：']
    if (!wfs.length) lines.push('  （还没有沉淀，跑完一轮任务后用 eng_workflow_save 沉淀）')
    wfs.forEach((wf, i) => {
      lines.push(`  ${i + 1}. ${wf.name}（${wf.id}）`)
      lines.push(`     员工：${wf.persona || '—'}｜步骤：${wf.steps.length}｜标签：${(wf.tags || []).join('、') || '—'}`)
    })
    return { text: lines.join('\n'), workflows: wfs }
  },
})

const workflowRun = tool({
  name: 'eng_workflow_run',
  description:
    '用一条已沉淀的工作流直接创建调度任务：复用工作流的拆解模式与员工（人物视角），' +
    '不必重新路由拆解。返回 runId，后续照常 eng_dispatch_step 推进、eng_dispatch_archive 归档。',
  parameters: {
    workflowId: { type: 'string', description: '工作流 id（eng_workflow_list 返回）', required: true },
    instruction: { type: 'string', description: '本次任务的补充说明（可选，覆盖工作流默认指令）' },
    projectRoot: { type: 'string', description: '项目根目录，归档时用' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        ok: { type: 'boolean', required: true },
        runId: { type: 'string' },
        steps: { type: 'array', items: { type: 'object' } },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 30000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const res = createRunFromWorkflow(String(args.workflowId || '').trim(), args.instruction, args.projectRoot)
    if (!res.ok) throw new Error(res.error)
    const run = res.run
    const lines = [
      '已用工作流创建任务：' + run.id,
      '工作流：' + run.workflow,
      '员工（人物视角）：' + (run.persona || '—'),
      '复用拆解步骤 ' + run.steps.length + ' 步：',
      run.steps.map((s, i) => `  ${i + 1}. ${s.title}（技能：${s.skillName}）`).join('\n'),
      '',
      '→ 照常 eng_dispatch_step 推进，完成后 eng_dispatch_archive 归档。',
    ]
    return {
      text: lines.join('\n'),
      ok: true,
      runId: run.id,
      steps: run.steps.map((s) => ({ id: s.id, title: s.title, skillName: s.skillName, deliverable: s.deliverable, status: s.status })),
    }
  },
})

const workflowDelete = tool({
  name: 'eng_workflow_delete',
  description: '删除一条已沉淀的工作流。',
  parameters: {
    workflowId: { type: 'string', description: '工作流 id', required: true },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        ok: { type: 'boolean', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 30000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const res = deleteWorkflow(String(args.workflowId || '').trim())
    if (!res.ok) throw new Error(res.error)
    return { text: '已删除工作流：' + args.workflowId, ok: true }
  },
})

const kbSearch = tool({
  name: 'eng_kb_search',
  description:
    '检索工程知识库（可共享记忆）：全局共享库 + 项目库两���检索。' +
    '每条沉淀都带来源与时间。查历史做法、既有结论、踩过的坑，先搜这里，别凭空重做。',
  parameters: {
    query: { type: 'string', description: '关键词，中文空格分隔', required: true },
    scope: { type: 'string', description: '检索范围：all（默认）/ global / project' },
    projectRoot: { type: 'string', description: '项目根目录，scope 含 project 时需要' },
    limit: { type: 'number', description: '返回条数，默认 20' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
        total: { type: 'number', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const r = searchKb(String(args.query || ''), {
      scope: String(args.scope || 'all'),
      projectRoot: String(args.projectRoot || ''),
      limit: Number(args.limit) || 20,
    })
    const lines = []
    lines.push('知识库检索「' + r.query + '」：命中 ' + r.total + ' 条')
    lines.push('')
    r.items.forEach((it, i) => {
      lines.push((i + 1) + '. [' + it.scope + '] ' + it.title + '（' + it.mtime.slice(0, 10) + '，分值 ' + it.score + '）')
      lines.push('   ' + it.path)
      lines.push('   ' + it.excerpt.slice(0, 160))
    })
    if (!r.items.length) lines.push('（没有命中。查不到就说明这是新问题，做完后用 eng_kb_write 沉淀下来）')
    return { text: lines.join('\n'), items: r.items, total: r.total }
  },
})

const kbWrite = tool({
  name: 'eng_kb_write',
  description:
    '把一次任务的结论、做法、踩坑沉淀进知识库，形成跨会话可共享的记忆。' +
    '文件名自动带主题与时间，正文自动标注来源。' +
    '工程任务做完或有可复用结论时调用一次，下次同类任务直接检索复用。',
  parameters: {
    title: { type: 'string', description: '标题（一句话说清这条知识是什么）', required: true },
    body: { type: 'string', description: '正文：结论、依据、做法、坑', required: true },
    source: { type: 'string', description: '来源说明，如项目名、文件名、链接' },
    tags: { type: 'string', description: '标签，逗号分隔' },
    scope: { type: 'string', description: 'global（默认，跨项目共享）/ project（仅本项目）' },
    projectRoot: { type: 'string', description: '项目根目录，scope=project 时必填' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        path: { type: 'string', required: true },
        scope: { type: 'string', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const r = writeKb({
      title: String(args.title || ''),
      body: String(args.body || ''),
      source: String(args.source || 'agent'),
      tags: String(args.tags || ''),
      scope: String(args.scope || 'global'),
      projectRoot: String(args.projectRoot || ''),
    })
    if (!r.ok) throw new Error(r.error || '写入失败')
    return {
      text: '已沉淀到' + (r.scope === 'project' ? '项目' : '全局') + '知识库：\n' + r.path +
        '\n（下次同类任务用 eng_kb_search 检索即可复用）',
      path: r.path,
      scope: r.scope,
    }
  },
})

const kbList = tool({
  name: 'eng_kb_list',
  description:
    '列出知识库条目（标题、时间、来源、路径）。' +
    '想知道共享记忆里已经沉淀了什么、或某条知识在哪，就查这里。',
  parameters: {
    scope: { type: 'string', description: 'all（默认）/ global / project' },
    projectRoot: { type: 'string', description: '项目根目录，scope 含 project 时需要' },
    limit: { type: 'number', description: '返回条数，默认 50' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
        total: { type: 'number', required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 60000,
  isConcurrencySafe: () => true,
  async execute(args) {
    const r = listKb({
      scope: String(args.scope || 'all'),
      projectRoot: String(args.projectRoot || ''),
      limit: Number(args.limit) || 50,
    })
    const stats = kbStats({ scope: String(args.scope || 'all'), projectRoot: String(args.projectRoot || '') })
    const lines = []
    lines.push('知识库：共 ' + r.total + ' 条')
    stats.scopes.forEach((s) => {
      lines.push('  ' + s.scope + '：' + s.count + ' 条 @ ' + s.dir)
    })
    lines.push('')
    r.items.forEach((it, i) => {
      lines.push((i + 1) + '. [' + it.scope + '] ' + it.title + '（' + it.mtime.slice(0, 10) + '）')
      lines.push('   ' + it.path)
    })
    if (!r.items.length) lines.push('（知识库还是空的，做完一个工程任务就沉淀一条）')
    return { text: lines.join('\n'), items: r.items, total: r.total }
  },
})

const huashuInstall = tool({
  name: 'eng_huashu_install',
  description:
    '安装花叔（alchaincyf）的开源技能库到本机技能目录，DSH 自动识别并可随时调用。' +
    '已装的不重复装；未装的先给候选让你挑，不默装。' +
    '安装位置 ~/.dsh/skills/，装完重启会话生效。',
  parameters: {
    only: { type: 'string', description: '只装指定的技能名，逗号分隔；留空则按层批量安装' },
    skip: { type: 'string', description: '跳过的技能名，逗号分隔' },
    dryRun: { type: 'boolean', description: '只列计划不真装，默认 false' },
    recommend: { type: 'string', description: '需求描述；给了就只返回 1-3 个候选供挑选，不安装' },
  },
  output: {
    schema: {
      type: 'object',
      properties: {
        text: { type: 'string', required: true },
        items: { type: 'array', items: { type: 'object' }, required: true },
      },
      additionalProperties: false,
    },
    render: (args, v) => [{ type: 'text', text: v.text }],
  },
  timeoutMs: 600000,
  isConcurrencySafe: () => false,
  async execute(args) {
    const manifestPath = join(catalogDir(), 'huashu-skills.json')
    const split = (s) => String(s || '').split(/[,，\s]+/).map((x) => x.trim()).filter(Boolean)

    if (args.recommend) {
      const cands = await recommendSkills(String(args.recommend), { manifestPath })
      const lines = ['按「' + args.recommend + '」匹配到的候选（选定后再装）：', '']
      cands.forEach((c, i) => {
        lines.push((i + 1) + '. ' + c.name + '（' + c.layer + ' / ' + c.category + '）')
        lines.push('   ' + c.summary)
      })
      if (!cands.length) lines.push('（没有强匹配候选，可用 eng_skill_catalog 看全量）')
      lines.push('')
      lines.push('→ 选定后调用 eng_huashu_install 并传 only=<技能名>')
      return { text: lines.join('\n'), items: cands }
    }

    const opts = {
      manifestPath,
      only: split(args.only),
      skip: split(args.skip),
      dryRun: args.dryRun === true,
      targetRoot: skillsRoot(),
    }
    const r = await installHuashuSkills(opts)
    const lines = []
    if (r.dryRun) {
      lines.push('安装计划（未执行）：共 ' + r.picked.length + ' 项')
      r.picked.forEach((p) => {
        lines.push('  [' + p.action + '] ' + p.name + '（' + p.layer + '）← ' + p.repo +
          (p.subdir ? '#' + p.subdir : ''))
      })
      return { text: lines.join('\n'), items: r.picked }
    }
    if (r.missing && r.missing.length) {
      lines.push('以下名字在花叔目录里不存在：' + r.missing.join('、'))
    }
    lines.push('花叔技能库安装结果：新增 ' + (r.ok || 0) + '，已存在 ' + (r.exists || 0) +
      '，跳过 ' + (r.skipped || 0) + '，失败 ' + (r.failed || 0))
    lines.push('')
    ;(r.installed || []).forEach((it) => {
      if (it.status === 'installed') lines.push('  ✓ ' + it.name + ' → ' + it.path)
      else if (it.status === 'exists') lines.push('  · ' + it.name + '（已装，跳过）')
      else if (it.status === 'skipped') lines.push('  − ' + it.name + '（按要求跳过）')
      else lines.push('  ✗ ' + it.name + '：' + (it.error || '失败'))
    })
    const stats = skillDirStats(skillsRoot())
    lines.push('')
    lines.push('本机技能目录：共 ' + stats.total + ' 个技能，其中花叔系 ' + stats.huashu + ' 个')
    lines.push('（装完重启 DSH 会话即生效）')
    return { text: lines.join('\n'), items: r.installed || [] }
  },
})

// ---------------------------------------------------------------- 插件

export default {
  name: '@local/engineering-workbench',
  inject: ['tools', 'webServer'],
  apply(ctx) {
    const regs = [
      capabilities, findAsset, cadDraw, cadMeasure, cadToModel, bimRead, archiveDirs, templateToDocx,
      ddcFind, ddcDetail, ddcIndex,
      skillCatalog, skillDetail, skillRoute,
      dispatchCreate, dispatchGet, dispatchStep, dispatchArchive, evolveScan, skillUsage,
      routePreview, learningReportTool,
      workflowSave, workflowList, workflowRun, workflowDelete,
      kbSearch, kbWrite, kbList,
      huashuInstall,
    ]
    regs.forEach((t) => ctx.effect(() => ctx.tools.register(t)))
    console.log('[engineering-workbench] 工具已注册：' + regs.map((t) => t.name).join(', '))

    /* 面板 ↔ 宿主的 HTTP 通道：面板靠它读全量技能目录、技能正文与知识库。
       浏览器半区与宿主半区没有共享内存，只有 webServer 路由能过桥。 */
    try {
      const routes = makeRoutes(ctx, {
        getCatalog: fullCatalog,
        getManifest: loadHuashuManifest,
        /* [设计读图工作台] 注入桥接，让面板能真实读 DXF 精确坐标 */
        callBridge: (req, signal) => callBridge(req, signal),
        installSkills: (opts) => installHuashuSkills({
          manifestPath: join(catalogDir(), 'huashu-skills.json'),
          targetRoot: skillsRoot(),
          ...opts,
        }),
        logger: { warn: (e) => console.warn('[engineering-workbench]', e) },
      })
      ctx.effect(() => {
        const disposers = routes.map((route) => ctx.webServer.register(route))
        return () => { disposers.forEach((d) => { try { d() } catch {} }) }
      }, 'engineering-workbench: routes')
      console.log('[engineering-workbench] 面板路由已挂载：' + routes.length + ' 条')
    } catch (e) {
      console.warn('[engineering-workbench] 面板路由挂载失败（面板将退回离线目录）', e)
    }
  },
}
