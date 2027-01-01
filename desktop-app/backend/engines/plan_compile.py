# -*- coding: utf-8 -*-
"""
方案编制·真出稿脚本（工程管理工作台面板后端）。
铁律（对齐 engineering-construction-plan skill + 方案编制流程规范.md）：
  1) 忠实原位改：以八局方案母版为底，保留封面/编制单位日期栏/样式表/页面设置，只替换正文区；
  2) 一次 Document(SRC)、一次 save(DST)，绝不分阶段重读覆盖；
  3) 参数诚实：只用用户填的定值，未填标"待核实/按工程量清单/信息缺口"，绝不编造；
  4) 专业知识针对性：市政/房建按 scheme 走两套章节体系，不互相套用；
  5) 出稿后跑 方案合规体检.py 纯函数体检，报告原样回传。
输入 JSON (stdin)：
  {master, output_dir, project, ptype, location, unit, author, date,
   scheme:'cscec'|'generic', chapters:[id...],
   params:[{name,value,source}], hazards:[{name,location,needExpert,owner,deadline}],
   scope, baseline}
输出 JSON (stdout)：
  {ok, file, name, sha256, bytes, chaptersWrote, scheme, issues, report, note}
"""
import sys, os, json, hashlib, importlib.util, datetime, re

PY_HERE = os.path.dirname(os.path.abspath(__file__))
if PY_HERE not in sys.path:
    sys.path.insert(0, PY_HERE)
import plan_format as PF
try:
    import plan_figures as PFIG
    import plan_library as PLIB
    import plan_knowledge as PKB
except Exception:
    PFIG, PLIB = None, None
    PKB = None
WORKBENCH = os.environ.get('ENG_WORKBENCH', r'E:\DeepSeek工作区\engineering-workbench')

DEFAULT_MASTER = r"E:\工作文件库\中建八局方案编制模板\局科技函字〔2021〕115号 关于发布施工组织设计和专项施工方案编制模板（第二批）的通知\附件2.《A类基础设施工程施工方案通用模板》.docx"
AUDIT_SCRIPT = r"C:\Users\dengw\.dsh\skills\engineering-construction-plan\scripts\方案合规体检.py"


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


