# -*- coding: utf-8 -*-
"""工程知识库接入：读取本机工程知识库（~/.dsh/engineering-workbench/knowledge_base 及其
wiki/raw 子目录、工作台 .dsh/knowledge_base、方案编制流程规范.md），按方案类型/专业/章节
筛选相关沉淀笔记，提炼可执行要点，注入方案编制（第1、6、7、8、10章及事实库/QA）。
- 只读本机真实存在的笔记；不编造；索引按 (path, mtime, size) 缓存；
- 插件开发/UI 迭代类日志不纳入，避免噪声进入工程方案。
"""
import os
import re
import json
import hashlib
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
WORKBENCH = os.environ.get('ENG_WORKBENCH', r'E:\DeepSeek工作区\engineering-workbench')
PLAN_SPEC_MD = r'E:\DeepSeek工作区\engineering-workbench\方案编制流程规范.md'

EXCLUDE_TITLE_KWS = [
    '插件', '面板', '工作台', '白屏', '卸载', '输入框', '菜单', '按钮', '重构', 'UI', 'Client', 'client',
    'DSH', 'dsh', 'GitHub', '开源项目接入', '知识库第', '设计管理', '进度管理', '重绘', 'RedrawIR', 'CAD', 'BIM',
    '读图', '建模', '出图', '算量', '会审员', '健康度', '双链', '热力图', '图谱', '编译型', '会话', '路由',
    '发布会', '安装', '报错', '修复', '样式', '皮肤', '三栏', '导航树', '目录树', '输入法', '终端', '截图',
]

CATEGORY_RULES = [
    ('compile', ['方案编制', '施工方案', '专项方案', '方案模板', '八局', '十章', '编制流程', '联审', '方案审核',
                 '编制与修改', '方案编制员', '方案编制流程', '编制规范', '开工三问', '交付门禁']),
    ('acceptance', ['检验批', '验收', '见证取样', '实测实量']),
    ('quality', ['质量通病', '质量整改', '质量问题', '整改闭环', '通病防治', '质量管控']),
    ('safety', ['危大', '安全交底', '应急预案', '应急', '危险源']),
    ('schedule', ['进度计划', '施工进度', '进度会诊', '进度对账', '计划编制']),
    ('business', ['装饰', '装修', '吊顶', '地砖', '抹灰', '涂饰', '门窗', '饰面', '精装', '地面工程',
                  '照明', '亮化', '路灯', '灯杆', '灯具', '电缆', '配电箱', '接地', '手孔井', '室外照明',
                  '电缆保护管', '电气']),
]

ACTION_WORDS = ('应', '须', '必须', '严禁', '不得', '禁止', '要求', '控制', '检查', '验收', '记录', '台账', '闭合',
                '签认', '审批', '交底', '样板', '复核', '检测', '试验', '流程', '步骤', '铁律', '门禁', '先', '后',
                '→', '①', '②', '③', '（1）', '1.')

CAT_APPLY = {
    'compile': '第1章1.1、第10章10.2',
    'acceptance': '第7章7.1、7.2',
    'quality': '第8章8.2、8.8',
    'safety': '第6章6.2.3、第9章',
    'schedule': '第4章、第8章8.3',
    'business': '第6章、第8章8.8',
}

# 方案库素材类笔记的业务标签（用于按专业过滤，避免装饰装修与照明亮化素材串用）
KNOWN_BIZ_TAGS = ('装饰装修', '照明亮化', '机电安装', '智能化', '临时用电', '脚手架与操作平台', '消防与应急',
                  '检验批划分', '防水工程', '起重吊装', '土方与基坑', '钢结构与提升', '道路工程', '绿化工程',
                  '测量工程', '景观工程', '导视标识', '交通组织', '试验检测')


def kb_roots():
    roots = []
    env = os.environ.get('ENG_KB_HOME')
    if env:
        roots.append(env)
    roots.append(os.path.join(os.path.expanduser('~'), '.dsh', 'engineering-workbench', 'knowledge_base'))
    roots.append(os.path.join(WORKBENCH, '.dsh', 'knowledge_base'))
    out, seen = [], set()
    for r in roots:
        rp = os.path.abspath(r)
        if rp not in seen and os.path.isdir(rp):
            seen.add(rp)
            out.append(rp)
    return out


def _cache_dir():
    d = os.path.join(WORKBENCH, 'agent-compile', 'kb-cache')
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        d = os.path.join(os.path.expanduser('~'), '.dsh', 'kb-cache')
        os.makedirs(d, exist_ok=True)
    return d


def _clean(v):
    return re.sub(r'\s+', ' ', str(v or '')).strip()


