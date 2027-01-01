# -*- coding: utf-8 -*-
import os,re,json,xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_DIR = os.path.join(ROOT, 'doc-rules')

CATALOG_LEVELS = [
    {'level': 'project', 'name': '工程项目', 'desc': '工程名称、建设单位、设计单位、施工单位、监理单位、开工日期'},
    {'level': 'landUse', 'name': '用地规划', 'desc': '建设用地批准书、土地使用证、规划许可证'},
    {'level': 'projectPlan', 'name': '项目规划', 'desc': '立项、节能审查、施工图审查、施工许可'},
    {'level': 'unit', 'name': '单位工程', 'desc': '单位工程名称、专业类型、结构形式、建筑面积'},
    {'level': 'volume', 'name': '案卷', 'desc': '案卷题名、档号、保管期限、密级、起止日期'},
    {'level': 'file', 'name': '文件', 'desc': '文件题名、表号、责任者、形成日期、页数、实体路径'},
]


def _read(name, default=None):
    p = os.path.join(RULES_DIR, name)
    try:
        with open(p, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception:
        return default


def _json(obj):
    """__main__ 输出逐行 JSON 时避免嵌入式换行符截断末行解析。"""
    return json.dumps(obj, ensure_ascii=False).replace('\n', '\\n').replace('\r', '\\r')


def zy_data():
    s = _read('data.js')
    if not s:
        return {'meta': {}, 'archive': {}, 'receive': []}
    m = re.search(r'window\.ZY_DATA\s*=\s*(\{.*\})\s*;?\s*$', s, re.S)
    return json.loads(m.group(1)) if m else {'meta': {}, 'archive': {}, 'receive': []}


def archive_nodes(kind='building'):
    return zy_data().get('archive', {}).get(kind, [])


def archive_tree(kind='building'):
    nodes = archive_nodes(kind)
    # 本机明文归档目录字段：i=GUID, p=父GUID, c=名称, r=必归标记, d=层级
    by_id = {n['i']: dict(n, children=[]) for n in nodes}
    roots = []
    for n in nodes:
        item = by_id[n['i']]
        parent = by_id.get(n.get('p'))
        if parent and parent is not item:
            parent['children'].append(item)
        else:
            roots.append(item)
    required = [n for n in nodes if n.get('r') == 1]
    volumes = {}
    for n in nodes:
        m = re.match(r'^([A-Z])\s', n.get('c', ''))
        if m:
            volumes.setdefault(m.group(1), []).append(n)
    return {
        'kind': kind, 'count': len(nodes), 'requiredCount': len(required),
        'volumes': {k: len(v) for k, v in volumes.items()},
        'roots': roots,
    }


def receive_nodes():
    return zy_data().get('receive', [])


def receive_tree():
    nodes = receive_nodes()
    by_id = {}
    for n in nodes:
        by_id.setdefault(n['s'], dict(n, children=[]))
    roots = []
    root_ids = set()
    attached = set()
    for n in nodes:
        item = by_id[n['s']]
        if item['s'] in attached and n.get('p') == item.get('p'):
            continue
        parent = by_id.get(n.get('p'))
        # 接收树含 433 条重复 ID 与多父共享；每个唯一节点只挂一个父，flat 保留全部 8225 行。
        if parent and parent is not item and item['s'] not in attached:
            parent['children'].append(item)
            attached.add(item['s'])
        elif item['s'] not in root_ids:
            roots.append(item)
            root_ids.add(item['s'])
            attached.add(item['s'])
    return {'count': len(nodes), 'roots': roots, 'flat': nodes}


def template_tree():
    return json.loads(_read('模板树.json', '{}') or '{}')


def tracking_nodes():
    xml = _read('trackingModuleFile.xml', '')
    if not xml:
        return []
    root = ET.fromstring(xml)
    out = []
    for e in root:
        if not e.tag.endswith('EntityProjectTrackingTree'):
            continue
        get = lambda k: (e.findtext(k) or '').strip()
        out.append({
            'id': get('f_trackingtreeid'), 'parent': get('f_pid'),
            'title': get('f_title'), 'type': get('f_nodetypecode'),
            'order': int(get('f_orderid') or 0),
            'processId': get('f_processid'), 'processTreeId': get('f_processtreeid'),
            'relationTableId': get('f_relationtableid'),
        })
    return out


def tracking_tree():
    nodes = tracking_nodes()
    by_id = {n['id']: dict(n, children=[]) for n in nodes}
    roots = []
    for n in nodes:
        item = by_id[n['id']]
        parent = by_id.get(n['parent'])
        if parent and parent is not item:
            parent['children'].append(item)
        else:
            roots.append(item)
    return {'count': len(nodes), 'roots': roots, 'flat': nodes}


def rules_bundle():
    """前端一次拉取的筑业云明文规则包（仅摘要树，避免超大响应）。"""
    return {
        'source': '本机筑业云明文归档目录/接收树/报验程序跟踪表/模板树 + 官方公开标准表式',
        'archive': {
            'building': archive_tree('building'),
            'municipal': archive_tree('municipal'),
        },
        'receive': receive_tree(),
        'tracking': tracking_tree(),
        'templateTree': template_tree(),
        'catalogLevels': CATALOG_LEVELS,
        'rulesText': _read('编制规则.md', ''),
        'jiangsuLink': {k: {kk: vv for kk, vv in jiangsu_link(k).items() if kk != 'roots'} for k in ('building', 'municipal')},
        'specialCharCount': len(special_chars().get('relation', [])),
        'screenTipCount': screen_tips().get('count', 0),
        'helpLength': len(help_manual()['text']),
        'cllCount': cll_catalog().get('fileCount', 0),
        'specialCharFullCount': special_char_full().get('itemCount', 0),
        'zhuluBlockCount': len(zhulu_structure().get('blocks', [])),
        'receiveTreeFullCount': receive_tree_full().get('fileCount', 0),
    }


def rule_outline():
    """轻量规则索引（不含 8225 行接收树明细），供前端首屏快速加载。"""
    return {
        'source': '本机筑业云明文归档目录/接收树/报验程序跟踪表/模板树 + 官方公开标准表式',
        'archive': {
            kind: {k: v for k, v in archive_tree(kind).items() if k != 'roots'}
            for kind in ('building', 'municipal')
        },
        'receiveCount': len(receive_nodes()),
        'trackingCount': len(tracking_nodes()),
        'templateTree': template_tree(),
        'catalogLevels': CATALOG_LEVELS,
        'rulesText': _read('编制规则.md', ''),
        'jiangsuLink': {k: {kk: vv for kk, vv in jiangsu_link(k).items() if kk != 'roots'} for k in ('building', 'municipal')},
        'specialCharCount': len(special_chars().get('relation', [])),
        'screenTipCount': screen_tips().get('count', 0),
        'helpLength': len(help_manual()['text']),
        'cllCount': cll_catalog().get('fileCount', 0),
    }


def _read_json(name, default=None):
    raw = _read(name)
    return json.loads(raw) if raw else default


def jiangsu_link(kind='building'):
    """江苏档案对接关联树（含 zyyzlid 档案编号，来自本机明文 XML）。"""
    data = json.loads(_read('jiangsu_link.json', '{}') or '{}')
    nodes = data.get(kind, [])
    by_id = {n['i']: dict(n, children=[]) for n in nodes}
    roots = []
    for n in nodes:
        item = by_id[n['i']]
        parent = by_id.get(n.get('p'))
        if parent and parent is not item:
            parent['children'].append(item)
        else:
            roots.append(item)
    return {
        'kind': kind, 'source': data.get('source', ''), 'standard': data.get('standard', ''),
        'count': len(nodes), 'requiredCount': sum(1 for n in nodes if n.get('r') == 1),
        'roots': roots,
    }


def special_chars():
    """筑业云特殊字符映射（SpecialCharRelation.txt + CharTrans.txt）。"""
    return json.loads(_read('special_chars.json', '{}') or '{}')


def screen_tips():
    """ScreenTips.config 真实主窗口操作引导索引（功能级逆向菜单/按钮映射）。"""
    return json.loads(_read('screentips.json', '{}') or '{}')


def cll_catalog():
    """Cell5.1 .cll 明文 gzip 容器解析索引（仅已明文可读部分）。"""
    return _read_json('cll_catalog.json', {})


def special_char_full():
    """筑业云 SpecialCharacter.txt 全量 17 组特殊字符表（GB18030 明文 JSON）。"""
    return _read_json('special_char_full.json', {})


def zhulu_structure():
    """工程信息/用地规划/工程规划著录字段结构（明文 XML）。"""
    return _read_json('zhulu_structure.json', {})


def zhulu_district():
    """区县行政区划树（ZhuLuDistrict.xml）。"""
    return _read_json('zhulu_district.json', {})


def receive_tree_full():
    """接收树全量 7792 文件/433 行（ReceiveTree.xml）。"""
    return _read_json('receive_tree_full.json', {})


def zy_settings():
    """SystemConfig/PartKeys/UserLocalSet/PurchaseInfo 明文配置集合。"""
    return _read_json('zy_settings.json', {})


def help_manual():
    """简要使用说明.pdf 明文文本（工程/组卷/著录/上报闭环）。"""
    return {'text': _read('help_manual.txt', ''), 'source': 'CZL/帮助/简要使用说明.pdf'}

def nav_trees():
    # 按地区模板包分组的左侧文件导航树（目录 -> 表式清单）
    return json.loads(_read('nav_trees.json', '{}') or '{}')


def form_example(pack_id, code):
    # 右侧案例面板：官方公开标准表式正文（来自 doc-packs/*-body.json）
    p = os.path.join(ROOT, 'doc-packs', str(pack_id) + '-body.json')
    if not os.path.exists(p): return {'packId': pack_id, 'code': code, 'text': ''}
    with open(p, 'r', encoding='utf-8') as f: d = json.load(f)
    return {'packId': pack_id, 'code': code, 'text': d.get(code, '')}
