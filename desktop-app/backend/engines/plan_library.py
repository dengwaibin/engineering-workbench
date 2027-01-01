# -*- coding: utf-8 -*-
"""方案库接入：按工程类型/方案类型匹配 plan-data/plan_library.json 中同类参考方案，
抽取同类工程的施工工艺流程（段落+表格）、施工要点、质量通病防控与成品保护等要点，注入方案编制。
- 只读取本机存在的参考文件，抽取结果按文件 mtime/size/版本 缓存；
- 对参考方案中的项目专有信息（其他项目名称、楼栋编号等）做脱敏替换，不串入新方案；
- 装饰装修专业对非本专业内容（桩基/路基/绿化/道路等）做相关性过滤，避免噪声；
- 主参考方案 ≤5 份 + 专题参考（成品保护/检验批划分/检测）单独归类；
- 按分项工程（吊顶/地面/墙面/隔墙/门窗/涂饰/防水/细部/幕墙/保温）组织 subitems，供第6章逐项使用；
- 未匹配到同类方案时返回空集，不编造。
"""
import os
import re
import json
import hashlib
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN_DATA = os.path.join(HERE, 'plan-data')
WORKBENCH = os.environ.get('ENG_WORKBENCH', r'E:\DeepSeek工作区\engineering-workbench')
if not os.path.isdir(PLAN_DATA):
    PLAN_DATA = os.path.join(WORKBENCH, 'plan-data')
DIGEST_VERSION = 6

# 业务类别关键词（按优先级匹配，顺序重要）
BUSINESS_KEYWORDS = [
    ('装饰装修', ['装饰装修', '装饰工程', '装修', '精装', '吊顶', '幕墙', '饰面', '涂饰', '涂料', '地砖', '墙砖', '轻质隔墙', '门窗工程', '细部']),
    ('临时用电', ['临时用电', '临电', '临水临电']),
    ('脚手架与操作平台', ['脚手架', '操作平台', '悬挑架', '盘扣架', '吊篮']),
    ('钢结构与提升', ['钢结构', '网架', '钢屋盖', '提升']),
    ('起重吊装', ['起重吊装', '吊装', '塔吊', '塔式起重机', '施工升降机', '履带吊', '汽车吊']),
    ('土方与基坑', ['基坑', '土方', '支护', '降水', '桩基']),
    ('道路工程', ['道路', '路面', '市政道路', '路基']),
    ('防水工程', ['防水', '屋面防水', '地下防水']),
    ('机电安装', ['机电', '给排水', '暖通', '电气安装', '管道安装', '消防水']),
    ('智能化', ['智能化', '弱电', '综合布线', '安防']),
    ('绿化工程', ['绿化', '园林', '种植']),
    ('景观工程', ['景观', '园建']),
    ('照明亮化', ['照明', '亮化']),
    ('测量工程', ['测量', '放线']),
    ('检验批划分', ['检验批']),
    ('试验检测', ['试验', '检测', '检试验']),
]

# 某业务类别下应排除的“非本专业”方案名关键词（这些方案属于同一 EPC 项目但专业不同）
BIZ_NAME_EXCLUDE = {
    '装饰装修': ['道路', '绿化', '景观', '照明', '亮化', '导视', '交通标线', '智能建筑', '智能化', '测量工程',
                 '检试验', '检测方案', '质量月', '方案模板', '操作平台', '安全专项', '安全施工组织', '临时用电',
                 '脚手架', '塔机', '塔吊', '模板', '水闸', '水利', '泵站', '桥梁', '隧道', '市政', '管廊',
                 '涵洞', '河道', '堤防', '山塘', '水库', '电站', '管网', '园林', '桩基', '基坑', '土方'],
}

# 专题参考方案：不作为主参考方案，按专题注入对应章节
TOPIC_RULES = [
    ('protect', ['成品保护']),
    ('accept', ['检验批划分', '检验批']),
    ('test', ['检测方案', '检试验']),
]

# 装饰装修专业相关性词与企业标准做法词
DECO_KW = ('吊顶', '天棚', '轻钢龙骨', '石膏板', '矿棉板', '铝扣板', '地面', '地砖', '地坪', '石材', '贴砖', '瓷砖',
           '大理石', '地板', '抹灰', '找平', '腻子', '乳胶漆', '涂料', '涂饰', '饰面', '墙砖', '墙面', '踢脚',
           '隔墙', '隔断', '门窗', '防火门', '铝合金', '玻璃门', '木门', '细部', '栏杆', '扶手', '窗帘盒',
           '防水', '卫生间', '蓄水', '涂膜', '幕墙', '保温', '板缝', '阴阳角', '收口', '挂网', '基层', '面层')
STRUCT_KW = ('桩基', '桩位', '灌注桩', '管桩', '基坑', '支护', '降水', '路基', '路面', '沥青', '绿化', '苗木', '种植',
             '土方开挖', '土方回填', '钢筋绑扎', '钢筋加工', '模板支设', '模板安装', '混凝土浇筑', '混凝土施工',
             '地下连续墙', '盾构', '箱梁', '墩柱', '盖梁', '道路标线', '交通标线')

