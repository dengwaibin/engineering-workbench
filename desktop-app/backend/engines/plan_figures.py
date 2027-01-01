# -*- coding: utf-8 -*-
"""方案附图生成：
- 组织架构图、施工工艺流程图、质量验收流程图、质量通病防治闭环管理流程图、应急响应流程图：
  统一由联网安装的 mermaid-diagram-generator 技能（plan_diagram 引擎）生成 Mermaid 源码并渲染白底黑字黑边 PNG 插入 Word。
- 施工进度计划横道图、质量通病防治重点分布图：matplotlib 绘制（白底黑字黑边）。
所有图片在 Word 中均以“图在上、图名（图题）在下”的方式排布。
"""
import os
import re
import json
import math
import datetime

import plan_defects

WORKBENCH = os.environ.get('ENG_WORKBENCH', r'E:\DeepSeek工作区\engineering-workbench')
FONT_CANDIDATES = ['Microsoft YaHei', 'SimHei', 'SimSun', 'Noto Sans CJK SC']


def _safe_name(text):
    s = re.sub(r'\s+', '_', str(text or '').strip())
    return re.sub(r'[\\/:*?"<>|]+', '', s)[:60] or 'figure'


def _chapter_numbers(chapter_specs):
    """根据章节契约中的标题/顺序推断各章节号。"""
    nums = {}
    specs = list(chapter_specs or [])
    cn_map = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
    for i, ch in enumerate(specs, 1):
        title = str(ch.get('title') or '')
        n = ''
        m = re.search(r'(\d+)', str(ch.get('no') or ''))
        if m:
            n = m.group(1)
        if not n:
            m = re.search(r'ch(\d+)', str(ch.get('id') or ch.get('key') or ch.get('chapterKey') or ''))
            if m:
                n = m.group(1)
        if not n:
            m = re.search(r'^\s*([一二三四五六七八九十]+)[、.．\s]', title)
            if m and all(c in cn_map for c in m.group(1)):
                n = str(cn_map[m.group(1)] if len(m.group(1)) == 1 else ({'十': 10}.get(m.group(1), i)))
        if not n:
            n = str(i)
        if '部署' in title or '施工安排' in title:
            nums.setdefault('deploy', n)
        if '进度' in title or '施工计划' in title:
            nums.setdefault('schedule', n)
        if '方法' in title or '工艺' in title:
            nums.setdefault('method', n)
        if '验收' in title:
            nums.setdefault('accept', n)
        if '管理计划' in title or '保证措施' in title or '管理措施' in title:
            nums.setdefault('manage', n)
        if '应急' in title:
            nums.setdefault('emergency', n)
    defaults = {'deploy': '3', 'schedule': '4', 'method': '6', 'accept': '7', 'manage': '8', 'emergency': '9'}
    for k, v in defaults.items():
        nums.setdefault(k, v)
    return nums


def _has_chapter(chapter_specs, keywords):
    for ch in chapter_specs or []:
        t = str(ch.get('title') or '')
        if any(k in t for k in keywords):
            return True
    return not chapter_specs  # 没有章节契约时默认生成全套附图


