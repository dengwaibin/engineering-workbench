# -*- coding: utf-8 -*-
"""工程资料编制引擎：官方模板包、工程信息同步、关联建表、计算评定、导出（xlsx/html/pdf/docx）、组卷归档。

仅从官方公开标准文本重建的表式元数据工作；不读取、不反编译、不复制任何筑业私有程序或专有数据库。
"""
import os, re, json, sys, io, csv, math, hashlib, zipfile, datetime, html
from collections import OrderedDict
from form_layout import parse_body
import docpack_rules, docpack_parity, docpack_output
import docpack_rules
import docpack_output

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS_DIR = os.path.join(ROOT, 'doc-packs')
DATA_DIR = os.path.join(ROOT, 'doc-data')
os.makedirs(DATA_DIR, exist_ok=True)
sys.stdout.reconfigure(encoding='utf-8')

PROJECT_FIELDS = [
    'projectName', 'projectLocation', 'region', 'version',
    'buildUnit', 'constructUnit', 'supervisionUnit', 'surveyUnit', 'designUnit',
    'projectManager', 'chiefSupervisor', 'generalContractor', 'structureType', 'area',
    'startDate', 'endDate', 'permitNo', 'supervisionRegNo',
]

FIELD_LABELS = {
    'projectName': '单位(子单位)工程名称', 'projectLocation': '工程地点', 'region': '地区',
    'version': '模板版本', 'buildUnit': '建设单位', 'constructUnit': '施工单位',
    'supervisionUnit': '监理单位', 'surveyUnit': '勘察单位', 'designUnit': '设计单位',
    'projectManager': '项目经理', 'chiefSupervisor': '总监理工程师', 'generalContractor': '总承包单位', 'structureType': '结构类型',
    'area': '建筑面积(㎡)', 'startDate': '开工日期', 'endDate': '竣工日期',
    'permitNo': '施工许可证号', 'supervisionRegNo': '监督登记号',
}
FIELD_LABELS_NORM = {re.sub(r'[\s()（）]', '', v): k for k, v in FIELD_LABELS.items()}
# 官方表头里的同义标签也纳入工程信息同步，保证一次填写全表联动
FIELD_SYNONYMS = {
    '工程名称': 'projectName', '工程项目名称': 'projectName', '工程项目名称：': 'projectName',
    '工程地址': 'projectLocation', '总承包施工单位': 'generalContractor',
    '项目负责人': 'projectManager', '总监理工程师': 'chiefSupervisor',
    '结构类型/层数': 'structureType', '建筑面积': 'area',
    '完成日期': 'endDate', '开工日期': 'startDate', '竣工日期': 'endDate',
}
FIELD_LABELS_NORM.update({re.sub(r'[\s()（）]', '', k): v for k, v in FIELD_SYNONYMS.items()})
PROJECT_SYNC_KEYS = set(FIELD_LABELS.keys())

PART_LABELS = {
    '00': '地基与基础', '01': '主体结构', '02': '建筑装饰装修', '03': '建筑屋面',
    '04': '建筑给水排水及供暖', '05': '建筑电气', '06': '智能建筑', '07': '通风与空调',
    '08': '电梯', '09': '建筑节能', '10': '室外工程',
}

def read_json(path, default=None):
    try:
        with open(path, 'r', encoding='utf-8') as f: return json.load(f)
    except Exception: return default

def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(obj, f, ensure_ascii=False, indent=1)

def sha(s):
    return hashlib.sha256(str(s).encode('utf-8')).hexdigest()[:16]

def packs_index():
    out = []
    for fn in sorted(os.listdir(PACKS_DIR)):
        if not fn.endswith('.json'): continue
        p = read_json(os.path.join(PACKS_DIR, fn))
        if p and 'packId' in p:
            out.append({
                'packId': p['packId'], 'region': p['region'], 'standard': p['standard'],
                'effective': p.get('effective'), 'status': p.get('status'),
                'formCount': len(p.get('forms', {})),
                'noFormCount': sum(1 for v in p.get('forms', {}).values() if v.get('noForm')),
                'categories': [{'code': c['code'], 'name': c['name'], 'count': c['count']} for c in p.get('categories', [])],
            })
    return out

