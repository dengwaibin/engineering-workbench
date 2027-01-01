# -*- coding: utf-8 -*-
"""本地排版渲染器：把 DocPack 已建表式与案卷目录渲染为 PDF / Excel / Word / 打印 HTML。

全程本机完成，不打开浏览器、不依赖筑业私有程序。PDF 走 PyMuPDF（reportlab 之外最稳），
Excel 走 openpyxl/xlsxwriter，Word 走 python-docx；VN3410 强制母版规则由调用方保证。
"""
import os, re, html, io, base64, datetime
try:
    import fitz
except ImportError:
    fitz = None  # DSH 捆绑 Python 无 PyMuPDF；PDF 导出需系统 Python311，其余操作不受影响
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAECO_MASTER = r'E:\HAECO MRO越南机场项目\_HAECO文档母版\HAECO_统一文档母版_空白模板.docx'

def _font():
    """PyMuPDF 内置简体中文 CJK 字体，无需外部字体路径，跨平台稳定。"""
    return 'china-s'


def _plain(v):
    if v is None:
        return ''
    if isinstance(v, bool):
        return '√' if v else '×'
    return str(v)


def _table_blocks(form):
    """把 cells 归并为视觉块：键值区 / 明细表 / 说明与段落 / 签字栏。"""
    cells = form.get('cells', [])
    kv = []
    tables = []
    notes = []
    paragraphs = []
    signs = []
    for c in cells:
        t = c.get('type')
        if c.get('hidden'):
            continue
        if t == 'table':
            tables.append(c)
        elif t == 'signature':
            signs.append(c)
        elif t == 'note':
            notes.append(_plain(c.get('value')))
        elif t == 'paragraph':
            paragraphs.append(_plain(c.get('value')))
        elif t in ('code', 'projectField', 'formField', 'select', 'date', 'text', 'input'):
            # 打印/导出稿不显示内部证据 ID（projectField:xxx 等），保持官方表式纯净
            kv.append((_plain(c.get('label')), _plain(c.get('value'))))
    return kv, tables, notes, paragraphs, signs


def render_pdf(form, state, out_path=None):
    """按 A4 渲染一张表式为 PDF（重复表头、签字盖章位、页脚页码）。"""
    if fitz is None:
        raise RuntimeError('PDF 渲染需要系统 Python（含 PyMuPDF）：C:\\Users\\dengw\\AppData\\Local\\Programs\\Python\\Python311\\python.exe；重启 DSH 后由宿主自动切换。')
    kv, tables, notes, paragraphs, signs = _table_blocks(form)
    doc = fitz.open()
    page = doc.new_page(width=595.28, height=841.89)
    fontname = _font()
    bold = fontname
    x0, y, right = 40, 44, 555
    fs = 9.0

    def line(txt, size=fs, bold_=False, center=False, dy=16):
        nonlocal y, page
        if y > 805:
            page = doc.new_page(width=595.28, height=841.89)
            y = 44
        tw = fitz.get_text_length(txt or '', fontname=bold if bold_ else fontname, fontsize=size)
        x = (595.28 - tw) / 2 if center else x0
        page.insert_text((x, y), txt or '', fontname=bold if bold_ else fontname, fontsize=size, color=(0, 0, 0))
        y += dy
        return page

    def draw_kv(label, value):
        nonlocal y, page
        if y > 795:
            return
        r = fitz.Rect(x0, y, right, y + 22)
        page.draw_rect(r, color=(0.35, 0.35, 0.35), width=0.6)
        mid = x0 + 150
        page.draw_line(fitz.Point(mid, y), fitz.Point(mid, y + 22), color=(0.35, 0.35, 0.35), width=0.6)
        page.insert_text((x0 + 5, y + 15), label[:24], fontname=fontname, fontsize=8.5)
        page.insert_text((mid + 5, y + 15), value[:60], fontname=fontname, fontsize=8.5)
        y += 22

    def draw_table(t):
        nonlocal y, page
        headers = t.get('headers') or []
        rows = t.get('rows') or []
        if not headers and not rows:
            return
        cols = len(headers) or 1
        colw = (right - x0) / cols
        title = _plain(t.get('label'))
        if title:
            line(title, 9.5, True, False, 18)
        def rowvals(row):
            return [_plain(row.get(k, '')) for k in ('name', 'spec', 'sample', 'record', 'result', 'value')][:cols]
        def draw_row(vals, is_head=False, rowh=22):
            nonlocal y, page
            if y + rowh > 800:
                return
            rh = rowh
            page.draw_rect(fitz.Rect(x0, y, right, y + rh), color=(0.35, 0.35, 0.35), width=0.6)
            for ci in range(1, cols):
                page.draw_line(fitz.Point(x0 + ci * colw, y), fitz.Point(x0 + ci * colw, y + rh),
                               color=(0.35, 0.35, 0.35), width=0.5)
            for ci, val in enumerate(vals):
                txt = (val or '').replace('\n', ' ')[:28]
                page.insert_text((x0 + ci * colw + 4, y + 15), txt, fontname=bold if is_head else fontname, fontsize=8)
            y += rh
        draw_row(headers, True, 22)
        for r in rows:
            draw_row(rowvals(r), False, 24)
        y += 6

    title = _plain(form.get('name'))
    line(title, 13, True, True, 22)
    line('表号：' + _plain(form.get('formCode')) + '　地区/版本：' + _plain(state.get('region')) + ' / ' + _plain(state.get('packId')), 8.5, False, True, 18)
    for lab, val in kv:
        draw_kv(lab, val)
    for t in tables:
        draw_table(t)
    for p in paragraphs:
        line(p, 8.5, False, False, 15)
    for n in notes:
        line(n, 8.5, False, False, 15)
    if signs:
        y += 12
        names = [_plain(c.get('label')) for c in signs]
        for i in range(0, len(names), 2):
            pair = names[i:i + 2]
            line('　'.join(n + '：____________' for n in pair), 9, False, False, 22)
    # 页脚
    for pi, pg in enumerate(doc):
        pg.insert_text((40, 825), '依据官方公开标准表式重建 · GB/T 50328-2019 归档口径', fontname=fontname, fontsize=7.5, color=(0.4, 0.4, 0.4))
        pg.insert_text((520, 825), '第 %d / %d 页' % (pi + 1, len(doc)), fontname=fontname, fontsize=7.5, color=(0.4, 0.4, 0.4))
    data = doc.tobytes()
    doc.close()
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, 'wb') as f:
            f.write(data)
    return data