# ---------------------------------------------------------------- Visio 流程图
def _visio_flow_specs(business):
    biz = str(business or '')
    deco = biz == '装饰装修'
    light = biz in ('照明亮化', '机电安装', '智能化')
    if deco:
        method_steps = [
            '施工准备（图纸会审·深化排版）', '测量放线', '技术交底·安全交底', '样板（首件）确认',
            '基层处理', '吊顶工程施工', '墙面工程施工', '地面工程施工',
            '涂饰及细部安装', '机电末端配合安装', '过程三检（自检·互检·专检）', '隐蔽工程验收',
            '检验批验收', '收尾清理·成品保护', '竣工预验收', '竣工验收',
        ]
        method_cols = 4
    elif light:
        method_steps = [
            '施工准备（图纸会审·电缆线路复测）', '测量放线·定位灯位', '技术交底·安全交底', '灯杆基础及地脚螺栓施工',
            '电缆保护管及手孔井施工', '灯杆组立·垂直度校正', '电缆敷设·穿管及绝缘测试', '灯具安装·防水接线',
            '配电箱安装·接地系统施工', '绝缘电阻·接地电阻检测', '通电试运行·亮灯调试', '过程三检（自检·互检·专检）',
            '隐蔽工程验收（接地·埋管）', '检验批验收', '收尾清理·成品保护', '竣工预验收·竣工验收',
        ]
        method_cols = 4
    else:
        method_steps = [
            '施工准备', '测量放线', '技术交底·安全交底', '样板（首件）确认',
            '分项工程施工', '过程三检（自检·互检·专检）', '隐蔽工程验收', '检验批验收',
            '收尾清理·成品保护', '竣工预验收', '竣工验收',
        ]
        method_cols = 4
    return {
        'flow_method': {'caption': '施工工艺流程图', 'steps': method_steps, 'cols': method_cols},
        'flow_accept': {'caption': '质量验收流程图', 'cols': 4, 'steps': [
            '班组自检', '项目部复检（质量员）', '报监理（建设）单位验收', '检验批验收签认',
            '分项工程验收', '分部（子分部）工程验收', '竣工预验收', '竣工验收']},
        'flow_defect': {'caption': '质量通病防治闭环管理流程图', 'cols': 4, 'steps': [
            '通病辨识（清单化管理）', '编制专项防治措施', '方案审批·技术交底', '样板引路（首件验收）',
            '过程管控（三检·旁站）', '实测实量·专项检查', '问题登记（整改通知单）', '限期整改（定人·定时·定措施）',
            '复查验证', '销项闭合', '总结分析·持续改进']},
        'flow_emergency': {'caption': '应急响应流程图', 'cols': 3, 'steps': [
            '事故发生·险情发现', '呼救并报告应急领导小组', '启动应急响应（分级）',
            '应急工作组集结处置（抢险·救护·警戒·保障）', '必要时请求外部支援（120/119/110）', '现场处置·人员救治',
            '险情控制·人员撤离', '响应终止', '后期处置·总结评估·预案修订']},
    }


def _style_visio_box(shp, text, size=9.5, bold=False):
    shp.Text = text
    shp.CellsU('LineColor').FormulaU = 'RGB(0,0,0)'
    shp.CellsU('FillForegnd').FormulaU = 'RGB(255,255,255)'
    shp.CellsU('LineWeight').FormulaU = '0.75 pt'
    for cell, val in (('Char.Font', 'FONT("宋体")'), ('Char.AsianFont', 'FONT("宋体")')):
        try:
            shp.CellsU(cell).FormulaU = val
        except Exception:
            pass
    shp.CellsU('Char.Size').FormulaU = '%g pt' % size
    for cell in ('Char.Color', 'Char.AsianColor'):
        try:
            shp.CellsU(cell).FormulaU = 'RGB(0,0,0)'
        except Exception:
            pass
    if bold:
        try:
            shp.CellsU('Char.Style').ResultIU = 1
        except Exception:
            pass
    for cell, val in (('Para.HorzAlign', 1), ('VerticalAlign', 1)):
        try:
            shp.CellsU(cell).ResultIU = val
        except Exception:
            pass
    try:
        shp.CellsU('LeftMargin').FormulaU = '2 pt'
        shp.CellsU('RightMargin').FormulaU = '2 pt'
        shp.CellsU('TopMargin').FormulaU = '1 pt'
        shp.CellsU('BottomMargin').FormulaU = '1 pt'
        shp.CellsU('Char.DoubleStrikethrough').ResultIU = 0
    except Exception:
        pass


def _visio_arrow(page, x1, y1, x2, y2):
    ln = page.DrawLine(x1, y1, x2, y2)
    ln.CellsU('LineColor').FormulaU = 'RGB(0,0,0)'
    ln.CellsU('LineWeight').FormulaU = '0.75 pt'
    ln.CellsU('EndArrow').FormulaU = '4'
    ln.CellsU('BeginArrow').FormulaU = '0'
    return ln