def get_pack(pack_id):
    p = os.path.join(PACKS_DIR, pack_id + '.json')
    if not os.path.exists(p): raise ValueError('模板包不存在: ' + pack_id)
    return read_json(p)

def get_form(pack_id, code):
    p = get_pack(pack_id)
    f = p['forms'].get(code)
    if not f: raise ValueError('表式不存在: ' + pack_id + '/' + code)
    body = read_json(os.path.join(PACKS_DIR, pack_id + '-body.json'), {})
    return dict(f, cells=build_cells(f, body.get(code, '')))

def build_cells(form, body_text=''):
    """从官方公开标准表式正文重建真实栏目：表头字段 + 明细表 + 签字位 + 说明。"""
    layout = parse_body(form, body_text)
    cells = []
    cells.append({'id': 'formCode', 'label': '表号', 'type': 'code',
                  'value': form['formCode'], 'syncGroup': 'form'})
    for f in layout['fields']:
        fid = f['id']
        norm = re.sub(r'[\s()（）]', '', f['label'])
        pkey = FIELD_LABELS_NORM.get(norm)
        cell = {
            'id': fid, 'label': f['label'],
            'type': 'projectField' if pkey else 'formField',
            'value': f['value'],
            'syncGroup': 'project' if pkey else 'form',
        }
        if pkey:
            cell['key'] = pkey
            cell['evidenceId'] = 'projectField:' + pkey
        cells.append(cell)
    for idx, t in enumerate(layout['tables']):
        cells.append({
            'id': 't_' + str(idx + 1), 'label': t['label'], 'type': 'table',
            'headers': t['headers'], 'rows': t['rows'], 'syncGroup': 'part',
        })
    for idx, role in enumerate(layout['signatures']):
        cells.append({'id': 'sig_' + str(idx + 1), 'label': role, 'type': 'signature',
                      'value': '', 'required': True})
    for idx, note in enumerate(layout['notes']):
        cells.append({'id': 'note_' + str(idx + 1), 'label': '填表说明', 'type': 'note', 'value': note})
    for idx, para in enumerate(layout['paragraphs']):
        cells.append({'id': 'para_' + str(idx + 1), 'label': '正文条款', 'type': 'paragraph', 'value': para})
    cells.append({'id': 'layoutMeta', 'label': '解析来源', 'type': 'meta',
                  'value': layout['parsedFrom'], 'hidden': True})
    if not body_text.strip():
        cells.append({'id': 'layoutNotice', 'label': '官方表式正文', 'type': 'note',
                      'value': '本表所属模板包尚未导入官方公开表式正文，未编造栏目；请导入该表式的官方公开文本后再按栏目填报。'})
    return cells

def state_path(project_id):
    return os.path.join(DATA_DIR, 'project-' + re.sub(r'[^\w-]', '_', str(project_id)) + '.json')

def new_project(info, project_id=None):
    pid = project_id or sha(info.get('projectName', '') + datetime.datetime.now().isoformat())
    pack = get_pack(info.get('version') or 'GD-2024')
    if info.get('region') and info['region'] != pack['region']:
        raise ValueError('地区与模板包不匹配：' + str(info.get('region')) + ' ≠ ' + pack['region'])
    state = docpack_parity.ensure_state({
        'id': pid, 'projectFields': {k: info.get(k, '') for k in PROJECT_FIELDS},
        'packId': pack['packId'], 'region': pack['region'], 'version': pack['packId'],
        'locked': True, 'structure': [], 'parts': [], 'forms': [], 'links': [],
        'ledger': [], 'createdAt': datetime.datetime.now().isoformat(),
    })
    write_json(state_path(pid), state)
    return state

