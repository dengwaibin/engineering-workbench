# -*- coding: utf-8 -*-
"""Word 方案预览与交互编辑：
- preview(path)：把 .docx 解析成有序内容块（标题/正文/表格/图片/图题），供前端渲染成可编辑页面；
  图片以 data URL 内嵌返回（流程图/组织机构图/横道图等）。
- apply_edits(path, payload)：按块号回写编辑结果（段落文本、块类型、表格单元格/行、段落新增/删除），
  保留原 Word 样式与版式，另存为新版本文件（默认不覆盖原件）。
"""
import os
import re
import base64
import copy
import datetime

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.table import Table
from docx.text.paragraph import Paragraph


def _collect(doc):
    """按文档正文顺序收集非空段落（含图片段）与表格；bid 与 preview/apply_edits 一致。"""
    items = []
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn('w:p'):
            p = Paragraph(child, doc)
            text = p.text or ''
            blips = [b.get(qn('r:embed')) for b in child.findall('.//' + qn('a:blip'))]
            if not text.strip() and not blips:
                continue
            items.append({'kind': 'p', 'obj': p, 'text': text, 'blips': blips,
                          'style': (p.style.name if p.style is not None else 'Normal')})
        elif child.tag == qn('w:tbl'):
            items.append({'kind': 't', 'obj': Table(child, doc), 'text': '', 'blips': [], 'style': 'Table'})
    return items


def _fmt_run(run, font='宋体', size=12, bold=False):
    run.font.name = font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    for a in ('w:eastAsia', 'w:ascii', 'w:hAnsi'):
        rFonts.set(qn(a), font)
    run.font.size = Pt(size)
    run.font.bold = bold


def _set_para_text(p, text, size=12):
    """替换段落文本并保首个 run 的字体格式。"""
    runs = list(p.runs)
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            el = r._element
            if el.getparent() is not None:
                el.getparent().remove(el)
    else:
        r = p.add_run(text)
        _fmt_run(r, '宋体', size, False)
        if size >= 12:
            p.paragraph_format.first_line_indent = Pt(24)
            p.paragraph_format.line_spacing = 1.5


def _set_cell_text(cell, text):
    ps = cell.paragraphs
    p0 = ps[0] if ps else cell.add_paragraph()
    for extra in ps[1:]:
        el = extra._element
        if el.getparent() is not None:
            el.getparent().remove(el)
    _set_para_text(p0, text, size=10.5)


def _style_by_name(doc, *names):
    """按名称在文档样式中查找（兼容中文 Word 的 Heading 1 / 标题 1）。"""
    want = {str(n).strip().lower() for n in names if n}
    for st in doc.styles:
        try:
            nm = (st.name or '').strip()
        except Exception:
            continue
        if nm.lower() in want:
            return st
    for st in doc.styles:
        try:
            nm = (st.name or '').strip()
        except Exception:
            continue
        if nm.lower().replace(' ', '') in {w.replace(' ', '') for w in want}:
            return st
    return None


def _apply_block_style(doc, p, typ):
    """把段落切换为指定块类型：p / h1 / h2 / h3 / caption。"""
    typ = str(typ or 'p').lower()
    if typ in ('h1', 'h2', 'h3'):
        idx = typ[1]
        st = _style_by_name(doc, 'Heading ' + idx, '标题 ' + idx, '标题' + idx)
        if st is not None:
            p.style = st
        try:
            p.paragraph_format.first_line_indent = Pt(0)
        except Exception:
            pass
    elif typ == 'caption':
        st = _style_by_name(doc, 'Caption', '题注')
        if st is not None:
            p.style = st
        else:
            p.style = _style_by_name(doc, 'Normal', '正文') or p.style
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.bold = True
    elif typ == 'p':
        st = _style_by_name(doc, 'Normal', '正文')
        if st is not None:
            p.style = st
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        try:
            p.paragraph_format.first_line_indent = Pt(24)
            p.paragraph_format.line_spacing = 1.5
        except Exception:
            pass
    return True