def _draw_visio_flow(app, page_spec, caption, vsdx_path, png_full, png_word, pdf_path):
    """在 Visio 空白文档上绘制蛇形回折流程图，保存 .vsdx 并导出 PNG。返回 dict(width_in, height_in, diag_bottom)。"""
    steps = page_spec['steps']
    cols = int(page_spec.get('cols') or 4)
    rows = int(math.ceil(len(steps) / float(cols)))
    box_w, box_h, gap_x, gap_y = 2.05, 0.70, 0.42, 0.50
    margin = 0.28
    title_gap, title_h, bottom_margin = 0.12, 0.34, 0.16
    page_w = margin * 2 + cols * box_w + (cols - 1) * gap_x
    diag_h = rows * box_h + (rows - 1) * gap_y
    diag_bottom = margin + diag_h               # 距页面顶部
    page_h = diag_bottom + title_gap + title_h + bottom_margin
    doc = app.Documents.Add('')
    page = doc.Pages.Item(1)
    page.PageSheet.CellsU('PageWidth').ResultIU = page_w
    page.PageSheet.CellsU('PageHeight').ResultIU = page_h
    boxes = []
    for i, step in enumerate(steps):
        r = i // cols
        k = i % cols
        col = k if r % 2 == 0 else (cols - 1 - k)
        x0 = margin + col * (box_w + gap_x)
        y_top_from_top = margin + r * (box_h + gap_y)
        y_top = page_h - y_top_from_top
        y_bot = y_top - box_h
        shp = page.DrawRectangle(x0, y_bot, x0 + box_w, y_top)
        txt = str(step)
        if len(txt) > 18 and '\n' not in txt:
            txt = txt.replace('（', '\n（', 1) if len(txt) <= 26 else txt
        _style_visio_box(shp, txt, size=9.0 if len(step) > 14 else 9.5)
        boxes.append({'x0': x0, 'x1': x0 + box_w, 'y0': y_bot, 'y1': y_top, 'r': r, 'col': col})
    for i in range(1, len(boxes)):
        p, c = boxes[i - 1], boxes[i]
        mid_p = (p['y0'] + p['y1']) / 2.0
        mid_c = (c['y0'] + c['y1']) / 2.0
        if p['r'] == c['r']:
            if c['col'] > p['col']:   # 向右
                _visio_arrow(page, p['x1'], mid_p, c['x0'], mid_c)
            else:                      # 向左
                _visio_arrow(page, p['x0'], mid_p, c['x1'], mid_c)
        else:                          # 换行回折：垂直向下
            cx = (p['x0'] + p['x1']) / 2.0
            _visio_arrow(page, cx, p['y0'], cx, c['y1'])
    # 图名：置于流程图下方居中
    title_top_from_top = diag_bottom + title_gap
    title_y1 = page_h - title_top_from_top
    title_y0 = title_y1 - title_h
    tb = page.DrawRectangle(margin, title_y0, page_w - margin, title_y1)
    tb.Text = caption
    tb.CellsU('LinePattern').ResultIU = 0
    tb.CellsU('FillPattern').ResultIU = 0
    for cell, val in (('Char.Font', 'FONT("宋体")'), ('Char.AsianFont', 'FONT("宋体")')):
        try:
            tb.CellsU(cell).FormulaU = val
        except Exception:
            pass
    tb.CellsU('Char.Size').FormulaU = '10.5 pt'
    tb.CellsU('Char.Style').ResultIU = 1
    for cell in ('Char.Color', 'Char.AsianColor'):
        try:
            tb.CellsU(cell).FormulaU = 'RGB(0,0,0)'
        except Exception:
            pass
    try:
        tb.CellsU('Para.HorzAlign').ResultIU = 1
    except Exception:
        pass
    for f in (vsdx_path, pdf_path, png_word, png_full):
        try:
            if os.path.isfile(f):
                os.remove(f)
        except Exception:
            pass
    doc.SaveAs(vsdx_path)
    rendered = False
    try:
        doc.ExportAsFixedFormat(1, pdf_path, 1, 0, 1, 1, True, True, True, True, False)
        if os.path.isfile(pdf_path):
            from PIL import Image
            import fitz
            pdf = fitz.open(pdf_path)
            pg = pdf.load_page(0)
            zoom = 220.0 / 72.0
            pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            pix.save(png_full)
            pdf.close()
            im = Image.open(png_full)
            crop_h = int(im.size[1] * (diag_bottom + 0.14) / page_h)
            im.crop((0, 0, im.size[0], min(im.size[1], crop_h))).save(png_word)
            rendered = True
    except Exception:
        rendered = False
    if not rendered:
        try:
            from PIL import Image
            page.Export(png_full)
            im = Image.open(png_full)
            crop_h = int(im.size[1] * (diag_bottom + 0.14) / page_h)
            im.crop((0, 0, im.size[0], min(im.size[1], crop_h))).save(png_word)
            rendered = True
        except Exception:
            rendered = False
    try:
        doc.Close()
    except Exception:
        pass
    return {'width_in': page_w, 'height_in': page_h, 'diag_bottom': diag_bottom, 'rendered': rendered}


def build_visio_flows(flow_specs, outdir, captions, names):
    """批量生成 Visio 流程图。返回 {key: {vsdx, png, word_png, ok, w_in, h_in}}；失败返回空。"""
    result = {}
    try:
        import win32com.client
        try:
            app = win32com.client.DispatchEx('Visio.Application')
        except Exception:
            app = win32com.client.Dispatch('Visio.Application')
        try:
            app.Visible = False
        except Exception:
            pass
        try:
            app.AlertResponse = 7
        except Exception:
            pass
        try:
            for key, spec in flow_specs.items():
                try:
                    _one_visio_flow(app, key, spec, captions, names, outdir, result)
                except Exception:
                    continue
        finally:
            try:
                app.Quit()
            except Exception:
                pass
    except Exception:
        result = result or {}
    return result