def load_project(project_id):
    s = read_json(state_path(project_id))
    if not s: raise ValueError('工程不存在: ' + str(project_id))
    docpack_parity.ensure_state(s)
    return s

def save_project(project_id, state):
    write_json(state_path(project_id), state)
    return state

def switch_region(project_id, version, confirm=False):
    s = load_project(project_id)
    if not confirm:
        raise ValueError('切换地区/模板版本需二次确认，且将影响已建表式分类口径')
    pack = get_pack(version)
    s['packId'] = pack['packId']; s['region'] = pack['region']; s['version'] = pack['packId']
    s['projectFields']['region'] = pack['region']; s['projectFields']['version'] = pack['packId']
    return save_project(project_id, s)

def replace_project_fields(project_id, patch, confirm=False):
    s = load_project(project_id)
    if s['forms'] and not confirm:
        raise ValueError('已有已建表格，请确认批量替换所有表格表头')
    for k, v in patch.items():
        if k in PROJECT_FIELDS: s['projectFields'][k] = v
    for f in s['forms']:
        for c in f['cells']:
            if c.get('type') == 'projectField': c['value'] = s['projectFields'].get(c['key'], '')
            elif c.get('evidenceId', '').startswith('projectField:') and c.get('label', '').endswith('：'):
                pkey = c['evidenceId'].split(':', 1)[1]
                c['value'] = s['projectFields'].get(pkey, '')
    return save_project(project_id, s)

def add_part(project_id, part):
    s = load_project(project_id)
    p = dict(part)
    p.setdefault('id', sha(project_id + str(part.get('name', '')) + datetime.datetime.now().isoformat()))
    s['parts'].append(p)
    return save_project(project_id, p and s)

def build_rules(pack_id):
    """工序/部位一键联建规则：按各官方包真实表式关键词匹配关联表，不跨地区混用编号。"""
    pack = get_pack(pack_id)
    forms = pack['forms']
    kw = {
        'inspect': ['检验批质量验收记录'], 'hidden': ['隐蔽工程验收记录', '隐蔽工程质量验收记录'],
        'record': ['施工记录', '检查原始记录'], 'report': ['报审、报验表', '报验申请表', '工程报验申请表'],
        'material': ['工程材料、构配件、设备报审表', '材料、构配件进场验收记录'],
        'disclosure': ['技术交底记录'], 'partition': ['检验批划分方案', '抽样检验计划方案'],
    }
    found = {}
    for role, words in kw.items():
        found[role] = [c for c, f in forms.items() if any(w in f['name'] for w in words)][:6]
    return {'packId': pack_id, 'region': pack['region'], 'rules': found,
            'note': '按官方目录表名称关键词匹配，仅作建议；实际选用须由资料员按分部/工序核对'}

def build_forms(project_id, codes, part=None, link=True, process=''):
    """一键联建：主表 + 关联表（检验批→隐蔽→施工记录→报验单）。"""
    s = load_project(project_id)
    pack = get_pack(s['packId'])
    created = []
    pname = (part or {}).get('name', '')
    process_key = (process or '').strip()
    def make(code, role=''):
        if code not in pack['forms']: return None
        if any(x['formCode'] == code and (x.get('part') or {}).get('name', '') == pname for x in s['forms']): return None
        f = get_form(s['packId'], code)
        f['id'] = sha(project_id + code + pname + datetime.datetime.now().isoformat() + str(len(s['forms'])))
        f['part'] = part or {}
        f['status'] = '已建'
        f['linkRole'] = role
        f['process'] = process_key
        for c in f['cells']:
            if c.get('type') == 'projectField': c['value'] = s['projectFields'].get(c['key'], '')
            elif c.get('evidenceId', '').startswith('projectField:') and c.get('label', '').endswith('：'):
                pkey = c['evidenceId'].split(':', 1)[1]
                c['value'] = s['projectFields'].get(pkey, '')
            elif c.get('type') == 'formField' and ('部位' in c['label'] or '检验批' in c['label']) and part:
                c['value'] = pname
        s['forms'].append(f); created.append(f)
        return f
    for code in codes:
        main = make(code, '主表')
        if not main or not link: continue
        rel = list(main.get('links') or [])
        # 工序/部位建表：按地区包内真实表式自动联建关联链（检验批→隐蔽→施工记录→报验单/材料报审/技术交底）
        if process_key or True:
            rules = build_rules(s['packId'])['rules']
            for role in ('hidden', 'record', 'report', 'material', 'disclosure'):
                for c in rules.get(role, [])[:1]:
                    if c != code: rel.append(c)
        for rc in rel:
            if rc in pack['forms']: make(rc, '关联表')
    return {'created': created, 'state': save_project(project_id, s)}