# 分项工程归类（顺序即展示优先级）
SUBITEM_RULES = [
    ('吊顶工程', ['吊顶', '天棚', '天花', '铝扣板', '矿棉板', '轻钢龙骨石膏板', '吊杆']),
    ('地面工程', ['地面', '地坪', '地砖', '石材地面', '架空地板', '静电地板', '自流平', '地胶', '木地板', '水泥砂浆面层']),
    ('抹灰工程', ['抹灰', '找平层', '抹灰层']),
    ('墙面饰面工程', ['墙面', '墙砖', '墙面板', '石材饰面', '木饰面', '硬包', '软包', '墙裙', '瓷砖']),
    ('涂饰工程', ['涂饰', '涂料', '乳胶漆', '油漆', '真石漆', '腻子']),
    ('轻质隔墙工程', ['隔墙', '隔断']),
    ('门窗工程', ['门窗', '防火门', '铝合金窗', '木门', '玻璃门', '窗台']),
    ('防水工程', ['防水', '卫生间', '厨卫', '蓄水', '涂膜']),
    ('细部工程', ['细部', '栏杆', '扶手', '窗帘盒', '变形缝', '包管', '检修口', '踢脚', '收口']),
    ('幕墙工程', ['幕墙']),
    ('保温工程', ['保温', '聚氨酯', '绝热', '节能']),
]
SUBITEM_ORDER = ['吊顶工程', '地面工程', '抹灰工程', '墙面饰面工程', '涂饰工程', '轻质隔墙工程',
                 '门窗工程', '防水工程', '细部工程', '幕墙工程', '保温工程']

TOPIC_HEADINGS = {
    'process': ('工艺流程', '施工流程', '施工工序', '工序流程', '施工顺序'),
    'method': ('施工要点', '操作要点', '施工方法', '技术要点', '施工工艺', '施工做法', '控制要点'),
    'quality': ('质量通病', '通病', '质量控制', '质量标准', '质量保证', '质量要求'),
    'accept': ('验收', '检验批', '质量标准', '检查验收'),
    'safety': ('安全', '危险源', '应急', '消防', '安全措施'),
}
DEFECT_WORDS = ('空鼓', '开裂', '裂缝', '渗漏', '渗水', '起砂', '起皮', '色差', '翘边', '翘曲', '脱落',
                '松动', '不平整', '偏位', '错台', '蜂窝', '麻面', '污染', '划伤', '锈蚀', '漏浆', '积水', '返潮')


def _clean(v):
    return re.sub(r'\s+', ' ', str(v or '')).strip()


def _norm_key(name):
    """归一化文件名，去掉版本号/序号/重复后缀，用于去重。"""
    s = os.path.splitext(os.path.basename(str(name)))[0]
    seg = s.split('-')[-1] if '-' in s else s
    seg = re.sub(r'[（(]\s*[Rr]?\d(?:\.\d)?\s*[）)]', '', seg)
    seg = re.sub(r'[（(]\s*\d+\s*[）)]', '', seg)
    seg = re.sub(r'^\d+[、._\s]*', '', seg)
    seg = re.sub(r'[\s_\-—]+', '', seg).lower()
    return seg


def short_name(name):
    """方案库展示名：去掉长编码前缀、版本后缀与日期，保留“工程/方案”可读名称。"""
    s = os.path.splitext(os.path.basename(str(name or '')))[0]
    s = re.sub(r'^\s*\d{6,8}[_\-]+', '', s)
    s = re.sub(r'^\s*\d{1,3}[、._\-\s]+', '', s)
    # 去掉“XX项目-”前缀，保留专项方案本体名称（如 南A…EPC项目-检验批划分方案 → 检验批划分方案）
    # 若本体名过于通用（如“施工组织设计”），保留压缩后的项目提示，避免多份同名不可区分
    mproj = re.match(r'^(.*?)(?:项目|EPC)\s*[-—－_]\s*', s)
    proj_hint = ''
    if mproj:
        proj_hint = mproj.group(1)
        s = s[mproj.end():]
    # 反复剥离纯编码段（如 MMSH-IV-4510-CCEED-CC-MSH-0043-、ED-CC-MSH-0043-、R4_CCEED-DDC-MS-CSA-009_）
    s = re.sub(r'^(?:[A-Za-z0-9]+[_\-])+', lambda m: '' if re.search(r'\d', m.group(0)) and not re.search(r'[\u4e00-\u9fa5]', m.group(0)) else m.group(0), s)
    s = re.sub(r'[_\-](?:CH|ch|V\d+|最终版?|修订版?)\s*$', '', s.strip())
    s = re.sub(r'[（(]\s*\d+\s*[）)]', '', s)
    s = re.sub(r'[（(][^（）()]*修改[^（）()]*[）)]', '', s)
    s = re.sub(r'\s*\d{4}[.\-年]\d{1,2}[.\-月]\d{0,2}日?\s*$', '', s)
    s = re.sub(r'\s*\d{8}\s*$', '', s)
    s = re.sub(r'^\s*[—\-_、]+|[—\-_、\s]+$', '', s).strip()
    if not s:
        s = os.path.splitext(os.path.basename(str(name or '')))[0]
    if s in ('施工组织设计', '施工方案', '专项施工方案', '施工组织总设计', '方案') and proj_hint:
        tag = proj_hint
        for w in ('EPC项目', 'EPC', '项目', '工程', '中心', '人工智能', '可信', '数据', '专区', '标段', '施工'):
            tag = tag.replace(w, '')
        tag = tag.strip(' -_（）()、')
        if tag and tag not in s:
            s = '%s（%s）' % (s, tag[:8])
    return s[:30]