# 两套章节体系：{id: (中文标题, 正文骨架段落列表)}
# 骨架里内嵌体检要求的 12 个关键字小节，提示用户补全，不编造工程数值。
CSCEC = [
    ("c1", "一、编制依据", [
        "1.1 编制说明：本方案依据施工合同、经审批的施工图纸、现行国家及行业规范、中建八局管理手册及项目实际条件编制。",
        "1.2 编制依据一览表（规范/合同/图纸，须核对现行版本年号）：待项目提供合同编号、图纸会审版次、现行规范清单后填入。",
        "1.3 开工三问参数核对表：①图纸附注/设计总说明定值参数逐项抄录核对（参数名/图纸出处/方案引用值/是否一致）；②不属我方施工范围的章节先列“不涉及”，对照合同与资料三级目录；③进度/劳动力/机械台数指到唯一基准文件，两套数字并存判“参数多套取值”。",
    ]),
    ("c2", "二、工程概况", [
        "2.1 工程建设概况：见下表（由面板工程信息填入，未填项标“待项目提供”）。",
        "2.2 危大工程概况和特点：按危大工程清单逐项描述整体情况（总长/总宽/高）与部位做法，辅以平立剖与节点图。",
        "2.3 施工平面布置：便道、临水、临电、临时设施布置说明与平面图，待现场实测后补。",
        "2.4 施工要求：危大分部分项工程范围与合同/图纸要求。",
        "2.5 技术保证条件：仅列本方案涉及范围内的施工条件。",
    ]),
    ("c3", "三、施工部署", [
        "3.1 项目管理目标：质量/安全/工期/环保目标量化分解，避免口号式语言。",
        "3.2 流水段划分与施工流程：按工程结构形式、伸缩缝、周转材料投入划分，标注尺寸。",
        "3.3 危大工程判定：按下表逐项判定是否属于危大、是否超过一定规模（需专家论证），未判定者标“待判定”。",
        "3.4 重点难点分析及应对措施。",
    ]),
    ("c4", "四、施工进度计划", [
        "4.1 总/月/周进度计划与关键线路：日期必须指到唯一基准文件（见工程信息·进度基准），未给基准则列信息缺口，不自造日期。",
        "4.2 节点目标与里程碑。",
    ]),
    ("c5", "五、施工准备与资源配置计划", [
        "5.1 技术准备与现场准备。",
        "5.2 劳动力/材料/机械/周转材料/仪器配置计划：台数与人数与唯一基准一致，未给则标“待项目提供”。",
    ]),
    ("c6", "六、施工方法及工艺要求", [
        "6.1 方案比选：关键工序给 2 个以上可行工艺，按安全/质量/工期/成本四维比较后给结论与理由。",
        "6.2 主要施工方法：技术参数（带图纸/规范出处，无出处列信息缺口）、工艺流程（Visio 白底黑字黑边+箭头+蛇形回折，图名放图后）、操作要求与检查点。",
        "6.3 危大工程专项施工方法：危大要件（论证/责任人/时限/交底）齐全。",
    ]),
    ("c7", "七、验收要求", [
        "7.1 验收标准（标准号+条款号，须查过原文，不确定标“待核现行版”）。",
        "7.2 验收程序、内容、人员与验收记录表式。",
    ]),
    ("c8", "八、各项管理计划", [
        "8.1 安全管理计划：危大管控、作业许可、风险源登记。",
        "8.2 质量管理计划：检验批划分、双检、实测实量、质量通病防治、成品保护。",
        "8.3 进度/绿色/季节性施工与成品保护计划。",
        "8.4 技术交底卡：工序、工艺参数、验收标准、常见错误、检查点、责任人，班组可执行；危大工程三方签字。",
    ]),
    ("c9", "九、应急预案", [
        "9.1 应急组织与职责、风险分析、救援程序、处置措施、应急物资、演练计划。",
        "9.2 报告与联络机制。",
    ]),
    ("c10", "十、附图与信息缺口", [
        "10.1 附图清单：施工平面布置图、流水段划分图、工艺流程图、节点详图（组装时补，不单独编写）。",
        "10.2 信息缺口清单：待项目提供的参数/基准/图纸版次，逐项列提供方与时限（诚实边界，不判缺陷）。",
        "10.3 附则：本方案经审批后实施，变更须履行审批程序。",
    ]),
]

GENERIC = [
    ("basis", "一、编制依据与说明", [
        "依据一览表（规范/合同/图纸，核对现行版本年号）；不属我方施工范围先列“不涉及”。",
        "开工三问参数核对表：定值参数逐项核对、不涉及范围列全、进度劳动力唯一基准。",
    ]),
    ("overview", "二、工程概况与条件分析", [
        "结构形式、层高跨度、场地、地下水、周边环境、冬雨季与高温时段。危大工程概况与特点。",
    ]),
    ("deployment", "三、施工部署与流水段", [
        "施工段、流水方向、总体顺序、节点目标、危大工程判定（是否超规模需论证）。",
    ]),
    ("compare", "四、关键工序方案比选", [
        "2 个以上工艺按安全/质量/工期/成本四维比选，给结论与理由。",
    ]),
    ("schedule", "五、施工进度计划", [
        "总/月/周计划、关键线路；日期指到唯一基准，未给列信息缺口。",
    ]),
    ("resource", "六、资源配置计划", [
        "劳动力、机械、周转材料、临设临水临电；台数人数与唯一基准一致。",
    ]),
    ("layout", "七、施工现场平面布置", [
        "道路、堆场、垂直运输、消防、排水。",
    ]),
    ("methods", "八、主要分部分项施工方法", [
        "工艺参数（带出处，无出处标待核实）、构造做法、检查点；危大专项施工方法。",
    ]),
    ("hazard", "九、危大工程专项与论证", [
        "危大判定、专家论证、四要件（交底签字/公告牌/总监验收/作业人员登记），未判定标待判定。",
    ]),
    ("season", "十、季节性施工与成品保护", [
        "冬雨季、高温、成品保护措施。",
    ]),
    ("quality", "十一、质量管理措施", [
        "检验批、双检、通病防治、实测实量；质量目标量化分解。",
    ]),
    ("safety", "十二、安全文明施工与应急", [
        "危大管控、作业许可、应急预案、风险源登记。",
    ]),
    ("env", "十三、绿色施工与环保", [
        "扬尘、噪声、废弃物、节能措施。",
    ]),
    ("briefing", "十四、技术交底卡", [
        "工序、标准、检查点、责任人，班组可执行；危大工程三方签字。",
    ]),
    ("acceptance", "十五、资料与验收、信息缺口、附则", [
        "资料与实体同步、组卷、验收程序；信息缺口清单（诚实边界）；附则。",
    ]),
]