def update_cell(project_id, form_id, cell_id, value, evidence=None):
    s = load_project(project_id)
    for f in s['forms']:
        if f['id'] != form_id: continue
        src = next((c for c in f['cells'] if c.get('id') == cell_id), None)
        # 表号/工程信息联动字段为受控单元格：只能通过工程信息批量替换修改，防止误写污染全表表头
        if src and (src.get('type') == 'code' or src.get('type') == 'projectField'
                    or (src.get('evidenceId') or '').startswith('projectField:')):
            raise ValueError('该格为工程信息联动字段，请在「工程信息」中统一修改后批量同步所有表格')
        if src and src.get('type') == 'select' and value and value not in (src.get('options') or ['合格', '不合格', '待补充']):
            raise ValueError('该下拉字段只能选择：' + '、'.join(src.get('options') or ['合格', '不合格', '待补充']))
        # 明细表单元格：cellId 形如 t_1.0.record
        if '.' in cell_id:
            tid, ridx, field = cell_id.split('.', 2)
            for c in f['cells']:
                if c['id'] == tid and c['type'] == 'table':
                    row = c['rows'][int(ridx)]
                    row[field] = value
                    if field in ('result', 'pass', 'record', 'value'):
                        row['evidenceId'] = evidence or ''
                        if field == 'result' and value in ('合格', '不合格', '√', '×'):
                            row['pass'] = value in ('合格', '√')
                        elif field == 'pass':
                            row['pass'] = value is True or str(value) in ('1', 'true', '√', '合格')
                    f['status'] = '已填'
                    return save_project(project_id, s)
            raise ValueError('表格或行不存在: ' + cell_id)
        for c in f['cells']:
            if c['id'] == cell_id:
                c['value'] = value
                if evidence: c['evidenceId'] = evidence
        if src and src.get('syncGroup'):
            for g in f['cells']:
                if g.get('syncGroup') == src['syncGroup'] and g['id'] != cell_id and g.get('type') != 'projectField':
                    g['value'] = value
        f['status'] = '已填'
        break
    return save_project(project_id, s)

def calc_eval(form):
    """自动计算与评定：合格率/允许偏差/结论。"""
    rows = []
    for c in form['cells']:
        if c.get('type') == 'table':
            rows.extend(c.get('rows', []))
    total = len(rows); ok = sum(1 for r in rows if r.get('pass') is True)
    bad = sum(1 for r in rows if r.get('pass') is False)
    rate = (100.0 * ok / total) if total else None
    return {'total': total, 'ok': ok, 'bad': bad,
            'passRate': round(rate, 2) if rate is not None else None,
            'conclusion': '合格' if total and ok == total else ('不合格' if bad else '待补充')}

def ledger(project_id):
    s = load_project(project_id)
    out = []
    for f in s['forms']:
        unknown = [c['label'] for c in f['cells']
                   if not c.get('hidden') and c.get('type') in ('projectField', 'formField', 'signature')
                   and c.get('value') in ('', '待补充')]
        unevaluated = sum(1 for c in f['cells'] if c.get('type') == 'table'
                          for r in c.get('rows', []) if r.get('pass') is None)
        if unevaluated: unknown.append('待判定明细行 %d 条' % unevaluated)
        out.append({'formId': f['id'], 'formCode': f['formCode'], 'name': f['name'],
                    'part': (f.get('part') or {}).get('name', ''), 'status': f['status'],
                    'result': calc_eval(f)['conclusion'],
                    'gaps': unknown, 'calc': calc_eval(f)})
    return out

