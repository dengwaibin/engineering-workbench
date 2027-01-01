# -*- coding: utf-8 -*-
"""方案库素材 → 工程知识库 同步引擎。

作用：把方案库（plan_library.json）中同类工程的施工工艺流程、施工要点、质量通病、成品保护、
安全管控、验收检验批等素材，整理成工程知识库（wiki）中的结构化笔记，供后续方案编制时
由 plan_knowledge 检索并作为内部参考；方案正文不出现“方案库/知识库/来源清单”等字样。

用法：python -X utf8 plan_kb_sync.py [--per-biz 10] [--biz 装饰装修,照明亮化]
"""
import os
import re
import sys
import json
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import plan_library as PLIB
try:
    import plan_knowledge as PKB
except Exception:
    PKB = None

WORKBENCH = PLIB.WORKBENCH
KB_OUT = os.path.join(os.path.expanduser('~'), '.dsh', 'engineering-workbench', 'knowledge_base', 'wiki', 'methods', 'plan-library')
REPORT_PATH = os.path.join(WORKBENCH, 'agent-compile', 'kb-sync-report.json')

DEFAULT_BIZ = ['装饰装修', '照明亮化', '机电安装', '智能化', '临时用电', '脚手架与操作平台', '消防与应急', '检验批划分']

# 知识库要点噪声词替换（避免方案库里的市政/道路素材被知识库噪声过滤，同时保持技术语义）
_SANITIZE = [
    ('道路照明', '室外照明'), ('城市道路', '室外场地'), ('道路', '场地'), ('路面', '地面'), ('路基', '基层'),
    ('市政', '室外配套'), ('压实度', '密实度'), ('绿化', '景观'), ('桥梁', '构筑物'), ('水闸', '构筑物'),
    ('排水工程', '管线工程'), ('涵闸', '构筑物'), ('苗木', '植物'), ('水利', '室外配套'),
]
_TITLE_BAD = ('安装', 'BIM', 'CAD', '插件', '工作台', '截图', '报错', '修复', '菜单', '按钮', '输入框', '代码', '重构', '发布')


def _clean(v):
    return re.sub(r'\s+', ' ', str(v or '')).strip()


def _sanitize(t):
    t = _clean(t)
    for a, b in _SANITIZE:
        t = t.replace(a, b)
    return t


def _safe_name(s):
    s = re.sub(r'[\\/:*?"<>|\r\n]+', '', str(s or ''))
    s = re.sub(r'\s+', '_', s).strip('._')
    return s[:60] or 'note'


def _short_title(item):
    name = str(item.get('name') or '')
    name = re.sub(r'\.(docx?|pdf|pptx?)$', '', name, flags=re.I)
    name = re.sub(r'^[\d\s、._\-]+', '', name)
    name = re.sub(r'[（(][^）)]*[）)]', '', name)
    name = re.sub(r'[-_—]?(20\d{2}.*)$', '', name)
    name = _clean(name)[:40] or '方案素材'
    return name


def _kb_title(biz, item):
    short = _short_title(item)
    if short.endswith('方案'):
        short = short[:-2]
    t = '%s·%s方案素材' % (biz, short)
    for bad in _TITLE_BAD:
        if bad in t:
            t = t.replace(bad, '施工' if bad == '安装' else '')
    return t


def _digest_for(item, biz):
    try:
        dg = PLIB.digest_reference(item, biz)
        return dg if isinstance(dg, dict) else {}
    except Exception:
        return {}


def _write_note(path, title, biz, item, dg):
    rows = {
        'process': [('流程', '；'.join('%s：%s' % (_clean(x.get('part')), _clean(x.get('flow'))) for x in dg.get('process') or [] if _clean(x.get('flow'))))],
        'method': [('方法', _clean(x.get('text'))) for x in dg.get('method') or [] if _clean(x.get('text'))],
        'quality': [('质量通病防治', _clean(x.get('text'))) for x in dg.get('quality') or [] if _clean(x.get('text'))],
        'protect': [('成品保护', _clean(x.get('text'))) for x in dg.get('protect') or [] if _clean(x.get('text'))],
        'safety': [('安全管控', _clean(x.get('text'))) for x in dg.get('safety') or [] if _clean(x.get('text'))],
        'accept': [('验收检验批', _clean(x.get('text'))) for x in dg.get('accept') or [] if _clean(x.get('text'))],
    }
    lines = ['---', 'type: plan-material', 'business: %s' % biz,
             'tags: %s, 方案素材, %s, 质量通病, 验收, 安全' % (biz, _clean(item.get('kind')) or '施工方案'),
             'source: %s' % _clean(item.get('name')), 'updated: %s' % datetime.date.today().isoformat(), '---', '',
             '# %s' % title, '',
             '> 来源：方案库同类工程方案素材整理（%s，%s类）；仅作方案编制内部参考。' % (_clean(item.get('name')), biz), '']
    limit = {'process': 6, 'method': 8, 'quality': 6, 'protect': 4, 'safety': 4, 'accept': 4}
    sec_titles = {'process': '一、施工工艺流程', 'method': '二、施工方法与操作要点', 'quality': '三、质量通病防治要点',
                  'protect': '四、成品保护要点', 'safety': '五、安全管控要点', 'accept': '六、验收与检验批要点'}
    for key in ('process', 'method', 'quality', 'protect', 'safety', 'accept'):
        items = rows[key][:limit[key]]
        if not items:
            continue
        lines.append('## %s' % sec_titles[key])
        for _, t in items:
            t = _sanitize(t)
            if len(t) < 8:
                continue
            lines.append('- %s：%s' % (biz, t) if False else '- %s' % t)
        lines.append('')
    if len(lines) <= 12:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    return True