def _biz_relevant(text, biz):
    """装饰装修专业相关性：含结构/道路/绿化等非本专业词且无装饰词 → 剔除。"""
    t = str(text or '')
    if biz != '装饰装修':
        return True
    if any(k in t for k in STRUCT_KW) and not any(k in t for k in DECO_KW):
        return False
    return True


def classify_subitem(text, biz='装饰装修'):
    t = str(text or '')
    for cat, kws in SUBITEM_RULES:
        if any(k in t for k in kws):
            return cat
    return ''


def _is_heading(style, text):
    if not text or len(text) > 60:
        return False
    st = str(style or '')
    if st.startswith('Heading') or st.startswith('标题'):
        return True
    if re.match(r'^\d+(\.\d+){0,4}\s*[\u4e00-\u9fa5]', text):
        return True
    if re.match(r'^[一二三四五六七八九十]+[、.．]\s*[\u4e00-\u9fa5]', text) and len(text) < 28:
        return True
    return False


def _heading_level(style, text):
    st = str(style or '')
    m = re.search(r'(\d+)', st) if st.startswith('Heading') else None
    if m:
        try:
            return max(1, min(6, int(m.group(1))))
        except Exception:
            pass
    m = re.match(r'^(\d+(?:\.\d+){0,4})', text or '')
    if m:
        return min(6, m.group(1).count('.') + 1)
    if re.match(r'^[一二三四五六七八九十]+[、.．]', text or ''):
        return 1
    return 2


def _sanitize(text, ref_title=''):
    """脱敏：参考方案中的其他工程名称/楼栋号等替换为通用表述，不把其他项目信息带入新方案。"""
    t = _clean(text)
    if not t:
        return ''
    t = re.sub(r'^(标书正文|正文|Normal)\s*', '', t)
    t = re.sub(r'南A中心[^，。；、\s]{0,24}项目', '同类工程', t)
    t = re.sub(r'南A中心[^，。；、\s]{0,16}', '同类工程', t)
    t = t.replace('南A', '同类工程').replace('南宁市良庆区五象新区', '项目所在地')
    t = t.replace('本项目', '本工程')
    t = re.sub(r'\d+#(?:、\d+#)*楼', '相应楼栋', t)
    t = re.sub(r'[（(][^（）()]*(?:楼栋|楼|层|大堂|前厅)[^（）()]*[）)]', '', t)
    t = _clean(t)
    if any(w in t for w in ('EPC项目', '招标文件', '投标', '合同编号')):
        return ''
    if len(t) < 8:
        return ''
    return t[:320]