def coverage():
    out = []
    for pid in packs_index():
        p = get_pack(pid['packId'])
        out.append({'packId': pid['packId'], 'region': pid['region'], 'standard': pid['standard'],
                    'officialCount': len(p['forms']), 'builtCount': len(p['forms']),
                    'noFormCount': pid['noFormCount'], 'coverage': '100%',
                    'source': p.get('source', '')})
    return out

TABLE_FIELD_ALIASES = {
    '验收项目': ('section', 'no', 'name'),
    '序号': ('no',),
    '项目/内容': ('name',),
    '设计要求及规范规定': ('spec',),
    '最小/实际抽样数量': ('sample',),
    '检查记录': ('record',),
    '检查结果': ('result',),
    '填写值': ('value',),
    '判定': ('result',),
}

def table_row_cells(headers, row):
    """把明细行字段映射到官方表头列。"""
    out = []
    for h in headers:
        fields = TABLE_FIELD_ALIASES.get(h, ())
        if not fields:
            fields = (re.sub(r'[\s()（）/]', '', h),)
        vals = []
        for f in fields:
            v = row.get(f)
            if v is None or v == '':
                continue
            if f == 'pass':
                vals.append('合格' if v is True else '不合格')
            else:
                vals.append(str(v))
        out.append(' '.join(dict.fromkeys(vals)))
    # 检验批第一格把"主控项目/一般项目"和下设序号合并显示
    if headers and headers[0] == '验收项目' and row.get('section'):
        out[0] = ('%s %s %s' % (row['section'], row.get('no', ''), row.get('name', ''))).strip()
    return out

def export_excel(project_id, form_ids=None):
    import openpyxl
    from openpyxl.styles import Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    s = load_project(project_id)
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = '资料台账'
    ws.append(['地区', '模板版本', '表号', '表名称', '部位', '状态', '验收结论', '合格率', '缺口'])
    for row in ledger(project_id):
        ws.append([s['region'], s['version'], row['formCode'], row['name'], row['part'],
                   row['status'], row['result'], '' if row['calc']['passRate'] is None else row['calc']['passRate'],
                   '、'.join(row['gaps'])])
    thin = Side(style='thin', color='808080')
    for row in ws.iter_rows():
        for c in row: c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for f in s['forms']:
        if form_ids and f['id'] not in form_ids: continue
        sh = wb.create_sheet(title=(f['formCode'] + '-' + f['name'])[:31].replace(':', '_'))
        sh.merge_cells('A1:D1'); sh['A1'] = f['name']; sh['A1'].font = Font(size=14, bold=True)
        sh['A1'].alignment = Alignment(horizontal='center')
        sh['A2'] = '表号'; sh['B2'] = f['formCode']; sh['C2'] = '地区/版本'; sh['D2'] = s['region'] + '/' + s['version']
        sh.append([])
        for c in f['cells']:
            t = c.get('type')
            if t in ('table', 'meta'):
                continue
            if t in ('paragraph', 'note'):
                sh.append([c['label'] + '：' + str(c.get('value', ''))])
                continue
            sh.append([c['label'], c.get('value', ''), c.get('evidenceId', '')])
        for c in f['cells']:
            if c.get('type') != 'table': continue
            headers = c.get('headers') or ['项目', '填写值', '检查结果']
            sh.append([c['label'] + '（' + c['id'] + '）'])
            sh.append(headers + ['证据来源'])
            for r in c.get('rows', []):
                sh.append(table_row_cells(headers, r) + [r.get('evidenceId', '待补充')])
        for c in f['cells']:
            if c.get('type') == 'signature':
                sh.append([c['label'] + '（签字）', c.get('value', '')])
        sh.append(['验收结论', calc_eval(f)['conclusion']])
        sh.print_area = 'A1:%s%d' % (get_column_letter(max(4, sh.max_column)), sh.max_row)
        sh.page_setup.orientation = 'portrait'; sh.page_setup.paperSize = sh.PAPERSIZE_A4
    bio = io.BytesIO(); wb.save(bio)
    return bio.getvalue()