def preview(path):
    doc = Document(path)
    items = _collect(doc)
    out = []
    for i, it in enumerate(items):
        if it['kind'] == 't':
            t = it['obj']
            rows = [[c.text or '' for c in row.cells] for row in t.rows]
            out.append({'bid': i, 'type': 'table', 'rows': rows,
                        'nrows': len(rows), 'cols': len(rows[0]) if rows else 0})
            continue
        p = it['obj']
        style = it['style'] or 'Normal'
        text = it['text']
        if it['blips']:
            imgs = []
            for rid in it['blips']:
                part = doc.part.related_parts.get(rid)
                if part is not None:
                    ctype = getattr(part, 'content_type', '') or 'image/png'
                    imgs.append('data:%s;base64,%s' % (ctype, base64.b64encode(part.blob).decode('ascii')))
            out.append({'bid': i, 'type': 'image', 'images': imgs, 'text': ''})
            continue
        typ = 'p'
        m = re.match(r'Heading\s*(\d)', style, re.I)
        if m:
            typ = 'h' + m.group(1)
        elif style.lower().startswith('toc'):
            typ = 'toc'
        role = ''
        if re.match(r'^\s*(图|表)\s*\d', text) and len(text) <= 100:
            role = 'caption'
        align = ''
        try:
            align = str(p.alignment) if p.alignment is not None else ''
        except Exception:
            align = ''
        out.append({'bid': i, 'type': typ, 'style': style, 'text': text, 'role': role, 'align': align})
    title = next((x['text'] for x in out if x['type'] == 'h1'), os.path.basename(path))
    return {
        'ok': True, 'name': os.path.basename(path), 'title': title,
        'counts': {
            'blocks': len(out),
            'headings': sum(1 for x in out if x['type'].startswith('h')),
            'tables': sum(1 for x in out if x['type'] == 'table'),
            'images': sum(1 for x in out if x['type'] == 'image'),
            'paras': sum(1 for x in out if x['type'] in ('p', 'h1', 'h2', 'h3', 'h4')),
            'chars': sum(len(x.get('text') or '') for x in out) + sum(len(c) for x in out if x['type'] == 'table' for r in x['rows'] for c in r),
        },
        'blocks': out,
    }


def _insert_para_after(doc, target_el, text, kind='p'):
    kind = str(kind or 'p').lower()
    if kind in ('h1', 'h2', 'h3'):
        idx = kind[1]
        st = _style_by_name(doc, 'Heading ' + idx, '标题 ' + idx, '标题' + idx)
        np = doc.add_paragraph(text)
        if st is not None:
            np.style = st
        else:
            r = np.runs[0] if np.runs else np.add_run(text)
            _fmt_run(r, '黑体', 16 if kind == 'h1' else 14, True)
    elif kind == 'caption':
        np = doc.add_paragraph()
        r = np.add_run(text)
        _fmt_run(r, '宋体', 10.5, True)
        np.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        np = doc.add_paragraph()
        r = np.add_run(text)
        _fmt_run(r, '宋体', 12, False)
        np.paragraph_format.first_line_indent = Pt(24)
        np.paragraph_format.line_spacing = 1.5
    target_el.addnext(np._element)
    return np


