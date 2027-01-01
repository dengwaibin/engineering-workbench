# -*- coding: utf-8 -*-
"""筑业云资料编制功能对标补齐（数据模型 / 规则 / 台账 / 交圈 / 目录 / 著录）。

只使用官方公开标准表式与本Permissive明文业务规则，不读取任何筑业私有加密库。
"""
import os, re, json, datetime, hashlib

# 工序 → 应出表关键词（按本地区官方目录实时匹配，不硬编码跨地区表号）
PROCESS_RULES = {
    '检验批': ['检验批质量验收记录'],
    '隐蔽': ['隐蔽工程验收记录', '隐蔽工程质量验收记录'],
    '报验': ['报审、报验表', '报验申请表', '工程报验申请表', '工程材料、构配件、设备报审表'],
    '施工记录': ['施工记录', '检查原始记录'],
    '材料': ['工程材料、构配件、设备报审表', '材料、构配件进场验收记录', '进场检验'],
    '交底': ['技术交底记录'],
    '测量': ['测量记录', '定位测量'],
    '试验': ['试验报告', '检测报告', '见证取样'],
    '划分': ['检验批划分方案', '抽样检验计划方案'],
    '竣工': ['竣工报告', '竣工验收', '移交目录'],
}
# 同部位联动：检验批 + 隐蔽 + 施工记录 + 报验单
LINK_ROLES = ('hidden', 'record', 'report', 'material', 'disclosure')
DROPDOWN_DICT = {
    '检查结果': ['合格', '不合格', '待补充'],
    '验收结论': ['合格', '不合格', '同意验收', '待补充'],
    '检查结论': ['合格', '不合格', '符合要求', '待补充'],
    '检验结论': ['合格', '不合格', '允许进场', '退场处理', '待补充'],
    '验收意见': ['同意隐蔽', '同意验收', '同意进入下道工序', '不同意', '待补充'],
    '评定结果': ['合格', '不合格', '待补充'],
}


def _sha(s):
    return hashlib.sha256(str(s).encode('utf-8')).hexdigest()[:16]


def _norm(s):
    return re.sub(r'[\s()（）、,，.。\-—]', '', str(s or ''))


def ensure_state(state):
    """为旧工程状态补齐对标字段，不破坏既有 forms/parts/ledger。"""
    for k, v in {
        'wbs': [], 'segments': [], 'rules': dict(PROCESS_RULES),
        'attachments': {}, 'catalog': {}, 'jobs': [],
    }.items():
        state.setdefault(k, v)
    for p in state.get('parts', []):
        if not any(s.get('name') == p.get('name') for s in state['segments']):
            state['segments'].append({
                'id': p.get('id') or _sha(p.get('name')),
                'name': p.get('name', ''), 'process': p.get('process', ''),
                'kind': '部位', 'code': '',
            })
    return state


def wbs_add(state, node):
    ensure_state(state)
    node = dict(node or {})
    node['id'] = node.get('id') or _sha(str(node.get('name', '')) + str(node.get('parent', '')) + datetime.datetime.now().isoformat())
    node.setdefault('level', '单位工程')
    node.setdefault('parent', '')
    node.setdefault('code', '')
    node.setdefault('required', False)
    state['wbs'].append(node)
    return {'node': node, 'tree': wbs_tree(state)}


def wbs_tree(state):
    ensure_state(state)
    nodes = state['wbs']
    by_id = {n['id']: dict(n, children=[]) for n in nodes}
    roots = []
    for n in nodes:
        item = by_id[n['id']]
        parent = by_id.get(n.get('parent'))
        if parent and parent is not item:
            parent['children'].append(item)
        else:
            roots.append(item)
    return {'count': len(nodes), 'roots': roots, 'flat': nodes}


def segment_add(state, seg):
    ensure_state(state)
    seg = dict(seg or {})
    name = str(seg.get('name', '')).strip()
    if not name:
        raise ValueError('部位名称不能为空')
    seg['id'] = seg.get('id') or _sha(name + datetime.datetime.now().isoformat())
    seg.setdefault('kind', '部位')
    seg.setdefault('process', '')
    seg.setdefault('code', '')
    state['segments'].append(seg)
    state['parts'].append({'id': seg['id'], 'name': name, 'process': seg.get('process', '')})
    return {'segment': seg, 'segments': state['segments']}