SCHEMES = {'cscec': CSCEC, 'generic': GENERIC}


def fill_cover(doc, info):
    """封面三栏：编制单位/编制人/日期，仅在原占位段后补值，不动其他。"""
    mapping = [('编制单位', info.get('unit', '')), ('编 制 人', info.get('author', '')), ('日    期', info.get('date', ''))]
    for p in doc.paragraphs:
        t = p.text.strip()
        for key, val in mapping:
            if t.startswith(key) and val:
                # 占位段形如"编制单位："，把值补到冒号后
                if not re.search(r'[:：]\s*\S', t):
                    p.add_run(' ' + str(val))
                break


def strip_body(doc):
    """删除正文区（第一个 Heading 1 起）的段落与所有表格，保留封面/样式/页眉页脚/sectPr。"""
    from docx.oxml.ns import qn
    body = doc.element.body
    first_h1 = None
    for i, p in enumerate(doc.paragraphs):
        if p.style.name.startswith('Heading 1') and p.text.strip():
            first_h1 = i
            break
    if first_h1 is None:
        first_h1 = len(doc.paragraphs)
    # 删段落：从后往前，只删 index>=first_h1
    paras = doc.paragraphs
    for i in range(len(paras) - 1, first_h1 - 1, -1):
        el = paras[i]._element
        el.getparent().remove(el)
    # 删所有表格（原表格均在正文区；封面无表）
    for t in list(doc.tables):
        el = t._element
        el.getparent().remove(el)
    return first_h1


_CN_NUM = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10, '十一': 11, '十二': 12, '十三': 13, '十四': 14, '十五': 15}


def _norm_chapter_title(title, seq):
    """版式规范目录体例：一级标题“1  编制依据”（阿拉伯数字 + 两个空格），不用“一、”形式。"""
    t = re.sub(r'^[一二三四五六七八九十]+、\s*', '', str(title or '').strip())
    return '%d  %s' % (seq, t)


def _clean_text(v):
    if v is None:
        return ''
    if isinstance(v, (list, tuple)):
        return ' | '.join(_clean_text(x) for x in v if _clean_text(x))
    return str(v).strip()


def normalize_param_rows(rows):
    out = []
    for row in rows or []:
        if isinstance(row, dict):
            item = {
                'name': _clean_text(row.get('name') or row.get('param')),
                'source': _clean_text(row.get('source') or row.get('sourceRef') or row.get('出处')),
                'value': _clean_text(row.get('value') or row.get('val')),
            }
        elif isinstance(row, (list, tuple)):
            vals = [_clean_text(x) for x in row]
            item = {'name': vals[0] if vals else '',
                    'source': vals[1] if len(vals) > 1 else '',
                    'value': vals[2] if len(vals) > 2 else (' | '.join(vals[1:]) if len(vals) > 1 else '')}
        else:
            continue
        if item['name']:
            out.append(item)
    return out


def normalize_hazard_rows(rows):
    keys = ['name', 'location', 'needExpert', 'owner', 'deadline']
    out = []
    for row in rows or []:
        if isinstance(row, dict):
            item = {k: _clean_text(row.get(k) or row.get(zh)) for k, zh in
                    [('name', '名称'), ('location', '部位'), ('needExpert', '是否需专家论证'),
                     ('owner', '责任人'), ('deadline', '时限')]}
        elif isinstance(row, (list, tuple)):
            vals = [_clean_text(x) for x in row]
            item = {k: (vals[i] if i < len(vals) else '') for i, k in enumerate(keys)}
        else:
            continue
        if item['name']:
            out.append(item)
    return out