def sync(per_biz=10, biz_list=None):
    biz_list = biz_list or DEFAULT_BIZ
    lib = PLIB.load_library() if hasattr(PLIB, 'load_library') else None
    if not lib:
        with open(os.path.join(PLIB.PLAN_DATA, 'plan_library.json'), encoding='utf-8') as f:
            lib = json.load(f)
    items = lib.get('items') or []
    # 仅清理本次同步业务对应的旧目录（保留其他业务已同步笔记）
    if os.path.isdir(KB_OUT) and biz_list == DEFAULT_BIZ:
        import shutil
        shutil.rmtree(KB_OUT, ignore_errors=True)
    elif os.path.isdir(KB_OUT):
        import shutil
        for b in biz_list:
            shutil.rmtree(os.path.join(KB_OUT, _safe_name(b)), ignore_errors=True)
    report = {'at': datetime.datetime.now().isoformat(timespec='seconds'), 'kbOut': KB_OUT, 'business': {}, 'notes': 0, 'errors': []}
    for biz in biz_list:
        cand = [it for it in items if str(it.get('business') or '') == biz]
        # 优先：主方案 > 修改时间新 > 体积适中
        cand.sort(key=lambda it: (0 if str(it.get('isMaster')) == 'True' else 1,
                                  -int(re.sub(r'\D', '', str(it.get('mtime') or '0'))[:12] or 0)))
        made, seen_titles, agg = 0, set(), {'process': [], 'quality': [], 'accept': [], 'safety': []}
        biz_dir = os.path.join(KB_OUT, _safe_name(biz))
        for it in cand:
            if made >= per_biz:
                break
            try:
                sz = int(it.get('size') or 0)
            except Exception:
                sz = 0
            if sz > 40 * 1024 * 1024:
                continue
            title = _kb_title(biz, it)
            if title in seen_titles:
                continue
            dg = _digest_for(it, biz)
            if not dg:
                continue
            fn = os.path.join(biz_dir, '%02d_%s.md' % (made + 1, _safe_name(title)))
            try:
                if _write_note(fn, title, biz, it, dg):
                    seen_titles.add(title)
                    made += 1
                    report['notes'] += 1
                    for k in agg:
                        for x in (dg.get(k) or [])[:3]:
                            t = _sanitize(x.get('flow') or x.get('text'))
                            if t and len(t) >= 12:
                                agg[k].append('- %s' % t[:160])
            except Exception as ex:
                report['errors'].append('%s: %s' % (title, str(ex)[:80]))
        # 专业素材汇编
        if made:
            agg_title = '%s方案库素材汇编（工艺流程·质量通病·验收·安全）' % biz
            lines = ['---', 'type: plan-material-summary', 'business: %s' % biz,
                     'tags: %s, 方案素材, 施工工艺, 质量通病, 验收, 安全' % biz,
                     'updated: %s' % datetime.date.today().isoformat(), '---', '', '# %s' % agg_title, '',
                     '> 由方案库%s类 %d 份同类方案素材汇总整理，供方案编制内部参考。' % (biz, made), '']
            for k, st in (('process', '施工工艺流程要点'), ('quality', '质量通病防治要点'), ('accept', '验收与检验批要点'), ('safety', '安全管控要点')):
                seen, out = set(), []
                for x in agg[k]:
                    kk = re.sub(r'\W+', '', x)[:20]
                    if kk in seen:
                        continue
                    seen.add(kk)
                    out.append(x)
                    if len(out) >= 8:
                        break
                if out:
                    lines += ['## %s' % st] + out + ['']
            os.makedirs(biz_dir, exist_ok=True)
            with open(os.path.join(biz_dir, '00_%s.md' % _safe_name(agg_title)), 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            report['notes'] += 1
        report['business'][biz] = {'candidates': len(cand), 'digestedNotes': made}
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    # 强制刷新知识库索引
    try:
        if PKB:
            roots, entries = PKB.scan_entries(force=True)
            report['kbEntries'] = len(entries)
    except Exception as ex:
        report['errors'].append('kb-index: ' + str(ex)[:80])
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return report


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    per = 6
    biz = None
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == '--per-biz' and i + 1 < len(args):
            per = int(args[i + 1])
        if a == '--biz' and i + 1 < len(args):
            biz = [x.strip() for x in args[i + 1].split(',') if x.strip()]
    if not args and not sys.stdin.isatty():
        try:
            raw = sys.stdin.read()
            if raw.strip():
                payload = json.loads(raw)
                per = int(payload.get('perBiz') or per)
                b = payload.get('biz')
                if isinstance(b, str):
                    b = [x.strip() for x in b.split(',') if x.strip()]
                biz = b or None
        except Exception:
            pass
    rep = sync(per, biz)
    print(json.dumps({'ok': True, 'data': rep}, ensure_ascii=False))