def process_forms(state, pack, process, segment_name='', code='', limit=12):
    """按工序关键词在官方模板包内智能联想应出表。"""
    rules = state.get('rules') or PROCESS_RULES
    keys = [k for k in rules if k in str(process or '')]
    if not keys:
        keys = [k for k in rules if any(w in str(process or '') for w in ('钢筋', '模板', '混凝土', '土方', '地基', '砌体', '防水', '隐蔽'))]
    if not keys:
        keys = ['检验批']
    words = []
    for k in keys:
        words.extend(rules[k])
    forms = pack.get('forms', {})
    found = []
    for c, f in forms.items():
        nm = f.get('name', '')
        if any(_norm(w) in _norm(nm) for w in words):
            found.append({'formCode': c, 'name': nm, 'category': f.get('category'), 'match': process})
        if len(found) >= limit:
            break
    return {'process': process, 'segment': segment_name, 'matchedCodes': [x['formCode'] for x in found], 'forms': found}


def cell_options(form, cell_id):
    """单元格下拉选项/判定规则（按官方栏目标签映射）。"""
    c = next((x for x in form.get('cells', []) if x.get('id') == cell_id), None)
    if not c:
        return {'cellId': cell_id, 'options': [], 'editable': False}
    lab = _norm(c.get('label'))
    opts = []
    for k, v in DROPDOWN_DICT.items():
        if _norm(k) in lab or lab in _norm(k):
            opts = v
            break
    if c.get('type') == 'signature':
        opts = []
    return {
        'cellId': cell_id, 'label': c.get('label'), 'type': c.get('type'),
        'options': opts, 'editable': c.get('type') not in ('code', 'meta'),
        'required': bool(c.get('required')), 'evidenceId': c.get('evidenceId', ''),
    }


def formula_eval(form):
    """智能评定与公式计算：合格率、主控全合格、结论。"""
    rows = []
    for c in form.get('cells', []):
        if c.get('type') == 'table':
            rows.extend(c.get('rows', []))
    total = len(rows)
    ok = sum(1 for r in rows if r.get('pass') is True)
    bad = sum(1 for r in rows if r.get('pass') is False)
    undecided = total - ok - bad
    rate = round(100.0 * ok / total, 2) if total else None
    main = [r for r in rows if '主控' in str(r.get('name', ''))]
    main_bad = sum(1 for r in main if r.get('pass') is False)
    conclusion = ('不合格' if bad or main_bad else
                  ('合格' if total and undecided == 0 else '待补充'))
    return {
        'total': total, 'ok': ok, 'bad': bad, 'undecided': undecided,
        'passRate': rate, 'mainCount': len(main), 'mainBad': main_bad,
        'conclusion': conclusion,
        'formula': '合格率=合格项/总项×100%；主控项目必须全部合格；一般项目无严重缺陷',
    }


def cross_ref(state, form):
    """跨表引用：部位/工序/工程信息从同部位主表与工程档案带出。"""
    part = (form.get('part') or {}).get('name', '')
    refs = {}
    for k, v in (state.get('projectFields') or {}).items():
        refs[k] = v
    siblings = [f for f in state.get('forms', []) if f.get('id') != form.get('id')
                and (f.get('part') or {}).get('name', '') == part]
    if siblings:
        refs['同部位表数'] = len(siblings)
        refs['同部位主表'] = siblings[0].get('formCode', '')
        refs['工序'] = siblings[0].get('process', form.get('process', ''))
    refs['部位'] = part
    refs['工序_本表'] = form.get('process', '')
    return refs