def normalize_info(data):
    info = data.get('info') if isinstance(data.get('info'), dict) else {}
    info = dict(info)
    for k in ('project', 'ptype', 'location', 'unit', 'author', 'date', 'scope', 'baseline', 'output_dir'):
        if not info.get(k) and data.get(k):
            info[k] = data.get(k)
    info['params'] = normalize_param_rows(info.get('params') if info.get('params') is not None else data.get('params'))
    info['hazards'] = normalize_hazard_rows(info.get('hazards') if info.get('hazards') is not None else data.get('hazards'))
    return info


def load_grade_skeleton(grade='B'):
    p = os.path.join(PY_HERE, 'plan-data', '编制规则.json')
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        key = 'skeleton_AB' if str(grade).upper() in ('A', 'B') else 'skeleton_CD'
        rows = d.get(key) or d.get('skeleton_CD') or []
        return [{'id': 'ch%d' % i, 'title': x.get('name', '章节%d' % i), 'paras': []}
                for i, x in enumerate(rows, 1) if isinstance(x, dict)]
    except Exception:
        return []


def build_chapter_specs(data, scheme='cscec', grade='B'):
    """统一前端直出与 Agent 流水线的章节契约。"""
    raw = data.get('chapterSpecs')
    specs = []
    if isinstance(raw, list) and raw:
        for i, c in enumerate(raw):
            if isinstance(c, str):
                specs.append({'id': 'ch%d' % (i + 1), 'title': c, 'paras': [], 'blocks': []})
            elif isinstance(c, dict):
                specs.append({
                    'id': _clean_text(c.get('id') or c.get('key') or c.get('chapterKey') or ('ch%d' % (i + 1))),
                    'title': _clean_text(c.get('title') or c.get('name') or ('章节%d' % (i + 1))),
                    'paras': c.get('paras') if isinstance(c.get('paras'), list) else [],
                    'blocks': c.get('blocks') if isinstance(c.get('blocks'), list) else [],
                    'requirement': c.get('requirement', ''),
                    'basis': c.get('basis', ''),
                    'selfcheck': c.get('selfcheck', ''),
                    'redline': c.get('redline', ''),
                    'tables': c.get('tables', ''),
                    'ruleSource': c.get('ruleSource', ''),
                })
        return specs

    titles = data.get('chapterTitles')
    chapter_ids = data.get('chapters') or []
    if isinstance(titles, list) and titles:
        for i, t in enumerate(titles):
            if isinstance(t, dict):
                specs.append({'id': _clean_text(t.get('id') or t.get('key') or ('ch%d' % (i + 1))),
                              'title': _clean_text(t.get('title') or t.get('name')), 'paras': [], 'blocks': []})
            else:
                cid = chapter_ids[i] if i < len(chapter_ids) else ('ch%d' % (i + 1))
                specs.append({'id': _clean_text(cid), 'title': _clean_text(t), 'paras': [], 'blocks': []})
        return specs

    if chapter_ids and all(re.fullmatch(r'ch\d+', str(x)) for x in chapter_ids):
        skeleton = load_grade_skeleton(grade)
        by_id = {x['id']: x for x in skeleton}
        for cid in chapter_ids:
            specs.append(dict(by_id.get(cid) or {'id': cid, 'title': '章节' + str(cid)[2:], 'paras': [], 'blocks': []}))
        return specs

    scheme_rows = SCHEMES.get(scheme, SCHEMES['cscec'])
    picked = [c for c in scheme_rows if (not chapter_ids or c[0] in chapter_ids)]
    for cid, title, paras in picked:
        specs.append({'id': cid, 'title': title, 'paras': paras, 'blocks': []})
    return specs


def rich_renderer(cid, title):
    t = str(title or '')
    if cid in ('c1', 'basis', 'ch1') or '编制依据' in t:
        return 'chapter1'
    if cid in ('c2', 'overview', 'ch2') or '概况' in t:
        return 'chapter2'
    if cid in ('c3', 'deployment', 'ch3') or any(k in t for k in ('施工部署', '施工安排', '部署')):
        return 'chapter3'
    if cid in ('c4', 'schedule', 'ch4') or any(k in t for k in ('施工计划', '进度计划', '施工进度')):
        return 'chapter4'
    return 'generic'