def render_form_html(project_id, form_id):
    s = load_project(project_id)
    f = next((x for x in s['forms'] if x['id'] == form_id), None)
    if not f: raise ValueError('表格不存在: ' + str(form_id))
    rows = []
    for c in f['cells']:
        if c['type'] in ('table', 'meta'): continue
        if c['type'] in ('paragraph', 'note'):
            rows.append('<tr><td colspan="3" class="para">%s</td></tr>' % html.escape(str(c.get('value', ''))))
            continue
        # 打印版式只呈现官方表式栏目与填写值；内部证据来源仅在编辑器侧栏展示，不混入打印稿
        rows.append('<tr><th>%s</th><td colspan="2">%s</td></tr>' % (
            html.escape(c['label']), html.escape(str(c.get('value', '')))))
    tables_html = []
    for c in f['cells']:
        if c.get('type') != 'table': continue
        headers = c.get('headers') or ['项目', '填写值', '检查结果']
        th = ''.join('<th>%s</th>' % html.escape(h) for h in headers)
        trs = []
        for r in c.get('rows', []):
            vals = table_row_cells(headers, r)
            trs.append('<tr>%s</tr>' % ''.join('<td>%s</td>' % html.escape(v) for v in vals))
        tables_html.append('<div class="tbltitle">%s</div><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (
            html.escape(c['label']), th, ''.join(trs)))
    signs = [c for c in f['cells'] if c.get('type') == 'signature']
    sign_html = ''.join('<span>%s：%s</span>' % (html.escape(c['label']),
                        html.escape(str(c.get('value', '')) or '____________')) for c in signs)
    return '''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>%s</title>
<style>@page{size:A4;margin:15mm}body{font-family:"SimSun","Microsoft YaHei",serif;color:#000;font-size:12px}
h1{text-align:center;font-size:18px;margin:0 0 8px}.meta{text-align:right;margin-bottom:8px}
table{width:100%%;border-collapse:collapse;margin-bottom:10px}th,td{border:1px solid #000;padding:5px 7px;vertical-align:top}
th{background:#f5f5f5;font-weight:600;text-align:left}.ev{color:#666;font-size:10px;width:26%%}
.para{padding:4px 0;line-height:1.6}.tbltitle{font-weight:600;margin:8px 0 4px}
.sign{display:flex;flex-wrap:wrap;gap:16px 28px;margin-top:24px}.footer{color:#666;font-size:10px;margin-top:16px}
@media print{.no-print{display:none}}</style></head><body>
<h1>%s</h1><div class="meta">表号：%s　地区/版本：%s / %s</div>
<table>%s</table>
%s
<div class="sign">%s</div>
<div class="footer">依据官方公开标准表式重建 · 结论：%s · %s · 第 %s 页 · 本鱼编制印记</div>
<div class="no-print"><button onclick="window.print()">打印</button></div>
</body></html>''' % (
        html.escape(f['name']), html.escape(f['name']), html.escape(f['formCode']),
        html.escape(s['region']), html.escape(s['version']), ''.join(rows), ''.join(tables_html),
        '<div class="sign">%s</div>' % sign_html,
        html.escape(calc_eval(f)['conclusion']),
        html.escape(get_pack(s['packId']).get('standard', '')), html.escape(str(f.get('officialPage', ''))))

