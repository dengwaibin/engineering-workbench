# -*- coding: utf-8 -*-
"""施工进度计划横道图引擎 —— 接入联网安装的 gantt-planner 技能。

链路：真实进度行（info.scheduleRows）→ 排日历列（工作日/周）→ 调用
``~/.dsh/skills/gantt-planner/scripts/render_gantt_word.js``（gantt-planner 技能的 Word 版式档，
由本应用补充：10in×6.2in 画布、中文字体、修复浅色主题任务名称配色）输出 PPTX →
PowerPoint COM 导出 2000×1240 PNG → 插入 Word 第 4 章 图 4.1-1。
任何一步失败均抛出异常，由 plan_figures 回退 matplotlib 横道图。
"""
import os
import re
import json
import datetime
import subprocess

SKILL_DIR = os.path.expanduser(r'~\.dsh\skills\gantt-planner')
SKILL_SCRIPT = os.path.join(SKILL_DIR, 'scripts', 'render_gantt_word.js')


def _parse_date(s):
    s = str(s or '').strip()
    m = re.match(r'^(20\d{2})[年./\-](\d{1,2})[月./\-](\d{1,2})', s)
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except Exception:
        return None


def _is_workday(d):
    return d.weekday() < 5


def _collect_rows(info, business):
    """返回 (tasks[(name, d1, d2, dur_label)], placeholder)。"""
    info = info if isinstance(info, dict) else {}
    rows = info.get('scheduleRows') or info.get('schedule') or []
    parsed = []
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, (list, tuple)) and len(row) >= 5:
                name = str(row[1] or '').strip()
                dur = str(row[2] or '').strip()
                d1, d2 = _parse_date(row[3]), _parse_date(row[4])
                if name and d1 and d2 and d2 >= d1 and ('待' not in name):
                    parsed.append((name, d1, d2, dur))
    if len(parsed) >= 2:
        return parsed, False
    # 无真实进度行：按相对工期排示意横道（以项目开工日或下周一为起排基准，图副标题注明）
    start = None
    for k in ('startDate', 'projectStart', 'planStart', '开工日期'):
        start = start or _parse_date(info.get(k))
    if not start:
        today = datetime.date.today()
        start = today + datetime.timedelta(days=(7 - today.weekday()) % 7 or 7)
    deco = str(business) == '装饰装修'
    light = str(business or '') in ('照明亮化', '机电安装', '智能化')
    if deco:
        phases = [('施工准备（图纸会审、深化排版）', 0, 6), ('测量放线与样板确认', 5, 5),
                  ('吊顶工程施工', 8, 14), ('墙面工程施工', 12, 15), ('地面工程施工', 20, 14),
                  ('涂饰及细部安装', 28, 16), ('机电末端配合安装', 26, 18),
                  ('收尾清理、成品保护及竣工验收', 46, 8)]
    elif light:
        phases = [('施工准备（图纸会审、线路复测）', 0, 5), ('测量放线、灯位定位', 5, 4),
                  ('灯杆基础施工', 8, 10), ('电缆保护管及手孔井施工', 10, 10),
                  ('灯杆组立及校正', 18, 8), ('电缆敷设及绝缘测试', 22, 8),
                  ('灯具安装及接线', 28, 10), ('配电箱安装及接地系统施工', 26, 8),
                  ('通电试运行及亮灯调试', 36, 6), ('收尾清理、成品保护及竣工验收', 42, 6)]
    else:
        phases = [('施工准备', 0, 8), ('主要分项工程施工', 6, 40), ('安装及装饰穿插施工', 30, 26),
                  ('收尾清理与竣工验收', 58, 8)]
    tasks = []
    for name, st, dur in phases:
        d1 = start + datetime.timedelta(days=st)
        d2 = start + datetime.timedelta(days=st + max(0, dur - 1))
        tasks.append((name, d1, d2, ''))
    return tasks, True


def _group_of(name):
    n = str(name or '')
    if any(k in n for k in ('准备', '深化', '排版', '测量放线', '样板', '交底', '图纸会审')):
        return '施工准备阶段'
    if any(k in n for k in ('竣工', '验收', '收尾', '清理', '成品保护', '移交', '保修')):
        return '竣工验收阶段'
    return '施工阶段'