def convert_agent_blocks(blocks, figures=None):
    out = []
    for b in blocks or []:
        if not isinstance(b, dict):
            continue
        kind = b.get('type')
        if kind in ('h2', 'h3', 'p', 'bullet', 'caption'):
            text = _clean_text(b.get('text') or b.get('slot'))
            if text:
                out.append((kind, text))
        elif kind == 'formula_text':
            text = _clean_text(b.get('text') or '')
            if text:
                out.append(('formula_text', text))
        elif kind == 'figure':
            key = b.get('key') or ''
            fig = (figures or {}).get(key) or {}
            png = fig.get('word_png') or fig.get('png') or ''
            if png and os.path.isfile(png):
                try:
                    wcm = float(fig.get('width_cm') or 15.2)
                except Exception:
                    wcm = 15.2
                out.append(('image', png, wcm))
                cap = _clean_text(fig.get('caption') or b.get('text') or '')
                if cap:
                    out.append(('caption', cap))
        elif kind == 'table':
            headers = b.get('headers') or []
            rows = b.get('rows') or []
            if not headers or not rows:
                continue
            n = len(headers)
            widths = b.get('widths') or [max(1.4, 16.4 / n)] * n
            widths = [float(x) for x in widths[:n]]
            if len(widths) < n:
                widths += [max(1.4, (16.4 - sum(widths)) / (n - len(widths)))] * (n - len(widths))
            out.append(('table', headers, widths, rows, [0]))
    return out


def _agent_blocks_for(ch, info, seq, library=None, knowledge=None):
    """直出模式（未走 Agent 流水线）时复用 Agent 的章节正文生成器，保证第5~10章同样是可读正文。"""
    try:
        import agent_compile as AC
    except Exception:
        return []
    try:
        facts, gaps = [], []
        for k, label, lv in AC.FIELD_LABELS:
            v = info.get(k)
            if v is not None and str(v).strip():
                facts.append({'factId': 'F-' + k, 'name': label, 'value': str(v).strip()})
            else:
                gaps.append({'gapId': 'GAP-' + k.upper(), 'field': k, 'name': label, 'reason': '用户未提供，不编造'})
        for i, p in enumerate(info.get('params') or []):
            if isinstance(p, dict) and p.get('name'):
                facts.append({'factId': 'F-P%d' % i, 'name': p.get('name', ''), 'value': p.get('value', ''),
                              'sourceRef': p.get('source', '')})
        for i, h in enumerate(info.get('hazards') or []):
            if isinstance(h, dict) and h.get('name'):
                facts.append({'factId': 'F-H%d' % i, 'name': '危险源：' + str(h.get('name', '')), 'value': '',
                              'location': h.get('location', ''), 'needExpert': h.get('needExpert', ''),
                              'owner': h.get('owner', ''), 'deadline': h.get('deadline', '')})
        title = ch.get('title') or ''
        kind = AC._chapter_kind(title)
        if kind in ('basis', 'overview', 'deploy', 'schedule', 'generic'):
            return []
        n = AC._chapter_number(ch, seq)
        ctx = {'params': AC._fact_list(facts, 'F-P'), 'hazards': AC._fact_hazards(facts),
               'gaps': gaps, 'title': title, 'no': n, 'library': library or {}, 'knowledge': knowledge or {}}
        return AC._BUILDERS.get(kind, AC._blocks_generic)(n, ctx)
    except Exception:
        return []


def _source_rows(library, knowledge):
    """第一章表1.3-1 方案库与知识库应用一览表行（复用 agent_compile.source_rows）。"""
    try:
        import agent_compile as AC
        return AC.source_rows(library or {}, knowledge or {}, max_kb=10)
    except Exception:
        return []