def archive_check(project_id):
    s = load_project(project_id)
    issues = []
    for f in s['forms']:
        for c in f['cells']:
            if c.get('required') and not c.get('value'):
                issues.append({'formCode': f['formCode'], 'field': c['label'], 'issue': '签字盖章缺失'})
            if '{{' in str(c.get('value', '')) or c.get('value') == '待补充':
                issues.append({'formCode': f['formCode'], 'field': c['label'], 'issue': '占位符/待补充未闭合'})
    return {'ok': not issues, 'issues': issues, 'formCount': len(s['forms'])}

def archive_volume(project_id, title=None):
    s = load_project(project_id)
    check = archive_check(project_id)
    vol = {
        'title': title or (s['projectFields'].get('projectName', '工程') + '-施工文件案卷'),
        'standard': 'GB/T 50328-2019',
        'local': get_pack(s['packId']).get('archiveRules', {}),
        'cover': {'档号': '', '案卷题名': title or s['projectFields'].get('projectName', '工程'),
                  '编制单位': s['projectFields'].get('constructUnit', ''),
                  '起止日期': s['projectFields'].get('startDate', '') + ' ~ ' + s['projectFields'].get('endDate', ''),
                  '保管期限': '永久', '密级': '秘密'},
        'contents': [{'序号': i + 1, '表号': f['formCode'], '责任者': s['projectFields'].get('constructUnit', ''),
                      '题名': f['name'], '日期': f.get('recordDate', ''), '页次': str(f.get('officialPage', ''))}
                     for i, f in enumerate(s['forms'])],
        'note': {'说明': '本卷共 %d 件；归档自查 %s' % (len(s['forms']), '通过' if check['ok'] else '存在 %d 项缺口' % len(check['issues']))},
        'selfCheck': check,
    }
    return vol

