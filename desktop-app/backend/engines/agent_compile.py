# -*- coding: utf-8 -*-
"""Agent 协同方案编制流水线（本机降级实现：单 Agent 串行 + 结构化中间产物落盘）。

A1 模板解析 → A2/A3/A4 取证与缺口 → A5/A6/A7 逐章槽位/正文/可视化配额 →
A8 合规审查 → A9 排版交付（复用 plan_compile.py + plan_format.py）。

事实原则：未取证内容进入 gaps，不编造工程参数；逐章规则来自前端模板契约与
plan-data/章节编制规则.json。所有中间结果按 runId 落盘，供页面回读和审计。
"""
import sys
import os
import re
import json
import datetime
import subprocess

sys.stdout.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(HERE)
DESKTOP = os.path.dirname(BACKEND)
PLAN_DATA = os.path.join(HERE, 'plan-data')
WORKBENCH = os.environ.get('ENG_WORKBENCH', r'E:\DeepSeek工作区\engineering-workbench')
if not os.path.isdir(PLAN_DATA):
    PLAN_DATA = os.path.join(WORKBENCH, 'plan-data')
COMPILE_PY = os.path.join(HERE, 'plan_compile.py')
ARTIFACTS = os.path.join(DESKTOP, 'artifacts')
try:
    import plan_library as PLIB
except Exception:
    PLIB = None
try:
    import plan_defects as PDEF
except Exception:
    PDEF = None
try:
    import plan_knowledge as PKB
except Exception:
    PKB = None
os.makedirs(ARTIFACTS, exist_ok=True)
PY = sys.executable

ORDER31 = [
    ('工程概况', ['概况', '工程简介']),
    ('编制依据', ['依据']),
    ('施工计划', ['计划', '进度']),
    ('施工工艺技术', ['工艺', '方法', '技术']),
    ('施工安全保证措施', ['安全', '保证措施']),
    ('施工管理及作业人员配备和分工', ['管理', '人员', '分工', '组织']),
    ('验收要求', ['验收']),
    ('应急处置措施', ['应急']),
    ('计算书及相关施工图纸', ['计算', '附图', '图纸']),
]
VISUAL_MATRIX = {
    'list': '表格', 'param': '参数对照表', 'flow': '流程图', 'schedule': '横道图+计划表',
    'space': 'CAD裁切标注图', 'detail': '节点详图', 'org': '组织机构图+职责表',
    'compare': '图表', 'calc': '计算简图+结论卡',
}
OBSOLETE = [
    ('建质〔2009〕87号', '已被建办质〔2018〕31号替代'),
    ('JGJ 130-2001', '已被 JGJ/T 130-2011 替代'),
    ('GB 50300-2001', '已被 GB 50300-2013 替代'),
    ('JGJ 59-2005', '已被 JGJ 59-2011 替代'),
    ('GB 50210-2001', '已被 GB 50210-2018 替代'),
    ('GB/T 1499.1-2017', '已被 GB/T 1499.1-2024 替代'),
    ('GB 175-2007', '已被 GB 175-2023 替代'),
    ('JGJ 46-2005', '已被 JGJ/T 46-2024 替代'),
]

FIELD_LABELS = [
    ('project', '工程名称', 'P0'),
    ('ptype', '工程类型', 'P1'),
    ('location', '工程地点', 'P1'),
    ('unit', '施工单位', 'P1'),
    ('author', '编制人', 'P2'),
    ('date', '编制日期', 'P2'),
    ('scope', '施工范围', 'P1'),
    ('baseline', '进度/资料基准', 'P1'),
]