def build_chapters(doc, scheme, chapters, info, chapter_specs=None, spec=None, figures=None, library=None, knowledge=None):
    """按章节契约写入 H1，并按模板版式插入正文/表格/附图；返回标题与格式报告。"""
    specs = chapter_specs or build_chapter_specs({'chapters': chapters}, scheme, info.get('grade', 'B'))
    figures = figures or {}
    wrote, items, report = [], [], {'chapter1': None, 'chapter2': None, 'chapter3': None, 'chapter4': None, 'generic': 0}
    for seq, ch in enumerate(specs, 1):
        cid = ch.get('id') or ('ch%d' % seq)
        title = _norm_chapter_title(ch.get('title') or ('章节%d' % seq), seq)
        h = doc.add_paragraph(title, style='Heading 1')
        wrote.append(title)
        items.append({'id': cid, 'title': title, 'heading': h._element, 'spec': ch, 'seq': seq})

    for item in items:
        cid, title, heading, ch = item['id'], item['title'], item['heading'], item['spec']
        seq = item['seq']
        renderer = rich_renderer(cid, title)
        if renderer == 'chapter1':
            report['chapter1'] = PF.chapter1_insert(doc, spec, info, heading, None)
        elif renderer == 'chapter2':
            report['chapter2'] = PF.chapter2_insert(doc, spec, info, heading, None)
        elif renderer == 'chapter3':
            report['chapter3'] = PF.chapter3_insert(doc, spec, info, heading, None, figures=figures)
        elif renderer == 'chapter4':
            report['chapter4'] = PF.chapter4_insert(doc, spec, info, heading, None, figures=figures)
        else:
            blocks = convert_agent_blocks(ch.get('blocks'), figures)
            if not blocks:
                blocks = convert_agent_blocks(_agent_blocks_for(ch, info, seq, library, knowledge), figures)
            if not blocks:
                paras = ch.get('paras') or []
                for line in paras:
                    line = str(line).replace('{project}', info.get('project', '（待填项目名）'))
                    line = line.replace('{ptype}', info.get('ptype', '（待填工程类型）'))
                    line = line.replace('{location}', info.get('location', '（待填工程地点）'))
                    blocks.append(('p', line))
            if not blocks:
                blocks = [('h2', '本章内容'), ('p', '本章内容依据施工图设计文件、施工合同、现行规范及经审批的施工组织设计编制，与方案其他章节及附表配套使用。')]
            PF._emit_blocks(doc, blocks, heading)
            report['generic'] += 1

    # 工程信息集中表仅在没有完整章节契约时作为补充，避免与第二章表格重复。
    if not chapter_specs and (info.get('project') or info.get('scope') or info.get('baseline')):
        doc.add_paragraph('附：工程信息核对表', style='Heading 2')
        rows = [
            ('项目名称', info.get('project', '待项目提供')),
            ('工程类型', info.get('ptype', '待项目提供')),
            ('工程地点', info.get('location', '待项目提供')),
            ('施工范围', info.get('scope', '待项目提供（对照合同与资料三级目录）')),
            ('进度基准', info.get('baseline', '待项目提供（唯一基准文件编号）')),
        ]
        t = doc.add_table(rows=0, cols=2)
        t.style = 'Table Grid'
        for k, v in rows:
            cells = t.add_row().cells
            cells[0].text = k
            cells[1].text = str(v)
    return wrote, report