def build_input(info, business):
    tasks, placeholder = _collect_rows(info, business)
    dmin = min(t[1] for t in tasks)
    dmax = max(t[2] for t in tasks)
    # 工作日序列
    workdays = []
    d = dmin
    while d <= dmax:
        if _is_workday(d):
            workdays.append(d)
        d += datetime.timedelta(days=1)
    cols = []
    col_of = {}
    if len(workdays) <= 26:
        # 日历列：周一~周五，每周五后插“周末”间隔列
        for i, wd in enumerate(workdays):
            cols.append({'label': '%d/%d' % (wd.month, wd.day), 'wk': 'W%d' % (i // 5 + 1), 'type': 'work'})
            col_of[wd] = len(cols) - 1
            nxt = workdays[i + 1] if i + 1 < len(workdays) else None
            if nxt and (nxt - wd).days > 1 and (wd.weekday() == 4):
                cols.append({'label': 'WKD', 'wk': '', 'type': 'gap'})
        def idx_of(dt):
            # 非工作日取之前最近工作日；早于起点取 0
            while dt >= dmin and dt not in col_of:
                dt -= datetime.timedelta(days=1)
            if dt < dmin:
                return 0
            return col_of[dt]
    else:
        # 周列：每周一为一列
        ws = dmin - datetime.timedelta(days=dmin.weekday())
        we = dmax
        i = 0
        while ws <= we:
            cols.append({'label': '%d/%d' % (ws.month, ws.day), 'wk': '第%d周' % (i + 1), 'type': 'work'})
            col_of[i] = len(cols) - 1
            ws += datetime.timedelta(days=7)
            i += 1
        ncol = len(cols)
        def idx_of(dt):
            k = ((dt - (dmin - datetime.timedelta(days=dmin.weekday()))).days) // 7
            return max(0, min(ncol - 1, k))
    # 分组
    order, groups = [], {}
    for name, d1, d2, dur in tasks:
        g = _group_of(name)
        if g not in groups:
            groups[g] = []
            order.append(g)
        s, e = idx_of(d1), idx_of(d2)
        if e < s:
            e = s
        groups[g].append({'label': name if len(name) <= 18 else name[:17] + '…', 'startIdx': s, 'endIdx': e})
    glist = [{'label': g, 'tasks': groups[g]} for g in order]
    first_col = min(t['startIdx'] for g in glist for t in g['tasks'])
    last_col = max(t['endIdx'] for g in glist for t in g['tasks'])
    milestones = [{'colIdx': first_col, 'label': '开工', 'above': True},
                  {'colIdx': last_col, 'label': '完工', 'above': False}]
    proj = str((info or {}).get('project') or '').strip()
    subtitle = proj[:22] + ('｜示意：工期以项目基准为准' if placeholder else '')
    data = {'title': '施工进度计划', 'subtitle': subtitle, 'style': 'light', 'language': 'zh',
            'cols': cols, 'groups': glist, 'milestones': milestones}
    return data, {'tasks': len(tasks), 'cols': len(cols), 'placeholder': placeholder,
                  'dmin': dmin.isoformat(), 'dmax': dmax.isoformat(),
                  'granularity': 'day' if len(workdays) <= 26 else 'week'}


def _find_node():
    import shutil
    for exe in (shutil.which('node'), r'C:\Program Files\nodejs\node.exe'):
        if exe and os.path.isfile(exe):
            return exe
    return ''


def _pptx_to_png(pptx, png, cx=2000, cy=1240):
    import win32com.client
    import pythoncom
    pythoncom.CoInitialize()
    app = win32com.client.Dispatch('PowerPoint.Application')
    try:
        pres = app.Presentations.Open(os.path.abspath(pptx), WithWindow=False, ReadOnly=True)
        try:
            pres.Slides(1).Export(os.path.abspath(png), 'PNG', cx, cy)
        finally:
            pres.Close()
    finally:
        try:
            app.Quit()
        except Exception:
            pass
    if not os.path.isfile(png) or os.path.getsize(png) < 5000:
        raise RuntimeError('PowerPoint 导出横道图 PNG 失败')


def build_gantt(info, business, outdir, name):
    """生成横道图 PPTX + PNG。name 为文件名主干。"""
    if not os.path.isfile(SKILL_SCRIPT):
        raise RuntimeError('未安装 gantt-planner 技能：' + SKILL_SCRIPT)
    node = _find_node()
    if not node:
        raise RuntimeError('未找到 node 运行环境')
    os.makedirs(outdir, exist_ok=True)
    data, meta = build_input(info, business)
    base = os.path.join(outdir, name)
    injson = base + '_gantt_input.json'
    pptx = base + '.pptx'
    png = base + '.png'
    with open(injson, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    r = subprocess.run([node, SKILL_SCRIPT, injson, pptx], cwd=SKILL_DIR, capture_output=True, text=True, timeout=90)
    if not os.path.isfile(pptx):
        raise RuntimeError('gantt-planner 生成 PPTX 失败：' + ((r.stderr or r.stdout or '')[-300:]))
    _pptx_to_png(pptx, png)
    meta.update({'pptx': pptx, 'png': png, 'input': injson, 'engine': 'gantt-planner', 'ok': True})
    return meta