def load_library():
    for base in (PLAN_DATA, os.path.join(WORKBENCH, 'plan-data')):
        p = os.path.join(base, 'plan_library.json')
        if os.path.isfile(p):
            try:
                with open(p, encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                continue
    return {'items': []}


def resolve_business(info, spec=None):
    """根据工程类型、施工范围、方案名称推断方案库业务类别。"""
    info = info if isinstance(info, dict) else {}
    spec = spec if isinstance(spec, dict) else {}
    strong = ' '.join(str(x or '') for x in [
        info.get('ptype'), info.get('schemeName'),
        spec.get('schemeName'), spec.get('title'), info.get('project'),
    ])
    for biz, kws in BUSINESS_KEYWORDS:
        if any(k in strong for k in kws):
            return biz
    text = ' '.join(str(x or '') for x in [info.get('scope'), info.get('ptype'), info.get('project')])
    for biz, kws in BUSINESS_KEYWORDS:
        if any(k in text for k in kws):
            return biz
    return '综合/其他'


def _cache_dir():
    d = os.path.join(WORKBENCH, 'agent-compile', 'library-cache')
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        d = os.path.join(os.path.expanduser('~'), '.dsh', 'library-cache')
        os.makedirs(d, exist_ok=True)
    return d


def _digest_path(path):
    st = os.stat(path)
    key = hashlib.md5(('%s|%s|%s|v%d' % (path, st.st_mtime, st.st_size, DIGEST_VERSION)).encode('utf-8')).hexdigest()
    return os.path.join(_cache_dir(), key + '.json')


def _iter_block_items(doc):
    from docx.oxml.table import CT_Tbl
    from docx.oxml.text.paragraph import CT_P
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    body = doc.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            yield ('p', Paragraph(child, doc))
        elif isinstance(child, CT_Tbl):
            yield ('t', Table(child, doc))


def _extract_digest(path, biz='装饰装修'):
    """解析 .docx 参考方案（段落+表格）：抽取工艺流程、施工要点、通病/成品保护、验收、安全等片段。"""
    import docx
    d = docx.Document(path)
    out = {'process': [], 'method': [], 'quality': [], 'protect': [], 'accept': [], 'safety': [],
           'outline': [], 'title': '', 'tables': [], 'subitem_hits': {}}
    stack = []
    pending_topic = None
    n_tables = 0

    def cur_part():
        for _, h in reversed(stack):
            if not any(k in h for kws in TOPIC_HEADINGS.values() for k in kws):
                return h[:30]
        return stack[-1][1][:30] if stack else ''

    def add(kind, part, text, cap=30):
        if len(out[kind]) >= cap:
            return
        s = _sanitize(text)
        if not s:
            return
        if not _biz_relevant(s, biz) and not _biz_relevant(part, biz):
            return
        if not _biz_relevant(part + ' ' + s, biz):
            return
        if any(x['text'] == s for x in out[kind]):
            return
        out[kind].append({'part': part, 'text': s})

    for typ, obj in _iter_block_items(d):
        if typ == 'p':
            txt = _clean(obj.text)
            if not txt:
                continue
            style = str(obj.style.name or '') if obj.style is not None else ''
            if _is_heading(style, txt):
                lvl = _heading_level(style, txt)
                while stack and stack[-1][0] >= lvl:
                    stack.pop()
                stack.append((lvl, txt))
                if len(out['outline']) < 80:
                    out['outline'].append(('%d' % lvl, txt[:60]))
                if not out['title'] and lvl == 1:
                    out['title'] = txt
                pending_topic = None
                for kind, kws in TOPIC_HEADINGS.items():
                    if any(k in txt for k in kws):
                        pending_topic = kind
                        if '成品保护' in txt:
                            pending_topic = 'protect'
                        break
                continue
            part = cur_part()
            if not _biz_relevant(part, biz):
                pending_topic = None if pending_topic else pending_topic
                # 非本专业章节内的段落不再采集（除非段落本身是装饰内容）
                if not any(k in txt for k in DECO_KW):
                    continue
            if pending_topic == 'process' and ('→' in txt or '施工顺序' in txt or ('工序' in txt and len(txt) < 200)):
                add('process', part, txt, 30)
            if pending_topic in ('method', 'quality', 'accept', 'safety', 'protect') and len(txt) >= 14:
                if pending_topic == 'quality' and not any(w in txt for w in DEFECT_WORDS) and not any(k in txt for k in ('通病', '防治', '缺陷', '裂缝', '渗漏')):
                    pass
                else:
                    add(pending_topic, part, txt, 30)
            if len(txt) >= 12 and any(w in txt for w in DEFECT_WORDS) and any(k in txt for k in ('防治', '防止', '控制', '避免', '质量', '要求', '不得', '严禁', '措施', '通病')) and _biz_relevant(txt, biz):
                add('quality', part, txt, 30)
            if '成品保护' in txt and txt not in ('成品保护',) and len(txt) >= 10:
                add('protect', part, txt, 14)
        else:
            # 表格：抽工艺流程/通病防治/验收标准/成品保护
            n_tables += 1
            if n_tables > 160:
                continue
            part = cur_part()
            try:
                rows = []
                for tr in obj.rows[:80]:
                    cells = []
                    for c in tr.cells[:6]:
                        cells.append(_clean(c.text)[:160])
                    if any(cells):
                        rows.append(cells)
            except Exception:
                continue
            if not rows:
                continue
            header = rows[0]
            htxt = ' '.join(header)
            body_rows = rows[1:] if len(rows) > 1 else rows
            part_ok = _biz_relevant(part, biz)
            tab_kind = 'process' if ('流程' in htxt or '工序' in htxt or '工艺' in htxt) else (
                'protect' if ('成品保护' in htxt or '成品保护' in part) else (
                    'accept' if ('验收' in htxt or '检验' in htxt or '质量标准' in htxt or '允许偏差' in htxt) else (
                        'quality' if ('通病' in htxt or '防治' in htxt or '缺陷' in htxt or '原因' in htxt) else (
                            'safety' if ('安全' in htxt or '危险' in htxt) else (
                                'method' if ('施工要点' in htxt or '操作' in htxt or '做法' in htxt or '控制' in htxt) else 'table')))))
            # 段落主题兜底
            if tab_kind == 'table' and pending_topic in ('process', 'method', 'quality', 'accept', 'protect', 'safety'):
                tab_kind = pending_topic
            ip = part if part_ok else ''
            if tab_kind == 'process':
                # 表格型工艺流程：定位“工序/流程/步骤”列，按行拼成 工序1→工序2→…
                flow_col = -1
                for ci, h in enumerate(header):
                    if any(k in h for k in ('工序', '流程', '工艺', '步骤', '施工顺序')):
                        flow_col = ci
                        break
                steps = []
                for r in body_rows:
                    if 0 <= flow_col < len(r):
                        s = re.sub(r'^\s*(?:\d+|[（(]\d+[）)]|[一二三四五六七八九十]+)[、.．)）]?\s*', '', r[flow_col]).strip(' ；;。')
                        if s and len(s) <= 40 and not s.startswith('序号'):
                            steps.append(s)
                    elif any('→' in c for c in r):
                        for c in r:
                            if '→' in c and len(c) <= 200:
                                steps.append(c)
                                break
                if len(steps) >= 2:
                    flow = '→'.join(steps)[:280]
                    if _flow_ok(flow) or '→' in flow:
                        add('process', ip, flow, 30)
            else:
                for r in body_rows:
                    joined = ' '.join(x for x in r if x)
                    if len(joined) < 8:
                        continue
                    if not _biz_relevant(joined, biz):
                        continue
                    if not ip and not any(k in joined for k in DECO_KW):
                        continue
                    if tab_kind in ('method', 'quality', 'accept', 'protect', 'safety'):
                        add(tab_kind, ip, joined, 30)
                    elif tab_kind == 'table':
                        if any(w in joined for w in DEFECT_WORDS) and any(k in joined for k in ('防治', '防止', '控制', '避免', '措施')):
                            add('quality', ip, joined, 30)
                        elif '成品保护' in joined:
                            add('protect', ip, joined, 14)
            # 收缩表行数（给第6章方案库对比表/第7章验收做法用）
            if tab_kind in ('process', 'method', 'accept', 'quality') and len(out['tables']) < 14:
                keep = [r for r in rows[:9] if any(r)]
                if len(keep) >= 2:
                    out['tables'].append({'kind': tab_kind, 'part': part, 'cat': classify_subitem(part, biz),
                                          'header': header, 'rows': keep})
    # 分项命中统计
    hits = {}
    for kind in ('process', 'method', 'quality', 'accept', 'safety', 'protect'):
        for x in out[kind]:
            cat = classify_subitem(x.get('part', ''), biz) or classify_subitem(x.get('text', ''), biz)
            if cat:
                hits[cat] = hits.get(cat, 0) + 1
    for t in out.get('tables') or []:
        if t.get('cat'):
            hits[t['cat']] = hits.get(t['cat'], 0) + 2
    out['subitem_hits'] = hits
    # 统一字段名：process 用 flow
    out['process'] = [{'part': x.get('part', ''), 'flow': x.get('text', '')} for x in out.get('process') or []]
    return out


BAD_FLOW_WORDS = ('严禁', '安全', '危险', '事故', '应急', '劳保', '防护用品', '持证', '检查/分析', '岗位',
                  '奖惩', '消防', '文明施工', '扬尘', '噪声')


def _flow_ok(flow):
    f = _clean(flow)
    if len(f) < 10 or len(f) > 280:
        return False
    if any(w in f for w in BAD_FLOW_WORDS):
        return False
    return ('→' in f) or ('工序' in f) or ('流程' in f) or ('步骤' in f)


def digest_reference(item, biz='装饰装修'):
    """读取（或命中缓存）单份参考方案摘要。"""
    path = item.get('path') or ''
    if not path or not os.path.isfile(path) or not path.lower().endswith('.docx'):
        return None
    try:
        if os.path.getsize(path) > 16 * 1024 * 1024:
            return None
        cp = _digest_path(path)
        if os.path.isfile(cp):
            with open(cp, encoding='utf-8') as f:
                dg = json.load(f)
        else:
            dg = _extract_digest(path, biz)
            with open(cp, 'w', encoding='utf-8') as f:
                json.dump(dg, f, ensure_ascii=False)
        dg['name'] = os.path.basename(path)
        dg['path'] = path
        return dg
    except Exception:
        return None


def _topic_of(name):
    nm = str(name or '')
    for topic, kws in TOPIC_RULES:
        if any(k in nm for k in kws):
            return topic
    return ''


def _code_of(name):
    """提取方案编码尾段（如 MSH-0043 / CSA-009），用于同名方案区分。"""
    s = os.path.splitext(os.path.basename(str(name or '')))[0]
    m = re.match(r'^((?:[A-Za-z0-9]+[_\-])+)(?=[\u4e00-\u9fa5])', s)
    if not m:
        return ''
    segs = [x for x in re.split(r'[_\-]+', m.group(1)) if x]
    segs = segs[-2:] if len(segs) >= 2 else segs
    return '-'.join(segs)[:14]


def _disambiguate(picked):
    cnt = {}
    for it in picked:
        d = it.get('display') or ''
        cnt[d] = cnt.get(d, 0) + 1
    for it in picked:
        d = it.get('display') or ''
        if cnt.get(d, 0) > 1:
            code = _code_of(it.get('name'))
            it['display'] = '%s（%s）' % (d, code) if code else d
    return picked


def match(info, spec=None, limit=5):
    """按业务类别/方案类型/工程名称匹配方案库同类参考方案（去重、优先 master / 高等级 / 体量适中）。
    返回 (biz, picked, supplements)：picked 为主参考方案，supplements 为专题参考（成品保护/检验批/检测）。"""
    lib = load_library()
    items = lib.get('items') or []
    biz = resolve_business(info, spec)
    info = info if isinstance(info, dict) else {}
    text = ' '.join(str(x or '') for x in [info.get('ptype'), info.get('scope'), info.get('schemeName'), info.get('project')])
    name_kws = []
    for b, kws in BUSINESS_KEYWORDS:
        if b == biz:
            name_kws = [k for k in kws if k in text]
            break
    proj_short = _clean(info.get('project'))[:6]
    excl_names = BIZ_NAME_EXCLUDE.get(biz) or []
    cands, supps = [], []
    for it in items:
        path = it.get('path') or ''
        if not path or not os.path.isfile(path) or not path.lower().endswith('.docx'):
            continue
        try:
            size = os.path.getsize(path)
        except Exception:
            continue
        if size > 60 * 1024 * 1024 or size < 20 * 1024:
            continue
        nm = str(it.get('name') or '')
        topic = _topic_of(nm)
        score = 0
        if it.get('business') == biz and biz != '综合/其他':
            score += 100
        if name_kws:
            score += 24 * sum(1 for k in set(name_kws) if k in nm)
        if biz != '综合/其他' and biz in nm:
            score += 30
        kind = str(it.get('kind') or '')
        if '专项施工方案' in kind:
            score += 14
        elif '施工方案' in kind:
            score += 12
        elif '施工组织设计' in kind:
            score += 8
        elif '方案模板' in kind:
            score -= 5
        if it.get('isMaster'):
            score += 8
        score += {'A': 10, 'B': 6, 'C': 4, 'D': 2}.get(str(it.get('grade') or ''), 0)
        if proj_short and proj_short in nm:
            score += 8
        if 150 * 1024 <= size <= 16 * 1024 * 1024:
            score += 5
        elif size > 25 * 1024 * 1024:
            score -= 10
        if any(k in nm for k in excl_names):
            score -= 130
        if topic:
            if topic == 'protect' and biz == '装饰装修' and it.get('business') == biz:
                supps.append((score + 20, it, topic))
            elif topic == 'accept' and it.get('business') == biz:
                supps.append((score + 16, it, topic))
            elif topic == 'test' and it.get('business') == biz:
                supps.append((score + 10, it, topic))
            continue
        if score <= 0:
            continue
        cands.append((score, it))
    cands.sort(key=lambda x: (-x[0], x[1].get('size') or 0))
    picked, seen = [], set()
    for score, it in cands:
        key = _norm_key(it.get('name'))
        if key in seen:
            continue
        # 主参考方案中最多保留 1 份“施工组织设计/方案模板”，其余为专项/施工方案
        if '施工组织设计' in str(it.get('kind') or '') and any('施工组织设计' in str(p.get('kind') or '') for p in picked):
            continue
        # 装饰装修业务：主参考方案须有实质可借鉴内容（工艺流程+要点+通病+验收合计≥8条），
        # 避免只抽到零散条目的方案占位（如“工艺流程0条/要点0条”），宁缺毋滥。
        if biz == '装饰装修':
            dg = digest_reference(it, biz)
            if dg is None:
                continue
            total = sum(len(dg.get(k) or []) for k in ('process', 'method', 'quality', 'accept'))
            if total < 8:
                continue
        seen.add(key)
        picked.append(dict(it, score=score, display=short_name(it.get('name'))))
        if len(picked) >= limit:
            break
    supps.sort(key=lambda x: (-x[0], x[1].get('size') or 0))
    sp, sseen = [], set()
    for score, it, topic in supps:
        key = topic + '|' + _norm_key(it.get('name')).replace('成品保护方案精装修', '').replace('检验批划分方案', '')
        if key in sseen or any(topic == x.get('topic') for x in sp):
            continue
        sseen.add(key)
        sp.append(dict(it, score=score, topic=topic, display=short_name(it.get('name'))))
    return biz, _disambiguate(picked), sp


BAD_POINT_WORDS = ('检查/分析人员', '岗位', '酒后上岗', '劳动防护用品', '警戒', '奖惩', '罚款', '事故报告',
                   '会议纪要', '签到', '考勤', '宿舍', '食堂',
                   # 检验批/检查表表格碎片（不是施工控制要点）
                   '每座建筑物', '检查数量', '抽样数量', '检验批容量', '全数检查', '抽查', '用钢尺检查', '用塞尺',
                   '用2m靠尺', '分部工程验收前', '每批抽', '检验批质量验收记录', '主控项目', '一般项目',
                   '内墙 内墙', '配电室', '燃烧性能等级', '地砖静电积聚', '工程做法', '做法表', '材料表', '详见图集',
                   '见下图', '如下图', '如图所示', '质量方针', '质量目标：', '管理评审')
TOC_LINE_RE = re.compile(r'[\.\s·…]{2,}\s*\d{1,3}\s*$|^[^，。；]{2,30}\s+\d{1,3}$')


def _is_toc_line(t):
    """目录行/标题行（如 “3.2 成品保护的职责 5”“第六章 成品保护措施 8”）。"""
    s = _clean(t)
    if TOC_LINE_RE.search(s):
        return True
    if re.match(r'^第[一二三四五六七八九十]+章\s*\S+\s*\d*$', s) and len(s) < 26:
        return True
    if re.match(r'^\d+(\.\d+)*\s*[\u4e00-\u9fa5]{2,16}\s*\d*$', s) and len(s) < 24:
        return True
    return False


def _point_ok(t, cat='', require_action=False):
    if not (12 <= len(t) <= 160):
        return False
    if any(w in t for w in BAD_POINT_WORDS):
        return False
    if _is_toc_line(t):
        return False
    # 表题/图题/表格行碎片（如“建筑装饰装修工程检验批划分表”“1#~相应楼栋 / 建筑装饰装修 …”）
    if t.rstrip('。；; ').endswith(('表', '图', '示意图', '一览表', '汇总表')):
        return False
    if ' / ' in t or re.match(r'^\d+[#＃]?[~～]', t):
        return False
    if t[:1].isdigit() and re.match(r'^\d+\s+[\u4e00-\u9fa5]', t):
        return False
    if require_action and not any(w in t for w in ('应', '须', '必须', '不得', '严禁', '控制', '防止', '避免', '保护',
                                                    '覆盖', '包裹', '防护', '封堵', '固定', '清理', '加强', '措施', '要求')):
        return False
    return True


NON_DECO_FLOW = ('卫生器具', '给排水', '给水管', '排水管', '雨水管', '电缆', '配电箱', '桥架', '风管', '通风',
                 '空调', '喷淋', '消火栓', '管道安装', '洁具', '消防水', '电气安装', '灯具安装', '智能化')
GENERIC_PART = ('质量', '管理', '保证', '验收', '管控', '过程', '方案', '概况', '措施', '体系', '目标', '制度', '组织', '部署', '工艺流程', '施工工艺', '工艺要求', '技术要求', '施工要点', '操作要点', '控制要点', '要点', '做法')


def classify_flow(flow, biz='装饰装修'):
    """流程文本归类：关键词须出现在开头或重复出现，避免“地面缝隙处理”这类偶然命中。"""
    f = str(flow or '')
    for cat, kws in SUBITEM_RULES:
        for k in kws:
            if k in f[:14] or f.count(k) >= 2:
                return cat
    return ''


def _clean_part(part, cat):
    p = _clean(part)
    p = re.sub(r'^\d+(\.\d+)*\s*[、.．]?\s*', '', p)
    if not p or len(p) > 18 or any(w in p for w in GENERIC_PART):
        return cat
    return p


def _subitems_from_digests(entries, biz):
    """按分项工程聚合：每个分项取最完整且可验证的一条工艺流程 + 若干控制要点。entries=[(src_display, dg)]"""
    agg = {}
    for src, dg in entries:
        for x in (dg.get('process') or []):
            flow = _clean(x.get('flow', ''))
            if not _flow_ok(flow):
                continue
            part = x.get('part', '')
            p_cat = classify_subitem(part, biz)
            if not p_cat and biz == '装饰装修' and any(k in flow for k in NON_DECO_FLOW):
                continue
            cat = p_cat or classify_flow(flow, biz)
            if not cat:
                continue
            cur = agg.setdefault(cat, {'cat': cat, 'part': '', 'flow': '', 'flow_src': '', 'points': [], 'sources': []})
            if src not in cur['sources']:
                cur['sources'].append(src)
            score = (2 if '→' in flow else 0) + (1 if any(k in flow for k in DECO_KW) else 0) + min(2, len(flow) // 80)
            cur.setdefault('flow_score', 0)
            if flow and (not cur['flow'] or score > cur['flow_score'] or (score == cur['flow_score'] and len(flow) > len(cur['flow']))):
                cur['flow'] = flow[:260]
                cur['flow_score'] = score
                cur['flow_src'] = src
                cur['part'] = _clean_part(part, cat)
        for x in (dg.get('method') or []) + (dg.get('quality') or []) + (dg.get('accept') or []):
            txt = _clean(x.get('text', ''))
            if not _point_ok(txt):
                continue
            part = x.get('part', '')
            cat = classify_subitem(part, biz) or classify_subitem(txt, biz)
            if not cat:
                continue
            cur = agg.setdefault(cat, {'cat': cat, 'part': '', 'flow': '', 'flow_src': '', 'points': [], 'sources': []})
            cur.setdefault('flow_score', 0)
            if src not in cur['sources']:
                cur['sources'].append(src)
            if not cur['part'] and part and len(part) <= 18 and '方案' not in part and '概况' not in part:
                cur['part'] = part
            if txt not in cur['points']:
                cur['points'].append(txt)
    out = []
    for cat in SUBITEM_ORDER:
        if cat not in agg:
            continue
        cur = agg[cat]
        kws = [k for c, ks in SUBITEM_RULES if c == cat for k in ks]
        # 要点排序：与分项直接相关、含措施词、长度适中的优先
        pts = sorted(cur['points'], key=lambda t: -(
            (2 if any(k in t for k in kws) else 0) +
            (1 if any(w in t for w in ('应', '必须', '不得', '严禁', '控制', '验收', '检查', '允许偏差', '≤', '≥')) else 0) -
            (1 if len(t) > 120 else 0)))
        out.append({'cat': cat, 'part': _clean_part(cur.get('part'), cat), 'flow': cur['flow'],
                    'flowSource': cur['flow_src'], 'points': pts[:4], 'sources': cur['sources'][:3]})
    return out


def build_context(info, spec=None, limit=5, with_digest=True):
    """返回方案库匹配上下文：匹配清单 + 按分项组织的子项 + 汇总片段（按主题分类、去重、脱敏）。"""
    biz, picked, supplements = match(info, spec, limit=limit)
    ctx = {'business': biz, 'matched': [], 'supplements': [], 'subitems': [],
           'processes': [], 'methods': [], 'defects': [], 'protect': [], 'accept': [], 'safety': [],
           'support': {'protect': [], 'accept': [], 'test': []}, 'tables': [],
           'digests': 0, 'digestErrors': [],
           'generatedAt': datetime.datetime.now().isoformat(timespec='seconds')}

    def meta_of(it):
        return {'name': it.get('name'), 'display': it.get('display') or short_name(it.get('name')),
                'path': it.get('path'), 'business': it.get('business'), 'grade': it.get('grade'),
                'kind': it.get('kind'), 'score': it.get('score'), 'size': it.get('size'),
                'isMaster': it.get('isMaster'), 'topic': it.get('topic') or ''}
    if not with_digest:
        ctx['matched'] = [meta_of(p) for p in picked]
        ctx['supplements'] = [meta_of(p) for p in supplements]
        return ctx
    seen_flow, seen_text = set(), set()
    entries = []
    for it in picked:
        dg = digest_reference(it, biz)
        meta = meta_of(it)
        meta['digest'] = bool(dg)
        if dg:
            ctx['digests'] += 1
            entries.append((meta['display'], dg))
            meta['topicCounts'] = {k: len(dg.get(k) or []) for k in ('process', 'method', 'quality', 'protect', 'accept', 'safety')}
            meta['outlineCount'] = len(dg.get('outline') or [])
            meta['subitemHits'] = dg.get('subitem_hits') or {}
            src = meta['display']
            for x in (dg.get('process') or []):
                if not _flow_ok(x.get('flow', '')):
                    continue
                k = re.sub(r'\W+', '', x.get('flow', ''))[:60]
                if k and k not in seen_flow and len(ctx['processes']) < 24:
                    seen_flow.add(k)
                    ctx['processes'].append({'part': x.get('part', ''), 'flow': x.get('flow', ''), 'source': src})
            for kind, key in (('method', 'methods'), ('quality', 'defects'), ('protect', 'protect'),
                              ('accept', 'accept'), ('safety', 'safety')):
                for x in (dg.get(kind) or []):
                    t = x.get('text', '')
                    if not _point_ok(t):
                        continue
                    k = re.sub(r'\W+', '', t)[:70]
                    if k and k not in seen_text and len(ctx[key]) < 18:
                        seen_text.add(k)
                        ctx[key].append({'part': x.get('part', ''), 'text': t, 'source': src,
                                         'cat': classify_subitem(x.get('part', ''), biz) or classify_subitem(t, biz)})
            for t in (dg.get('tables') or []):
                if len(ctx['tables']) < 12 and t.get('rows'):
                    ctx['tables'].append(dict(t, source=src))
        else:
            meta['note'] = '未解析（格式为 .doc 或超过解析上限）'
        ctx['matched'].append(meta)
    ctx['subitems'] = _subitems_from_digests(entries, biz)
    for it in supplements:
        dg = digest_reference(it, biz)
        meta = meta_of(it)
        meta['digest'] = bool(dg)
        topic = it.get('topic') or 'protect'
        if dg:
            meta['topicCounts'] = {k: len(dg.get(k) or []) for k in ('process', 'method', 'quality', 'protect', 'accept', 'safety')}
            src = meta['display']
            for x in (dg.get(topic) or dg.get('protect' if topic == 'protect' else 'accept') or dg.get('method') or []):
                t = x.get('text', '')
                if not t or len(ctx['support'][topic]) >= 10 or any(y['text'] == t for y in ctx['support'][topic]):
                    continue
                if not _point_ok(t, require_action=(topic == 'protect')):
                    continue
                if topic == 'protect' and not any(w in t for w in ('保护', '防护', '覆盖', '包裹', '防止', '避免', '不得', '严禁', '封堵', '护角', '贴膜', '遮盖')):
                    continue
                ctx['support'][topic].append({'text': t, 'part': x.get('part', ''), 'source': src})
        ctx['supplements'].append(meta)
    return ctx


def brief(ctx, max_n=3):
    """给日志/QA 用的简短描述。"""
    ctx = ctx or {}
    names = [m.get('display') or m.get('name') for m in (ctx.get('matched') or [])][:max_n]
    return '业务=%s · 匹配 %d 份%s · 分项 %d' % (
        ctx.get('business') or '综合/其他', len(ctx.get('matched') or []),
        ('（' + '；'.join(str(n)[:30] for n in names) + '）') if names else '',
        len(ctx.get('subitems') or []))


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    c = build_context({'project': '南A中心人工智能可信数据专区装修工程EPC项目', 'ptype': '装饰装修工程', 'scope': '室内装饰装修'})
    print(brief(c))
    for m in c['matched']:
        print(' MAIN', m.get('score'), m.get('display'), m.get('kind'), m.get('digest'), m.get('topicCounts'))
    for m in c['supplements']:
        print(' SUPP', m.get('topic'), m.get('score'), m.get('display'), m.get('digest'))
    for s in c['subitems']:
        print('  SUB', s['cat'], '|', s['part'], '|', (s['flow'] or '')[:70], '| pts', len(s['points']), '|', s['sources'])
    print('counts', {k: len(c[k]) for k in ('processes', 'methods', 'defects', 'protect', 'accept', 'safety', 'tables')}, 'support', {k: len(v) for k, v in c['support'].items()})