def _strip_md(s):
    t = str(s or '')
    t = re.sub(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]', lambda m: m.group(2) or m.group(1), t)
    t = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t)
    t = re.sub(r'`{1,3}([^`]+)`{1,3}', r'\1', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'\1', t)
    t = re.sub(r'^\s*[-*+]\s+', '', t)
    t = re.sub(r'^\s*\d+[.、)]\s*', '', t)
    t = t.replace('|', ' ').replace('#', '')
    return _clean(t)


def _parse_md(path):
    """解析 md：frontmatter、标题、章节（## 标题 -> 要点列表）、全量要点候选。"""
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            raw = f.read()
    except Exception:
        return None
    meta = {}
    body = raw
    if raw.startswith('---'):
        m = re.match(r'^---\s*\n(.*?)\n---\s*\n', raw, re.S)
        if m:
            for line in m.group(1).splitlines():
                if ':' in line:
                    k, v = line.split(':', 1)
                    meta[k.strip().lower()] = v.strip().strip('[]"\'')
            body = raw[m.end():]
    title = ''
    for line in body.splitlines():
        if line.startswith('# '):
            title = _clean(line[2:])
            break
    if not title:
        title = _clean(meta.get('title') or os.path.splitext(os.path.basename(path))[0])
    sections, cur, cur_buf = [], '', []
    for line in body.splitlines():
        s = line.rstrip()
        if re.match(r'^#{2,4}\s+', s):
            if cur:
                sections.append([cur, cur_buf])
            cur = _clean(re.sub(r'^#{2,4}\s+', '', s))
            cur_buf = []
            continue
        t = s.strip()
        if not t:
            continue
        t = _strip_md(t)
        if not t or len(t) < 6:
            continue
        cur_buf.append(t)
    if cur:
        sections.append([cur, cur_buf])
    return {'title': title, 'meta': meta, 'body': body, 'sections': sections}


def _score_entry(ent):
    title = ent.get('title') or ''
    body = (ent.get('body') or '')[:20000]
    if any(k in title for k in EXCLUDE_TITLE_KWS):
        return 0, []
    cats = []
    score = 0.0
    for cat, kws in CATEGORY_RULES:
        th = sum(1 for k in kws if k in title)
        bh = sum(1 for k in kws if k in body)
        if th or bh:
            s = th * 12 + min(8, bh) * 1.2
            if cat == 'compile' and th:
                s += 20
            if s >= 6:
                cats.append(cat)
            score += s
    # 插件/迭代日志即便未命中排除词，也按“是否解决工程问题”降权
    if any(k in (ent.get('path') or '') for k in ('\\legacy\\', '/legacy/', '\\drafts\\')):
        score *= 0.35
    return round(score, 1), cats


def _index_path():
    return os.path.join(_cache_dir(), 'index.json')