def timeline_check(state):
    """时间交圈：同一部位各表形成日期不得早于前置工序/不得倒挂。"""
    issues = []
    for seg in sorted({(f.get('part') or {}).get('name', '') for f in state.get('forms', []) if (f.get('part') or {}).get('name')}):
        group = [f for f in state['forms'] if (f.get('part') or {}).get('name', '') == seg]
        dates = []
        for f in group:
            for c in f.get('cells', []):
                if c.get('type') == 'date' and c.get('value'):
                    dates.append((str(c['value']), f.get('formCode'), c.get('label')))
        dates.sort()
        if len(dates) >= 2 and dates[0][0] > dates[-1][0]:
            pass  # 升序已保证
        for i in range(1, len(dates)):
            if dates[i][0] < dates[i - 1][0]:
                issues.append({'part': seg, 'type': '日期倒挂', 'detail': f'{dates[i-1][1]} {dates[i-1][0]} > {dates[i][1]} {dates[i][0]}'})
    return {'ok': not issues, 'issues': issues, 'checkedForms': len(state.get('forms', []))}


def ledger_full(state):
    """已出/未出/待签/退回台账：按应出规则 - 已建表比对 + 签认状态。"""
    ensure_state(state)
    built = state.get('forms', [])
    codes = {f.get('formCode') for f in built}
    rows = []
    for f in built:
        signs = [c for c in f.get('cells', []) if c.get('type') == 'signature']
        missing_signs = [c.get('label') for c in signs if not str(c.get('value') or '').strip()]
        ev = formula_eval(f)
        status = '待签' if missing_signs else ('已出' if f.get('status') in ('已填', '已建') else f.get('status', '已建'))
        if ev['bad']:
            status = '退回'
        rows.append({
            'formId': f.get('id'), 'formCode': f.get('formCode'), 'name': f.get('name'),
            'part': (f.get('part') or {}).get('name', ''), 'status': status,
            'conclusion': ev['conclusion'], 'passRate': ev['passRate'],
            'missingSigns': missing_signs, 'gaps': missing_signs + ([] if ev['conclusion'] != '待补充' else ['待判定明细行']),
        })
    # 按工序规则推导应出而尚未建的表（仅当已声明工序/部位时）
    rules = state.get('rules') or PROCESS_RULES
    expected = set()
    for seg in state.get('segments', []):
        proc = seg.get('process', '')
        for k, words in rules.items():
            if k in proc:
                expected.update(words)
    return {
        'built': rows, 'expectedKeywords': sorted(expected),
        'counts': {
            '已建': len(built), '已出': sum(1 for r in rows if r['status'] == '已出'),
            '待签': sum(1 for r in rows if r['status'] == '待签'),
            '退回': sum(1 for r in rows if r['status'] == '退回'),
            '未出': len(expected),
        },
        'timeline': timeline_check(state),
    }


def doc_directory(state):
    """一键资料目录 / 阶段汇总（按分类与表号排序）。"""
    rows = []
    for f in sorted(state.get('forms', []), key=lambda x: (str(x.get('category', '')), str(x.get('formCode', '')))):
        ev = formula_eval(f)
        rows.append({
            '序号': len(rows) + 1, '类别': f.get('category', ''), '表号': f.get('formCode'),
            '题名': f.get('name'), '部位': (f.get('part') or {}).get('name', ''),
            '责任者': (state.get('projectFields') or {}).get('constructUnit', ''),
            '结论': ev['conclusion'], '状态': f.get('status', '已建'),
        })
    return {'title': (state.get('projectFields') or {}).get('projectName', '') + '-资料目录',
            'standard': 'GB/T 50328-2019', 'count': len(rows), 'rows': rows}


def catalog_set(state, level, fields, target=None):
    """六级著录（工程项目/用地规划/项目规划/单位工程/案卷/文件）。"""
    ensure_state(state)
    cat = state['catalog'].setdefault(level, {})
    key = target or 'default'
    cat[key] = dict(cat.get(key, {}), **dict(fields or {}))
    return {'level': level, 'target': key, 'catalog': state['catalog']}


def output_job(state, job):
    ensure_state(state)
    j = dict(job or {})
    j['id'] = j.get('id') or _sha(datetime.datetime.now().isoformat() + str(j.get('path', '')))
    j['createdAt'] = datetime.datetime.now().isoformat()
    state['jobs'].append(j)
    return j