def apply_edits(path, payload):
    payload = payload if isinstance(payload, dict) else {}
    doc = Document(path)
    items = _collect(doc)
    changed = {'paragraphs': 0, 'styled': 0, 'cells': 0, 'inserted': 0, 'deleted': 0,
               'rowsAdded': 0, 'rowsDeleted': 0, 'skipped': 0}

    def anchor_el(it):
        if it['kind'] == 'p':
            return it['obj']._element
        if it['kind'] == 't':
            return it['obj']._tbl
        return None

    # 1) 段落文本修改
    edits = payload.get('edits') or {}
    pairs = []
    if isinstance(edits, dict):
        pairs = [(k, v) for k, v in edits.items()]
    elif isinstance(edits, list):
        pairs = [(e.get('bid'), e.get('text')) for e in edits if isinstance(e, dict)]
    for k, v in pairs:
        try:
            bid = int(k)
        except Exception:
            changed['skipped'] += 1
            continue
        if bid < 0 or bid >= len(items) or items[bid]['kind'] != 'p' or items[bid]['blips']:
            changed['skipped'] += 1
            continue
        text = str(v if v is not None else '')
        p = items[bid]['obj']
        if (p.text or '') == text:
            continue
        _set_para_text(p, text, size=12)
        changed['paragraphs'] += 1

    # 1b) 段落块类型修改（正文/一级/二级/三级标题/图题）
    style_edits = payload.get('blockStyles') or {}
    if isinstance(style_edits, dict):
        style_pairs = list(style_edits.items())
    elif isinstance(style_edits, list):
        style_pairs = [(e.get('bid'), e.get('style')) for e in style_edits if isinstance(e, dict)]
    else:
        style_pairs = []
    for k, v in style_pairs:
        try:
            bid = int(k)
        except Exception:
            changed['skipped'] += 1
            continue
        if bid < 0 or bid >= len(items) or items[bid]['kind'] != 'p' or items[bid]['blips']:
            changed['skipped'] += 1
            continue
        typ = str(v or 'p').lower()
        if typ not in ('p', 'h1', 'h2', 'h3', 'caption'):
            changed['skipped'] += 1
            continue
        _apply_block_style(doc, items[bid]['obj'], typ)
        changed['styled'] += 1

    # 2) 表格单元格修改（先处理表尾增行，新增行的单元格也可在同一请求里写入）
    for op in payload.get('tableOps') or []:
        if not isinstance(op, dict) or str(op.get('op') or '') != 'addRow':
            continue
        try:
            bid = int(op.get('b'))
        except Exception:
            changed['skipped'] += 1
            continue
        if bid < 0 or bid >= len(items) or items[bid]['kind'] != 't':
            changed['skipped'] += 1
            continue
        tbl = items[bid]['obj']
        row = tbl.add_row()
        try:
            # 复制上一行单元格样式（对齐、底纹、边框）并保持文本为空
            if len(tbl.rows) >= 2:
                src = tbl.rows[len(tbl.rows) - 2]._tr
                dst = row._tr
                for si, di in zip(src.findall(qn('w:tc')), dst.findall(qn('w:tc'))):
                    siPr = si.find(qn('w:tcPr'))
                    if siPr is not None:
                        diPr = di.find(qn('w:tcPr'))
                        if diPr is not None:
                            di.remove(diPr)
                        di.insert(0, copy.deepcopy(siPr))
        except Exception:
            pass
        changed['rowsAdded'] += 1

    for te in payload.get('tableEdits') or []:
        if not isinstance(te, dict):
            continue
        try:
            bid = int(te.get('b'))
            r = int(te.get('r'))
            c = int(te.get('c'))
        except Exception:
            changed['skipped'] += 1
            continue
        if bid < 0 or bid >= len(items) or items[bid]['kind'] != 't':
            changed['skipped'] += 1
            continue
        tbl = items[bid]['obj']
        try:
            cell = tbl.rows[r].cells[c]
        except Exception:
            changed['skipped'] += 1
            continue
        text = str(te.get('text') if te.get('text') is not None else '')
        if (cell.text or '') == text:
            continue
        _set_cell_text(cell, text)
        changed['cells'] += 1

    # 2b) 表格行增删（从表尾增行 / 删除指定行）
    for op in payload.get('tableOps') or []:
        if not isinstance(op, dict):
            continue
        try:
            bid = int(op.get('b'))
        except Exception:
            changed['skipped'] += 1
            continue
        if bid < 0 or bid >= len(items) or items[bid]['kind'] != 't':
            changed['skipped'] += 1
            continue
        tbl = items[bid]['obj']
        opn = str(op.get('op') or '')
        if opn == 'addRow':
            # 已在单元格回写前统一处理
            continue
        if opn == 'delRow':
            try:
                r = int(op.get('r'))
            except Exception:
                changed['skipped'] += 1
                continue
            if len(tbl.rows) <= 1 or r < 0 or r >= len(tbl.rows):
                changed['skipped'] += 1
                continue
            tbl.rows[r]._tr.getparent().remove(tbl.rows[r]._tr)
            changed['rowsDeleted'] += 1
        else:
            changed['skipped'] += 1

    # 3) 新增段落（插在指定块之后；支持段落块与表格之后；同一锚点按提交顺序依次排在后面）
    last_anchor = {}
    for ins in payload.get('inserts') or []:
        if not isinstance(ins, dict):
            continue
        text = str(ins.get('text') or '').strip()
        if not text:
            continue
        try:
            after = int(ins.get('after'))
        except Exception:
            changed['skipped'] += 1
            continue
        if after < 0 or after >= len(items):
            changed['skipped'] += 1
            continue
        ael = last_anchor.get(after)
        if ael is None:
            ael = anchor_el(items[after])
        if ael is None:
            changed['skipped'] += 1
            continue
        np = _insert_para_after(doc, ael, text, ins.get('style') or 'p')
        last_anchor[after] = np._element
        changed['inserted'] += 1

    # 4) 删除段落（保留图片段与表格）
    for bid in payload.get('deletes') or []:
        try:
            b = int(bid)
        except Exception:
            changed['skipped'] += 1
            continue
        if b < 0 or b >= len(items) or items[b]['kind'] != 'p' or items[b]['blips']:
            changed['skipped'] += 1
            continue
        el = items[b]['obj']._element
        par = el.getparent()
        if par is not None:
            par.remove(el)
            changed['deleted'] += 1

    outdir = payload.get('out_dir') or os.path.dirname(os.path.abspath(path))
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(path))[0]
    if payload.get('overwrite'):
        out = path
    else:
        ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        out = os.path.join(outdir, base + '_edited_' + ts + '.docx')
        k = 2
        while os.path.isfile(out):
            out = os.path.join(outdir, base + '_edited_' + ts + '_%d.docx' % k)
            k += 1
    doc.save(out)
    total = (changed['paragraphs'] + changed['styled'] + changed['cells'] + changed['inserted'] +
             changed['deleted'] + changed['rowsAdded'] + changed['rowsDeleted'])
    changed['total'] = total
    return {'ok': True, 'file': out, 'name': os.path.basename(out), 'bytes': os.path.getsize(out),
            'changed': changed, 'changedCount': total,
            'note': '已保存为新版本 Word（保留原样式与版式）' if total else '未检测到修改，已另存副本'}


if __name__ == '__main__':
    import sys, json
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        print(json.dumps(preview(sys.argv[2]), ensure_ascii=False)[:2000])
    else:
        print('usage: plan_preview.py preview <docx>')