def render_docx(form, state, out_path=None):
    """导出可编辑 Word。VN3410 项目必须以 HAECO 统一母版另存为再填正文。"""
    kv, tables, notes, paragraphs, signs = _table_blocks(form)
    pname = _plain(state.get('projectName', ''))
    pf = state.get('projectFields', {}) or {}
    blob = (pname + str(pf.get('projectName', '')) + str(pf.get('projectLocation', ''))
            + str(pf.get('buildUnit', '')) + str(state.get('id', ''))).lower()
    is_vn3410 = ('vn3410' in blob) or ('haeco' in blob)
    if is_vn3410 and os.path.exists(HAECO_MASTER):
        d = Document(HAECO_MASTER)
        for p in list(d.paragraphs):
            if p.text.strip():
                p._element.getparent().remove(p._element)
        for tb in list(d.tables):
            tb._element.getparent().remove(tb._element)
    else:
        d = Document()
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.top_margin = sec.bottom_margin = Cm(1.8)
        sec.left_margin = sec.right_margin = Cm(1.8)
        normal = d.styles['Normal']
        normal.font.name = '宋体'
        normal.font.size = Pt(10.5)
    h = d.add_paragraph(_plain(form.get('name')))
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h.runs[0].bold = True
    h.runs[0].font.size = Pt(16)
    sub = d.add_paragraph('表号：' + _plain(form.get('formCode')) + '　地区/版本：' + _plain(state.get('region')) + ' / ' + _plain(state.get('packId')))
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if kv:
        t = d.add_table(rows=len(kv), cols=2)
        t.style = 'Table Grid'
        for i, (lab, val) in enumerate(kv):
            t.cell(i, 0).text = lab
            t.cell(i, 1).text = val
    for tb in tables:
        headers = tb.get('headers') or []
        rows = tb.get('rows') or []
        if not headers:
            continue
        p = d.add_paragraph(_plain(tb.get('label')))
        p.runs[0].bold = True
        t = d.add_table(rows=1 + len(rows), cols=len(headers))
        t.style = 'Table Grid'
        for ci, hd in enumerate(headers):
            t.cell(0, ci).text = _plain(hd)
        for ri, r in enumerate(rows, 1):
            vals = [_plain(r.get(k, '')) for k in ('name', 'spec', 'sample', 'record', 'result', 'value')][:len(headers)]
            for ci, val in enumerate(vals):
                t.cell(ri, ci).text = val
    for p in paragraphs + notes:
        d.add_paragraph(p)
    if signs:
        d.add_paragraph('　'.join(_plain(c.get('label')) + '：____________' for c in signs))
    buf = io.BytesIO()
    d.save(buf)
    data = buf.getvalue()
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, 'wb') as f:
            f.write(data)
    return data