def _one_visio_flow(app, key, spec, captions, names, outdir, result):
    cap = captions.get(key) or spec.get('caption')
    nm = names.get(key) or _safe_name(cap)
    vsdx = os.path.join(outdir, nm + '.vsdx')
    full_png = os.path.join(outdir, nm + '.png')
    word_png = os.path.join(outdir, nm + '_word.png')
    pdf = os.path.join(outdir, nm + '.pdf')
    geo = _draw_visio_flow(app, spec, cap, vsdx, full_png, word_png, pdf)
    ok = geo.get('rendered') and os.path.isfile(word_png)
    result[key] = {'key': key, 'caption': cap, 'vsdx': vsdx if os.path.isfile(vsdx) else '',
                   'png': full_png if os.path.isfile(full_png) else '',
                   'word_png': word_png if ok else '', 'ok': bool(ok),
                   'w_in': geo.get('width_in'), 'h_in': geo.get('height_in'),
                   'engine': 'visio'}
    try:
        if os.path.isfile(pdf):
            os.remove(pdf)
    except Exception:
        pass


# ---------------------------------------------------------------- 组织机构图（Visio）与通用导出
def _visio_line(page, x1, y1, x2, y2, arrow=False):
    ln = page.DrawLine(x1, y1, x2, y2)
    ln.CellsU('LineColor').FormulaU = 'RGB(0,0,0)'
    ln.CellsU('LineWeight').FormulaU = '0.75 pt'
    try:
        ln.CellsU('EndArrow').FormulaU = '4' if arrow else '0'
        ln.CellsU('BeginArrow').FormulaU = '0'
    except Exception:
        pass
    return ln


def _trim_white(src, dst, pad=14):
    from PIL import Image, ImageChops
    im = Image.open(src).convert('RGB')
    w, h = im.size
    bg = Image.new('RGB', im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 12 else 0)
    bbox = diff.getbbox()
    if bbox:
        l, t, r, b = bbox
        l = max(0, l - pad); t = max(0, t - pad); r = min(w, r + pad); b = min(h, b + pad)
        im = im.crop((l, t, r, b))
    im.save(dst)


def _draw_visio_org(app, caption, vsdx_path, png_full, png_word, pdf_path, project=''):
    """Visio 绘制项目管理组织机构图（树形总线结构，白底黑字黑框），保存 .vsdx 并导出 PNG。"""
    page_w, page_h = 7.6, 3.90
    doc = app.Documents.Add('')
    page = doc.Pages.Item(1)
    page.PageSheet.CellsU('PageWidth').ResultIU = page_w
    page.PageSheet.CellsU('PageHeight').ResultIU = page_h

    def Y(top):
        return page_h - top

    def box(cx, top, w, h, text, size=9.5, bold=False):
        x0, x1 = cx - w / 2.0, cx + w / 2.0
        y1, y0 = Y(top), Y(top + h)
        shp = page.DrawRectangle(x0, y0, x1, y1)
        _style_visio_box(shp, text, size=size, bold=bold)
        return {'cx': cx, 'l': x0, 'r': x1, 'top': top, 'bot': top + h, 'w': w}

    # 各层级（顶部起算坐标，单位 in）
    r0 = box(3.8, 0.18, 2.00, 0.52, '项目经理', 11, True)
    lvl1 = []
    for cx, t in zip((1.00, 2.87, 4.73, 6.60), ('项目总工', '生产经理', '商务经理', '安全总监')):
        lvl1.append(box(cx, 1.10, 1.55, 0.52, t, 9.5))
    lvl2 = []
    for i, t in enumerate(('工程部', '技术部', '质量部', '安全部', '物资设备部', '商务部', '综合办公室')):
        lvl2.append(box(0.62 + i * 1.06, 2.02, 0.94, 0.66, t, 9.0))
    r3 = box(3.8, 3.06, 5.80, 0.56, '各专业施工作业班组（吊顶、墙面、地面、涂饰、门窗、水电安装等）', 9.5)

    def V(cx, t1, t2, arrow=False):
        _visio_line(page, cx, Y(t1), cx, Y(t2), arrow)

    def H(x1, x2, top):
        _visio_line(page, x1, Y(top), x2, Y(top))

    # 项目经理 → 项目总工/生产经理/商务经理/安全总监（总线）
    bus1 = (r0['bot'] + 1.10) / 2.0
    V(3.8, r0['bot'], bus1)
    H(lvl1[0]['cx'], lvl1[-1]['cx'], bus1)
    for b in lvl1:
        V(b['cx'], bus1, b['top'], arrow=True)
    # 班子 → 职能部门（总线）
    bus2 = (lvl1[0]['bot'] + lvl2[0]['top']) / 2.0
    for b in lvl1:
        V(b['cx'], b['bot'], bus2)
    H(lvl2[0]['cx'], lvl2[-1]['cx'], bus2)
    for b in lvl2:
        V(b['cx'], bus2, b['top'], arrow=True)
    # 职能部门 → 作业班组（总线）
    bus3 = (lvl2[0]['bot'] + r3['top']) / 2.0
    for b in lvl2:
        V(b['cx'], b['bot'], bus3)
    H(lvl2[0]['cx'], lvl2[-1]['cx'], bus3)
    V(3.8, bus3, r3['top'], arrow=True)

    for f in (vsdx_path, pdf_path, png_word, png_full):
        try:
            if os.path.isfile(f):
                os.remove(f)
        except Exception:
            pass
    doc.SaveAs(vsdx_path)
    rendered = False
    try:
        doc.ExportAsFixedFormat(1, pdf_path, 1, 0, 1, 1, True, True, True, True, False)
        if os.path.isfile(pdf_path):
            import fitz
            pdf = fitz.open(pdf_path)
            pg = pdf.load_page(0)
            zoom = 240.0 / 72.0
            pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            pix.save(png_full)
            pdf.close()
            _trim_white(png_full, png_word)
            rendered = os.path.isfile(png_word)
    except Exception:
        rendered = False
    if not rendered:
        try:
            page.Export(png_full)
            _trim_white(png_full, png_word)
            rendered = os.path.isfile(png_word)
        except Exception:
            rendered = False
    try:
        doc.Close()
    except Exception:
        pass
    return {'width_in': page_w, 'height_in': page_h, 'rendered': rendered}