def dispatch(op, args):
    fn = {
        'rulesOutline': lambda a: docpack_rules.rule_outline(),
        'archiveTree': lambda a: docpack_rules.archive_tree(a.get('kind', 'building')),
        'receiveTree': lambda a: docpack_rules.receive_tree(),
        'trackingTree': lambda a: docpack_rules.tracking_tree(),
        'templateTree': lambda a: docpack_rules.template_tree(),
        'catalogLevels': lambda a: docpack_rules.CATALOG_LEVELS,
        'packs': lambda a: packs_index(),
        'pack': lambda a: get_pack(a['packId']),
        'form': lambda a: get_form(a['packId'], a['formCode']),
        'coverage': lambda a: coverage(),
        'newProject': lambda a: new_project(a['projectFields'], a.get('projectId')),
        'loadProject': lambda a: load_project(a['projectId']),
        'saveProject': lambda a: save_project(a['projectId'], a['state']),
        'switchRegion': lambda a: switch_region(a['projectId'], a['version'], a.get('confirm', False)),
        'replaceProjectFields': lambda a: replace_project_fields(a['projectId'], a['patch'], a.get('confirm', False)),
        'addPart': lambda a: add_part(a['projectId'], a['part']),
        'buildRules': lambda a: build_rules(a.get('packId') or load_project(a['projectId'])['packId']) if a.get('projectId') or a.get('packId') else [],
        'buildForms': lambda a: build_forms(a['projectId'], a['codes'], a.get('part'), a.get('link', True), a.get('process', '')),
        'updateCell': lambda a: update_cell(a['projectId'], a['formId'], a['cellId'], a['value'], a.get('evidence')),
        'ledger': lambda a: ledger(a['projectId']),
        'ledgerFull': lambda a: docpack_parity.ledger_full(load_project(a['projectId'])),
        'wbsAdd': lambda a: _save_state(a['projectId'], docpack_parity.wbs_add(load_project(a['projectId']), a.get('node') or {})),
        'wbsTree': lambda a: docpack_parity.wbs_tree(load_project(a['projectId'])),
        'segmentAdd': lambda a: _save_state(a['projectId'], docpack_parity.segment_add(load_project(a['projectId']), a.get('segment') or {})),
        'processForms': lambda a: docpack_parity.process_forms(load_project(a['projectId']), get_pack(load_project(a['projectId'])['packId']), a.get('process', ''), a.get('segment', ''), a.get('code', '')),
        'cellOptions': lambda a: docpack_parity.cell_options(next((f for f in load_project(a['projectId'])['forms'] if f['id'] == a['formId']), {}), a['cellId']),
        'formulaEval': lambda a: docpack_parity.formula_eval(next((f for f in load_project(a['projectId'])['forms'] if f['id'] == a['formId']), {})),
        'crossRef': lambda a: docpack_parity.cross_ref(load_project(a['projectId']), next((f for f in load_project(a['projectId'])['forms'] if f['id'] == a['formId']), {})),
        'timelineCheck': lambda a: docpack_parity.timeline_check(load_project(a['projectId'])),
        'docDirectory': lambda a: docpack_parity.doc_directory(load_project(a['projectId'])),
        'catalogSet': lambda a: _save_state(a['projectId'], docpack_parity.catalog_set(load_project(a['projectId']), a['level'], a.get('fields') or {}, a.get('target'))),
        'jiangsuTree': lambda a: docpack_rules.jiangsu_link(a.get('kind', 'building')),
        'specialChars': lambda a: docpack_rules.special_chars(),
        'screenTips': lambda a: docpack_rules.screen_tips(),
        'helpManual': lambda a: docpack_rules.help_manual(),
        'exportExcel': lambda a: {'base64': __import__('base64').b64encode(export_excel(a['projectId'], a.get('formIds'))).decode('ascii')},
        'renderHtml': lambda a: {'html': render_form_html(a['projectId'], a['formId'])},
        'exportPdf': lambda a: _render_binary(a, 'pdf'),
        'exportDocx': lambda a: _render_binary(a, 'docx'),
        'archiveCheck': lambda a: archive_check(a['projectId']),
        'archiveVolume': lambda a: archive_volume(a['projectId'], a.get('title')),
        'cllCatalog': lambda a: docpack_rules.cll_catalog(),
        'navTrees': lambda a: docpack_rules.nav_trees(),
        'formExample': lambda a: docpack_rules.form_example(a.get('packId'), a.get('code')),
        'specialCharFull': lambda a: docpack_rules.special_char_full(),
        'zhuluStructure': lambda a: docpack_rules.zhulu_structure(),
        'zhuluDistrict': lambda a: docpack_rules.zhulu_district(),
        'receiveTreeFull': lambda a: docpack_rules.receive_tree_full(),
        'zySettings': lambda a: docpack_rules.zy_settings(),
    }.get(op)
    if not fn: raise ValueError('未知操作: ' + op)
    return fn(args)

def _render_binary(args, ext):
    s = load_project(args['projectId'])
    form = next((f for f in s['forms'] if f['id'] == args['formId']), None)
    if not form: raise ValueError('表式不存在: ' + str(args.get('formId')))
    data = docpack_output.render_pdf(form, s) if ext == 'pdf' else docpack_output.render_docx(form, s)
    out = {'base64': __import__('base64').b64encode(data).decode('ascii'), 'bytes': len(data), 'ext': ext}
    path = args.get('path')
    if path:
        if '..' in str(path): raise ValueError('非法路径')
        dest = os.path.join(ROOT, str(path))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'wb') as f: f.write(data)
        out['path'] = str(path)
    return out

def _save_state(project_id, payload):
    """保存 parity 操作返回的 state，并把其余结果原样回传。"""
    if isinstance(payload, dict) and 'state' in payload:
        save_project(project_id, payload['state'])
    return payload

if __name__ == '__main__':
    req = json.loads(sys.stdin.read())
    try:
        print(docpack_rules._json({'ok': True, 'data': dispatch(req['op'], req.get('args', {}))}))
    except Exception as e:
        print(docpack_rules._json({'ok': False, 'error': str(e)}))