def _load_index():
    p = _index_path()
    if os.path.isfile(p):
        try:
            with open(p, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save_index(idx):
    try:
        with open(_index_path(), 'w', encoding='utf-8') as f:
            json.dump(idx, f, ensure_ascii=False)
    except Exception:
        pass


def scan_entries(force=False):
    roots = kb_roots()
    idx = {} if force else _load_index()
    out, seen_paths = [], set()
    files = []
    for root in roots:
        # 顶层笔记 + wiki/raw 子目录（排除 legacy/drafts/隐藏目录）
        for name in sorted(os.listdir(root)):
            full = os.path.join(root, name)
            if os.path.isfile(full) and name.lower().endswith('.md'):
                files.append((root, full))
            elif os.path.isdir(full) and name.lower() in ('wiki', 'raw'):
                for dp, dns, fns in os.walk(full):
                    dns[:] = [d for d in dns if not d.startswith('.')]
                    for fn in sorted(fns):
                        if fn.lower().endswith('.md'):
                            files.append((root, os.path.join(dp, fn)))
    if os.path.isfile(PLAN_SPEC_MD):
        files.append((os.path.dirname(PLAN_SPEC_MD), PLAN_SPEC_MD))
    changed = False
    for root, fp in files:
        ap = os.path.abspath(fp)
        if ap in seen_paths:
            continue
        seen_paths.add(ap)
        try:
            st = os.stat(ap)
        except Exception:
            continue
        if st.st_size > 200 * 1024:
            continue
        rec = idx.get(ap)
        if not rec or rec.get('mtime') != st.st_mtime or rec.get('size') != st.st_size:
            parsed = _parse_md(ap)
            if not parsed:
                continue
            rel = os.path.relpath(ap, root).replace('\\', '/')
            section = rel.split('/')[0] if '/' in rel else 'top'
            rec = {'path': ap, 'rel': rel, 'section': section, 'title': parsed['title'],
                   'type': parsed['meta'].get('type') or ('note' if section == 'top' else section),
                   'tags': [x.strip() for x in re.split(r'[,，\s]+', parsed['meta'].get('tags') or '') if x.strip()],
                   'mtime': st.st_mtime, 'size': st.st_size,
                   'body': parsed['body'], 'sections': parsed['sections']}
            idx[ap] = rec
            changed = True
        out.append(rec)
    if changed:
        _save_index(idx)
    return roots, out


def distill(rec, max_points=8):
    """从笔记章节/列表中提炼可执行要点（短句）。"""
    pts, seen = [], set()
    secs = rec.get('sections') or []
    for sec_title, lines in secs:
        for ln in lines:
            t = _clean(ln)
            if len(t) < 8 or len(t) > 150:
                continue
            if not any(w in t for w in ACTION_WORDS) and '；' not in t and '，' not in t:
                continue
            key = re.sub(r'\W+', '', t)[:24]
            if key in seen:
                continue
            seen.add(key)
            pts.append({'section': sec_title, 'text': t})
            if len(pts) >= max_points * 2:
                break
        if len(pts) >= max_points * 2:
            break
    # 优先含强动作词/数字的要点
    strong = ('铁律', '必须', '严禁', '不得', '门禁', '→', '验收', '检查', '记录', '交底', '样板', '控制', '审批')
    pts.sort(key=lambda x: -sum(1 for w in strong if w in x['text']))
    return pts[:max_points]


def _pick_cat(ctx, cat, limit=3):
    return [m for m in (ctx.get('matched') or []) if cat in (m.get('categories') or [])][:limit]


def build_context(info, spec=None, limit=10, with_points=True):
    info = info if isinstance(info, dict) else {}
    spec = spec if isinstance(spec, dict) else {}
    biz = ''
    try:
        import plan_library as PLIB
        biz = PLIB.resolve_business(info, spec)
    except Exception:
        biz = ''
    prof_text = ' '.join(str(x or '') for x in [
        info.get('ptype'), info.get('scope'), info.get('project'), info.get('schemeName'),
        spec.get('schemeName'), spec.get('title'), biz])
    ctx = {'dirs': [], 'scanned': 0, 'matched': [], 'byCategory': {}, 'counts': {'entries': 0, 'matched': 0, 'points': 0},
           'business': biz, 'generatedAt': datetime.datetime.now().isoformat(timespec='seconds')}
    try:
        roots, entries = scan_entries()
    except Exception:
        return ctx
    ctx['dirs'] = roots
    ctx['scanned'] = len(entries)
    ctx['counts']['entries'] = len(entries)
    scored = []
    biz_allowed = {
        '装饰装修': {'装饰装修'},
        '照明亮化': {'照明亮化'},
        '机电安装': {'机电安装', '照明亮化'},
        '智能化': {'智能化'},
    }.get(biz)
    biz_title_ban = {
        '装饰装修': ('照明', '绿化', '室外照明', '给排水', '智能化', '机电安装', '幕墙', '智能建筑', '操作平台', '脚手架', '临时用电'),
        '照明亮化': ('装饰装修', '智能化', '绿化', '幕墙', '吊顶', '精装'),
        '机电安装': ('装饰装修', '绿化', '幕墙', '吊顶', '精装'),
        '智能化': ('装饰装修', '绿化', '幕墙', '路灯', '灯杆', '室外照明'),
    }.get(biz) or ()
    for e in entries:
        if biz_allowed:
            etags = set(e.get('tags') or [])
            eb = etags & set(KNOWN_BIZ_TAGS)
            if eb and not (eb & biz_allowed):
                continue
            et = str(e.get('title') or '')
            if any(w in et for w in biz_title_ban):
                continue
        sc, cats = _score_entry(e)
        if not sc or not cats:
            continue
        # 专业匹配加权：业务相关笔记若命中工程类型关键词再加分
        if 'business' in cats and biz and any(k in (e.get('body') or '')[:4000] + (e.get('title') or '') for k in biz.split('/')):
            sc += 4
        scored.append((sc, cats, e))
    scored.sort(key=lambda x: -x[0])
    picked, seen_titles = [], set()

    def add(cat, cap):
        n = 0
        for sc, cats, e in scored:
            if n >= cap:
                break
            if cat not in cats:
                continue
            key = re.sub(r'\W+', '', e.get('title') or '')[:30]
            if key in seen_titles:
                continue
            seen_titles.add(key)
            pts = distill(e) if with_points else []
            if biz == '装饰装修':
                pts = [p for p in pts if not any(w in p['text'] for w in ('市政', '道路改造', '苗木', '路基', '绿化', '墨胶路', '水闸', '水利', '桥梁', '排水工程', '路面', '压实度', '坐标系统', '房建残留'))]
            elif biz in ('照明亮化', '机电安装', '智能化'):
                pts = [p for p in pts if not any(w in p['text'] for w in ('吊顶', '抹灰', '涂饰', '乳胶漆', '地砖', '瓷砖', '饰面', '精装', '石材', '门窗', '腻子', '壁纸', '幕墙'))]
            picked.append({'title': e.get('title'), 'path': e.get('path'), 'rel': e.get('rel'),
                           'section': e.get('section'), 'type': e.get('type'), 'score': sc,
                           'categories': cats, 'primary': cat, 'points': pts,
                           'charCount': len(e.get('body') or '')})
            n += 1

    # 按类别限额：编制规则/验收/质量/安全/进度/专业
    for cat, cap in (('compile', 3), ('acceptance', 3), ('quality', 2), ('safety', 2), ('schedule', 1), ('business', 2)):
        add(cat, cap)
    picked = picked[:limit + 4]
    # 命中笔记的要点同样过一遍噪声过滤（剔除“下次同类…直接读本文/状态机/脚本”等内部工作流语句）
    for m in picked:
        pts = []
        for p in (m.get('points') or []):
            t = p.get('text') if isinstance(p, dict) else str(p)
            if not t or any(n in t for n in KB_NOISE):
                continue
            # 目录行（“七、验收要求 7.1 验收标准 / 7.2 验收程序…”）与表头行（“步骤 动作 产出 门禁”）
            if ' / ' in t and re.search(r'\d+\.\d+\s', t):
                continue
            if len(t.replace(' ', '')) <= 12 and len(t.split()) >= 3:
                continue
            pts.append(p)
        m['points'] = pts
    ctx['matched'] = picked
    by = {}
    for m in picked:
        for c in (m.get('categories') or []):
            by.setdefault(c, []).append(m)
    ctx['byCategory'] = by
    ctx['counts']['matched'] = len(picked)
    ctx['counts']['points'] = sum(len(m.get('points') or []) for m in picked)
    return ctx


KB_NOISE = ('排水工程', '市政', '道路', '路面', '压实度', '涵闸', '水闸', '苗木', '绿化', '墨胶路', '路面结构',
            '坐标系统', '路基', '桥梁', '水利', '房建残留',
            'BOQ', 'BGT', 'QC(', '作业包', 'deepseek', 'DeepSeek', '.py', '.csv', '.md', '工作区', '脚本', 'skill', '——', '下次同类', '直接读本文', '本文结构',
            '角色任务', '参考部门常见任务', '状态机', 'reopened', 'rectifying', 'dispatched', 'open→', 'closed')


def points_for(ctx, cats, keywords=None, limit=5, per_entry=2):
    """按类别与关键词取要点：[{text, title, section}]（主类别优先、去重、剔除其他专业噪声、每条笔记限 per_entry 条）。"""
    ctx = ctx or {}
    cats = [cats] if isinstance(cats, str) else list(cats or [])
    ms = [m for m in (ctx.get('matched') or []) if any(c in (m.get('categories') or []) for c in cats)]
    ms.sort(key=lambda m: (0 if m.get('primary') in cats else 1, -(m.get('score') or 0)))
    out, seen = [], set()
    for m in ms:
        n = 0
        for p in (m.get('points') or []):
            t = p.get('text') if isinstance(p, dict) else str(p)
            t = str(t or '')
            if not t:
                continue
            if keywords and not any(k in t for k in keywords):
                continue
            if any(w in t for w in KB_NOISE):
                continue
            key = re.sub(r'\W+', '', t)[:24]
            if key in seen:
                continue
            seen.add(key)
            out.append({'text': t, 'title': m.get('title') or '',
                        'section': (p.get('section') if isinstance(p, dict) else '') or ''})
            n += 1
            if n >= per_entry or len(out) >= limit:
                break
        if len(out) >= limit:
            break
    return out


def brief(ctx, max_n=3):
    ctx = ctx or {}
    names = [m.get('title') for m in (ctx.get('matched') or [])][:max_n]
    return '知识库扫描 %d 篇 · 命中 %d 篇%s' % (
        ctx.get('counts', {}).get('entries') or ctx.get('scanned') or 0,
        len(ctx.get('matched') or []),
        ('（' + '；'.join(str(n)[:22] for n in names) + '）') if names else '')


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    c = build_context({'project': '南宁市某中学教学楼装饰装修工程', 'ptype': '装饰装修工程', 'scope': '室内装饰装修'})
    print('dirs', c['dirs'], 'scanned', c['scanned'], 'matched', c['counts'])
    for m in c['matched']:
        print('\n##', m['primary'], '|', m['score'], '|', m['title'], '|', m['section'])
        for p in (m['points'] or [])[:4]:
            print('   -', p['text'][:120])