def build_visio_org(caption, outdir, name):
    """生成 Visio 组织机构图。返回 figure dict；失败返回 {}。"""
    try:
        import win32com.client
        try:
            app = win32com.client.DispatchEx('Visio.Application')
        except Exception:
            app = win32com.client.Dispatch('Visio.Application')
        try:
            app.Visible = False
        except Exception:
            pass
        try:
            app.AlertResponse = 7
        except Exception:
            pass
        try:
            vsdx = os.path.join(outdir, name + '.vsdx')
            full_png = os.path.join(outdir, name + '.png')
            word_png = os.path.join(outdir, name + '_word.png')
            pdf = os.path.join(outdir, name + '.pdf')
            geo = _draw_visio_org(app, caption, vsdx, full_png, word_png, pdf, '')
            ok = geo.get('rendered') and os.path.isfile(word_png)
            try:
                if os.path.isfile(pdf):
                    os.remove(pdf)
            except Exception:
                pass
            if not ok:
                return {}
            return {'key': 'org', 'caption': caption, 'vsdx': vsdx if os.path.isfile(vsdx) else '',
                    'png': full_png if os.path.isfile(full_png) else '', 'word_png': word_png,
                    'ok': True, 'engine': 'visio', 'w_in': geo.get('width_in'), 'h_in': geo.get('height_in')}
        finally:
            try:
                app.Quit()
            except Exception:
                pass
    except Exception:
        return {}


# ---------------------------------------------------------------- matplotlib 图
def _mpl():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    installed = {f.name for f in font_manager.fontManager.ttflist}
    fam = next((f for f in FONT_CANDIDATES if f in installed), 'DejaVu Sans')
    plt.rcParams['font.sans-serif'] = [fam, 'DejaVu Sans']
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['axes.unicode_minus'] = False
    return plt


def _setup_white(ax):
    ax.set_facecolor('white')
    for sp in ax.spines.values():
        sp.set_color('black')
        sp.set_linewidth(0.8)
    ax.tick_params(colors='black')