def load_json(name, default=None):
    for base in (PLAN_DATA, os.path.join(WORKBENCH, 'plan-data')):
        p = os.path.join(base, name)
        try:
            with open(p, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return default


def run_dir(run_id):
    safe = re.sub(r'[^A-Za-z0-9_-]', '_', str(run_id or 'run'))
    d = os.path.join(ARTIFACTS, safe)
    os.makedirs(d, exist_ok=True)
    return d


def put(run_id, name, data):
    p = os.path.join(run_dir(run_id), name + '.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def get(run_id, name):
    p = os.path.join(run_dir(run_id), name + '.json')
    if os.path.isfile(p):
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    return None


def log(run_id, agent, action, detail):
    arr = get(run_id, 'compileLog') or []
    arr.append({'ts': datetime.datetime.now().isoformat(timespec='seconds'),
                'agent': agent, 'action': action, 'detail': detail})
    return put(run_id, 'compileLog', arr)


def _clean(v):
    if v is None:
        return ''
    if isinstance(v, (list, tuple)):
        return ' | '.join(_clean(x) for x in v if _clean(x))
    return str(v).strip()


def normalize_params(rows):
    out = []
    for i, row in enumerate(rows or []):
        if isinstance(row, dict):
            item = {
                'name': _clean(row.get('name') or row.get('param')),
                'source': _clean(row.get('source') or row.get('sourceRef') or row.get('出处')),
                'value': _clean(row.get('value') or row.get('val') or row.get('参数值')),
            }
        elif isinstance(row, (list, tuple)):
            vals = [_clean(x) for x in row]
            item = {'name': vals[0] if vals else '',
                    'source': vals[1] if len(vals) > 1 else '',
                    'value': vals[2] if len(vals) > 2 else (' | '.join(vals[1:]) if len(vals) > 1 else '')}
        else:
            continue
        if item['name']:
            out.append(item)
    return out


def normalize_hazards(rows):
    out = []
    keys = ['name', 'location', 'needExpert', 'owner', 'deadline']
    for row in rows or []:
        if isinstance(row, dict):
            item = {k: _clean(row.get(k) or row.get(zh)) for k, zh in
                    [('name', '名称'), ('location', '部位'), ('needExpert', '是否需专家论证'),
                     ('owner', '责任人'), ('deadline', '时限')]}
        elif isinstance(row, (list, tuple)):
            vals = [_clean(x) for x in row]
            item = {k: (vals[i] if i < len(vals) else '') for i, k in enumerate(keys)}
        else:
            continue
        if item['name']:
            out.append(item)
    return out


def normalize_info(b):
    info = b.get('info') if isinstance(b.get('info'), dict) else {}
    info = dict(info)
    for k, _, _ in FIELD_LABELS:
        if not info.get(k) and b.get(k):
            info[k] = b.get(k)
    info['params'] = normalize_params(info.get('params') if info.get('params') is not None else b.get('params'))
    info['hazards'] = normalize_hazards(info.get('hazards') if info.get('hazards') is not None else b.get('hazards'))
    return info


def _norm_title(title):
    t = _clean(title)
    t = re.sub(r'^第[一二三四五六七八九十百0-9]+章\s*', '', t)
    t = re.sub(r'^\d+(?:\.\d+)*[、.\s]*', '', t)
    return re.sub(r'[\s—\-_：:，,。；;]+', '', t).lower()


def load_rule_index():
    rules = load_json('章节编制规则.json', {}) or {}
    chapters = rules.get('chapters') if isinstance(rules, dict) else {}
    by_no, by_name = {}, []
    if isinstance(chapters, dict):
        for key, rule in chapters.items():
            if not isinstance(rule, dict):
                continue
            no = _clean(rule.get('chapter') or key.replace('ch', ''))
            by_no[str(no)] = rule
            by_name.append(rule)
    elif isinstance(chapters, list):
        by_name = [x for x in chapters if isinstance(x, dict)]
        for i, rule in enumerate(by_name, 1):
            by_no[str(rule.get('chapter') or i)] = rule
    general = load_json('编制规则.json', {}) or {}
    general_chapters = general.get('chapters') if isinstance(general, dict) else []
    return by_no, by_name, general_chapters if isinstance(general_chapters, list) else []


def match_chapter_rule(title, index, frontend_rules=None):
    by_no, by_name, general = load_rule_index()
    nt = _norm_title(title)
    candidates = []
    for rule in (frontend_rules or []):
        if isinstance(rule, dict):
            candidates.append(rule)
    for rule in by_name:
        candidates.append(rule)
    for rule in general:
        if isinstance(rule, dict):
            candidates.append(rule)
    for rule in candidates:
        names = [rule.get('name'), rule.get('title'), rule.get('chapterName')]
        for name in names:
            nn = _norm_title(name)
            if nn and (nn == nt or nn in nt or nt in nn):
                return rule
    return by_no.get(str(index + 1)) or (by_name[index] if index < len(by_name) else {}) or {}


def extract_rule_fields(rule):
    if not isinstance(rule, dict):
        return {}
    req = rule.get('requirement')
    if isinstance(req, list):
        req = '；'.join(_clean(x) for x in req if _clean(x))
    sections = rule.get('sections') or []
    section_fmt = []
    for s in sections if isinstance(sections, list) else []:
        if isinstance(s, dict):
            section_fmt.append('{no} {name}：{format}'.format(
                no=_clean(s.get('no')), name=_clean(s.get('name')), format=_clean(s.get('format'))))
    tables = rule.get('tables') or rule.get('table_specs') or []
    table_names = []
    for t in tables:
        if isinstance(t, dict):
            table_names.append(_clean(t.get('name') or t.get('id')))
        else:
            table_names.append(_clean(t))
    redlines = rule.get('redlines') or []
    if isinstance(redlines, list):
        redlines = '；'.join(_clean(x) for x in redlines if _clean(x))
    return {
        'requirement': _clean(req or rule.get('requirements')),
        'basis': _clean(rule.get('basis') or rule.get('source_spec') or rule.get('basisText')),
        'selfcheck': _clean(rule.get('selfcheck') or rule.get('selfCheck')),
        'redline': _clean(redlines or rule.get('redline')),
        'tables': '、'.join(x for x in table_names if x),
        'format': _clean(rule.get('title_format') or rule.get('body_format')),
        'sections': section_fmt,
        'source': _clean(rule.get('source_spec') or rule.get('chapterSource') or '章节编制规则.json'),
    }


def build_spec(b):
    run_id = b.get('runId') or ('ac-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S%f')[:-3])
    raw_chapters = b.get('chapters') or []
    frontend_rules = b.get('chapterRules') or b.get('rulesForGrade') or []
    chapters = []
    for i, c in enumerate(raw_chapters):
        if isinstance(c, str):
            title = c
            cid = 'ch%d' % (i + 1)
            raw_rule = {}
        elif isinstance(c, dict):
            title = _clean(c.get('title') or c.get('name') or c.get('chapterName') or ('章节%d' % (i + 1)))
            cid = _clean(c.get('id') or c.get('key') or c.get('chapterKey') or ('ch%d' % (i + 1)))
            raw_rule = c
        else:
            title, cid, raw_rule = '章节%d' % (i + 1), 'ch%d' % (i + 1), {}
        matched = match_chapter_rule(title, i, frontend_rules)
        rule = extract_rule_fields({**(matched if isinstance(matched, dict) else {}), **raw_rule})
        chapters.append({
            'no': _clean(raw_rule.get('no') or raw_rule.get('chapter') or (i + 1)),
            'key': cid,
            'id': cid,
            'title': title,
            'requirement': rule.get('requirement', ''),
            'basis': rule.get('basis', ''),
            'selfcheck': rule.get('selfcheck', ''),
            'redline': rule.get('redline', ''),
            'tables': rule.get('tables', ''),
            'format': rule.get('format', ''),
            'sections': rule.get('sections', []),
            'ruleSource': rule.get('source', ''),
        })
    info = load_json('pipeline_contract.json', {}) or {}
    spec = {
        'runId': run_id,
        'grade': b.get('grade', 'B'),
        'scheme': b.get('scheme', 'cscec'),
        'schemeKey': b.get('schemeKey', ''),
        'schemeName': b.get('schemeName', ''),
        'ruleGroup': b.get('ruleGroup', ''),
        'templatePath': b.get('templatePath', ''),
        'templateName': b.get('templateName', ''),
        'project': b.get('project', ''),
        'output_dir': b.get('output_dir', ''),
        'chapters': chapters,
        'parentContract': 'plan-data/pipeline_contract.json',
        'order31': ORDER31,
        'visualMatrix': VISUAL_MATRIX,
        'contractKeys': list(info.keys())[:20],
        'createdAt': datetime.datetime.now().isoformat(timespec='seconds'),
    }
    put(run_id, 'templateSpec', spec)
    log(run_id, 'A1 模板解析', '完成', '章节 %d；模板=%s' % (len(chapters), spec['templateName'] or spec['templatePath'] or '默认母版'))
    return {'ok': True, 'data': spec}


def build_facts(b):
    run_id = b.get('runId')
    info = normalize_info(b)
    facts, gaps = [], []
    for k, label, level in FIELD_LABELS:
        v = _clean(info.get(k))
        if v:
            facts.append({'factId': 'F-' + k, 'name': label, 'value': v,
                          'sourceType': 'user', 'sourceRef': 'form.' + k,
                          'locator': '项目信息', 'confidence': 1.0})
        else:
            gaps.append({'gapId': 'GAP-%s' % k.upper(), 'field': k, 'name': label,
                         'reason': '用户未提供，不编造', 'blockLevel': level,
                         'sourceRef': 'form.' + k, 'locator': '第3步项目信息'})
    for i, p in enumerate(info.get('params') or []):
        facts.append({'factId': 'F-P%d' % i, 'name': p.get('name', ''), 'value': p.get('value', ''),
                      'sourceType': 'user', 'sourceRef': p.get('source') or 'paramsText',
                      'locator': '定值参数第%d行' % (i + 1), 'confidence': 1.0})
    for i, h in enumerate(info.get('hazards') or []):
        facts.append({'factId': 'F-H%d' % i, 'name': '危险源：' + h.get('name', ''),
                      'value': '；'.join(x for x in [h.get('location'), h.get('needExpert'), h.get('owner'), h.get('deadline')] if x),
                      'location': h.get('location', ''), 'needExpert': h.get('needExpert', ''),
                      'owner': h.get('owner', ''), 'deadline': h.get('deadline', ''),
                      'sourceType': 'user', 'sourceRef': 'hazardsText', 'locator': '危大清单第%d行' % (i + 1),
                      'confidence': 1.0})
    for i, d in enumerate(b.get('drawings') or []):
        path = d.get('path') if isinstance(d, dict) else str(d)
        if path:
            facts.append({'factId': 'F-D%d' % i, 'name': '设计图纸', 'value': path,
                          'sourceType': 'drawing', 'sourceRef': path, 'locator': '图纸路径', 'confidence': 0.8})
    citations = b.get('citations') or []
    for i, c in enumerate(citations):
        if isinstance(c, dict) and c.get('code'):
            facts.append({'factId': 'F-C%d' % i, 'name': '规范条文 ' + str(c.get('code')),
                          'value': _clean(c.get('excerpt') or c.get('article')),
                          'sourceType': 'code_strong', 'sourceRef': str(c.get('code')),
                          'locator': str(c.get('article') or '条文'), 'confidence': 1.0})

    conflicts = []
    param_map = {}
    for p in info.get('params') or []:
        param_map.setdefault(p['name'], []).append(p)
    for name, rows in param_map.items():
        values = {r.get('value') for r in rows if r.get('value')}
        if len(values) > 1:
            conflicts.append({'conflictId': 'C-' + re.sub(r'\W+', '_', name)[:24],
                              'name': name, 'values': sorted(values),
                              'policy': '同一参数必须统一为唯一基准，未澄清前不得作为定稿值',
                              'reason': '发现多套取值'})
    citation_text = '\n'.join(_clean(c) for c in citations)
    for old, new in OBSOLETE:
        if old in citation_text:
            conflicts.append({'conflictId': 'OBS-' + re.sub(r'\W+', '_', old)[:20],
                              'name': old, 'values': [new], 'policy': '替换为现行有效版本',
                              'reason': '引用规范已废止或被替代'})

    library = {}
    try:
        if PLIB:
            library = PLIB.build_context(info, {'schemeName': b.get('schemeName') or b.get('templateName') or ''})
            for i, m in enumerate(library.get('matched') or []):
                facts.append({'factId': 'F-LIB%d' % i,
                              'name': '方案库同类方案：' + str(m.get('name') or '')[:60],
                              'value': '%s / %s / %s' % (m.get('business') or '', m.get('grade') or '', m.get('kind') or ''),
                              'sourceType': 'plan_library', 'sourceRef': m.get('path') or '',
                              'locator': '方案库匹配第%d份' % (i + 1), 'confidence': 0.7})
    except Exception:
        library = {}
    knowledge = {}
    try:
        if PKB:
            knowledge = PKB.build_context(info, {'schemeName': b.get('schemeName') or b.get('templateName') or '',
                                                 'title': b.get('templateName') or ''})
            for i, m in enumerate((knowledge.get('matched') or [])[:10]):
                pts = m.get('points') or []
                val = '；'.join((p.get('text') if isinstance(p, dict) else str(p))[:90] for p in pts[:2])
                facts.append({'factId': 'F-KB%d' % i,
                              'name': '知识库笔记：' + str(m.get('title') or '')[:48],
                              'value': val or '工程经验条目',
                              'sourceType': 'knowledge_base', 'sourceRef': m.get('path') or '',
                              'locator': '%s / %s' % (m.get('section') or 'top', ','.join(m.get('categories') or [])),
                              'confidence': 0.7})
    except Exception:
        knowledge = {}
    fb = {'runId': run_id, 'facts': facts, 'gaps': gaps, 'conflicts': conflicts,
          'info': info, 'library': library, 'knowledge': knowledge,
          'priority': ['user', 'drawing', 'code_strong', 'calc', 'template', 'generic'],
          'createdAt': datetime.datetime.now().isoformat(timespec='seconds')}
    put(run_id, 'factBase', fb)
    log(run_id, 'A2/A3/A4 取证', '完成', '事实 %d · 缺口 %d · 冲突 %d' % (len(facts), len(gaps), len(conflicts)))
    if library:
        log(run_id, 'A2 方案库匹配', '完成', PLIB.brief(library) if PLIB else '')
    if knowledge:
        log(run_id, 'A2 知识库检索', '完成', PKB.brief(knowledge) if PKB else '')
    return {'ok': True, 'data': {'factBase': fb, 'facts': facts, 'gaps': gaps, 'conflicts': conflicts,
                                 'library': library, 'knowledge': knowledge}}


def slots(name):
    s = [{'type': 'text', 'name': '本章编制说明', 'required': True},
         {'type': 'citation', 'name': '规范条文依据', 'required': True}]
    if any(k in name for k in ('概况', '范围', '特点')):
        s += [{'type': 'table', 'name': '工程概况一览表'}, {'type': 'param', 'name': '关键设计参数对照表'}]
    if '依据' in name:
        s.append({'type': 'table', 'name': '编制依据一览表（现行有效）'})
    if any(k in name for k in ('部署', '组织', '管理', '分工')):
        s += [{'type': 'org', 'name': '组织机构图'}, {'type': 'table', 'name': '岗位职责与人员配备表'}]
    if any(k in name for k in ('计划', '进度')):
        s.append({'type': 'schedule', 'name': '施工进度横道图与计划表'})
    if any(k in name for k in ('工艺', '方法', '技术')):
        s += [{'type': 'flow', 'name': '施工工艺流程图'}, {'type': 'param', 'name': '工序参数控制表'}]
    if any(k in name for k in ('安全', '应急', '保证')):
        s += [{'type': 'list', 'name': '风险辨识与管控清单'}, {'type': 'flow', 'name': '应急响应流程图'}]
    if any(k in name for k in ('验收', '计算')):
        s.append({'type': 'calc', 'name': '验收标准与计算结论卡'})
    return s


def _chapter_kind(title):
    """按章节标题归类：1-4 章由 plan_format 标准渲染器负责，5-10 章生成可读正文。"""
    t = _clean(title)
    if '依据' in t:
        return 'basis'
    if '概况' in t:
        return 'overview'
    if '部署' in t or '施工安排' in t:
        return 'deploy'
    if '进度' in t or '施工计划' in t:
        return 'schedule'
    if '准备' in t:
        return 'prepare'
    if '方法' in t or '工艺' in t:
        return 'method'
    if '验收' in t:
        return 'accept'
    if '管理计划' in t or '保证措施' in t or '管理措施' in t:
        return 'manage'
    if '应急' in t:
        return 'emergency'
    if '附图' in t or '计算' in t or '图纸' in t:
        return 'drawing'
    return 'generic'


def _chapter_number(ch, seq):
    raw = _clean(ch.get('no'))
    m = re.search(r'(\d+)', raw) or re.search(r'^\s*第?(\d+)', _clean(ch.get('title')))
    if m:
        return m.group(1)
    cn = {'一': '1', '二': '2', '三': '3', '四': '4', '五': '5', '六': '6',
          '七': '7', '八': '8', '九': '9', '十': '10'}
    m2 = re.search(r'第([一二三四五六七八九十]+)章', _clean(ch.get('title')))
    if m2 and m2.group(1) in cn:
        return cn[m2.group(1)]
    return str(seq)


def _fact_value(facts, fid, default=''):
    for f in facts or []:
        if f.get('factId') == fid and f.get('value'):
            return _clean(f.get('value'))
    return default


def _fact_list(facts, prefix):
    return [f for f in (facts or []) if str(f.get('factId', '')).startswith(prefix) and f.get('value')]


def _fact_hazards(facts):
    """把 F-H* 事实还原成危大/危险源行（用于第6、8章表格）。"""
    out = []
    for f in facts or []:
        if str(f.get('factId', '')).startswith('F-H') and f.get('name'):
            out.append({'name': re.sub(r'^危险源：', '', str(f.get('name'))),
                        'location': f.get('location') or '', 'needExpert': f.get('needExpert') or '',
                        'owner': f.get('owner') or '', 'deadline': f.get('deadline') or ''})
    return out


def _p(slot, text):
    return {'type': 'p', 'slot': slot, 'text': text}


def _h2(slot, text):
    return {'type': 'h2', 'slot': slot, 'text': text}


def _h3(slot, text):
    return {'type': 'h3', 'slot': slot, 'text': text}


def _tbl(slot, caption, headers, rows, widths):
    return [{'type': 'caption', 'slot': slot, 'text': caption},
            {'type': 'table', 'slot': slot, 'headers': headers, 'rows': rows, 'widths': widths}]


def _fig(slot, key, caption):
    """附图块：排版阶段由 plan_figures 生成的 PNG 替换为图片（图在上、图名在下）。"""
    return {'type': 'figure', 'slot': slot, 'key': key, 'text': caption}


def _short_name(name):
    if PLIB:
        try:
            s = PLIB.short_name(name)
            if s:
                return s
        except Exception:
            pass
    s = re.sub(r'\.(docx?|pdf)$', '', str(name or ''), flags=re.I)
    s = re.sub(r'[（(]\s*\d+\s*[）)]$', '', s).strip()
    if len(s) > 36:
        s = s[-36:]
    return s or '方案库参考方案'


def _lib_names(lib, n=5):
    lib = lib or {}
    names = [str(m.get('display') or _short_name(m.get('name'))) for m in (lib.get('matched') or [])[:n]]
    return '；'.join(names)


def _kb_pts(kb, cats, keywords=None, limit=5, per_entry=2):
    if not PKB:
        return []
    try:
        return PKB.points_for(kb, cats, keywords=keywords, limit=limit, per_entry=per_entry)
    except Exception:
        return []


def _kb_title(t, n=30):
    """知识库笔记标题：截断时不留半个括号（如“实测实量判定：…（2026-12-05”）。"""
    s = _clean(t)
    if s.count('（') > s.count('）') and '（' in s:
        s = s[:s.rfind('（')].strip(' ：:·-')
    if len(s) > n:
        s = s[:n - 1] + '…'
    return s


def _kb_titles(kb, cats=None, n=4):
    out = []
    for m in ((kb or {}).get('matched') or []):
        if cats and not any(c in (m.get('categories') or []) for c in cats):
            continue
        out.append(str(m.get('title') or '')[:28])
        if len(out) >= n:
            break
    return '；'.join(out)


def _kb_apply(cats):
    if not PKB:
        return '第1章1.1'
    for c in cats or []:
        if c in PKB.CAT_APPLY:
            return PKB.CAT_APPLY[c]
    return '第1章1.1'


def source_rows(library, knowledge, max_kb=10):
    """表1.3-1 / 表10-3 通用行：方案库主参考/专题参考 + 工程知识库命中笔记（[序号, 来源, 条目, 采纳要点, 应用章节]）。"""
    rows = []
    lib = library or {}
    kb = knowledge or {}
    for m in (lib.get('matched') or []):
        tc = m.get('topicCounts') or {}
        if tc:
            pts = '工艺流程%d条 / 施工要点%d条 / 通病防控%d条 / 验收%d条' % (
                tc.get('process', 0), tc.get('method', 0), tc.get('quality', 0), tc.get('accept', 0))
        elif m.get('note'):
            pts = str(m.get('note'))
        else:
            pts = '同类工程方案（%s/%s）' % (m.get('business') or '', m.get('kind') or '')
        rows.append(['方案库·主参考方案', m.get('display') or _short_name(m.get('name')), pts, '第6章6.2、第8章8.8'])
    topic_zh = {'protect': '成品保护', 'accept': '检验批划分', 'test': '检测'}
    for m in (lib.get('supplements') or []):
        tp = m.get('topic') or ''
        tc = m.get('topicCounts') or {}
        cnt = sum(v for k, v in tc.items() if k == ('protect' if tp == 'protect' else 'accept')) or sum(tc.values())
        rows.append(['方案库·专题参考（%s）' % topic_zh.get(tp, '专题'),
                     m.get('display') or _short_name(m.get('name')),
                     '%s专题要点 %d 条' % (topic_zh.get(tp, '专题'), cnt),
                     '第7章7.6、第8章8.6' if tp in ('protect', 'accept') else '第7章7.1'])
    for m in (kb.get('matched') or [])[:max_kb]:
        pts = m.get('points') or []
        first = ''
        if pts:
            p0 = pts[0]
            first = (p0.get('text') if isinstance(p0, dict) else str(p0)) or ''
        sec = m.get('section') or ''
        src = '工程知识库（wiki）' if sec.startswith('wiki') else ('工程知识库（raw）' if sec.startswith('raw') else '工程知识库（笔记）')
        rows.append([src, str(m.get('title') or '')[:40], (first or '工程编制经验要点')[:100],
                     _kb_apply(m.get('categories'))])
    return [[str(i)] + r for i, r in enumerate(rows, 1)]


def _lib_two(lib, text_key='fill'):
    """方案库匹配说明（业务类别 + 参考方案名称）。"""
    lib = lib or {}
    names = '；'.join(str(m.get('display') or _short_name(m.get('name'))) for m in (lib.get('matched') or [])[:5])
    return str(lib.get('business') or '相关专业'), names


def _blocks_prepare(n, ctx):
    """第五章 施工准备与资源配置计划：正文 + 表5-1/表5-2，引用第4章已列资源表，避免重复造表。"""
    s = '施工准备与资源配置'
    P = '待项目提供'
    blocks = [
        _h2(s, '%s.1  施工准备' % n),
        _p(s, '施工准备按“技术准备、现场准备、物资准备、人员准备”四条主线同步推进，由项目总工统一组织、各专业工程师分工负责。'
              '技术文件准备、测量准备及检（试）验计划详见第4章4.2节相应表格，本章不再重复列项；施工准备工作的内容、完成时间及责任人见表%s-1。' % n),
    ]
    blocks += _tbl(s, '表%s-1  施工准备工作计划表' % n,
                   ['序号', '准备工作', '主要内容', '完成时间', '责任人'],
                   [['1', '图纸会审与设计交底', '组织各专业会审施工图，形成图纸会审记录并完成设计交底，明确设计变更及技术核定流程', P, P],
                    ['2', '施工方案编制与审批', '完成施工组织设计及专项施工方案编制、内部审核与报审；危大工程专项方案按规定组织专家论证', P, P],
                    ['3', '技术交底与安全交底', '按公司、项目部、班组三级分级交底，交底内容书面化并履行签字手续', P, P],
                    ['4', '测量控制网布设与复核', '复核交接桩点，建立平面及高程控制网，测量成果报监理复核', P, P],
                    ['5', '临时设施及临水临电', '按施工平面布置搭设办公、加工、材料堆场及临时用电系统，验收合格后投入使用', P, P],
                    ['6', '材料设备采购与进场验收', '编制进场计划，落实合格供应商，进场验收、见证取样及复验', P, P],
                    ['7', '劳动力进场与教育培训', '办理实名制登记，完成三级安全教育、岗位技能培训及特种作业人员证件核验', P, P],
                    ['8', '试验与计量准备', '确定检测机构，计量器具检定校准并在有效期内使用', P, P]],
                   [0.9, 2.6, 7.4, 2.5, 2.5])
    blocks += [
        _p(s, '上述准备工作实行清单化销项管理：每项准备工作明确责任人、完成时限和验证资料，完成一项、验收一项、销项一项；'
              '未完成或验收不合格的，不得进入相应工序施工。施工准备完成情况作为开工条件核查和首次工地例会的检查内容。'),
        _h2(s, '%s.2  资源配置计划' % n),
        _p(s, '本工程劳动力、施工机械、施工机具及主要材料的配置计划分别见表4.3.1-1、表4.3.2-1、表4.3.2-2和表4.3.3-1，'
              '其数量、规格及进出场时间与第3章资源供应安排、第4章施工进度计划保持同一基准。施工过程中按周计划动态调配，主要资源的配置依据及调整原则见表%s-2。' % n),
    ]
    blocks += _tbl(s, '表%s-2  主要资源配置及动态管理表' % n,
                   ['资源类别', '配置依据', '配置计划', '动态调整原则', '责任人'],
                   [['劳动力', '施工进度计划、工程量及劳动定额', '见表4.3.1-1', '按周计划及工作面移交情况增减，关键工序优先保障', P],
                    ['主要材料及周转材料', '施工图预算、材料计划及进场批次', '见表4.3.3-1', '按施工进度分批进场，库存量满足连续施工需要并控制损耗', P],
                    ['施工机械', '施工方案、工程量及工期要求', '见表4.3.2-1', '根据施工阶段及作业面变化及时进退场，提高设备利用率', P],
                    ['施工机具及计量器具', '分项工程施工方法及质量检测需要', '见表4.3.2-2', '定期检查维护，计量器具在检定有效期内使用', P],
                    ['安全防护及应急物资', '危大工程清单、安全防护标准及应急预案', '见表9-3', '进场即配齐，损耗后及时补充，每月盘点一次', P]],
                   [2.4, 3.4, 2.2, 5.8, 2.6])
    blocks += [
        _h2(s, '%s.3  资源动态管理要求' % n),
        _p(s, '（1）计划管理：以总进度计划为纲，编制月计划、周计划及劳动力、材料、机械进场计划，经项目总工审核、项目经理批准后执行。'),
        _p(s, '（2）过程监控：每周对资源实际投入与计划进行对比分析，出现劳动力不足、材料到场滞后或机械故障等情况时，及时分析原因并采取增加资源、调整工序搭接或优化作业时间等措施。'),
        _p(s, '（3）分包与劳务管理：劳务及专业分包人员纳入项目统一管理，执行实名制考勤、工资支付监管和进退场手续，特种作业人员持证上岗并核验证件有效性。'),
        _p(s, '（4）资源节约：合理安排施工顺序，减少材料二次搬运和周转材料闲置；实行限额领料，余料及时回收利用，降低资源消耗。'),
    ]
    return blocks


DEFAULT_FLOWS = {
    '装饰装修': [
        ['吊顶工程', '图纸深化排版 → 弹标高线 → 吊杆及龙骨安装 → 机电管线配合 → 隐蔽验收 → 石膏板（硅酸钙板）安装 → 板缝处理 → 涂料饰面'],
        ['轻质隔墙', '弹线定位 → 沿地、沿顶龙骨安装 → 竖龙骨及通贯横撑安装 → 门窗洞口加固 → 机电管线敷设 → 隐蔽验收 → 面板安装 → 板缝防裂处理'],
        ['抹灰工程', '基层清理湿润 → 甩浆拉毛（刷界面剂） → 贴灰饼、冲筋 → 分层抹灰 → 阴阳角找方 → 养护'],
        ['地面工程', '基层清理 → 找平层施工 → 弹线排版 → 干硬性砂浆结合层 → 铺贴面层 → 敲实找平 → 养护 → 勾缝'],
        ['涂饰工程', '基层清理 → 腻子批刮打磨 → 底漆涂刷 → 面漆涂刷 → 检查修补'],
        ['门窗工程', '洞口复测 → 框就位校正 → 固定片固定 → 塞缝 → 密封胶收口 → 扇及玻璃安装 → 五金调试'],
        ['防水工程', '基层清理修补 → 阴阳角圆弧及附加层 → 大面涂膜（薄涂多遍） → 闭水（淋水）试验 → 保护层施工'],
    ],
    '照明亮化': [
        ['灯杆基础', '灯位复核放线 → 基坑开挖及验槽 → 垫层施工 → 钢筋笼及地脚螺栓预埋 → 电缆保护管预埋 → 混凝土浇筑振捣 → 养护 → 基础复测'],
        ['电缆保护管及手孔井', '管沟开挖 → 基底处理 → 保护管敷设及接口连接 → 手孔井砌筑 → 管口封堵 → 隐蔽验收 → 分层回填夯实'],
        ['电缆敷设', '管内清孔 → 电缆盘检查 → 管内穿线（穿引线） → 电缆敷设及标识 → 绝缘电阻测试 → 端头制作'],
        ['灯杆组立', '灯杆及附件检查 → 吊装设备就位 → 灯杆吊装就位 → 法兰盘对孔 → 垂直度校正 → 双螺母紧固 → 法兰防水封堵 → 接地连接'],
        ['灯具安装', '灯具及光源检查 → 灯臂（支架）安装 → 灯具就位固定 → 调光角度校正 → 防水接线 → 回路编号标识'],
        ['配电箱及接地系统', '基础及箱体安装 → 箱内电器安装 → 电缆进线及接线 → 接地扁钢及接地极连接 → 绝缘及接地电阻测试 → 端子标识'],
        ['通电调试', '回路绝缘复核 → 分级送电 → 分区通电试运行 → 亮灯率及电流检测 → 时控（光控）参数整定 → 调试记录签认'],
    ],
}
DEFAULT_FLOW_FALLBACK = [['主要分项工程', '施工准备 → 测量放线 → 基层（基础）处理 → 主体施工 → 细部收口 → 自检报验']]

DEFAULT_PARAMS = {
    '装饰装修': [
        ['吊杆间距', '不大于1200mm', 'GB 50210-2018', '吊杆距主龙骨端部不大于300mm；吊杆长度大于1500mm设反支撑'],
        ['主、次龙骨间距', '主龙骨≤1200mm，次龙骨≤600mm', 'GB 50210-2018及设计文件', '按设计排版图施工，起拱按短向跨度1/200～1/300控制'],
        ['吊顶表面平整度', '≤3mm/2m', 'GB 50210-2018', '2m靠尺及塞尺检查'],
        ['抹灰层每遍厚度', '≤8mm', 'GB 50210-2018', '分层抹灰，不同基层交接处挂≥300mm宽耐碱玻纤网格布'],
        ['防水蓄水试验', '≥24h无渗漏', 'JGJ 298-2013', '防水层完成后做蓄水试验，合格后施工保护层'],
        ['地面砖空鼓', '不允许空鼓', 'GB 50209-2010', '小锤敲击检查，发现空鼓返工重铺'],
    ],
    '照明亮化': [
        ['灯具防护等级', '不低于IP65（按设计）', 'CJJ 45-2015及设计文件', '灯具进场核对型号、功率、防护等级及3C认证'],
        ['灯杆垂直度偏差', '≤杆高的0.3%', 'CJJ 89-2012', '经纬仪或铅垂仪校正，法兰盘双螺母紧固'],
        ['地脚螺栓预埋偏位', '≤2mm', 'CJJ 89-2012', '采用定位钢板固定，基础混凝土强度不低于设计值'],
        ['电缆绝缘电阻', '≥0.5MΩ', 'GB 50303-2015 第12章', '逐回路测量并记录，不合格不得通电'],
        ['接地电阻', '≤4Ω（设计有要求时按设计）', 'GB 50303-2015、CJJ 89-2012', '接地电阻测试仪检测，灯杆外壳及金属管线可靠接地'],
        ['通电试运行', '≥24h，亮灯率100%', 'GB 50303-2015 第21章', '实测回路电流与设计值偏差不大于10%'],
    ],
}

DEFAULT_HAZARDS = {
    '照明亮化': [
        ['吊装作业（灯杆组立）', '道路及广场灯杆安装区段', '按单件起吊重量及设备参数判定', '汽车吊支腿全伸并垫设路基板；吊点按灯杆重心设置，设溜绳控制；作业区设围挡警戒，专人指挥，严禁超载和斜吊', '项目总工、专职安全员'],
        ['临时用电', '配电箱、电缆敷设及通电调试作业面', '按临时用电组织设计执行', 'TN-S 三相五线制，三级配电两级漏电保护；停电验电挂牌上锁后接线，绝缘电阻及接地电阻测试合格后送电', '电气施工员、专职安全员'],
        ['高处作业', '灯杆灯具安装、高空作业车作业', '按作业高度判定', '作业人员系挂全身式安全带并高挂低用，佩戴安全帽；高空作业车支腿稳固、设警戒区，恶劣天气停止作业', '施工员、专职安全员'],
    ],
    '装饰装修': [
        ['脚手架及操作平台', '吊顶、墙面高处作业区', '按搭设高度判定', '按专项方案搭设并验收挂牌；设置连墙件、剪刀撑及防护栏杆；平台锁定脚轮，严禁超载及载人移动', '项目总工、专职安全员'],
        ['临时用电', '楼层配电箱及末端电源', '按临时用电组织设计执行', '三级配电两级漏电保护，电缆架空或穿管保护，潮湿场所采用安全电压照明', '电气施工员、专职安全员'],
        ['高处作业及动火作业', '临边、洞口及吊顶内焊接作业', '按作业条件判定', '临边洞口防护到位，安全带高挂低用；动火作业办理审批，配备灭火器材并设看火人', '施工员、专职安全员'],
    ],
}


def _biz_key(business):
    b = str(business or '')
    if b == '装饰装修':
        return '装饰装修'
    if b in ('照明亮化', '机电安装', '智能化'):
        return '照明亮化'
    return ''


def _blocks_method(n, ctx):
    """第六章 施工方法及工艺要求：工艺流程、施工方法、参数表、危大管控、工艺图示、操作与检验要求（纯方案内容）。"""
    s = '施工方法及工艺'
    params = ctx.get('params') or []
    hazards = ctx.get('hazards') or []
    lib = ctx.get('library') or {}
    business = str(lib.get('business') or '')
    bizk = _biz_key(business)
    lib_procs = [x for x in (lib.get('processes') or []) if _clean(x.get('part')) and _clean(x.get('flow'))]
    lib_methods = lib.get('methods') or []
    subitems = [x for x in (lib.get('subitems') or []) if x.get('cat')]

    # 表6-1 行：通用工序 + 按分项工程组织的工艺流程
    flow_rows = [
        ['1', '施工测量放线', '交接桩复核 → 控制网（点）加密 → 轴线及标高引测 → 测量成果复核报验',
         '使用经检定合格的测量仪器；控制点定期复测；测量成果实行双人复核', '测量放线记录、报验单'],
        ['2', '样板（首件）施工', '技术交底 → 样板施工 → 建设/监理确认 → 总结固化 → 全面推广',
         '样板经确认后方可大面积展开；固化工艺参数、材料品牌及验收标准', '样板验收记录、影像资料'],
    ]
    if subitems:
        for si in subitems[:8]:
            cat = _clean(si.get('cat'))
            part = _clean(si.get('part'))
            label = cat if (not part or part == cat or cat in part) else '%s（%s）' % (cat, part)
            flow = _clean(si.get('flow')) or '基层处理 → 放线定位 → 施工安装 → 细部收口 → 自检报验'
            pts = [_clean(p) for p in (si.get('points') or []) if _clean(p)][:1]
            point = '；'.join(y[:90] for y in pts) if pts else '按设计文件、经审批的施工方案及技术交底控制关键工序参数'
            flow_rows.append([str(len(flow_rows) + 1), label, flow[:150], point[:150], '检验批质量验收'])
    elif lib_procs and bizk:
        seen = set()
        for x in lib_procs[:8]:
            part = _clean(x.get('part'))
            flow = _clean(x.get('flow'))
            if not part or not flow or part in seen:
                continue
            seen.add(part)
            pts = [_clean(m.get('text')) for m in lib_methods
                   if _clean(m.get('part')) == part and _clean(m.get('text'))][:2]
            point = '；'.join(y[:72] for y in pts) if pts else '按设计文件、经审批的施工方案及技术交底控制关键工序参数'
            flow_rows.append([str(len(flow_rows) + 1), part, flow[:150], point[:150], '检验批质量验收'])
    if len(flow_rows) <= 2:
        for cat, flow in (DEFAULT_FLOWS.get(bizk) or DEFAULT_FLOW_FALLBACK):
            flow_rows.append([str(len(flow_rows) + 1), cat, flow,
                              '按设计文件、现行规范及经审批的施工方案控制关键工序参数，工序完成自检合格后报验', '检验批质量验收'])
    flow_rows.append([str(len(flow_rows) + 1), '隐蔽工程施工',
                      '隐蔽前自检 → 隐蔽工程验收 → 影像资料留存 → 覆盖并进入下道工序',
                      '未经监理工程师验收不得覆盖；影像资料与部位一一对应并可追溯',
                      '隐蔽工程验收记录（接地、埋管、预埋件等）' if bizk == '照明亮化' else '隐蔽工程验收记录'])
    flow_rows.append([str(len(flow_rows) + 1), '收尾及成品保护',
                      '作业面清理 → 成品保护 → 缺陷修补 → 竣工预验收',
                      '成品保护责任到人；移交前完成问题整改闭合', '竣工预验收记录'])
    intro = ('本工程总体施工工艺流程为：施工准备 → 测量放线 → 技术交底 → 样板（首件）确认 → 分项工程施工 → 过程三检 → 隐蔽工程验收 → 检验批验收 → 收尾清理及成品保护 → 竣工验收；'
             '施工工艺流程图见图%s-1，各主要分项工程的工艺流程、操作要点及检验节点见表%s-1。' % (n, n))
    blocks = [
        _h2(s, '%s.1  施工工艺流程' % n),
        _p(s, intro),
        _fig(s, 'flow_method', '图%s-1  施工工艺流程图' % n),
    ]
    blocks += _tbl(s, '表%s-1  主要分项工程施工工艺流程及操作要点' % n,
                   ['序号', '分项工程', '施工工艺流程', '操作要点', '检验/验收节点'],
                   flow_rows, [0.9, 2.9, 4.6, 5.0, 3.0])
    # 6.2 施工方法
    if bizk == '照明亮化':
        cond = ('分项工程施工前应具备以下作业条件：路灯（景观照明）施工图、供电电源及管线综合图已完成会审并有图纸会审记录；灯位坐标及标高经测量复核并报验；'
                '灯杆、灯具、电缆、保护管等材料进场验收合格，合格证、检测报告及3C认证齐全；灯杆基础混凝土强度达到设计强度的75%以上并经验收合格；'
                '吊装设备、高空作业车进场验收合格，作业人员持证上岗；地下管线交底完成并采取保护措施。')
        method_sel = ('施工方法按“方法选择 → 样板（首件）确认 → 展开施工”程序确定：灯杆基础、电缆管敷设、灯杆组立及灯具安装先做首件（样板段），'
                      '经建设、监理单位确认后固化施工工艺、灯具品牌和验收标准，再分段展开施工；灯杆组立采用汽车吊分杆吊装、高空作业车配合灯具安装，'
                      '严禁人工立杆；电缆敷设采用人工与机械牵引结合，穿管前清孔并做润滑处理。')
    elif bizk == '装饰装修':
        cond = ('分项工程施工前应具备以下作业条件：上道工序验收合格并办理工作面移交手续；施工图、施工方案及技术交底已完成；'
                '材料、机具、劳动力按计划到位，材料进场验收及复验合格；安全防护设施及作业环境经检查符合要求；测量控制线、标高已复核并标识清楚。')
        method_sel = ('施工方法按“方法选择 → 样板确认 → 展开施工”的程序确定：优先采用成熟、可靠的施工工艺和企业标准做法；'
                      '对新技术、新工艺、新材料、新设备，应先进行工艺试验或样板验证，经建设、监理单位确认后方可推广使用。'
                      '大面积施工前先做样板（首件），样板经确认后作为大面积施工和验收的实物标准。')
    else:
        cond = ('分项工程施工前应具备以下作业条件：上道工序验收合格并办理工作面移交手续；施工图、施工方案及技术交底已完成；'
                '材料、机具、劳动力按计划到位，材料进场验收及复验合格；安全防护设施及作业环境经检查符合要求；测量控制线、标高已复核并标识清楚。')
        method_sel = ('施工方法按“方法选择 → 样板（首件）确认 → 展开施工”的程序确定：优先采用成熟、可靠的施工工艺和企业标准做法；'
                      '大面积施工前先做样板（首件），样板经确认后作为大面积施工和验收的实物标准。')
    blocks += [
        _h2(s, '%s.2  主要分项工程施工方法' % n),
        _h3(s, '%s.2.1  作业条件与施工准备' % n),
        _p(s, cond),
        _h3(s, '%s.2.2  施工方法选择与样板引路' % n),
        _p(s, method_sel),
    ]
    # 表6-2 主要施工技术参数表
    if params:
        rows = []
        for i, f in enumerate(params, 1):
            val = _clean(f.get('value'))
            src = _clean(f.get('sourceRef')) or '设计文件及现行规范'
            rows.append([str(i), _clean(f.get('name')), val or '按设计文件', src, '按设计值及现行规范控制，偏差不得超限'])
        blocks += _tbl(s, '表%s-2  主要施工技术参数表' % n, ['序号', '参数名称', '参数值', '来源/依据', '控制要求'], rows, [0.9, 3.4, 3.4, 3.6, 5.1])
    else:
        dparams = DEFAULT_PARAMS.get(bizk) or []
        rows = [[str(i), x[0], x[1], x[2], x[3]] for i, x in enumerate(dparams, 1)] if dparams else [
            ['1', '主要施工技术参数', '按设计文件及现行规范执行', '设计文件及现行规范', '按设计值及现行规范控制，偏差不得超限']]
        blocks += _tbl(s, '表%s-2  主要施工技术参数表' % n, ['序号', '参数名称', '参数值', '来源/依据', '控制要求'], rows, [0.9, 3.4, 3.4, 3.6, 5.1])
    # 表6-3 危大工程管控
    blocks.append(_h3(s, '%s.2.3  危大工程施工方法及控制措施' % n))
    if hazards:
        blocks.append(_p(s, '本方案范围内的危大工程按《危险性较大的分部分项工程安全管理规定》（住建部令第37号）及建办质〔2018〕31号文判定并编制专项施工方案，'
                           '超过一定规模的危大工程须组织专家论证；施工前完成方案交底、安全技术交底和条件验收，作业过程安排专人旁站监督。危大工程管控要点见表%s-3。' % n))
        rows = []
        for i, h in enumerate(hazards, 1):
            rows.append([str(i), _clean(h.get('name')), _clean(h.get('location')) or '按施工图确定',
                         _clean(h.get('needExpert')) or '按规范阈值判定', '按经审批的专项施工方案实施，关键工序旁站监督并做好监测', _clean(h.get('owner')) or '项目总工'])
        blocks += _tbl(s, '表%s-3  危大工程施工方法及控制措施表' % n,
                       ['序号', '危大工程名称', '部位/区域', '是否需专家论证', '主要施工方法及控制措施', '责任人'], rows,
                       [0.9, 3.0, 2.4, 2.0, 5.3, 2.2])
    else:
        dh = DEFAULT_HAZARDS.get(bizk) or []
        if dh:
            blocks.append(_p(s, '本方案范围内涉及起重吊装、临时用电及高处作业等危险性较大的分部分项工程时，按《危险性较大的分部分项工程安全管理规定》（住建部令第37号）及'
                               '建办质〔2018〕31号文附件一、附件二的阈值逐项判定，需要时编制专项施工方案，超过一定规模的组织专家论证，论证通过并按意见修改完善后方可实施。危大工程管控要点见表%s-3。' % n))
            rows = [[str(i), h[0], h[1], h[2], h[3], h[4]] for i, h in enumerate(dh, 1)]
        else:
            blocks.append(_p(s, '本方案范围内如涉及危大工程，应按《危险性较大的分部分项工程安全管理规定》（住建部令第37号）及建办质〔2018〕31号文附件一、附件二的阈值逐项判定，'
                               '判定为危大工程的编制专项施工方案，超过一定规模的组织专家论证，论证通过并按意见修改完善后方可实施。'))
            rows = [['1', '危大工程（按规范阈值判定）', '按施工图确定', '按规范阈值判定', '按经审批（论证）的专项施工方案实施，关键工序旁站监督并做好监测', '项目总工']]
        blocks += _tbl(s, '表%s-3  危大工程施工方法及控制措施表' % n,
                       ['序号', '危大工程名称', '部位/区域', '是否需专家论证', '主要施工方法及控制措施', '责任人'], rows,
                       [0.9, 3.0, 2.4, 2.0, 5.3, 2.2])
    # 6.2.4 主要分项工程工艺图示（图文结合：模拟动画工艺示意图，按分项工程对应）
    try:
        import plan_photos as PPH
        pspecs = PPH.photo_specs(n, business, lib)
    except Exception:
        pspecs = []
    if pspecs:
        blocks.append(_h3(s, '%s.2.4  主要分项工程工艺图示' % n))
        blocks.append(_p(s, '为便于理解主要分项工程施工工艺、构造做法及质量安全控制要求，本节按分项工程配置工艺示意图（共 %d 张），'
                           '与表%s-1工艺流程对应使用；图示为工艺及安全质量要求示意，具体构造做法、材料规格及尺寸以设计文件、现行规范及经审批的专项施工方案为准。' % (
                               len(pspecs), n)))
        for i, sp in enumerate(pspecs, 1):
            blocks.append(_p(s, '（%d）%s：%s。%s，见图%s-%d。' % (
                i, sp.get('cat') or '', sp.get('title') or '', sp.get('alt') or sp.get('title') or '',
                n, i + 1)))
            blocks.append(_fig(s, sp.get('key'), sp.get('caption') or ''))
    blocks += [
        _h2(s, '%s.3  施工操作要求与技术交底' % n),
        _p(s, '施工前由项目总工向施工员、质量员及班组长进行方案交底，施工员向作业班组进行技术交底，交底内容包括施工工艺、操作要点、质量标准、安全风险、成品保护及应急处置措施；'
              '交底双方签字确认，未经交底不得施工。'),
        _p(s, '作业人员应严格按照设计图纸、施工方案、技术交底及作业指导书操作，不得擅自变更施工方法和材料；关键工序、特殊工序实行定人、定机、定岗，并做好施工记录；'
              '施工中发现图纸或现场条件与方案不符时，应暂停施工并及时上报，按技术核定或设计变更程序处理。'),
        _h2(s, '%s.4  过程质量控制与检验' % n),
        _p(s, '施工过程实行“三检制”（班组自检、班组间互检、专职质量员专检）和工序交接检制度；每道工序完成后经自检合格方可报验，上道工序未验收合格不得进入下道工序。'
              '隐蔽工程在覆盖前完成隐蔽验收并留存影像资料，检验批按现行施工质量验收标准划分和验收，具体验收要求见第7章。'),
    ]
    return blocks


def _blocks_accept(n, ctx):
    """第七章 验收要求：验收标准、内容、程序、人员、资料（纯方案内容）。"""
    s = '验收要求'
    lib = ctx.get('library') or {}
    bizk = _biz_key(str(lib.get('business') or ''))
    blocks = [
        _h2(s, '%s.1  验收标准' % n),
        _p(s, '本工程验收执行《建筑工程施工质量验收统一标准》GB 50300-2013、各专业现行施工质量验收标准、设计文件及施工合同约定；'
              '涉及危大工程的，同时执行经审批（论证）的专项施工方案和现行相关标准。' +
              ('室外照明工程执行《建筑电气工程施工质量验收规范》GB 50303-2015、《城市道路照明工程施工及验收规程》CJJ 89-2012 及《城市道路照明设计标准》CJJ 45-2015。' if bizk == '照明亮化' else
               '装饰装修工程执行《建筑装饰装修工程质量验收标准》GB 50210-2018、《建筑地面工程施工质量验收规范》GB 50209-2010、《住宅室内装饰装修工程质量验收规范》JGJ/T 304-2013 及《建筑与市政工程防水通用规范》GB 55030-2022。' if bizk == '装饰装修' else '') +
              '具体验收依据以第1章“编制依据一览表”为准。'),
        _h2(s, '%s.2  验收内容' % n),
        _p(s, '验收内容包括检验批验收、隐蔽工程验收、分项工程验收、分部（子分部）工程验收、危大工程验收及竣工预验收。'
              '检验批按主控项目和一般项目逐项检查：主控项目必须全部合格；一般项目应满足现行验收标准规定的合格点率要求，且不得有严重缺陷。检验批划分及验收控制要点见表%s-1。' % n),
    ]
    if bizk == '照明亮化':
        accept_rows = [
            ['1', '灯杆基础', '按灯杆基础数量及施工段划分，同一区段同类基础划为一个检验批', '混凝土强度、钢筋规格间距、地脚螺栓位置及外露长度、电缆保护管预埋符合设计', '基础外观质量、顶面标高、轴线偏位', 'CJJ 89-2012、GB 50303-2015'],
            ['2', '电缆保护管及手孔井', '按施工段及线路回路划分', '保护管材质、规格、埋深及连接、管口封堵、手孔井尺寸符合设计', '管道顺直、井壁抹面、井盖安装', 'GB 50303-2015 第12章'],
            ['3', '电缆敷设及接线', '按回路及施工段划分', '电缆型号规格、绝缘电阻不小于0.5MΩ、相色及接线正确', '电缆排列、固定、标识及端头制作', 'GB 50303-2015 第12、13章'],
            ['4', '灯杆及灯具安装', '按施工段及灯具类型划分', '灯杆垂直度、法兰紧固、灯具型号功率及防护等级、固定及防水接线符合设计', '灯具安装高度、朝向、成排顺直度', 'CJJ 89-2012、CJJ 45-2015、GB 50303-2015 第15章'],
            ['5', '配电箱及接地系统', '按配电箱数量及接地系统分区划分', '箱体防护等级、电器规格、PE线连接、接地电阻不大于4Ω（按设计）', '箱体安装垂直度、配线整齐、标识清晰', 'GB 50303-2015、CJJ 89-2012'],
            ['6', '通电试运行', '按照明回路及分区划分', '绝缘及接地测试合格、亮灯率100%、试运行不少于24h、控制功能符合设计', '回路电流偏差、时控（光控）参数整定', 'GB 50303-2015 第21章'],
            ['7', '隐蔽工程（接地、埋管、预埋件）', '按施工段及隐蔽验收批次划分', '材料、规格、埋深、连接质量及接地连续性符合设计及规范要求', '外观质量、防腐处理、保护层及回填质量', '隐蔽工程验收记录及设计文件'],
        ]
    elif bizk == '装饰装修':
        accept_rows = [
            ['1', '吊顶工程', '按楼层、施工段及房间类别划分，同一分项同类吊顶按检验批验收', '吊杆及龙骨材质规格间距、标高、起拱、面板材质及固定符合设计', '表面平整度、接缝高低差、阴阳角顺直', 'GB 50210-2018 第6章'],
            ['2', '轻质隔墙工程', '按楼层、施工段及墙体类型划分', '龙骨规格间距、沿地沿顶固定、洞口加固、面板材质及固定', '墙面垂直度、平整度、接缝处理', 'GB 50210-2018 第7章'],
            ['3', '抹灰及涂饰工程', '按楼层、施工段划分', '基层处理、砂浆品种配比、分层厚度、腻子及涂料品种符合设计', '表面平整度、垂直度、阴阳角方正、颜色均匀', 'GB 50210-2018 第4、12章'],
            ['4', '地面工程', '按楼层、施工段及地面类型划分', '基层、结合层、面层材料规格、粘结质量符合设计，无空鼓', '表面平整度、缝格顺直、接缝高低差、坡向', 'GB 50209-2010'],
            ['5', '门窗工程', '按楼层、施工段及门窗类型划分', '框安装固定、塞缝及密封、玻璃品种规格、五金配件符合设计', '开启灵活、安装牢固、周边密封、外观质量', 'GB 50210-2018 第6章'],
            ['6', '防水工程', '按楼层、施工段及房间类型划分', '防水材料品种厚度、细部附加层、墙面上翻高度符合设计，蓄水无渗漏', '防水层外观、坡度及蓄水（淋水）试验', 'JGJ 298-2013、GB 50209-2010'],
            ['7', '隐蔽工程', '按施工段及隐蔽验收批次划分', '基层、龙骨、管线、预埋件及防水层等符合设计及规范要求', '外观质量、保护层、连接及固定', '隐蔽工程验收记录及设计文件'],
        ]
    else:
        accept_rows = [
            ['1', '主要分项工程', '按楼层、施工段、变形缝或系统划分', '材料、规格、构造做法及连接质量符合设计及规范要求', '按专业验收标准一般项目要求', '现行专业验收规范'],
            ['2', '隐蔽工程', '按施工段及隐蔽验收批次划分', '材料、规格、构造做法及连接质量符合设计及规范要求', '外观质量、保护层、防腐防火处理', '隐蔽工程验收记录及设计文件'],
            ['3', '危大工程', '按专项施工方案及验收规定划分', '关键受力参数、构造措施、承载力及稳定性满足设计与方案要求', '外观质量、施工记录及监测数据', '专项施工方案及现行标准'],
        ]
    blocks += _tbl(s, '表%s-1  检验批划分及验收控制要点表' % n,
                   ['序号', '分项工程', '检验批划分', '主控项目', '一般项目', '验收依据'],
                   [[str(i)] + r for i, r in enumerate(accept_rows, 1)],
                   [0.9, 3.1, 3.0, 3.6, 3.0, 2.8])
    blocks += [
        _h2(s, '%s.3  验收程序与组织' % n),
        _p(s, '验收实行“班组自检 → 项目部复检 → 报监理（建设）单位验收”三级程序。检验批及隐蔽工程由专业质量员自检合格后报专业监理工程师验收并签认；'
              '分项工程由项目技术负责人组织自评后报监理工程师验收；分部（子分部）工程由项目总工组织自评，总监理工程师（或建设单位项目负责人）组织相关单位项目负责人及技术负责人验收；'
              '危大工程验收由施工单位组织，建设、监理、设计、监测等相关单位人员参加，验收合格并经各方责任人签字确认后方可进入下道工序。'),
        _p(s, '验收不合格的，由责任单位限期整改并重新报验；涉及结构安全或主要使用功能的，应按规定进行实体检验或抽样检测，检测合格后方可通过验收。质量验收流程见图%s-1。' % n),
        _fig(s, 'flow_accept', '图%s-1  质量验收流程图' % n),
        _h2(s, '%s.4  验收人员及职责' % n),
    ]
    blocks += _tbl(s, '表%s-2  验收人员及职责表' % n,
                   ['角色', '主要职责', '资格/要求'],
                   [['施工单位项目负责人', '组织项目验收，对施工质量全面负责，签字确认分部（子分部）及以上工程验收', '建造师及安全生产考核合格证'],
                    ['项目技术负责人', '组织分项工程自评、隐蔽及危大工程验收，审查检验批验收记录', '中级及以上职称，具备相应技术能力'],
                    ['专业质量员、施工员', '实施检验批检查、隐蔽工程自检、工序交接检，填报质量验收记录', '岗位证书，持证上岗'],
                    ['总监理工程师（专业监理工程师）', '组织或参与检验批、隐蔽、分项、分部工程验收，签发验收结论', '注册监理工程师'],
                    ['建设单位项目负责人', '参与分部（子分部）及竣工验收，协调外部条件', '建设单位项目负责人'],
                    ['设计、勘察、监测单位', '参加危大工程及相关分部（子分部）工程验收，提出意见', '项目负责人及相关专业人员']],
                   [4.0, 8.6, 3.8])
    blocks += [_h2(s, '%s.5  验收资料' % n)]
    blocks += _tbl(s, '表%s-3  验收资料清单' % n,
                   ['序号', '资料名称', '形成阶段', '责任人', '备注'],
                   [['1', '图纸会审记录、设计交底记录、设计变更及技术核定单', '施工准备阶段', '项目技术负责人', '按时间顺序编号归档'],
                    ['2', '施工组织设计及专项施工方案审批表、专家论证意见及修改记录', '施工准备阶段', '项目技术负责人', '危大工程必备'],
                    ['3', '材料、构配件合格证、出厂检验报告及进场复验报告', '材料进场阶段', '材料员、试验员', '与检验批一一对应'],
                    ['4', '施工测量放线记录及复核记录', '各分项施工前', '施工员、测量员', ''],
                    ['5', '检验批、分项、分部（子分部）工程质量验收记录', '各工序验收阶段', '质量员', ''],
                    ['6', '隐蔽工程验收记录及影像资料', '隐蔽前', '质量员、施工员', '影像与部位对应'],
                    ['7', '混凝土试块、砂浆试块及其他试验报告', '施工及养护阶段', '试验员', '按规范频次取样'],
                    ['8', '危大工程验收记录、监测记录及整改闭环资料', '危大工程施工过程', '项目总工、专职安全员', ''],
                    ['9', '竣工预验收报告及问题整改闭合记录', '竣工验收阶段', '项目技术负责人', '']],
                   [0.9, 7.4, 2.8, 2.3, 3.0])
    return blocks


def _blocks_manage(n, ctx):
    """第八章 各项管理计划：安全、质量、进度、环境文明、消防治安、成品保护、季节性施工、通病防治（纯方案内容）。"""
    s = '各项管理计划'
    hazards = ctx.get('hazards') or []
    lib = ctx.get('library') or {}
    business = str(lib.get('business') or '')
    bizk = _biz_key(business)
    blocks = [
        _h2(s, '%s.1  安全生产管理计划' % n),
        _p(s, '坚持“安全第一、预防为主、综合治理”的方针，落实全员安全生产责任制，建立风险分级管控和隐患排查治理双重预防机制。'
              '项目经理为项目安全生产第一责任人，项目总工对安全技术负责，专职安全员负责日常巡查和隐患督办；危大工程作业前完成方案交底、安全技术交底和条件验收，作业过程安排专人旁站监督。'
              '主要危险源及安全管控措施见表%s-1。' % n),
    ]
    rows = []
    if hazards:
        for i, h in enumerate(hazards, 1):
            rows.append([str(i), _clean(h.get('name')), _clean(h.get('location')) or '按施工图确定',
                         '编制并执行专项施工方案，作业前交底、过程监测、专人旁站', _clean(h.get('owner')) or '项目总工', '作业全过程'])
    base_rows = [
        ['高处作业及临边洞口', '临边、洞口、攀登、悬空作业防护缺失或未系挂安全带', '设置标准化防护栏杆、安全网及水平生命线；临边洞口防护验收挂牌；作业前检查防护用品', '专职安全员、施工员', '每日巡查'],
        ['临时用电', '线路破损、漏电保护失效、非电工接线', '执行TN-S系统、三级配电两级保护；电工持证上岗；定期检测接地电阻及漏电保护器', '电气施工员、专职安全员', '每周检查'],
        ['动火作业', '动火未审批、看火人缺位、周边有易燃物', '履行动火审批手续，清理可燃物，配备灭火器材并设专人看火，作业后检查确认无火种', '施工员、专职安全员', '每次动火'],
        ['起重吊装及机械设备', '吊索具失效、违章指挥、机械防护缺失', '起重设备验收合格后使用；吊索具班前检查；执行“十不吊”；机械防护装置齐全有效', '机械员、专职安全员', '每日班前'],
        ['物体打击及交叉作业', '上下同时作业、材料机具传递或堆放不当', '设置隔离防护棚；禁止上下垂直交叉作业；材料限高堆放并固定', '施工员、专职安全员', '每日巡查'],
        ['拆除及坍塌', '拆除顺序不当、堆载超限、临时结构失稳', '按拆除专项方案自上而下逐层拆除；控制堆载；临时结构按方案搭设并验收', '项目总工、施工员', '作业全过程'],
        ['有限空间作业', '通风不良、有害气体超标、监护缺位', '执行“先通风、再检测、后作业”，配备监护人、气体检测仪及应急救援装备', '专职安全员', '每次作业'],
        ['消防及易燃材料', '易燃材料乱堆乱放、消防通道堵塞、消防器材缺失', '易燃易爆物品分类专库存放；按区配置灭火器材；保持消防通道畅通；定期演练', '项目综合办、专职安全员', '每周检查'],
    ]
    start = len(rows) + 1
    for r in base_rows:
        rows.append([str(start)] + r)
        start += 1
    blocks += _tbl(s, '表%s-1  主要危险源及安全管控措施表' % n,
                   ['序号', '危险源/作业活动', '主要风险', '管控措施', '责任人', '检查频次'], rows,
                   [0.8, 2.8, 3.3, 5.8, 1.8, 1.9])
    blocks += [
        _h2(s, '%s.2  质量管理计划' % n),
        _p(s, '以“一次验收合格、无质量事故”为目标，建立以项目经理为第一责任人、项目总工技术负责、专职质量员检查把关、作业班组自检为基础的质量管理体系。'
              '严格执行图纸会审、样板引路、材料进场验收与复验、三检制、隐蔽验收和质量例会制度，实行质量责任追溯和质量奖惩。质量保证措施见表%s-2。' % n),
    ]
    blocks += _tbl(s, '表%s-2  质量保证措施表' % n,
                   ['阶段', '主要措施', '责任人', '验证方式/记录'],
                   [['事前控制', '图纸会审与设计交底；施工方案及专项方案审批；样板引路；材料进场验收与见证复验；人员岗前培训与技术交底；测量控制网复核',
                     '项目总工、技术负责人', '图纸会审记录、方案审批表、样板验收记录、材料复验报告、交底记录'],
                    ['事中控制', '三检制及工序交接检；关键工序旁站；隐蔽工程验收；计量器具检定；质量周检及例会讲评；成品保护',
                     '质量员、施工员', '检验批验收记录、隐蔽验收记录、旁站记录、质量检查整改单'],
                    ['事后控制', '检验批、分项、分部工程验收；实体检验；缺陷整改闭合；质量回访与保修',
                     '项目总工、质量员', '验收记录、检测报告、整改回复单、回访记录']],
                   [1.8, 8.6, 2.2, 3.8])
    blocks += [
        _h2(s, '%s.3  进度管理计划' % n),
        _p(s, '以施工合同工期和第4章施工进度计划为基准，将总进度计划逐级分解为月计划、周计划，明确关键线路和关键节点；'
              '每周对比计划与实际进度，分析偏差原因并采取纠偏措施，确保总工期目标实现。进度控制措施见表%s-3。' % n),
    ]
    blocks += _tbl(s, '表%s-3  进度控制措施表' % n,
                   ['影响因素', '预防措施', '纠偏措施'],
                   [['劳动力不足', '按计划提前储备劳务资源，签订用工协议，关键岗位人员稳定', '增加作业班组、延长作业时间或组织两班作业，优先保障关键线路'],
                    ['材料、设备供应滞后', '提前编制进场计划，选择多家合格供应商，跟踪生产及运输进度', '驻厂催交、调整供应渠道、对非关键工序先行穿插施工'],
                    ['设计变更、图纸问题', '开工前完成图纸会审，建立设计变更快速响应流程', '及时办理技术核定和设计变更，先施工不受影响部位'],
                    ['气候及外部环境', '关注天气预报，安排雨季、高温、大风等季节性施工措施', '合理调整工序搭接，增加防雨、防风、防暑措施，抢抓有利天气'],
                    ['工序交叉与工作面移交', '优化施工组织设计，明确工序穿插及工作面移交条件', '增加工作面，调整流水段划分，组织多作业面平行施工'],
                    ['分包管理及资金保障', '选择履约能力强的分包单位，按月编制资金使用计划', '加强分包考核，及时办理计量支付，必要时增补资源']],
                   [3.2, 6.6, 6.6])
    blocks += [
        _h2(s, '%s.4  环境与文明施工管理计划' % n),
        _p(s, '严格执行当地扬尘、噪声、污水及建筑垃圾管理要求，落实文明施工标准化管理，做到现场围挡封闭、标牌齐全、材料码放整齐、场地整洁、生活区卫生。具体措施见表%s-4。' % n),
    ]
    blocks += _tbl(s, '表%s-4  环境与文明施工管理措施表' % n,
                   ['控制项', '控制措施', '控制指标', '责任人'],
                   [['扬尘控制', '裸土及堆土覆盖、道路硬化、洒水降尘、出场车辆冲洗、易扬尘材料封闭存放', '现场无明显扬尘，颗粒物排放符合当地规定', '施工员、文明施工管理员'],
                    ['噪声控制', '选用低噪声设备，强噪声作业安排在限定时间段，设置隔声屏障，禁止夜间违规施工', '昼间、夜间噪声符合当地排放标准', '施工员'],
                    ['废弃物及建筑垃圾', '分类收集、定点堆放、及时清运，可回收材料回收利用', '建筑垃圾及时清运率100%', '材料员、施工员'],
                    ['污水排放', '设置沉淀池、隔油池，施工污水经沉淀处理后排入市政管网', '不得直接排入水体或市政管网', '施工员'],
                    ['现场文明', '封闭管理、五牌一图齐全、材料按平面布置码放、生活区卫生定期检查', '符合文明工地标准', '项目综合办'],
                    ['节能降耗', '优先选用节能设备及环保材料，做好水电计量，控制材料损耗', '水、电、材料消耗控制在定额指标内', '材料员、机械员']],
                   [2.4, 7.6, 3.6, 2.8])
    blocks += [
        _h2(s, '%s.5  消防与治安管理计划' % n),
        _p(s, '（1）消防管理：落实消防安全责任制，按区域配置灭火器材和消防水源，保持消防通道畅通；实行动火作业审批和看火人制度；'
              '易燃易爆及危险化学品分类专库存放、专人保管；临时用电线路定期检查，严禁私拉乱接；开展消防知识培训和灭火疏散演练。'),
        _p(s, '（2）治安管理：施工现场实行封闭管理和实名制门禁，外来人员及车辆登记；材料、设备入库登记并落实夜间巡查和值班制度；'
              '加强劳务人员法制教育，及时排查化解矛盾纠纷，维护现场秩序稳定。'),
        _h2(s, '%s.6  成品保护管理计划' % n),
        _p(s, '坚持“谁施工、谁保护”和“移交即负责”的原则，建立成品保护责任制度和交接手续，防止已完工序和成品损坏、污染。成品保护措施见表%s-5。' % n),
    ]
    if bizk == '照明亮化':
        prot_rows = [['测量控制点、灯位坐标及标高标识', '设置保护围栏及警示标识，严禁压占、碰撞或随意拆除', '施工员、测量员', '书面移交并双方签认'],
                     ['灯杆基础及预埋地脚螺栓', '混凝土达到设计强度前设围挡防碰撞；地脚螺栓涂防锈油脂并加保护套，法兰盘调平螺母妥善保护', '施工员、质量员', '基础验收后办理交接'],
                     ['电缆保护管及手孔井', '管口采用封堵帽封堵并做标识；井口加盖临时盖板，防止泥沙杂物进入', '施工员、班组长', '回填前检查签认'],
                     ['已安装灯杆及灯具', '灯杆底部包裹护角，镀锌层及涂层破损处及时补涂防腐；灯具安装前保持包装完好，安装后清除包装并加防尘罩', '施工员、班组长', '完工后清理保护'],
                     ['配电箱及电缆', '箱体安装后加临时防雨防尘罩并上锁；电缆端头做好绝缘密封，箱内保持清洁干燥', '电气施工员', '通电调试前办理移交'],
                     ['材料堆放及周转材料', '按平面布置分类码放，灯杆垫高防变形，灯具入库防潮防雨', '材料员', '领用登记，限额管理']]
    else:
        prot_rows = [['测量控制点、轴线及标高标识', '设置保护围栏及警示标识，严禁压占、碰撞或随意拆除', '施工员、测量员', '书面移交并双方签认'],
                     ['已完结构、抹灰及饰面层', '达到规定强度后方可进行后续施工；阳角、踏步等部位采取护角保护；禁止随意开凿', '施工员、质量员', '验收合格后办理交接'],
                     ['门窗、幕墙及五金件', '安装后贴膜覆盖，防止碰撞划伤和砂浆污染；五金件加保护套', '施工员、班组长', '完工后清理保护膜'],
                     ['机电设备及管线', '设备就位后加盖防尘防雨罩，管口封堵防止异物进入；试压冲洗前复核', '电气施工员、班组长', '调试前办理移交'],
                     ['材料堆放及周转材料', '按平面布置分类码放，垫高防潮、覆盖防雨，模板拆卸后及时清理保养', '材料员', '领用登记，限额管理']]
    # 方案库专题《成品保护方案》要点：按成品类别补充针对性保护措施（内部参考，不列来源）
    for x in (((lib.get('support') or {}).get('protect')) or [])[:4]:
        t = _clean(x.get('text'))
        if not t or any(t[:20] in r[1] for r in prot_rows):
            continue
        part = _clean(x.get('part')) or '已完饰面成品'
        if bizk == '照明亮化' and any(k in part for k in ('精装', '吊顶', '地面', '饰面', '石材', '门窗', '涂料')):
            continue
        prot_rows.append([part[:16], t[:120], '质量员、专业班组', '按措施执行并办理交接签认'])
    blocks += _tbl(s, '表%s-5  成品保护措施表' % n,
                   ['成品/工序', '保护措施', '责任岗位', '移交要求'],
                   prot_rows,
                   [3.2, 6.6, 2.4, 4.2])
    if bizk == '照明亮化':
        season = [
            '（1）雨季施工：建立气象信息收集和预警机制，提前做好管沟排水、基坑防雨及电缆端头防潮；雨后对基坑、灯杆基础、临时用电及吊装作业面检查确认后方可施工；雷雨天气停止室外接线及通电调试作业。',
            '（2）高温施工：合理安排作业时间，避开中午高温时段；为作业人员配备防暑降温用品；混凝土基础浇筑后及时覆盖洒水养护，防止早期开裂。',
            '（3）冬期及低温施工：当环境温度低于规定要求时，混凝土基础采取保温及防冻措施；电缆敷设前检查绝缘层是否变硬开裂，接线作业采取防冻措施。',
            '（4）大风、台风及雷雨天气：及时停止灯杆吊装、高空作业车作业及通电调试；加固围挡、灯杆及临时设施；雷雨天气做好防雷接地检查，天气恢复后全面检查确认安全后复工。',
        ]
    else:
        season = [
            '（1）雨季施工：建立气象信息收集和预警机制，提前做好场地排水、材料防雨防潮及临电线路防潮检查；雨后对边坡、脚手架、临时设施及机电设备进行检查确认后方可施工。',
            '（2）高温施工：合理安排作业时间，避开中午高温时段；设置遮阳、通风和防暑降温设施，配备防暑药品；加强混凝土、砂浆养护和成品保湿，防止早期开裂。',
            '（3）冬期及低温施工：当环境温度低于规定要求时，采取材料保温、暖棚、加热及防冻措施，混凝土及砂浆掺加防冻剂并加强测温，确保强度增长满足要求。',
            '（4）大风、台风及雷雨天气：及时停止高处作业、起重吊装及室外作业；加固脚手架、围挡、临时设施及大型设备；雷雨天气做好防雷接地检查，天气恢复后全面检查确认安全后复工。',
        ]
    blocks += [_h2(s, '%s.7  季节性施工管理计划' % n)]
    for p in season:
        blocks.append(_p(s, p))
    blocks.append(_h2(s, '%s.8  质量通病防治' % n))
    blocks.append(_p(s, '（1）落实公司要求。按照《中建八局工程质量全员履职管理办法（2026版）》，项目总工程师研究、制定解决质量通病的技术措施，质量总监（质量负责人）组织研究解决工程质量缺陷或质量通病，项目各岗位人员参与工程质量通病、缺陷的处理工作；'
                        '按照《中建八局科技质量管理手册（2025版）》及 CSCEC8B-TQ-M30601《中建八局实测实量操作手册-建筑（试行）》，坚持“策划先行、样板引路、过程管控、实测实量、闭环销项”，实现质量通病防治清单化、责任化、常态化。'))
    blocks.append(_p(s, '（2）防治管理机制。项目总工牵头编制质量通病防治清单，纳入施工方案、技术交底和作业指导书；分项工程大面积施工前先做样板（首件），经建设、监理单位确认后固化材料、工艺和验收标准；'
                        '质量员每周组织通病排查，对发现问题下发整改通知单，按“定人、定时、定措施”整改并复查销项；每月结合实测实量数据开展质量分析，同类问题重复发生的提交项目质量例会专题分析并追责。'
                        '公司质量通病防治要求落实见表%s-6，质量通病防治闭环管理流程见图%s-1。' % (n, n)))
    if PDEF:
        req_rows = [list(r) for r in PDEF.COMPANY_REQUIREMENTS]
        blocks += _tbl(s, '表%s-6  公司质量通病防治要求落实表' % n,
                       ['序号', '公司要求事项', '公司要求依据/内容', '项目落实措施', '责任岗位', '形成记录'], req_rows,
                       [0.65, 1.9, 4.3, 4.7, 1.75, 2.6])
        blocks.append(_fig(s, 'flow_defect', '图%s-1  质量通病防治闭环管理流程图' % n))
        cat_rows = [list(r) for r in PDEF.catalog_for(business)]
        trows = []
        for i, r in enumerate(cat_rows, 1):
            trows.append([str(i), '【%s】%s' % (r[0], r[1]), r[2], r[3], r[4], r[5], r[6], r[7]])
        biz_label = '装饰装修工程' if bizk == '装饰装修' else ('室外照明工程' if bizk == '照明亮化' else '本工程')
        blocks.append(_p(s, '（3）%s质量通病防治清单见表%s-7，按“易发部位—主要成因—防治措施—验收标准—责任人—检查频次”逐项交底并检查落实；各类通病防治重点分布见图%s-2。' % (biz_label, n, n)))
        blocks += _tbl(s, '表%s-7  %s质量通病防治清单' % (n, biz_label),
                       ['序号', '质量通病（类别）', '易发部位', '主要成因', '防治措施（含公司管控要点）', '验收标准/检查方法', '责任人', '检查频次'],
                       trows, [0.55, 2.2, 1.75, 2.25, 4.85, 2.15, 1.45, 0.95])
        blocks.append(_fig(s, 'fig_defect', '图%s-2  质量通病防治重点分布图' % n))
    else:
        blocks += _tbl(s, '表%s-6  常见质量通病及防治措施表' % n,
                       ['序号', '质量通病', '主要原因', '防治措施'],
                       [['1', '渗漏（屋面、卫生间、外墙）', '节点构造处理不到位，防水层破损或粘贴不牢，收口密封不严', '严格基层处理与附加层施工，管根、阴阳角等节点加强；完工后按规定进行蓄水、淋水试验'],
                        ['2', '抹灰、面层空鼓开裂', '基层清理不彻底、未湿润或未刷界面剂，材料配比及养护不当', '基层充分清理湿润，分层抹压并及时养护；不同材料交接处挂网防裂'],
                        ['3', '吊顶变形、接缝开裂', '吊杆间距过大、龙骨固定不牢、面板未预留伸缩缝', '控制吊杆及龙骨间距，按规范设置反支撑及伸缩缝，面板安装留缝均匀'],
                        ['4', '管线敷设及设备安装偏差', '预留预埋不准、各专业未配合协调', '施工前进行管线综合深化排布，严格执行预留预埋复核及交接检查'],
                        ['5', '饰面平整度差、色差明显', '同一批次材料未统一排版，施工工序控制不严', '同一部位使用同批次材料并预排预拼；控制施工环境及工序质量，逐间验收']],
                       [0.9, 3.4, 5.0, 7.1])
    return blocks


def _blocks_emergency(n, ctx):
    """第九章 应急预案。"""
    s = '应急预案'
    lib = ctx.get('library') or {}
    bizk = _biz_key(str(lib.get('business') or ''))
    blocks = [
        _h2(s, '%s.1  应急组织机构及职责' % n),
        _p(s, '项目部成立应急救援领导小组，项目经理任组长，项目总工、生产经理任副组长，下设抢险救援、医疗救护、警戒疏散、后勤保障、信息联络和善后处理等应急工作组。'
              '领导小组负责应急工作的组织指挥、资源调配和对外协调；各工作组按职责开展现场处置。应急值班电话及外部救援电话（火警119、匪警110、急救120）在现场公示。组织机构与职责见表%s-1。' % n),
    ]
    blocks += _tbl(s, '表%s-1  应急组织机构及职责表' % n,
                   ['职务/工作组', '负责人/岗位', '主要职责', '联系电话'],
                   [['应急领导小组组长', '项目经理', '全面指挥应急救援工作，决定启动和终止应急响应，向企业和属地主管部门报告', '现场公示'],
                    ['应急领导小组副组长', '项目总工、生产经理', '协助组长组织现场处置，负责抢险技术与资源调配，组长不在时代行职责', '现场公示'],
                    ['抢险救援组', '施工员、作业班组长及骨干', '实施现场抢险、排险和人员营救，控制事故扩大，保护现场', '现场公示'],
                    ['医疗救护组', '项目综合办及急救培训人员', '对受伤人员进行现场急救，联系120并陪同转送医院', '120'],
                    ['警戒疏散组', '专职安全员、门卫', '设置警戒区域，组织人员疏散撤离，维护现场秩序并引导救援车辆', '现场公示'],
                    ['后勤保障组', '材料员、机械员', '保障应急物资、设备、车辆及资金供应', '现场公示'],
                    ['信息联络组', '资料员、技术员', '负责内外联络、信息上报与记录，接待媒体及家属', '现场公示'],
                    ['善后处理组', '项目商务及综合管理人员', '负责伤亡人员善后、保险理赔、事故调查配合及恢复施工', '现场公示']],
                   [2.8, 2.8, 8.0, 2.8])
    blocks += [
        _h2(s, '%s.2  事故风险分析及应急处置措施' % n),
        _p(s, '结合本工程施工特点及危险源辨识结果，主要事故风险类型、易发部位及应急处置措施见表%s-2。' % n),
    ]
    risk_rows = [
        ['高处坠落', '临边、洞口、脚手架、高空作业车及悬空作业', '立即停止作业并保护现场；对伤员进行止血、包扎、固定，疑有脊柱损伤时用硬担架平抬，拨打120送医', '立即报告项目应急领导小组，按规定上报'],
        ['物体打击', '交叉作业区、起重吊装作业下方', '移开压覆物，检查伤情并急救止血；疏散周边人员，排查坠物隐患', '立即报告，项目负责人到场处置'],
        ['触电', '配电箱、临时用电线路、电缆敷设及通电调试', '立即切断电源或用绝缘物挑开带电体，严禁徒手施救；心跳呼吸停止时立即进行心肺复苏并拨打120', '立即报告，电工排查整改'],
        ['火灾', '动火作业点、易燃材料堆场、临时用电区域', '立即报警119并组织初期扑救，切断电源、疏散人员，使用就近灭火器材控制火势', '立即启动消防应急响应，上报企业及消防部门'],
        ['机械伤害/起重伤害', '机械设备运转区、汽车吊灯杆吊装作业区', '立即停机断电，防止二次伤害；对伤员止血包扎固定后送医', '立即报告，调查设备及操作原因'],
        ['坍塌', '基坑（管沟）边坡、脚手架、堆载区及拆除作业区', '立即停止作业并撤离人员，设置警戒；在确保安全的前提下组织搜救，防止二次坍塌', '立即报告，必要时请求专业救援'],
        ['中毒窒息', '有限空间、手孔井、密闭容器及地下管沟', '严禁盲目施救；先通风检测，救援人员佩戴呼吸防护装备并有监护，将伤员移至通风处并急救', '立即报告并拨打120、119'],
        ['极端天气（台风、暴雨）', '全场，重点为围挡、脚手架、灯杆、临时设施及基坑', '提前加固并停止室外和高处作业；暴雨时启动排水，撤离危险区域人员', '按预警响应，天气过后检查确认后复工'],
    ]
    if bizk == '照明亮化':
        risk_rows.insert(5, ['地下管线破坏', '电缆管沟开挖、灯杆基础开挖作业区', '立即停止开挖、切断危险源并设置警戒；燃气、给水等管线破损时立即通知产权单位抢修并疏散人员', '立即报告项目应急领导小组及相关产权单位'])
    blocks += _tbl(s, '表%s-2  主要事故风险及应急处置措施表' % n,
                   ['事故类型', '易发部位/作业', '应急处置措施', '报告与响应'], risk_rows,
                   [2.6, 3.2, 7.4, 3.2])
    blocks += [
        _h2(s, '%s.3  应急响应程序' % n),
        _p(s, '（1）事故发现与报告：事故现场人员立即向项目应急领导小组报告并呼救，同时采取力所能及的自救互救措施；项目负责人按规定及时向企业及属地住房城乡建设、应急管理等主管部门报告。'),
        _p(s, '（2）响应启动：应急领导小组根据事故性质、危害程度和发展态势启动相应级别应急响应，各应急工作组按职责集结并开展抢险救援、医疗救护、警戒疏散和后勤保障工作。'),
        _p(s, '（3）外部救援：事态超出项目处置能力时，立即请求120、119、110及周边单位支援，安排专人在路口引导救援车辆，并向上级应急指挥机构报告。'),
        _p(s, '（4）扩大应急与响应终止：当事故可能扩大或造成次生灾害时，启动扩大应急响应；险情得到控制、人员得到救治、现场趋于稳定后，由应急领导小组宣布应急响应终止，转入恢复与善后阶段。'),
        _p(s, '（5）后期处置：保护事故现场，配合事故调查，做好伤亡人员善后和保险理赔，总结评估应急处置工作，提出整改和预案修订意见。应急响应流程见图%s-1。' % n),
        _fig(s, 'flow_emergency', '图%s-1  应急响应流程图' % n),
        _h2(s, '%s.4  应急物资与装备' % n),
        _p(s, '项目部按应急预案要求配备应急物资和装备，建立台账并设专人管理，定期检查、维护和更新，确保处于完好可用状态。应急物资装备配备见表%s-3，具体数量及存放地点由项目按现场实际确定。' % n),
    ]
    blocks += _tbl(s, '表%s-3  应急物资与装备配备表' % n,
                   ['序号', '物资/装备名称', '规格', '数量', '存放地点', '责任人'],
                   [['1', '急救药箱', '含常用急救药品及包扎材料', '按需配置', '项目办公室', '项目综合办'],
                    ['2', '担架（含硬担架）', '折叠式', '按需配置', '项目办公室', '项目综合办'],
                    ['3', '应急照明灯、强光手电', '充电式', '按需配置', '材料仓库', '材料员'],
                    ['4', '灭火器、消防水带', '干粉灭火器、消防水带', '按规范配置', '各消防点', '专职安全员'],
                    ['5', '安全帽、安全带、生命线', '符合国家标准', '按需配置', '材料仓库', '材料员'],
                    ['6', '警戒带、警示标志牌', '—', '按需配置', '材料仓库', '专职安全员'],
                    ['7', '雨衣、雨靴、抽水泵', '—', '按需配置', '材料仓库', '材料员'],
                    ['8', '对讲机', '—', '按需配置', '项目办公室', '项目综合办'],
                    ['9', '应急车辆', '—', '1辆', '现场待命', '项目综合办'],
                    ['10', '气体检测仪、正压式空气呼吸器', '有限空间作业时配备', '按需配置', '材料仓库', '专职安全员']],
                   [0.9, 3.4, 3.2, 1.8, 3.6, 2.5])
    blocks += [
        _h2(s, '%s.5  应急培训、演练与预案管理' % n),
        _p(s, '应急预案经施工单位技术负责人审批后，向全体管理人员和作业人员进行交底和培训，使其掌握应急职责、响应程序和自救互救技能。'
              '项目部定期组织应急演练（危大工程施工前组织专项应急演练），演练结束后进行评估总结，对演练中暴露的问题及时整改并修订预案。'
              '当工程进度、作业条件、组织机构或人员发生变化时，应及时修订应急预案并重新报审。'),
    ]
    return blocks


def _blocks_drawing(n, ctx):
    """第十章 附图与计算书（纯方案内容）。"""
    s = '附图与计算'
    gaps = ctx.get('gaps') or []
    lib = ctx.get('library') or {}
    business = str(lib.get('business') or '')
    bizk = _biz_key(business)
    try:
        import plan_photos as PPH
        pspecs = PPH.photo_specs(6, business, lib)
    except Exception:
        pspecs = []
    photo_range = ('图6-2～图6-%d' % (1 + len(pspecs))) if len(pspecs) >= 1 else '—'
    if bizk == '照明亮化':
        photo_use = '按灯杆基础、电缆保护管及手孔井、灯杆组立、灯具安装、配电箱及接地、通电调试等分项配置工艺示意图，图文结合'
        extra_dwgs = [['危大工程专项施工图及节点详图（灯杆基础、吊装站位）', '—', '标明基础尺寸、配筋、地脚螺栓及吊装站位、作业半径', '随专项施工方案报审'],
                      ['室外照明配电系统图及平面布置图', '—', '标明配电箱位置、回路编号、电缆规格走向、接地及漏电保护配置', '由项目技术部绘制后报审'],
                      ['灯位坐标及灯杆大样图', '—', '标明灯位坐标、灯杆高度、灯具型号及安装角度', '由项目技术部绘制后报审']]
    else:
        photo_use = '按主要分项工程配置工艺示意图，图文结合'
        extra_dwgs = [['危大工程专项施工图及节点详图', '—', '标明几何尺寸、材料、构造做法及监测点布置', '由项目技术部绘制后报审'],
                      ['临时用电系统图及平面布置图', '—', '标明配电箱位置、线路走向、接地及漏电保护配置', '由项目技术部绘制后报审'],
                      ['应急疏散路线图', '—', '标明疏散通道、集合点、急救点及报警电话', '由项目技术部绘制后报审']]
    blocks = [
        _h2(s, '%s.1  附图清单' % n),
        _p(s, '本方案附图与正文对应编排，图名置于图下方居中，图号按章节连续编号，附图清单见表%s-1。' % n),
    ]
    dwg_rows = [
        ['1', '施工平面布置图', '图2.3-1', '标明施工区、材料堆场、加工区、临时设施、道路及消防通道', '按设计文件及现场实测绘制'],
        ['2', '项目管理组织机构图', '图3.1-1', '与第3章项目管理组织机构及岗位职责对应', '已随方案附图'],
        ['3', '施工进度计划横道图', '图4.1-1', '与表4.1-1施工进度计划对应，标明施工阶段、起止日期及开竣工里程碑', '已随方案附图'],
        ['4', '施工工艺流程图', '图6-1', '与第6章表6-1施工工艺流程对应', '已随方案附图'],
        ['5', '主要分项工程工艺图示', photo_range, photo_use, '已随方案附图'],
        ['6', '质量验收流程图', '图7-1', '与第7章7.3节验收程序与组织对应', '已随方案附图'],
        ['7', '质量通病防治闭环管理流程图', '图8-1', '与第8章质量通病防治管理机制对应', '已随方案附图'],
        ['8', '质量通病防治重点分布图', '图8-2', '与表8-7质量通病防治清单对应', '已随方案附图'],
        ['9', '应急响应流程图', '图9-1', '与第9章9.3节应急响应程序对应', '已随方案附图'],
    ]
    k = len(dwg_rows) + 1
    for r in extra_dwgs:
        dwg_rows.append([str(k)] + r)
        k += 1
    blocks += _tbl(s, '表%s-1  附图清单' % n,
                   ['序号', '图纸名称', '图号', '用途/说明', '状态'],
                   dwg_rows, [0.9, 3.6, 1.7, 6.2, 3.0])
    blocks += [
        _h2(s, '%s.2  附图编制要求' % n),
        _p(s, '（1）附图应与正文表述一致，图名置于图下方居中，图号按“章-序号”连续编号，图内文字、符号、尺寸标注清晰规范，图幅方向与装订方向一致。'),
        _p(s, '（2）流程图：项目管理组织机构图采用树形总线结构；施工工艺流程、质量验收、质量通病防治闭环、应急响应等流程图采用统一图元，'
              '执行“白底、黑字、黑色单线边框、正交连接线加箭头、自左至右/自上而下蛇形回折”，起止框、判断框、处理框区分清楚，节点文字简洁、不跨行断字。'),
        _p(s, '（3）横道图：按工作日/周排布时间列，分施工准备、施工阶段、竣工验收阶段分组着色，标注各项工作的起止日期与持续时间，并标注开工、完工里程碑；'
              '横道图与表4.1-1施工进度计划、资源配置计划保持同一时间基准。'),
        _p(s, '（4）工艺图示：与表6-1分项工程工艺流程一一对应，突出工序顺序、构造做法、质量通病预控要点及安全防护要求（安全帽、安全带、临边防护、警戒区等），'
              '做到图文结合、图表化、有针对性；图内不得出现与本工程无关的项目名称、标识或水印。具体构造做法、材料规格以设计文件、现行规范及经审批的专项施工方案为准。'),
        _p(s, '（5）平面布置图应标注指北针、尺寸、材料堆场、加工区、临时设施及消防通道；节点详图应标注尺寸、材料、构造做法及执行标准图集编号；'
              '进度图、危险源清单、验收指标应与相应表格和数据保持一致。'),
        _h2(s, '%s.3  计算书' % n),
        _p(s, '涉及危大工程或需要验算的临时结构、临时用电及配电线路应附计算书。计算书内容包括：计算依据、计算简图、荷载（负荷）取值及组合、'
              '参数来源、验算过程及结论；计算书由编制人编制、审核人审核并签字，作为专项方案的组成部分一并报审（或论证）。本方案主要验算项目、参数取值、逐步验算过程及结论汇总见本节下文。'),
    ]
    calc_info = {}
    try:
        import plan_calc as PCALC
        cbook = PCALC.build_calc(n, ctx)
        blocks += cbook.get('blocks') or []
        calc_info = {'items': [{'key': it['key'], 'title': it['title'], 'result': it['result'], 'passed': it['passed']} for it in cbook.get('items') or []]}
    except Exception as ce:
        calc_info = {'error': str(ce)}
        blocks.append(_p(s, '本节验算内容应结合设计文件及现场实际参数按现行规范补充计算书后随方案报审。'))
    blocks += [
        _h2(s, '%s.4  待核实信息清单' % n),
        _p(s, '本方案对尚未取得设计文件、地勘报告及合同明确依据的参数统一标注“待项目提供”，施工前由项目技术负责人组织对照设计文件、施工合同及现场条件逐项核实并据实填写，'
              '核实后的参数同步修订相关章节及表格。当前需核实确认的信息见表%s-2。' % n),
    ]
    rows = []
    for i, g in enumerate(gaps, 1):
        field = g.get('field') or ''
        rows.append([g.get('gapId') or ('GAP-%d' % i), g.get('name') or field,
                     _GAP_CHAPTER.get(field, '相关章节'), '项目技术部/项目各专业岗位', '施工前核实'])
    if not rows:
        rows = [['—', '无（项目信息已完整）', '—', '—', '已完整']]
    blocks += _tbl(s, '表%s-2  待核实信息清单' % n,
                   ['编号', '信息项', '影响章节', '核实责任方', '状态'], rows,
                   [2.6, 3.0, 4.6, 3.8, 2.4])
    return blocks


_GAP_CHAPTER = {
    'project': '封面、2.1 工程建设概况', 'ptype': '2.1 工程建设概况', 'location': '2.1、2.3 施工平面布置',
    'unit': '封面、2.1 工程建设概况', 'author': '封面、修订记录', 'date': '封面、修订记录',
    'scope': '2.1 工程建设概况', 'baseline': '4.1 施工进度计划', 'params': '6.2 主要施工技术参数',
    'hazards': '2.2 危大工程概况、6.2 危大工程管控', 'drawings': '10.1 附图清单', 'citations': '1.2 编制依据一览表',
}


def _blocks_generic(n, ctx):
    s = '本章内容'
    return [
        _h2(s, '%s.1  本章内容' % n),
        _p(s, '本章内容依据施工图设计文件、施工合同、现行规范及经审批的施工组织设计编制，与方案其他章节及附表配套使用。'),
    ]


_BUILDERS = {
    'prepare': _blocks_prepare, 'method': _blocks_method, 'accept': _blocks_accept,
    'manage': _blocks_manage, 'emergency': _blocks_emergency, 'drawing': _blocks_drawing,
    'generic': _blocks_generic,
}


def _checklist_blocks(ch, facts):
    """第1~4章（由 plan_format 标准渲染器写入 Word）的章节规则卡，供页面预览与 QA 溯源。"""
    title = ch.get('title') or ''
    no = ch.get('no') or 'X'
    blocks = [{'type': 'h2', 'slot': '编制要求', 'text': '本章编制要求'}]
    req = ch.get('requirement') or ''
    blocks.append({'type': 'p', 'slot': '编制要求', 'text': req or '按所选方案模板及本章编制规则编写；未提供的项目参数、人员、证号、日期和图纸编号统一标注“待项目提供”，不得虚构。'})
    rows = [
        ['编制要求', req or '按模板章节要素逐项编制', ch.get('ruleSource') or '章节编制规则'],
        ['依据/出处', ch.get('basis') or '合同、施工图、现行规范及项目资料（待补充）', '不得空挂依据'],
        ['自检要点', ch.get('selfcheck') or '章节完整、参数有出处、表号连续、编号统一', '成稿前逐项核验'],
        ['红线', ch.get('redline') or '未提供参数不得编造；危大判定未闭合不得施工', '报审前闭环'],
    ]
    if ch.get('tables'):
        rows.append(['应配表格', ch['tables'], '表名在表上方，表号按“章.节-序”连续编号'])
    blocks.append({'type': 'caption', 'slot': '编制控制表', 'text': '表%s-1  %s编制控制表' % (no, re.sub(r'^[一二三四五六七八九十0-9]+[、.\s]*', '', title))})
    blocks.append({'type': 'table', 'slot': '编制控制表', 'headers': ['控制项', '编制内容/要求', '检查口径'], 'rows': rows, 'widths': [2.6, 9.8, 4.0]})
    matched = _match_facts(facts, title)[:8]
    if matched:
        blocks.append({'type': 'caption', 'slot': '证据表', 'text': '表%s-2  本章证据与来源表' % no})
        blocks.append({'type': 'table', 'slot': '证据表', 'headers': ['事实ID', '名称', '采用值/摘要', '来源与定位'],
                       'rows': [[f.get('factId', ''), f.get('name', ''), f.get('value', ''),
                                 '%s @ %s' % (f.get('sourceRef', ''), f.get('locator', ''))] for f in matched],
                       'widths': [2.2, 3.2, 6.4, 4.6]})
    return blocks, matched


def _match_facts(facts, title):
    keywords = ['工程', '规范', '参数', '危险源', '图纸', '进度', '人员', '设备', '材料']
    matched = []
    for f in facts or []:
        if any(k in str(f.get('name', '')) for k in keywords) or any(k in title for k in keywords):
            matched.append(f)
    return matched


def _chapter_blocks(ch, facts, chapter_titles=None, gaps=None, seq=None, library=None, knowledge=None):
    """章节内容块：1~4章返回规则卡（Word 由 plan_format 渲染），5~10章生成正式章节正文。"""
    title = ch.get('title') or ''
    kind = _chapter_kind(title)
    if kind in ('basis', 'overview', 'deploy', 'schedule'):
        bl, mt = _checklist_blocks(ch, facts)
        return bl, mt
    n = _chapter_number(ch, seq or 1)
    ctx = {
        'params': _fact_list(facts, 'F-P'),
        'hazards': _fact_hazards(facts),
        'gaps': gaps or [],
        'title': title,
        'no': n,
        'library': library or {},
        'knowledge': knowledge or {},
    }
    blocks = _BUILDERS.get(kind, _blocks_generic)(n, ctx)
    return blocks, _match_facts(facts, title)


def build_chapter(b):
    run_id = b.get('runId')
    spec = b.get('templateSpec') or get(run_id, 'templateSpec') or {}
    fb = b.get('factBase') or get(run_id, 'factBase') or {}
    ch = next((c for c in spec.get('chapters', []) if c.get('key') == b.get('chapterKey') or c.get('id') == b.get('chapterKey')), {})
    if not ch and b.get('title'):
        ch = {'key': b.get('chapterKey'), 'title': b.get('title'), 'no': b.get('no') or ''}
    title = ch.get('title', '')
    sl = slots(title)
    facts = fb.get('facts', [])
    chapter_titles = [c.get('title', '') for c in spec.get('chapters', []) if isinstance(c, dict)]
    seq = next((k + 1 for k, c in enumerate(spec.get('chapters', [])) if c.get('key') == ch.get('key')), len(spec.get('chapters', [])))
    library = fb.get('library') or {}
    if not library and PLIB:
        try:
            library = PLIB.build_context(fb.get('info') or {}, {'schemeName': b.get('schemeName') or spec.get('schemeName') or ''})
        except Exception:
            library = {}
    knowledge = fb.get('knowledge') or {}
    if not knowledge and PKB:
        try:
            knowledge = PKB.build_context(fb.get('info') or {}, {'schemeName': b.get('schemeName') or spec.get('schemeName') or '',
                                                                 'title': spec.get('templateName') or ''})
        except Exception:
            knowledge = {}
    blocks, matched = _chapter_blocks(ch, facts, chapter_titles, fb.get('gaps') or [], seq, library, knowledge)
    evidence_ids = [f.get('factId') for f in matched]
    coverage = round(min(1.0, len(matched) / max(1, len(sl))), 2)
    out = {
        'runId': run_id,
        'chapterKey': ch.get('key') or b.get('chapterKey'),
        'no': ch.get('no') or '',
        'title': title,
        'slots': sl,
        'blocks': blocks,
        'evidenceIds': evidence_ids,
        'visualPlan': {k: sum(1 for x in sl if x['type'] == k) for k in sorted(set(x['type'] for x in sl))},
        'visualActual': {'tables': sum(1 for x in blocks if x.get('type') == 'table'),
                         'figures': sum(1 for x in blocks if x.get('type') == 'figure')},
        'evidenceCoverage': coverage,
        'visualPass': any(x.get('type') in ('table', 'figure') for x in blocks),
        'status': 'ready-draft' if ch.get('requirement') else 'needs-rule',
        'facts': matched[:8],
        'rule': {k: ch.get(k, '') for k in ('requirement', 'basis', 'selfcheck', 'redline', 'tables', 'format', 'ruleSource')},
    }
    arr = get(run_id, 'chapters') or []
    arr = [x for x in arr if x.get('chapterKey') != out['chapterKey']] + [out]
    put(run_id, 'chapters', arr)
    log(run_id, 'A5/A6/A7 ' + str(out['chapterKey']), '完成',
        '证据 %.0f%% · 块 %d · 表 %d' % (coverage * 100, len(blocks), out['visualActual']['tables']))
    return {'ok': True, 'data': out}


def build_qa(b):
    run_id = b.get('runId')
    spec = b.get('templateSpec') or get(run_id, 'templateSpec') or {}
    fb = b.get('factBase') or get(run_id, 'factBase') or {}
    gaps = fb.get('gaps', [])
    conflicts = fb.get('conflicts', [])
    chapters = get(run_id, 'chapters') or []
    issues = []
    for g in gaps:
        issues.append({'issueId': 'Q-' + g.get('gapId', 'GAP'), 'severity': g.get('blockLevel', 'P1'),
                       'kind': '信息缺口', 'location': g.get('locator') or '项目信息',
                       'field': g.get('field'), 'detail': g.get('reason'),
                       'rollback': '返回第3步“项目信息与定值”补录后重新执行流水线',
                       'requiredFix': '在「项目信息与定值」补录，不得编造',
                       'gapId': g.get('gapId')})
    for c in conflicts:
        issues.append({'issueId': 'Q-' + c.get('conflictId', 'CONF'), 'severity': 'P1',
                       'kind': '参数/规范冲突', 'location': c.get('name'), 'field': 'conflict',
                       'detail': c.get('reason', '') + '：' + '、'.join(c.get('values') or []),
                       'rollback': '返回第3步统一唯一基准，或在规范引用中替换现行版本',
                       'requiredFix': c.get('policy', '统一口径并保留出处')})
    weak = [c.get('chapterKey') for c in chapters if c.get('evidenceCoverage', 0) < 0.3]
    if weak:
        issues.append({'issueId': 'Q-EVIDENCE', 'severity': 'P1', 'kind': '证据不足',
                       'location': '、'.join(weak), 'field': 'evidence',
                       'detail': '章节证据覆盖偏低：' + '、'.join(str(x) for x in weak),
                       'rollback': '返回第3步补充图纸、规范条文、参数或危大清单后重跑',
                       'requiredFix': '补充可追溯证据；无法提供时保留“待项目提供”'})
    # 成稿质量统计：正文字数、小节数、表格数、待补充占位、表号重复、正文单薄章节
    stats = {'chapters': len(chapters), 'sections': 0, 'tables': 0, 'figures': 0, 'chars': 0, 'placeholders': 0}
    dup_caps, seen_caps, thin = [], set(), []
    for c in chapters:
        blocks = c.get('blocks') or []
        secs = sum(1 for b in blocks if isinstance(b, dict) and b.get('type') == 'h2')
        tbls = sum(1 for b in blocks if isinstance(b, dict) and b.get('type') == 'table')
        figs = sum(1 for b in blocks if isinstance(b, dict) and b.get('type') == 'figure')
        txt = ''.join(str(b.get('text') or '') for b in blocks if isinstance(b, dict) and b.get('type') in ('p', 'bullet', 'h2', 'caption'))
        stats['sections'] += secs
        stats['tables'] += tbls
        stats['figures'] += figs
        stats['chars'] += len(txt)
        stats['placeholders'] += txt.count('待项目提供')
        for b in blocks:
            if isinstance(b, dict) and b.get('type') == 'caption':
                key = re.sub(r'\s+', '', str(b.get('text') or ''))[:16]
                if key in seen_caps:
                    dup_caps.append(key)
                seen_caps.add(key)
        ct = str(c.get('title') or '')
        if ct and not any(k in ct for k in ('依据', '概况', '部署', '进度')) and secs < 2:
            thin.append(ct)
    if dup_caps:
        issues.append({'issueId': 'Q-DUPCAP', 'severity': 'P1', 'kind': '表号重复',
                       'location': '、'.join(sorted(set(dup_caps))[:5]), 'field': 'tableNumber',
                       'detail': '存在重复表题/表号：' + '、'.join(sorted(set(dup_caps))[:5]),
                       'rollback': '返回对应章节重新生成，表号按章连续编号',
                       'requiredFix': '同一章内表号唯一、表题在表上方'})
    if thin:
        issues.append({'issueId': 'Q-THIN', 'severity': 'P2', 'kind': '正文单薄',
                       'location': '、'.join(thin[:5]), 'field': 'content',
                       'detail': '以下章节未按小节展开正文：' + '、'.join(thin[:5]),
                       'rollback': '重新执行逐章精编，按章节模板展开小节',
                       'requiredFix': '每章至少 2 个二级小节并配正文/表格'})
    if chapters and stats['figures'] == 0:
        issues.append({'issueId': 'Q-FIG', 'severity': 'P2', 'kind': '附图不足',
                       'location': '第3~9章', 'field': 'figure',
                       'detail': '方案未生成组织机构图、横道图、工艺流程图、验收流程图、通病防治流程图、应急响应流程图等附图',
                       'rollback': '重新执行出稿，由 plan_figures 调用 mermaid-diagram-generator 技能生成附图并插入正文',
                       'requiredFix': '图文结合：按模板配置组织机构图、横道图、工艺流程图、验收流程图、通病防治流程图、应急响应流程图及工艺示意图，图名置于图下方'})
    lib_m = (fb.get('library') or {}).get('matched') or []
    lib_sub = (fb.get('library') or {}).get('subitems') or []
    kb_m = (fb.get('knowledge') or {}).get('matched') or []
    kb_stats = (fb.get('knowledge') or {}).get('counts') or {}
    # 方案库/知识库作为内部参考来源，仅在后台质量报告中统计，不作为方案正文内容或扣分项
    stats['library'] = len(lib_m)
    stats['librarySubitems'] = len(lib_sub)
    stats['knowledge'] = len(kb_m)
    stats['knowledgePoints'] = kb_stats.get('points') or 0
    chapter_titles = [c.get('title', '') for c in spec.get('chapters', [])]
    order31 = []
    for item, kws in ORDER31:
        authored = None
        for c in chapters:
            title_text = str(c.get('title', ''))
            block_text = json.dumps(c.get('blocks') or [], ensure_ascii=False)
            if any(k in title_text or k in block_text for k in kws):
                authored = c
                break
        hit = (authored or {}).get('title', '')
        passed = bool(authored and authored.get('blocks'))
        order31.append({'item': item, 'pass': passed, 'chapter': hit,
                        'evidence': (authored or {}).get('chapterKey', '')})
    # 正文纯净度自检：不得出现编制过程、工具、素材来源等非方案内容字样
    banned = ['方案库', '知识库', '真实施工照片', 'BIM图片', 'handcalcs', 'gantt-planner', 'visio-flowchart',
              'Microsoft Visio', '.vsdx', '.pptx', '流水线', '开源计算', '本应用']
    if chapters:
        alljson = json.dumps(chapters, ensure_ascii=False)
        hits = [w for w in banned if w in alljson]
        if hits:
            issues.append({'issueId': 'Q-META', 'severity': 'P1', 'kind': '正文含非方案内容',
                           'location': '章节正文', 'field': 'content',
                           'detail': '正文出现编制过程/工具/素材来源等非方案内容字样：' + '、'.join(hits),
                           'rollback': '清除相关表述后重新出稿',
                           'requiredFix': '方案正文仅保留方案内容，编制工具与参考来源仅在后台记录'})
    p0 = sum(1 for x in issues if x['severity'] == 'P0')
    out = {'runId': run_id, 'issueCount': len(issues), 'p0': p0,
           'canSubmit': p0 == 0, 'draftAllowed': True,
           'order31': order31, 'issues': issues, 'stats': stats,
           'summary': 'P0 %d 项；P1/P2 %d 项；正文 %d 小节 / %d 表 / %d 图 / 约 %d 字；内部参考：方案库 %d 份（分项 %d 个）、知识库 %d 篇（要点 %d 条）；初稿可生成，P0 未闭环前不得作为报审定稿。' % (
               p0, len(issues) - p0, stats['sections'], stats['tables'], stats['figures'], stats['chars'],
               len(lib_m), stats['librarySubitems'], len(kb_m), stats['knowledgePoints'])}
    put(run_id, 'qaReport', out)
    log(run_id, 'A8 合规审查', '通过' if p0 == 0 else '待整改', '问题 %d (P0 %d)' % (len(issues), p0))
    return {'ok': True, 'data': out}


def _chapter_specs(spec, chapters):
    authored = {c.get('chapterKey'): c for c in chapters}
    out = []
    for sc in spec.get('chapters', []):
        ac = authored.get(sc.get('key')) or {}
        merged = dict(sc)
        merged['blocks'] = ac.get('blocks') or []
        merged['evidenceIds'] = ac.get('evidenceIds') or []
        merged['status'] = ac.get('status') or 'draft'
        out.append(merged)
    return out


def deliver(b):
    run_id = b.get('runId')
    spec = b.get('templateSpec') or get(run_id, 'templateSpec') or build_spec(b).get('data')
    fb = b.get('factBase') or get(run_id, 'factBase') or {}
    chapters = get(run_id, 'chapters') or []
    if not chapters:
        # 允许只调用 deliver 时补齐逐章产物
        for ch in spec.get('chapters', []):
            build_chapter({'runId': run_id, 'chapterKey': ch.get('key'), 'templateSpec': spec, 'factBase': fb})
        chapters = get(run_id, 'chapters') or []
    info = normalize_info(b)
    if not info.get('project') and spec.get('project'):
        info['project'] = spec.get('project')
    if not info.get('output_dir') and spec.get('output_dir'):
        info['output_dir'] = spec.get('output_dir')
    if not info.get('schemeName'):
        info['schemeName'] = b.get('schemeName') or spec.get('schemeName') or ''
    if not info.get('grade'):
        info['grade'] = b.get('grade') or spec.get('grade') or ''
    chapter_specs = _chapter_specs(spec, chapters)
    master = b.get('master') or b.get('templatePath') or spec.get('templatePath') or ''
    payload = {
        'op': 'compile',
        'master': master,
        'templatePath': master,
        'scheme': b.get('scheme') or spec.get('scheme') or 'cscec',
        'schemeKey': b.get('schemeKey') or spec.get('schemeKey') or '',
        'schemeName': b.get('schemeName') or spec.get('schemeName') or '',
        'grade': b.get('grade') or spec.get('grade') or 'B',
        'ruleGroup': b.get('ruleGroup') or spec.get('ruleGroup') or '',
        'chapters': [c.get('key') or c.get('id') for c in chapter_specs],
        'chapterTitles': [c.get('title') for c in chapter_specs],
        'chapterSpecs': chapter_specs,
        'info': info,
        'output_dir': b.get('output_dir') or spec.get('output_dir') or info.get('output_dir', ''),
        'runId': run_id,
    }
    r = subprocess.run([PY, '-X', 'utf8', COMPILE_PY],
                        input=json.dumps(payload, ensure_ascii=False),
                        capture_output=True, text=True, encoding='utf-8', timeout=300,
                        cwd=HERE, env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    stdout = (r.stdout or '').strip()
    line = stdout.split('\n')[-1] if stdout else ''
    try:
        result = json.loads(line)
    except Exception:
        result = {'ok': False, 'error': (r.stderr or line or '引擎无输出')[-1200:], 'stdout': stdout[-1200:]}
    result['masterRequested'] = master
    result['artifactsDir'] = run_dir(run_id)
    if result.get('ok') and not result.get('library'):
        result['library'] = {'business': (fb.get('library') or {}).get('business'),
                             'matched': (fb.get('library') or {}).get('matched') or [],
                             'subitems': [{'cat': s.get('cat'), 'flow': s.get('flow')} for s in ((fb.get('library') or {}).get('subitems') or [])],
                             'supplements': [{'display': m.get('display'), 'topic': m.get('topic')} for m in ((fb.get('library') or {}).get('supplements') or [])]}
    if result.get('ok') and not result.get('knowledge'):
        kbc = fb.get('knowledge') or {}
        result['knowledge'] = {'counts': kbc.get('counts') or {}, 'dirs': kbc.get('dirs') or [],
                               'matched': [{'title': m.get('title'), 'section': m.get('section'),
                                            'categories': m.get('categories') or [],
                                            'points': len(m.get('points') or [])} for m in (kbc.get('matched') or [])]}
    out = {'runId': run_id, 'data': result, 'artifactsDir': run_dir(run_id),
           'chapterCount': len(chapter_specs), 'qa': get(run_id, 'qaReport')}
    put(run_id, 'deliver', out)
    log(run_id, 'A9 排版交付', '完成' if result.get('ok') else '失败',
        result.get('name') or result.get('error', ''))
    return {'ok': True, 'data': out}


def main():
    req = json.loads(sys.stdin.read() or '{}')
    op = req.get('op')
    body = req.get('body') or {}
    fn = {'spec': build_spec, 'facts': build_facts, 'chapter': build_chapter,
          'qa': build_qa, 'deliver': deliver}.get(op)
    if not fn:
        print(json.dumps({'ok': False, 'error': '未知操作: ' + str(op)}, ensure_ascii=False))
        return
    print(json.dumps(fn(body), ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        import traceback
        print(json.dumps({'ok': False, 'error': str(e), 'trace': traceback.format_exc()[-1200:]}, ensure_ascii=False))