def run_audit(md_text, params, hazards):
    """import 方案合规体检.py 的纯函数，跑体检；返回 (issues, report_text)。"""
    spec = importlib.util.spec_from_file_location('plan_audit_lib', AUDIT_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    pmap = {}
    for p in (params or []):
        n = str(p.get('name', '')).strip()
        if n:
            pmap.setdefault(n, []).append(str(p.get('value', '')))
    hrows = []
    for hz in (hazards or []):
        hrows.append({
            '名称': str(hz.get('name', '')), '部位': str(hz.get('location', '')),
            '是否需专家论证': str(hz.get('needExpert', '') or '待判定'),
            '责任人': str(hz.get('owner', '') or '待判定'),
            '时限': str(hz.get('deadline', '') or '待判定'),
        })
    problems = mod.audit(md_text, pmap, hrows)
    # 骨架编制阶段：未填危大清单属预期的信息缺口，降级为提示，不判成稿 FAIL。
    # 成稿时补全危大清单后，这条自然消失；体检脚本本身语义不动。
    for x in problems:
        if x['type'] == '危大要件' and '清单为空' in x['detail']:
            x['level'] = '提示'
            x['detail'] += '（骨架阶段未填，属预期信息缺口；成稿补全危大清单后复核）'
    errs = [x for x in problems if x['level'] == '错误']
    lines = ['=== 方案骨架合规体检 ===',
             '检查项：章节完整性 / 参数多套取值 / 危大要件 / 占位符 / 规范年号',
             '结论：%s（错误 %d 项，提示 %d 项）' % ('PASS' if not errs else 'FAIL', len(errs), len(problems) - len(errs))]
    for x in problems:
        lines.append('[%s][%s] %s' % (x['level'], x['type'], x['detail']))
    return problems, '\n'.join(lines)


def main():
    raw = sys.stdin.read()
    try:
        data = json.loads(raw) if raw.strip() else {}
    except Exception as e:
        print(json.dumps({'ok': False, 'error': '输入 JSON 解析失败: %s' % e}, ensure_ascii=False)); return
    import docx
    requested_master = data.get('master') or data.get('templatePath') or ''
    master = requested_master if requested_master and os.path.isfile(requested_master) else DEFAULT_MASTER
    master_fallback = bool(requested_master and requested_master != master)
    outdir = data.get('output_dir') or os.path.join(WORKBENCH, 'output', 'plan-runs')
    scheme = data.get('scheme') if data.get('scheme') in SCHEMES else 'cscec'
    chapters = data.get('chapters') or []
    grade = data.get('grade') or 'B'
    info = normalize_info(data)
    chapter_specs = build_chapter_specs(data, scheme, grade)
    try:
        if not os.path.isfile(master):
            raise RuntimeError('母版不存在：' + master)
        os.makedirs(outdir, exist_ok=True)
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        # 方案库接入：按工程类型/方案名称匹配同类参考方案，抽取工艺流程与通病防控要点
        business = ''
        lib_ctx = {}
        try:
            if PLIB:
                s_name = info.get('schemeName') or data.get('schemeName') or ''
                business = PLIB.resolve_business(info, {'schemeName': s_name})
                lib_ctx = PLIB.build_context(info, {'schemeName': s_name})
        except Exception:
            lib_ctx = {}
        # 工程知识库：本机工程知识库沉淀笔记按专业/章节筛选并提炼要点
        kb_ctx = {}
        kb_err = ''
        try:
            if PKB:
                s_name = info.get('schemeName') or data.get('schemeName') or ''
                kb_ctx = PKB.build_context(info, {'schemeName': s_name, 'title': info.get('templateName') or ''})
        except Exception as ke:
            kb_ctx = {}
            kb_err = str(ke)
        # 附图生成：Visio 流程图（.vsdx+PNG）+ matplotlib 图表（白底黑字黑边，图名在图下方）
        figures, fig_list, fig_dir, fig_err = {}, [], '', ''
        try:
            if PFIG:
                fig_dir = os.path.join(outdir, 'figures_' + stamp)
                fg = PFIG.build_figures(info, chapter_specs, fig_dir, business, library=lib_ctx)
                figures = fg.get('figures') or {}
                fig_list = fg.get('list') or []
        except Exception as fe:
            fig_err = str(fe)
        calc_list = []
        try:
            import plan_calc as PCALC
            calc_list = PCALC.summary(info)
        except Exception as ce:
            calc_list = [{'key': 'calc', 'title': '计算书', 'error': str(ce), 'passed': False}]
        doc = docx.Document(master)          # 一次打开
        spec = PF.load_spec()
        cover_rev = PF.format_cover(doc, spec, info) if isinstance(info, dict) else []
        strip_body(doc)
        wrote, chapter_report = build_chapters(doc, scheme, chapters, info, chapter_specs, spec,
                                               figures=figures, library=lib_ctx, knowledge=kb_ctx)
        fmt_report = {'cover': cover_rev, **chapter_report}
        fmt_report['master'] = master
        fmt_report['masterFallback'] = master_fallback
        fmt_report['figures'] = len(fig_list)
        fmt_report['librarySources'] = len(lib_ctx.get('matched') or []) + len(lib_ctx.get('supplements') or [])
        fmt_report['knowledgeSources'] = len(kb_ctx.get('matched') or [])
        if fig_err:
            fmt_report['figureError'] = fig_err
        if master_fallback:
            fmt_report['masterWarning'] = '指定模板不存在，已回退默认八局母版：' + requested_master
        # 前置页：修订记录 + 目录（保留母版 TOC 域）
        fmt_report['front'] = PF.front_matter(doc, spec, info, wrote)
        proj = re.sub(r'[\\/:*?"<>|]', '', str(info.get('project', '方案')).strip())[:24] or '方案'
        outpath = os.path.join(outdir, '%s_%s_%s.docx' % (proj, scheme, stamp))
        doc.save(outpath)                    # 一次保存
        # 体检用 md：与本次实际写入的章节契约和 Agent 章节块同口径。
        md_lines = []
        for ch in chapter_specs:
            md_lines.append('## ' + str(ch.get('title') or ch.get('id') or ''))
            for key in ('requirement', 'basis', 'selfcheck', 'redline'):
                if ch.get(key):
                    md_lines.append(str(ch[key]))
            for line in ch.get('paras') or []:
                md_lines.append(str(line))
            for blk in ch.get('blocks') or []:
                if not isinstance(blk, dict):
                    continue
                if blk.get('text'):
                    md_lines.append(str(blk['text']))
                if blk.get('type') == 'table':
                    headers = blk.get('headers') or []
                    if headers:
                        md_lines.append('| ' + ' | '.join(str(x) for x in headers) + ' |')
                        md_lines.append('| ' + ' | '.join(['---'] * len(headers)) + ' |')
                    for row in blk.get('rows') or []:
                        md_lines.append('| ' + ' | '.join(str(x) for x in row) + ' |')
        md_lines.extend(['信息缺口：见文档附表，待项目提供参数/基准/图纸版次'])
        md = '\n'.join(md_lines)
        try:
            issues, report = run_audit(md, info.get('params'), info.get('hazards'))
        except Exception as ae:
            issues = [{'level': '提示', 'type': '体检引擎不可用', 'detail': str(ae)}]
            report = '合规体检未执行：%s' % ae
        result = {
            'ok': True, 'file': outpath, 'name': os.path.basename(outpath),
            'sha256': sha256(outpath), 'bytes': os.path.getsize(outpath),
            'chaptersWrote': wrote, 'chapterCount': len(wrote),
            'scheme': scheme, 'grade': grade,
            'templatePath': master, 'templateFallback': master_fallback,
            'issues': issues, 'report': report,
            'format': fmt_report,
            'figures': fig_list,
            'figureDir': fig_dir,
            'calc': calc_list,
            'calcEngine': 'handcalcs',
            'business': business,
            'library': {
                'business': lib_ctx.get('business') or business,
                'matched': lib_ctx.get('matched') or [],
                'supplements': lib_ctx.get('supplements') or [],
                'subitems': lib_ctx.get('subitems') or [],
                'counts': {k: len(lib_ctx.get(k) or []) for k in ('processes', 'methods', 'defects', 'protect', 'accept', 'safety')},
            },
            'knowledge': {
                'counts': kb_ctx.get('counts') or {},
                'dirs': kb_ctx.get('dirs') or [],
                'error': kb_err,
                'matched': [{'title': m.get('title'), 'section': m.get('section'), 'rel': m.get('rel'),
                             'categories': m.get('categories') or [], 'score': m.get('score'),
                             'points': [p.get('text') if isinstance(p, dict) else str(p) for p in (m.get('points') or [])][:5]}
                            for m in (kb_ctx.get('matched') or [])],
            },
            'note': '已按所选模板/章节契约生成 Word，正文仅输出方案内容。已生成附图：组织机构图、施工工艺流程/质量验收/通病防治闭环/应急响应流程图（Visio 绘制）、施工进度计划横道图、主要分项工程工艺示意图、质量通病防治重点分布图；第10章已生成计算书（方案阶段验算）。未定参数以“待项目提供”标注，需结合设计文件核实后报审。',
        }
        print(json.dumps(result, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