def draw_org_chart(png_path, project=''):
    """项目管理组织机构图：由 mermaid-diagram-generator 技能生成 Mermaid 源码并渲染白底黑字 PNG。"""
    import plan_diagram as PD
    code = """flowchart TD
  PM["项目经理"] --> TE["项目总工"]
  PM --> PR["生产经理"]
  PM --> CM["商务经理"]
  PM --> SA["安全总监（质量总监）"]
  TE --> D1["技术部"]
  PR --> D2["工程部"]
  TE --> D3["质量部"]
  SA --> D4["安全部"]
  PR --> D5["物资部"]
  CM --> D6["商务部"]
  CM --> D7["综合办公室"]
  D1 --> W["各专业施工作业班组"]
  D2 --> W
  D3 --> W
  D4 --> W
  D5 --> W
  D6 --> W
  D7 --> W"""
    r = PD.render(code, 'png', '')
    if not r.get('ok'):
        raise RuntimeError('Mermaid 组织机构图渲染失败：' + str(r.get('errors')))
    import base64
    with open(png_path, 'wb') as f:
        f.write(base64.b64decode(r['pngBase64']))


def _parse_date(s):
    s = str(s or '').strip()
    m = re.match(r'^(20\d{2})[年./\-](\d{1,2})[月./\-](\d{1,2})', s)
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except Exception:
        return None


def draw_gantt(png_path, info, business=''):
    plt = _mpl()
    info = info if isinstance(info, dict) else {}
    rows = info.get('scheduleRows') or info.get('schedule') or []
    bars, real = [], False
    if isinstance(rows, list):
        parsed = []
        for row in rows:
            if isinstance(row, (list, tuple)) and len(row) >= 5:
                name = str(row[1] or '').strip()
                t_dur = str(row[2] or '').strip()
                d1, d2 = _parse_date(row[3]), _parse_date(row[4])
                if name and d1 and d2 and d2 >= d1:
                    parsed.append((name, d1, d2, t_dur))
        if len(parsed) >= 2:
            real = True
            dmin = min(x[1] for x in parsed)
            dmax = max(x[2] for x in parsed)
            total = max(1, (dmax - dmin).days)
            for name, d1, d2, t_dur in parsed:
                bars.append((name, (d1 - dmin).days, max(1, (d2 - d1).days), total, t_dur))
    if not real:
        deco = str(business) == '装饰装修'
        if deco:
            phases = [('施工准备', 0, 10), ('测量放线与深化排版', 8, 10), ('吊顶工程施工', 15, 25),
                      ('墙面工程施工', 22, 26), ('地面工程施工', 32, 24), ('涂饰及细部安装', 50, 28),
                      ('机电末端配合安装', 46, 34), ('收尾清理、成品保护及竣工验收', 80, 15)]
        else:
            phases = [('施工准备', 0, 12), ('主要分项工程施工', 10, 55), ('安装及装饰穿插施工', 40, 40),
                      ('收尾清理与竣工验收', 85, 12)]
        for name, st, dur in phases:
            bars.append((name, st, dur, 100, ''))
    n = len(bars)
    fig, ax = plt.subplots(figsize=(10.2, max(3.2, 0.46 * n + 1.6)), dpi=200)
    fig.patch.set_facecolor('white')
    ys = list(range(n))
    for i, (name, st, dur, total, t_dur) in enumerate(bars):
        ax.barh(n - 1 - i, dur, left=st, height=0.52, facecolor='white', edgecolor='black', linewidth=1.0, hatch='///', zorder=3)
        ax.text(st + dur + (total * 0.006), n - 1 - i, (t_dur + '工日') if t_dur and real else '%d%%' % int(dur if not real else st + dur), va='center', fontsize=8.5, color='black')
    ax.set_yticks([n - 1 - i for i in range(n)])
    ax.set_yticklabels([b[0] for b in bars], fontsize=9.2, color='black')
    ax.set_xlim(0, 100 if not real else 100)
    ax.set_xticks([0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    ax.set_xlabel('相对工期比例（%）' if not real else '计划工期（%）', fontsize=9, color='black')
    ax.grid(axis='x', color='#bbbbbb', linewidth=0.5, linestyle=':', zorder=0)
    _setup_white(ax)
    if not real:
        fig.text(0.5, 0.015, '注：图中横道为施工阶段相对工期示意，具体起止时间及总工期以项目进度基准及表4.1-1为准。',
                 ha='center', fontsize=8.2, color='black')
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(png_path, facecolor='white')
    plt.close(fig)


def draw_defect_chart(png_path, business=''):
    plt = _mpl()
    counts = plan_defects.category_counts(plan_defects.catalog_for(business))
    counts = sorted(counts, key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(9.4, 4.4), dpi=200)
    fig.patch.set_facecolor('white')
    labels = [c[0] for c in counts]
    vals = [c[1] for c in counts]
    ax.barh(range(len(vals)), vals, height=0.55, facecolor='white', edgecolor='black', linewidth=1.0, hatch='\\\\\\', zorder=3)
    for i, v in enumerate(vals):
        ax.text(v + 0.08, i, '%d 条' % v, va='center', fontsize=9, color='black')
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9.2, color='black')
    ax.set_xlabel('通病防治条数（条）', fontsize=9, color='black')
    ax.set_xlim(0, max(vals) + 1.2)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.grid(axis='x', color='#bbbbbb', linewidth=0.5, linestyle=':', zorder=0)
    _setup_white(ax)
    fig.tight_layout(pad=0.5)
    fig.savefig(png_path, facecolor='white')
    plt.close(fig)


def _flow_mermaid_code(steps, cols=4):
    """按列数蛇形回折生成 Mermaid 源码（白底黑字、箭头连接、蛇形回折）。"""
    cols = max(2, int(cols or 4))
    rows = int(math.ceil(len(steps) / float(cols)))
    decls, edges = ['flowchart LR'], []
    for i, step in enumerate(steps):
        nid = 'N%d' % (i + 1)
        label = str(step).replace('"', "'").replace('\n', ' ')
        decls.append('  %s["%s"]' % (nid, label))
        decls.append('  style %s fill:#ffffff,stroke:#000000,color:#000000' % nid)
    for r in range(rows):
        n = min(cols, len(steps) - r * cols)
        ids = []
        for k in range(n):
            col = k if r % 2 == 0 else (n - 1 - k)
            ids.append((col, 'N%d' % (r * cols + k + 1)))
        ordered = [x[1] for x in sorted(ids, key=lambda x: x[0])] if r % 2 == 0 else [x[1] for x in sorted(ids, key=lambda x: -x[0])]
        for a, b in zip(ordered, ordered[1:]):
            edges.append('  %s --> %s' % (a, b))
        if r < rows - 1:
            edges.append('  %s --> N%d' % (ordered[-1], (r + 1) * cols + 1))
    return '\n'.join(decls + edges)


def _fallback_flow_png(png_path, caption, steps, cols):
    """流程图渲染：mermaid-diagram-generator 技能 + plan_diagram 引擎，白底黑字黑边箭头、蛇形回折。"""
    import base64
    import plan_diagram as PD
    r = PD.render(_flow_mermaid_code(steps, cols), 'png', '')
    if not r.get('ok'):
        raise RuntimeError('Mermaid 流程图渲染失败：' + str(r.get('errors')))
    with open(png_path, 'wb') as f:
        f.write(base64.b64decode(r['pngBase64']))


def build_figures(info, chapter_specs=None, outdir=None, business='', stamp=None, library=None):
    """生成方案附图集，返回 {'figures': {key: {...}}, 'list': [...], 'outdir': ...}。

    出图链路：
    - 组织机构图 / 工艺·验收·通病闭环·应急流程图：Microsoft Visio（.vsdx + PNG），失败逐张回退 mermaid；
    - 横道图：gantt-planner 技能（PPTX + PowerPoint 导出 PNG），失败回退 matplotlib；
    - 工艺图示（图文结合）：plan_photos 素材库按方案库分项匹配真实施工照片 / BIM 效果图；
    - 质量通病分布图：matplotlib。
    """
    info = info if isinstance(info, dict) else {}
    outdir = outdir or os.path.join(WORKBENCH, 'output', 'figures')
    os.makedirs(outdir, exist_ok=True)
    nums = _chapter_numbers(chapter_specs)
    figs = {}
    want = {
        'org': _has_chapter(chapter_specs, ['部署', '施工安排']),
        'gantt': _has_chapter(chapter_specs, ['进度', '施工计划']),
        'flow_method': _has_chapter(chapter_specs, ['方法', '工艺']),
        'flow_accept': _has_chapter(chapter_specs, ['验收']),
        'flow_defect': _has_chapter(chapter_specs, ['管理计划', '保证措施', '管理措施']),
        'fig_defect': _has_chapter(chapter_specs, ['管理计划', '保证措施', '管理措施']),
        'flow_emergency': _has_chapter(chapter_specs, ['应急']),
    }
    # 1) 组织机构图：Visio（.vsdx + PNG）优先，失败回退 mermaid
    if want['org']:
        cap = '图%s.1-1  项目管理组织机构图' % nums['deploy']
        nm = _safe_name(cap)
        fig = {}
        try:
            fig = build_visio_org(cap, outdir, nm)
        except Exception:
            fig = {}
        if not fig:
            try:
                p = os.path.join(outdir, nm + '.png')
                draw_org_chart(p, info.get('project', ''))
                fig = {'key': 'org', 'caption': cap, 'png': p, 'word_png': p, 'vsdx': '',
                       'ok': os.path.isfile(p), 'engine': 'mermaid-diagram-generator'}
            except Exception:
                fig = {}
        if fig:
            figs['org'] = fig
    # 2) 施工进度计划横道图：gantt-planner 技能（PPTX + PNG）优先，失败回退 matplotlib
    if want['gantt']:
        cap = '图%s.1-1  施工进度计划横道图' % nums['schedule']
        nm = _safe_name(cap)
        fig = {}
        try:
            import plan_gantt as PGAN
            meta = PGAN.build_gantt(info, business, outdir, nm)
            png = meta.get('png') or ''
            fig = {'key': 'gantt', 'caption': cap, 'png': png, 'word_png': png, 'vsdx': '',
                   'pptx': meta.get('pptx') or '', 'ok': bool(png and os.path.isfile(png)),
                   'engine': 'gantt-planner', 'granularity': meta.get('granularity'),
                   'placeholder': bool(meta.get('placeholder')), 'cols': meta.get('cols')}
        except Exception:
            fig = {}
        if not fig.get('ok'):
            try:
                p = os.path.join(outdir, nm + '.png')
                draw_gantt(p, info, business)
                fig = {'key': 'gantt', 'caption': cap, 'png': p, 'word_png': p, 'vsdx': '',
                       'ok': os.path.isfile(p), 'engine': 'matplotlib'}
            except Exception:
                fig = {}
        if fig:
            figs['gantt'] = fig
    # 3) 质量通病防治重点分布图：matplotlib
    try:
        if want['fig_defect']:
            cap = '图%s-2  质量通病防治重点分布图' % nums['manage']
            nm = _safe_name(cap)
            p = os.path.join(outdir, nm + '.png')
            draw_defect_chart(p, business)
            figs['fig_defect'] = {'key': 'fig_defect', 'caption': cap, 'png': p, 'word_png': p, 'vsdx': '', 'ok': os.path.isfile(p), 'engine': 'matplotlib'}
    except Exception:
        pass
    # 4) Visio 流程图（.vsdx + PNG）；Visio 不可用时逐张回退 mermaid
    all_flows = _visio_flow_specs(business)
    flow_specs = {k: v for k, v in all_flows.items() if want.get(k)}
    cap_map = {
        'flow_method': '图%s-1  施工工艺流程图' % nums['method'],
        'flow_accept': '图%s-1  质量验收流程图' % nums['accept'],
        'flow_defect': '图%s-1  质量通病防治闭环管理流程图' % nums['manage'],
        'flow_emergency': '图%s-1  应急响应流程图' % nums['emergency'],
    }
    captions = {k: cap_map[k] for k in flow_specs}
    names = {k: _safe_name(v) for k, v in captions.items()}
    vis = {}
    if flow_specs:
        try:
            vis = build_visio_flows(flow_specs, outdir, captions, names)
        except Exception:
            vis = {}
    for k, spec in flow_specs.items():
        v = vis.get(k) or {}
        if v.get('ok'):
            figs[k] = v
            continue
        cap = captions[k]
        nm = names[k]
        p = os.path.join(outdir, nm + '.png')
        try:
            _fallback_flow_png(p, cap, spec['steps'], int(spec.get('cols') or 4))
            mmd = os.path.join(outdir, nm + '.mmd')
            with open(mmd, 'w', encoding='utf-8') as f:
                f.write(_flow_mermaid_code(spec['steps'], int(spec.get('cols') or 4)))
            figs[k] = {'key': k, 'caption': cap, 'png': p, 'word_png': p, 'vsdx': mmd, 'ok': os.path.isfile(p), 'engine': 'mermaid-diagram-generator'}
        except Exception:
            continue
    # 5) 工艺图示（图文结合）：按方案库分项匹配真实施工照片 / BIM 效果图，插入第 6 章
    if want['flow_method']:
        try:
            import plan_photos as PPH
            figs.update(PPH.build_photo_figures(outdir, nums['method'], business, library))
        except Exception:
            pass
    photo_keys = [k for k in figs if str(k).startswith('photo_')]
    order = ['org', 'gantt', 'flow_method'] + photo_keys + ['flow_accept', 'flow_defect', 'fig_defect', 'flow_emergency']
    lst = [figs[k] for k in order if k in figs and figs[k].get('ok')]
    manifest = {'createdAt': datetime.datetime.now().isoformat(timespec='seconds'), 'business': business,
                'outdir': outdir, 'figures': lst}
    try:
        with open(os.path.join(outdir, 'figures.json'), 'w', encoding='utf-8') as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return {'figures': figs, 'list': lst, 'outdir': outdir}