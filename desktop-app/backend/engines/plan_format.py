# -*- coding: utf-8 -*-
"""方案版式规范落地：按 plan-data/版式规范.json 处理 封面 / 修订记录 / 目录 / 第一章编制依据。

供 plan_compile.py 调用：
  fmt = load_spec()
  format_cover(doc, fmt, info)                 # 封面原位改（不改母版版式骨架）
  build_chapter1(doc, fmt, info)               # 若勾选第一章：在第一章标题后写 1.1 说明 + 1.2 依据表
  front_matter(doc, fmt, info, chapter_titles) # 第一个 Heading 1 前插 修订记录页 + 目录页
原则：不重建整篇；不编造工程数据；未填项写“待项目提供”，不写占位符。
"""
import os, re, json
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC_PATH = os.path.join(HERE, 'plan-data', '版式规范.json')


def load_spec():
    with open(SPEC_PATH, encoding='utf-8') as f:
        return json.load(f)


def _set_run(run, font=None, pt=None, bold=None):
    if font:
        run.font.name = font
        rPr = run._element.get_or_add_rPr()
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = OxmlElement('w:rFonts')
            rPr.append(rFonts)
        for a in ('w:eastAsia', 'w:ascii', 'w:hAnsi'):
            rFonts.set(qn(a), font)
    if pt:
        run.font.size = Pt(pt)
    if bold is not None:
        run.font.bold = bold


def _clear_runs(p):
    for r in list(p.runs):
        r._element.getparent().remove(r._element)


def _write_para(p, text, font=None, pt=None, bold=None, align=None):
    _clear_runs(p)
    if align is not None:
        p.alignment = align
    run = p.add_run(text)
    _set_run(run, font, pt, bold)
    return p


def _cell_text(cell, text, font='仿宋', pt=9, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = align
    r = p.add_run(str(text))
    _set_run(r, font, pt, bold)


def _shade(cell, fill='D9E2F3'):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)


def _new_para_before(doc, ref_el, text='', style=None, font=None, pt=None, bold=None, align=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    ref_el.addprevious(p._element)
    if text:
        _write_para(p, text, font, pt, bold, align)
    return p


def _page_break_before(doc, ref_el):
    """在 ref_el 前插入分页段；若前一个兄弟已是分页段则复用，不再叠加（防空白页）。"""
    prev = ref_el.getprevious()
    if prev is not None and prev.tag == qn('w:p'):
        for br in prev.iter(qn('w:br')):
            if br.get(qn('w:type')) == 'page':
                return prev
    p = _new_para_before(doc, ref_el, '', font='宋体', pt=12)
    p.add_run().add_break(WD_BREAK.PAGE)
    return p


def _insert_before_break(doc, anchor):
    """把新段落插在 anchor 前的分页段之前（用于放回落款到封面页内，而不是落到新页）。"""
    prev = anchor.getprevious()
    if prev is not None and prev.tag == qn('w:p'):
        for br in prev.iter(qn('w:br')):
            if br.get(qn('w:type')) == 'page':
                return prev
    return anchor


# ---------------------------------------------------------------- 封面
def format_cover(doc, spec, info):
    """封面原位改：工程名(宋体26)/方案名(黑体24-36)/副题/编制栏(仿宋14)/落款(隶书22)。返回已改项。"""
    rev = []
    paras = doc.paragraphs[:40]
    idx_title = None
    for i, p in enumerate(paras):
        t = p.text.strip()
        if not t:
            continue
        if any(k in t for k in ('专项施工方案', '施工组织设计', '安全专项', '专项方案')):
            idx_title = i
            break
    idx_proj = None
    if idx_title is not None:
        for j in range(idx_title - 1, -1, -1):
            if paras[j].text.strip():
                idx_proj = j
                break
    project = str(info.get('project') or '').strip()
    title = str(info.get('title') or '').strip()
    ptype = str(info.get('ptype') or '').strip()
    if not title and ptype and idx_title is not None:
        # 未单独填“方案名称”时，用“工程类型 + 母版方案类别”拼出完整方案名，避免只剩“装饰装修工程”丢掉“专项施工方案”
        orig = paras[idx_title].text.strip()
        suffix = '专项施工方案' if '专项' in orig else ('施工组织设计' if '施工组织设计' in orig else '')
        title = ptype if (not suffix or ptype.endswith(suffix)) else (ptype + suffix)
    if idx_proj is not None:
        if project:
            _write_para(paras[idx_proj], project, '宋体', 26, True, WD_ALIGN_PARAGRAPH.CENTER)
            rev.append('工程名=' + project)
        else:
            # 未填工程名称时不保留母版空壳“工程”，按“未提供不编造”统一标注待项目提供
            _write_para(paras[idx_proj], '待项目提供（工程名称）', '宋体', 26, True, WD_ALIGN_PARAGRAPH.CENTER)
            rev.append('工程名=待项目提供')
    if idx_title is not None and title:
        _write_para(paras[idx_title], title, '黑体', 24, True, WD_ALIGN_PARAGRAPH.CENTER)
        rev.append('方案名=' + title)
    if idx_title is not None and idx_title + 1 < len(paras):
        sub = str(info.get('subtitle') or '').strip()
        has_sub = idx_title + 1 < len(paras) and ('按照地方要求执行' in paras[idx_title + 1].text)
        tgt = paras[idx_title + 1]
        if sub:
            _write_para(tgt, sub, '仿宋', 14, True, WD_ALIGN_PARAGRAPH.CENTER)
            rev.append('副题=' + sub)
        elif has_sub:
            # 母版默认的红字说明句（“地方对AB类…按照地方要求执行”）不属正文，清空并收回一行
            _write_para(tgt, '', '仿宋', 14, False, WD_ALIGN_PARAGRAPH.CENTER)
            rev.append('副题（模板说明句）已清空')
    mapping = [
        ('编制单位', info.get('unit'), '编制单位'), ('编制人', info.get('author'), '编 制 人'),
        ('审核人', info.get('reviewer'), '审 核 人'), ('审批人', info.get('approver'), '审 批 人'),
        ('日期', info.get('date'), '日    期'),
    ]
    for p in paras:
        key_txt = p.text.strip().replace(' ', '')
        for key, val, label in mapping:
            if key_txt.startswith(key) and val:
                _write_para(p, label + '：' + str(val), '仿宋', 14, True, WD_ALIGN_PARAGRAPH.LEFT)
                rev.append(key + '=' + str(val))
                break
    org = str(info.get('org') or '').strip()
    if org:
        done = False
        for p in paras:
            is_li = False
            for r in p.runs:
                rPr = r._element.rPr
                if rPr is None:
                    continue
                f = rPr.find(qn('w:rFonts'))
                if f is not None and f.get(qn('w:eastAsia')) == '隶书':
                    is_li = True
                    break
            if is_li:
                _write_para(p, org, '隶书', 22, False, WD_ALIGN_PARAGRAPH.CENTER)
                rev.append('落款=' + org)
                done = True
                break
        if not done:
            # 母版封面无落款段（如 2021 版 A 类模板）：在封面末尾（目录 SDT / 第一章标题之前）补隶书 22pt 落款
            anchor = find_toc_el(doc)
            if anchor is None:
                for p in doc.paragraphs:
                    if p.style.name.startswith('Heading 1') and p.text.strip():
                        anchor = p._element
                        break
            if anchor is not None:
                p = doc.add_paragraph()
                _insert_before_break(doc, anchor).addprevious(p._element)
                _write_para(p, org, '隶书', 22, False, WD_ALIGN_PARAGRAPH.CENTER)
                rev.append('落款(新增)=' + org)
    try:
        tidy_cover(doc)
    except Exception:
        pass
    return rev


def tidy_cover(doc):
    """封面收边：空白段行距收为 14pt 固定、文本段 space_before/after 归零，确保封面单页（母版原为两页留白）。"""
    body = doc.element.body
    covered = 0
    for el in list(body):
        tag = el.tag.split('}')[1]
        if tag == 'sdt':
            break
        if tag == 'p':
            txt = ''.join(x.text or '' for x in el.iter(qn('w:t'))).strip()
            pPr = el.find(qn('w:pPr'))
            if pPr is None:
                pPr = OxmlElement('w:pPr')
                el.insert(0, pPr)
            sp = pPr.find(qn('w:spacing'))
            if sp is None:
                sp = OxmlElement('w:spacing')
                pPr.append(sp)
            sp.set(qn('w:before'), '0')
            sp.set(qn('w:after'), '0')
            if not txt:
                sp.set(qn('w:line'), '240')
                sp.set(qn('w:lineRule'), 'exact')
            covered += 1
        elif tag in ('tbl',):
            covered += 1
    return covered


# ---------------------------------------------------------------- 修订记录
def build_revision(doc, spec, info, ref_el):
    """在 ref_el 前插入修订记录（表A 表头块 + 表B 修订明细），返回行数。"""
    rv = spec.get('revision', {})
    rows = info.get('revisions') or []
    rows = [r for r in rows if isinstance(r, (list, tuple)) and len(r) >= 4]
    # 不回落母版样例修订记录（样例里的人名/日期/专家意见属于别的工程，不能写进用户方案）
    if not rows:
        rows = [['1.0', str(info.get('date') or '待项目提供'), '初稿', str(info.get('author') or '待项目提供')]]

    tA = doc.add_table(rows=0, cols=4)
    tA.style = 'Table Grid'
    tA.alignment = WD_TABLE_ALIGNMENT.CENTER

    def row4(a, b, c='', d=''):
        cells = tA.add_row().cells
        vals = [a, b, c, d]
        for i, v in enumerate(vals):
            _cell_text(cells[i], v, '仿宋', 9, i in (0, 2),
                       WD_ALIGN_PARAGRAPH.CENTER if i in (0, 2) else WD_ALIGN_PARAGRAPH.LEFT)
            if i in (0, 2):
                _shade(cells[i])
        return cells

    def row_wide(a, b):
        cells = row4(a, b)
        m = cells[1].merge(cells[3])
        _cell_text(m, b, '仿宋', 9, False, WD_ALIGN_PARAGRAPH.LEFT)
        return cells

    r0 = tA.add_row().cells
    _cell_text(r0[0], str(rv.get('title') or '施工组织设计（施工方案）修订记录'), '仿宋', 14, False, WD_ALIGN_PARAGRAPH.LEFT)
    r0[0].merge(r0[2])
    _cell_text(r0[3], '表格编号：' + str(info.get('revNo') or '待项目提供'), '仿宋', 10, False, WD_ALIGN_PARAGRAPH.CENTER)
    scheme_name = str(info.get('title') or '').strip()
    if not scheme_name:
        _proj = str(info.get('project') or '').strip()
        _ptype = str(info.get('ptype') or '').strip()
        scheme_name = (_proj + ('' if (not _ptype or _ptype in _proj) else ' ' + _ptype)).strip() or '待项目提供'
    row_wide('方案名称', scheme_name)
    cur_ver = str(info.get('version') or (rows[-1][0] if rows else '1.0'))
    row4('文件编号', str(info.get('fileNo') or '待项目提供'), '现行版本', cur_ver)
    row_wide('编制人员', str(info.get('author') or '待项目提供'))
    row_wide('审批人员', str(info.get('approver') or '待项目提供'))
    tA._element.getparent().remove(tA._element)
    ref_el.addprevious(tA._element)

    tB = doc.add_table(rows=0, cols=4)
    tB.style = 'Table Grid'
    tB.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = tB.add_row().cells
    cols = rv.get('columns') or ['版本', '日期', '版本描述', '修订人']
    for i, c in enumerate(cols):
        _cell_text(hdr[i], c, '仿宋', 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
        _shade(hdr[i])
    for r in rows:
        cs = tB.add_row().cells
        for i in range(4):
            v = r[i] if i < len(r) else ''
            _cell_text(cs[i], str(v), '仿宋', 9, False,
                       WD_ALIGN_PARAGRAPH.CENTER if i != 2 else WD_ALIGN_PARAGRAPH.LEFT)
    widths = [Cm(1.6), Cm(3.0), Cm(10.0), Cm(2.4)]
    for row in tB.rows:
        for i, w in enumerate(widths):
            if i < len(row.cells):
                row.cells[i].width = w
    tB._element.getparent().remove(tB._element)
    ref_el.addprevious(tB._element)
    return len(rows)


# ---------------------------------------------------------------- 目录
def build_toc(doc, spec, titles, ref_el):
    """在 ref_el 前插入 目录页（静态条目 + 提示在 Word 中更新域刷新页码）。返回条目数。"""
    toc = spec.get('toc', {})
    _new_para_before(doc, ref_el, '目  录', font='黑体', pt=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    n = 0
    for t in titles:
        try:
            p = doc.add_paragraph(style='TOC 1')
        except Exception:
            p = doc.add_paragraph()
        ref_el.addprevious(p._element)
        _clear_runs(p)
        r = p.add_run(t)
        _set_run(r, '宋体', 12, True)
        n += 1
    _new_para_before(doc, ref_el, '（目录页码以 Word 自动域为准：全选按 F9 更新目录后输出）', '仿宋', 10.5, False, WD_ALIGN_PARAGRAPH.RIGHT)
    return n


# ---------------------------------------------------------------- 第一章编制依据
def build_chapter1(doc, spec, info):
    """在已写好的第一章标题后补充：1.1 编制说明 + 1.2 表1.2-1 编制依据一览表。
    需传入 first_h1_el（文档中第一个 Heading 1 的 XML 元素）；直接调用时用 chapter1_insert。"""
    raise NotImplementedError('use chapter1_insert(doc, spec, info, first_h1_el, end_el_list)')


def _basis_rows(info, spec):
    rows = info.get('basisRows')
    if isinstance(rows, list) and rows:
        out = []
        for r in rows:
            if isinstance(r, (list, tuple)) and len(r) >= 4:
                out.append([str(x) for x in r[:4]])
            elif isinstance(r, dict):
                out.append([str(r.get('no', '')), str(r.get('category', '')), str(r.get('name', '')), str(r.get('code', ''))])
        if out:
            return out, 'user'
    out = [[str(x) for x in row] for row in spec.get('chapter1', {}).get('table', {}).get('rows_example', []) if len(row) >= 4]
    return out, 'spec-example'


def chapter1_insert(doc, spec, info, start_el, stop_el, source_rows=None, library=None, knowledge=None):
    """在 start_el（第一章标题）之后、stop_el（第二章标题/文末）之前插入 1.1/1.2（+1.3 方案库与知识库应用）。
    返回 {rows, source, sourceRows}。"""
    c1 = spec.get('chapter1', {})
    subs = c1.get('subsections') or []
    # 1.1
    cur = start_el

    # 重建顺序：先建好元素再按链插入
    els = []
    h11 = doc.add_paragraph('1.1  编制说明', style='Heading 2')
    els.append(h11._element)
    txt11 = str(info.get('basisNote') or (
        '本方案依据工程施工合同、经审查合格的施工图纸、现行国家及行业规范、中建八局管理标准及现场实际条件编制，'
        '适用于本工程施工范围内的装饰装修、机电安装及相关配套工程；具体工程范围及分部分项工程划分详见第2章。'))
    p = doc.add_paragraph(); r = p.add_run(txt11); _set_run(r, '宋体', 12, False); p.paragraph_format.first_line_indent = Pt(24)
    els.append(p._element)
    h12 = doc.add_paragraph('1.2  编制依据一览表', style='Heading 2')
    els.append(h12._element)
    cap = doc.add_paragraph(); rc = cap.add_run('表1.2-1  编制依据一览表'); _set_run(rc, '宋体', 10.5, True); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    els.append(cap._element)
    for e in els:
        if e.getparent() is not None:
            e.getparent().remove(e)
        cur.addnext(e)
        cur = e
    # 表
    rows, src = _basis_rows(info, spec)
    tbl = doc.add_table(rows=0, cols=4)
    tbl.style = 'Table Grid'
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = tbl.add_row().cells
    for i, c in enumerate(c1.get('table', {}).get('columns') or ['序号', '类  别', '文件名称', '编  号']):
        _cell_text(hdr[i], c, '宋体', 10.5, True, WD_ALIGN_PARAGRAPH.CENTER)
        _shade(hdr[i])
    try:
        trPr0 = tbl.rows[0]._tr.get_or_add_trPr()
        th0 = OxmlElement('w:tblHeader'); th0.set(qn('w:val'), 'true'); trPr0.append(th0)
        for rr in tbl.rows:
            cs0 = OxmlElement('w:cantSplit'); cs0.set(qn('w:val'), 'true'); rr._tr.get_or_add_trPr().append(cs0)
    except Exception:
        pass
    for r in rows:
        cs = tbl.add_row().cells
        for i in range(4):
            v = r[i] if i < len(r) else ''
            _cell_text(cs[i], v, '宋体', 10.5, False,
                       WD_ALIGN_PARAGRAPH.CENTER if i in (0, 3) else WD_ALIGN_PARAGRAPH.LEFT)
    widths = [Cm(1.2), Cm(3.4), Cm(9.6), Cm(3.2)]
    for row in tbl.rows:
        for i, w in enumerate(widths):
            if i < len(row.cells):
                row.cells[i].width = w
    # 类别纵向合并（相邻同类别且后续行为空类别）
    cat_cells = [tbl.rows[i].cells[1] for i in range(1, len(tbl.rows))]
    i = 0
    while i < len(cat_cells):
        j = i + 1
        cur_cat = rows[i][1] if i < len(rows) else ''
        while j < len(rows) and not str(rows[j][1]).strip():
            j += 1
        if j - 1 > i and cur_cat:
            a = cat_cells[i].merge(cat_cells[j - 1])
            _cell_text(a, cur_cat, '宋体', 10.5, False, WD_ALIGN_PARAGRAPH.CENTER)
        i = j
    tbl._element.getparent().remove(tbl._element)
    cur.addnext(tbl._element)
    cur = tbl._element
    # 方案库/知识库仅在后台作为内部参考，不写入方案正文
    return {'rows': len(rows), 'source': src, 'sourceRows': len(source_rows or [])}


# ---------------------------------------------------------------- 第二章工程概况
def _pick(info, *keys):
    for k in keys:
        v = info.get(k)
        if v is not None and str(v).strip():
            return str(v).strip()
    return '待项目提供'


def _ch2_21_rows(info, spec):
    """表2.1-1 工程建设概况一览表：从 info 取值，未给项写“待项目提供”（不编造）。"""
    project = _pick(info, 'project')
    ptype = _pick(info, 'ptype')
    title = _pick(info, 'title')
    location = _pick(info, 'location')
    unit = _pick(info, 'unit')
    scope = _pick(info, 'scope')
    baseline = _pick(info, 'baseline')
    rows = [
        ['工程名称', project, '工程性质', ptype],
        ['建设规模', '待项目提供（见施工图/合同）', '工程地址', location],
        ['总占地面积', '待项目提供', '总建筑面积', '待项目提供'],
        ['建设单位', '待项目提供', '项目承包范围', scope],
        ['设计单位', '待项目提供', '主要分包工程', '待项目提供'],
        ['勘察单位', '待项目提供', '监理单位', '待项目提供'],
        ['总承包单位', unit, '分包单位', '待项目提供'],
        ['质量目标', '待项目提供（验收合格）', '工期目标', baseline if baseline != '待项目提供' else '待项目提供'],
        ['安全目标', '待项目提供（杜绝重伤及以上事故）', '科技目标', '待项目提供'],
        ['工程主要功能或用途', title if title != '待项目提供' else project, '', ''],
    ]
    return rows


def _ch2_22_rows(info):
    """表2.2-1 危大工程概况表：来自 info.hazards；空则一行提示待判定。"""
    hz = info.get('hazards') or []
    rows = []
    for i, h in enumerate(hz, 1):
        rows.append([str(i), str(h.get('name') or '待判定'), str(h.get('location') or '待项目提供'),
                     str(h.get('params') or '待项目提供（量化参数）'), str(h.get('needExpert') or '待判定'),
                     str(h.get('owner') or '待项目提供')])
    if not rows:
        rows.append(['1', '待项目提供：危大工程名称', '待项目提供', '待项目提供（开挖深度/搭设高度/跨度/荷载）', '待判定', '待项目提供'])
    return rows


def _ch2_23_rows(info):
    """表2.3-1 工程及周边环境情况（4 列表：项目｜内容｜项目｜内容，紧凑版）。"""
    loc = _pick(info, 'location')
    return [
        ['施工区域环境', loc, '地下管线', '待项目提供'],
        ['地上管线', '待项目提供', '相邻建（构）筑物', '待项目提供'],
        ['气温', '待项目提供（最高/最低及期限）', '降雨/风力', '待项目提供（雨季/大风期）'],
        ['施工条件', '材料堆场、临水临电条件：待项目提供', '可利用道路', '待项目提供'],
    ]


def _ch2_24_rows(info, spec):
    req = spec.get('chapter2', {}).get('tables', {}).get('table2.4-1', {}).get('rows_example') or []
    rows = []
    for r in req:
        if len(r) >= 3:
            rows.append([str(r[0]), str(r[1]), str(r[2])])
    return rows


def _ch2_25_rows(info, spec):
    """表2.5-1 风险辨识/分级/管控：优先取 info.risks；未提供时给通用风险类别（不引用母版样例工程的基坑风险）。"""
    src = info.get('risks') if isinstance(info, dict) else None
    rows = []
    if isinstance(src, list) and src and all(isinstance(r, (list, tuple)) for r in src):
        for i, r in enumerate(src, 1):
            vals = [str(x) for x in r]
            rows.append([str(i)] + vals[:4])
        return rows
    generic = [
        ['高处坠落', '临边、洞口、攀登及悬空作业防护缺失或失效', '待评估', '设置标准化防护栏杆及水平生命线；作业人员系挂安全带；临边洞口作业前验收挂牌'],
        ['物体打击', '交叉作业、材料机具传递或堆放不当', '待评估', '设置隔离防护棚；禁止上下同时垂直作业；工具袋收纳、材料限高堆放'],
        ['触电', '临时用电线路破损、漏保失效、非电工接线', '待评估', '执行TN-S三级配电两级保护；定期检测接地电阻与漏电保护器；持证电工维护'],
        ['机械伤害', '机具无防护罩、违章操作或检修未断电', '待评估', '机具防护装置齐全有效；专机专人持证操作；检修执行断电挂牌上锁'],
        ['火灾', '动火作业未审批、易燃材料堆放、临时用电超负荷', '待评估', '动火作业审批及看火人制度；灭火器材按区配置；易燃易爆物品分类专库存放'],
        ['坍塌', '支模架、脚手架、堆载或局部结构受力超限', '待评估', '按专项方案搭设并验收；控制堆载；关键受力工序实施变形监测'],
    ]
    for i, r in enumerate(generic, 1):
        rows.append([str(i)] + r)
    return rows


def chapter2_blocks(spec, info):
    """生成第二章（2.1~2.5）内容块序列：('h2',text) ('p',text) ('caption',text) ('table',cols,widths_cm,rows)。"""
    c2 = spec.get('chapter2', {})
    subs = {s.get('no'): s for s in (c2.get('subsections') or [])}
    info = info or {}
    blocks = []
    # 2.1 工程建设概况
    blocks.append(('h2', '2.1  工程建设概况'))
    blocks.append(('p', '本工程的建设概况见表2.1-1。'))
    blocks.append(('caption', '表2.1-1  工程建设概况一览表'))
    blocks.append(('table', ['工程名称', '内容', '项目', '内容'], [3.6, 6.0, 3.6, 3.2], _ch2_21_rows(info, spec)))
    # 2.2 危大工程概况和特点
    blocks.append(('h2', '2.2  危大工程概况和特点'))
    blocks.append(('p', '本方案涉及的危大工程概况及关键参数见表2.2-1。危大参数逐项对照住建部令第37号及建办质〔2018〕31号附件一/附件二阈值：开挖深度≥5m、搭设高度≥8m、搭设跨度≥18m、施工总荷载≥15kN/m²、集中线荷载≥20kN/m、单件起吊重量≥100kN；按“是否属危大→是否超过一定规模→是否需专家论证”三步闭合判定。'))
    blocks.append(('caption', '表2.2-1  危大工程概况表'))
    blocks.append(('table', ['序号', '危大工程名称', '部位/区域', '规模/关键参数', '是否需专家论证', '责任人'], [1.0, 3.0, 2.6, 4.6, 2.2, 1.8], _ch2_22_rows(info)))
    # 2.3 施工平面布置
    blocks.append(('h2', '2.3  施工平面布置'))
    blocks.append(('p', '本方案施工平面布置及周边环境条件见表2.3-1，施工平面布置图见图2.3-1。'))
    blocks.append(('caption', '表2.3-1  工程及周边环境情况'))
    blocks.append(('table', ['项目', '内容', '项目', '内容'], [3.2, 4.8, 3.4, 5.0], _ch2_23_rows(info)))
    # 2.4 施工要求
    blocks.append(('h2', '2.4  施工要求'))
    blocks.append(('p', '根据合同文本及图纸要求，本工程施工要求见表2.4-1。'))
    blocks.append(('caption', '表2.4-1  项目施工要求'))
    blocks.append(('table', ['序号', '项目', '目标'], [1.2, 3.0, 12.2], _ch2_24_rows(info, spec)))
    # 2.5 技术保证条件
    blocks.append(('h2', '2.5  技术保证条件'))
    blocks.append(('p', '本方案涉及范围内的施工条件：工程地质、水文地质、气候特征及现场临时设施条件以地勘报告与现场踏勘为准；主要风险辨识、分级及管控措施见表2.5-1。'))
    blocks.append(('caption', '表2.5-1  风险辨识、风险分级及风险管控措施'))
    blocks.append(('table', ['序号', '风险类别', '风险辨识', '风险分级', '风险管控措施'], [1.0, 2.2, 4.0, 1.6, 7.4], _ch2_25_rows(info, spec)))
    return blocks


def chapter2_insert(doc, spec, info, start_el, stop_el):
    """在第二章标题（start_el）之后插入 2.1~2.5 节与对应表格。返回 {sections, tables, rows}。"""
    cur = start_el

    def put_el(el):
        nonlocal cur
        if el.getparent() is not None:
            el.getparent().remove(el)
        cur.addnext(el)
        cur = el

    report = {'sections': [], 'tables': 0, 'rows': 0}
    for blk in chapter2_blocks(spec, info):
        kind = blk[0]
        if kind == 'h2':
            p = doc.add_paragraph(blk[1], style='Heading 2')
            put_el(p._element)
            report['sections'].append(blk[1])
        elif kind == 'p':
            p = doc.add_paragraph()
            r = p.add_run(blk[1])
            _set_run(r, '宋体', 12, False)
            p.paragraph_format.first_line_indent = Pt(24)
            p.paragraph_format.line_spacing = 1.5
            put_el(p._element)
        elif kind == 'caption':
            p = doc.add_paragraph()
            r = p.add_run(blk[1])
            _set_run(r, '宋体', 10.5, True)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            put_el(p._element)
        elif kind == 'image':
            path = blk[1]
            width_cm = float(blk[2]) if len(blk) > 2 else 15.2
            if path and os.path.isfile(path):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(2)
                run = p.add_run()
                run.add_picture(path, width=Cm(width_cm))
                put_el(p._element)
                report['figures'] = report.get('figures', 0) + 1
        elif kind == 'table':
            _, hdr, widths, rows = blk
            tbl = doc.add_table(rows=0, cols=len(hdr))
            tbl.style = 'Table Grid'
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            hc = tbl.add_row().cells
            for i, c in enumerate(hdr):
                _cell_text(hc[i], c, '宋体', 10.5, True, WD_ALIGN_PARAGRAPH.CENTER)
                _shade(hc[i])
            for row in rows:
                cs = tbl.add_row().cells
                for i in range(len(hdr)):
                    v = row[i] if i < len(row) else ''
                    half = (i == 0 or i == 2) and len(hdr) == 4
                    align = WD_ALIGN_PARAGRAPH.CENTER if (half or i == 0) else WD_ALIGN_PARAGRAPH.LEFT
                    _cell_text(cs[i], v, '宋体', 10.5, False, align)
            # 列宽：逐列设置 + 每单元格 tblW（python-docx 只设列宽在固定布局下不生效）
            for i, w in enumerate(widths):
                if i < len(tbl.columns):
                    tbl.columns[i].width = Cm(w)
            for row in tbl.rows:
                for i, w in enumerate(widths):
                    if i < len(row.cells):
                        row.cells[i].width = Cm(w)
            # 表头行跨页重复 + 行禁止跨页断开 + 固定列宽（autofit 关）
            try:
                from docx.oxml.ns import qn as _qn
                # tblW = 各列宽度之和（dxa），否则 Word 按 auto 布局均分列宽
                tblPr = tbl._tbl.tblPr
                for oldw in tblPr.findall(_qn('w:tblW')):
                    tblPr.remove(oldw)
                tw = OxmlElement('w:tblW'); tw.set(_qn('w:w'), str(int(sum(widths) * 567))); tw.set(_qn('w:type'), 'dxa'); tblPr.append(tw)
                for ri, row in enumerate(tbl.rows):
                    trPr = row._tr.get_or_add_trPr()
                    if ri == 0:
                        th = OxmlElement('w:tblHeader'); th.set(_qn('w:val'), 'true'); trPr.append(th)
                    cs_ = OxmlElement('w:cantSplit'); cs_.set(_qn('w:val'), 'true'); trPr.append(cs_)
                    for c in row.cells:
                        c.vertical_alignment = 1  # CENTER
                lay = OxmlElement('w:tblLayout'); lay.set(_qn('w:type'), 'fixed'); tblPr.append(lay)
            except Exception:
                pass
            put_el(tbl._element)
            report['tables'] += 1
            report['rows'] += len(rows)
    return report


def _tw2cm(twips):
    """twips → cm（1cm = 567 twips），保留两位。"""
    return [round(float(t) / 567.0, 2) for t in twips]


def _emit_blocks(doc, blocks, start_el, report=None):
    """把块序列按序插到 start_el 之后。块：('h2',t)/('h3',t)/('p',t)/('bullet',t)/('caption',t)/('table',cols,widths_cm,rows,align_center idx)。"""
    cur = start_el

    def put_el(el):
        nonlocal cur
        if el.getparent() is not None:
            el.getparent().remove(el)
        cur.addnext(el)
        cur = el

    if report is None:
        report = {'sections': [], 'tables': 0, 'rows': 0}
    for blk in blocks:
        kind = blk[0]
        if kind in ('h2', 'h3'):
            p = doc.add_paragraph(blk[1], style='Heading 2' if kind == 'h2' else 'Heading 3')
            put_el(p._element)
            if kind == 'h2':
                report['sections'].append(blk[1])
            else:
                report.setdefault('subsections', []).append(blk[1])
        elif kind in ('p', 'bullet'):
            p = doc.add_paragraph()
            r = p.add_run(blk[1])
            _set_run(r, '宋体', 12, False)
            p.paragraph_format.first_line_indent = Pt(24)
            p.paragraph_format.line_spacing = 1.5
            put_el(p._element)
        elif kind == 'caption':
            p = doc.add_paragraph()
            r = p.add_run(blk[1])
            _set_run(r, '宋体', 10.5, True)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            put_el(p._element)
        elif kind == 'image':
            path = blk[1]
            width_cm = float(blk[2]) if len(blk) > 2 else 15.2
            if path and os.path.isfile(path):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(2)
                run = p.add_run()
                run.add_picture(path, width=Cm(width_cm))
                put_el(p._element)
                report['figures'] = report.get('figures', 0) + 1
        elif kind == 'formula_text':
            # 计算书验算过程单行公式（handcalcs 渲染的“符号公式 → 数值代入 → 结果”）
            p = doc.add_paragraph()
            r = p.add_run(blk[1])
            _set_run(r, '宋体', 10.5, False)
            p.paragraph_format.left_indent = Cm(1.2)
            p.paragraph_format.line_spacing = 1.4
            p.paragraph_format.space_after = Pt(0)
            put_el(p._element)
        elif kind == 'table':
            hdr, widths, rows = blk[1], blk[2], blk[3]
            center_idx = blk[4] if len(blk) > 4 else [0]
            tbl = doc.add_table(rows=0, cols=len(hdr))
            tbl.style = 'Table Grid'
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            hc = tbl.add_row().cells
            for i, c in enumerate(hdr):
                _cell_text(hc[i], c, '宋体', 10.5, True, WD_ALIGN_PARAGRAPH.CENTER)
                _shade(hc[i])
            for row in rows:
                cs = tbl.add_row().cells
                for i in range(len(hdr)):
                    v = row[i] if i < len(row) else ''
                    align = WD_ALIGN_PARAGRAPH.CENTER if i in center_idx else WD_ALIGN_PARAGRAPH.LEFT
                    _cell_text(cs[i], v, '宋体', 10.5, False, align)
            for i, w in enumerate(widths):
                if i < len(tbl.columns):
                    tbl.columns[i].width = Cm(w)
            for row in tbl.rows:
                for i, w in enumerate(widths):
                    if i < len(row.cells):
                        row.cells[i].width = Cm(w)
            try:
                tblPr = tbl._tbl.tblPr
                for oldw in tblPr.findall(qn('w:tblW')):
                    tblPr.remove(oldw)
                tw = OxmlElement('w:tblW'); tw.set(qn('w:w'), str(int(sum(widths) * 567))); tw.set(qn('w:type'), 'dxa'); tblPr.append(tw)
                for ri, row in enumerate(tbl.rows):
                    trPr = row._tr.get_or_add_trPr()
                    if ri == 0:
                        th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th)
                    cs_ = OxmlElement('w:cantSplit'); cs_.set(qn('w:val'), 'true'); trPr.append(cs_)
                    for c in row.cells:
                        c.vertical_alignment = 1
                lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tblPr.append(lay)
            except Exception:
                pass
            put_el(tbl._element)
            report['tables'] += 1
            report['rows'] += len(rows)
    return report


# ---------------------------------------------------------------- 第三章施工安排（施工部署）
# 母版样例行里夹带的是别的工程（水闸/围堰项目）的数据：日期、工期、资质等级、机械材料名称等。
# 用户未提供数据时一律输出“待项目提供”骨架行，绝不把样例值写进用户方案。
_SAMPLE_DATE = re.compile(r'20\d{2}\s*[.\-/年]\s*\d{1,2}(?:\s*[.\-/月]\s*\d{1,2}\s*日?)?\s*(?:\s*[-~/]\s*20\d{2}\s*[.\-/年]\s*\d{1,2}\s*[月.]?)?')
_SAMPLE_DURATION = re.compile(r'^\s*\d+(?:\.\d+)?\s*(?:个月|日历天|天|工日|年)\s*$')
_SAMPLE_GRADE = re.compile(r'^(?:特级|壹级|贰级|叁级|一级|二级|三级)$')
_SAMPLE_WORDS = ('涵闸', '堤岸', '围堰', '钢板桩', '旋喷桩', '淤泥', '灌注桩', '基坑监测', '深井泵', '支护',
                 '拉森', '盘扣架', '钢模板', '反铲挖掘机', '自卸汽车', '土方')
_PENDING = '待项目提供'

# 样例行整表替换（行内是母版样例工程专属内容，不能只做词替换）
_PLACEHOLDER_ROWS = {
    'table3.1-1': [
        ['1', '工期（进度）管理目标', '待项目提供（合同/招标文件约定的总工期与关键节点）'],
        ['2', '质量管理目标', '1）合格 2）无质量事故'],
        ['3', '安全管理目标', '1）零安全事故 2）零伤亡 3）零损失'],
        ['4', '文明施工管理目标', '符合招标文件和合同约定，争创文明工地'],
        ['5', '环保管理目标', '扬尘、噪声、废弃物排放符合当地规定'],
        ['6', '成本管理目标', '待项目提供（责任成本口径）'],
    ],
    'table3.2.1-1': [['待项目提供：分部分项/专业分包名称', '待项目提供', '待项目提供', '待项目提供', '待项目提供', '待项目提供', '待项目提供', '待项目提供']],
    'table3.2.2-1': [['1', '待项目提供：大型机械设备名称', '待项目提供', '待项目提供', '待项目提供', '待项目提供', '待项目提供']],
    'table3.4-1': [['1', '待项目提供：结合本工程特点识别的施工重点/难点', '待项目提供', '待项目提供', '待项目提供']],
    'table4.1-1': [['1', '待项目提供：单位工程/区段施工内容', '待项目提供', '待项目提供', '待项目提供'],
                   ['2', '待项目提供：关键工序', '待项目提供', '待项目提供', '待项目提供'],
                   ['3', '待项目提供：收尾及验收', '待项目提供', '待项目提供', '待项目提供']],
    'table4.2.2-1': [['1', '待项目提供：本工程需检（试）验项目（原材料复验/试块/实体检验/监测）', '待项目提供', '待项目提供',
                       '按现行有效标准（见编制依据一览表）', '待项目提供', '待项目提供', '待项目提供', '待项目提供']],
    'table4.3.1-1': [['1', '待项目提供：按本工程工种配置', '待项目提供', '关键岗位及特种作业人员持证上岗']],
    'table4.3.2-1': [['1', '待项目提供：主要施工机械', '待项目提供', '待项目提供', '待项目提供（按经审批的施工方案配置）']],
    'table4.3.2-2': [['1', '待项目提供：主要施工机具', '待项目提供', '待项目提供', '待项目提供', '']],
    'table4.3.3-1': [['1', '待项目提供：主要材料', '待项目提供', '待项目提供', '待项目提供', '待项目提供（按进度计划进场）']],
}


def _clean_sample_cell(v):
    s = str(v if v is not None else '').strip()
    if not s:
        return s
    s = s.replace('待项目提供：YYYY.MM.DD', _PENDING).replace('待项目提供：YYYY.MM', _PENDING)
    if _SAMPLE_DATE.fullmatch(s) or _SAMPLE_DURATION.match(s) or _SAMPLE_GRADE.match(s):
        return _PENDING
    if any(w in s for w in _SAMPLE_WORDS):
        return _PENDING
    return s


def _fallback_rows(tkey, spec, chapter):
    """用户未提供数据时的表格行：整表替换或逐格清洗样例值。"""
    ex = spec.get(chapter, {}).get('tables', {}).get(tkey, {}).get('rows_example') or []
    if tkey in _PLACEHOLDER_ROWS:
        return [list(r) for r in _PLACEHOLDER_ROWS[tkey]]
    out = []
    for r in ex:
        if isinstance(r, (list, tuple)):
            out.append([_clean_sample_cell(x) for x in r])
    return out


def _user_rows(info, key):
    src = info.get(key) if isinstance(info, dict) else None
    if isinstance(src, list) and src and all(isinstance(r, (list, tuple)) for r in src):
        return [[str(x) for x in r] for r in src]
    return None


def _c3_rows(info, key, tkey, spec):
    """取 info[key]（list[list]）优先；否则用待项目提供骨架行。"""
    user = _user_rows(info, key)
    if user is not None:
        return user
    return _fallback_rows(tkey, spec, 'chapter3')


def chapter3_blocks(spec, info, figures=None):
    """第三章（3.1~3.5）内容块序列。"""
    c3 = spec.get('chapter3', {})
    tb = c3.get('tables', {})
    info = info if isinstance(info, dict) else {}
    figs = figures or {}

    def tw(k):
        return _tw2cm(tb.get(k, {}).get('col_widths_twips') or [1000] * 4)

    blocks = []
    # 3.1 项目管理目标
    blocks.append(('h2', '3.1  项目管理目标'))
    blocks.append(('p', '本工程施工管理目标见表3.1-1，总工期及关键节点满足施工合同要求，质量、安全、文明施工及环境管理目标均可量化考核。'))
    blocks.append(('caption', '表3.1-1  施工管理目标一览表'))
    blocks.append(('table', ['序号', '目标名称', '目标值'], tw('table3.1-1'), _c3_rows(info, 'goals', 'table3.1-1', spec), [0]))
    # 3.1.1 项目管理组织机构（图3.1-1）
    org = figs.get('org') or {}
    org_png = org.get('word_png') or org.get('png') or ''
    if org_png and os.path.isfile(org_png):
        blocks.append(('h3', '3.1.1  项目管理组织机构'))
        blocks.append(('p', '本工程实行项目经理负责制，项目管理组织机构见图3.1-1。项目经理对项目施工全过程全面负责；项目总工、生产经理、商务经理、安全总监（质量总监）按分工分管技术质量、施工生产、商务合约与安全监督工作；各职能部门及专业作业班组在项目经理统一领导下履行岗位职责，做到机构健全、分工明确、责任到人。'))
        blocks.append(('image', org_png, 15.2))
        blocks.append(('caption', org.get('caption') or '图3.1-1  项目管理组织机构图'))
    # 3.2 各项资源供应方式
    blocks.append(('h2', '3.2  各项资源供应方式'))
    blocks.append(('h3', '3.2.1  劳动力资源安排'))
    blocks.append(('caption', '表3.2.1-1  劳动力资源安排一览表'))
    blocks.append(('table', ['施工项目名称', '专业施工队名称', '资质要求', '开始施工时间', '建设工期', '分包方式', '分包商选择方式', '责任人'], tw('table3.2.1-1'), _c3_rows(info, 'labor', 'table3.2.1-1', spec), [2, 3, 4, 5, 6]))
    blocks.append(('h3', '3.2.2  大型机械设备采购供应安排'))
    blocks.append(('caption', '表3.2.2-1  大型机械设备采购供应安排一览表'))
    blocks.append(('table', ['序号', '机械设备名称', '拟选供应商', '提供方式', '要求进场时间', '计划出场时间', '责任人'], tw('table3.2.2-1'), _c3_rows(info, 'machinery', 'table3.2.2-1', spec), [0, 4, 5]))
    blocks.append(('h3', '3.2.3  工程用大宗物资供应安排'))
    blocks.append(('caption', '表3.2.3-1  工程用大宗物资供应安排一览表'))
    blocks.append(('table', ['物资名称', '采购单位', '拟选供应商', '采购地点', '要求进场时间', '责任人'], tw('table3.2.3-1'), _c3_rows(info, 'materials', 'table3.2.3-1', spec), [4]))
    # 3.3 流水段
    blocks.append(('h2', '3.3  施工流水段的划分及施工流程'))
    blocks.append(('p', str(info.get('flowNote') or '按施工段、楼层（区段）、变形缝及专业工序划分施工流水段，总体施工顺序遵循“先深后浅、先地下后地上、分段流水”的原则，流水段长度与劳动力及周转材料投入相匹配，做到工序衔接紧凑、资源均衡。')))
    blocks.append(('h3', '3.3.1  平面布置原则'))
    blocks.append(('p', '依据本工程特点和施工管理要求，结合现场实际情况对施工平面实行分区布置，方便施工管理；紧凑有序，在满足施工的条件下尽量节约施工用地；按分项作业类型划分施工用地，避免各分项用地交叉干扰；在满足安全文明施工规定的前提下按美观、实用、节约原则规划临时设施；减少场内二次搬运，保证运输畅通；符合现场卫生、防火及机械作业需要。'))
    blocks.append(('h3', '3.3.2  施工顺序'))
    blocks.append(('p', str(info.get('sequenceNote') or '按“先准备后施工、先深后浅、先地下后地上、先主体后装饰”的顺序组织：施工准备 → 测量放线 → 分部分项工程施工 → 检验批自检及隐蔽验收 → 后续工序穿插 → 收尾及竣工验收；各工序按流水段依次推进，关键节点与总进度计划同一基准。')))
    # 3.4 重难点
    blocks.append(('h2', '3.4  工程施工重点和难点分析及应对措施'))
    blocks.append(('p', '本工程施工重点和难点分析及应对措施见表3.4-1。'))
    blocks.append(('caption', '表3.4-1  工程施工重点和难点分析及应对措施'))
    blocks.append(('table', ['序号', '施工重点及难点', '具体分析', '应对措施', '责任人'], tw('table3.4-1'), _c3_rows(info, 'difficulties', 'table3.4-1', spec), [0]))
    # 3.5 新技术
    blocks.append(('h2', '3.5  新技术应用要求'))
    blocks.append(('p', '本工程拟应用的新技术（四新技术）见表3.5-1。'))
    blocks.append(('caption', '表3.5-1  新技术应用一览表'))
    blocks.append(('table', ['序号', '新技术名称', '应用部位', '应用要点', '责任人', '应用时间'], tw('table3.5-1'), _c3_rows(info, 'newTech', 'table3.5-1', spec), [0]))
    return blocks


def chapter3_insert(doc, spec, info, start_el, stop_el, figures=None):
    """在第三章标题后插入 3.1~3.5 节与对应表格。返回 {sections, subsections, tables, rows, figures}。"""
    return _emit_blocks(doc, chapter3_blocks(spec, info, figures), start_el)


# ---------------------------------------------------------------- 第四章施工计划（施工进度计划）
def _c4_rows(info, key, tkey, spec):
    """取 info[key]（list[list]）优先；否则用待项目提供骨架行。"""
    user = _user_rows(info, key)
    if user is not None:
        return user
    return _fallback_rows(tkey, spec, 'chapter4')


def chapter4_blocks(spec, info, figures=None):
    """第四章（4.1~4.3，含三级节与 8 张表）内容块序列；B 类临电/塔吊按 info.ch4Mode 切换。"""
    c4 = spec.get('chapter4', {})
    tb = c4.get('tables', {})
    info = info if isinstance(info, dict) else {}
    mode = str(info.get('ch4Mode') or '').strip().lower()
    figs = figures or {}

    def tw(k):
        return _tw2cm(tb.get(k, {}).get('col_widths_twips') or [1000] * 4)

    blocks = []
    # B 类临电单节体例
    if mode in ('temp', 'linDian', 'lindian'):
        blocks.append(('h2', '4.1  施工进度计划'))
        blocks.append(('p', str(info.get('scheduleNote') or '本工程临时用电施工进度计划随现场施工进度动态调整，开工、完工日期及总工期以施工合同及经批准的施工总进度计划为准；具体计划见表4.1-1。')))
        blocks.append(('caption', '表4.1-1  临时用电施工进度计划'))
        blocks.append(('table', ['序号', '施工内容', '开始时间', '结束时间'], tw('table4.1-1b'), _c4_rows(info, 'scheduleRows', 'table4.1-1b', spec), [0, 2, 3]))
        return blocks

    # A 类深基坑三节体例（鉴江真样张）
    blocks.append(('h2', '4.1  施工进度计划'))
    blocks.append(('p', str(info.get('scheduleNote') or '本工程施工进度计划是在单位工程施工总进度计划指导下的细化计划，开工、完工日期及总工期以施工合同及经批准的施工总进度计划为准；各工序顺序与第3章施工部署一致。具体安排见表4.1-1，施工进度横道图见图4.1-1。')))
    blocks.append(('caption', '表4.1-1  施工进度计划'))
    blocks.append(('table', ['序号', '施工内容', '工期（工日）', '计划开始时间', '计划完成时间'], tw('table4.1-1'), _c4_rows(info, 'scheduleRows', 'table4.1-1', spec), [0, 2, 3, 4]))
    gantt = figs.get('gantt') or {}
    gantt_png = gantt.get('word_png') or gantt.get('png') or ''
    if gantt_png and os.path.isfile(gantt_png):
        blocks.append(('image', gantt_png, 15.2))
        blocks.append(('caption', gantt.get('caption') or '图4.1-1  施工进度计划横道图'))
    else:
        blocks.append(('p', '图4.1-1  施工进度计划横道图'))

    blocks.append(('h2', '4.2  施工准备计划'))
    # 4.2.1 技术准备
    blocks.append(('h3', '4.2.1  技术准备'))
    blocks.append(('p', '1、技术文件准备'))
    blocks.append(('p', '现场施工员、质量员、技术员应熟悉下表中所要求的文件，并组织工人学习。'))
    blocks.append(('caption', '表4.2.1-1  技术文件准备计划一览表'))
    blocks.append(('table', ['序号', '文件名称', '文件编号', '配备数量', '持有人'], tw('table4.2.1-1'), _c4_rows(info, 'techDocRows', 'table4.2.1-1', spec), [0, 3]))
    blocks.append(('p', '2、测量准备'))
    blocks.append(('p', str(info.get('surveyNote') or '项目技术负责人组织项目部技术、生产人员熟悉图纸、现场坐标控制点、轴线、尺寸、标高及设计要求；施工前测量人员对建设单位提供的控制点及基线进行复测，待基线验收合格后方可进行测量放样工作。测量仪器设备见表4.2.1-2。')))
    blocks.append(('caption', '表4.2.1-2  测量仪器设备表'))
    blocks.append(('table', ['序号', '仪器设备名称', '用途', '精度', '数量', '示意图', '备注'], tw('table4.2.1-2'), _c4_rows(info, 'surveyRows', 'table4.2.1-2', spec), [0, 4]))
    blocks.append(('p', str(info.get('surveyResourceNote') or '测量仪器与设备均须经计量检定合格并在有效期内使用；平面坐标系统采用建设单位所要求使用的平面坐标系，施工前对建设单位提供的平面控制点成果资料进行校核，合理选点并布设控制点，所有测量资料完整无误后方投入使用，确保测量成果正确、可靠、可追溯。')))
    # 4.2.2 试验及隐蔽验收计划
    blocks.append(('h3', '4.2.2  试验及隐蔽验收计划'))
    blocks.append(('p', '本工程检（试）验及隐蔽验收计划见表4.2.2-1，逐项列明设计值、部位、检验依据、试验要求、检（试）验内容、时间计划与责任人。'))
    blocks.append(('caption', '表4.2.2-1  检试验计划表'))
    blocks.append(('table', ['序号', '检（试）验项目', '设计值', '部位', '检（试）验依据', '试验要求', '检（试）验内容', '时间计划', '责任人'], tw('table4.2.2-1'), _c4_rows(info, 'testRows', 'table4.2.2-1', spec), [0, 3, 5]))
    # 4.2.3 现场准备
    blocks.append(('h3', '4.2.3  现场准备'))
    prep = info.get('sitePrep')
    if not (isinstance(prep, list) and prep):
        prep = [
            '掌握气象资料，制定雨季、高温、大风等季节性天气的施工措施。',
            '落实现场用水用电，保证施工用水、用电正常并经验收合格。',
            '根据现场实际情况明确施工流程，对施工人员进行方案交底及安全技术交底。',
            '根据施工进度要求提前做好施工机械、机具及周转材料的进场安排，保证施工道路畅通。',
            '施工前做好通电、通水、通路及场地平整，完成加工区、材料堆场及临时设施布置。',
            '施工前保证相关报批报建及进场手续完备，不影响正常施工。',
            '在行车行人可能经过的路线及危险区域设置明显警示标志和安全防护设施，并设置隔离带。',
            '施工前对现场周边管线、相邻建（构）筑物进行排查确认并采取保护措施。'
        ]
    for i, line in enumerate(prep, 1):
        blocks.append(('p', '%d、%s' % (i, str(line))))

    # 4.3 资源配置计划
    blocks.append(('h2', '4.3  资源配置计划'))
    blocks.append(('h3', '4.3.1  劳动力资源配置计划'))
    blocks.append(('p', '劳动力配备见表4.3.1-1，关键岗位及特种作业人员须持证上岗，各阶段劳动力数量与施工进度计划相匹配。'))
    blocks.append(('caption', '表4.3.1-1  劳动力配备计划表'))
    blocks.append(('table', ['序号', '工种', '人数（人）', '备注'], tw('table4.3.1-1'), _c4_rows(info, 'laborPlan', 'table4.3.1-1', spec), [0, 2]))
    blocks.append(('h3', '4.3.2  施工机械与施工机具配置计划'))
    blocks.append(('p', '根据该工程实际情况，项目部拟投入的施工机械与施工机具分别见表4.3.2-1、表4.3.2-2，型号规格与数量与第三章机械设备安排及计算书一致。'))
    blocks.append(('caption', '表4.3.2-1  施工机械设备投入计划表'))
    blocks.append(('table', ['序号', '设备名称', '型号规格', '数量', '用途'], tw('table4.3.2-1'), _c4_rows(info, 'machineryPlan', 'table4.3.2-1', spec), [0, 3]))
    blocks.append(('caption', '表4.3.2-2  施工机具投入计划表'))
    blocks.append(('table', ['序号', '设备名称', '型号', '数量', '用途', '备注'], tw('table4.3.2-2'), _c4_rows(info, 'toolsPlan', 'table4.3.2-2', spec), [0, 3]))
    blocks.append(('h3', '4.3.3  材料计划表'))
    blocks.append(('p', '主要材料计划详见表4.3.3-1；材料规格、数量与进场时间与第三章大宗物资供应安排及第四章进度计划对应。'))
    blocks.append(('caption', '表4.3.3-1  主要材料计划表'))
    blocks.append(('table', ['序号', '材料名称', '规格', '单位', '数量', '进场时间'], tw('table4.3.3-1'), _c4_rows(info, 'materialPlan', 'table4.3.3-1', spec), [0, 3, 4, 5]))
    return blocks


def chapter4_insert(doc, spec, info, start_el, stop_el, figures=None):
    """在第四章标题后插入 4.1~4.3 节与对应表格。返回 {sections, subsections, tables, rows, figures}。"""
    return _emit_blocks(doc, chapter4_blocks(spec, info, figures), start_el)


# ---------------------------------------------------------------- 前置页
def find_toc_el(doc):
    """母版是否自带 Word 目录域（SDT 内 instrText 含 TOC）→ 返回该元素。"""
    body = doc.element.body
    for el in body.iter():
        if el.tag == qn('w:instrText') and el.text and 'TOC' in el.text.upper():
            cur = el
            while cur is not None and cur.tag != qn('w:sdt'):
                cur = cur.getparent()
            if cur is not None:
                return cur
            return None
    return None


def set_update_fields(doc):
    """settings.xml 写入 <w:updateFields w:val='true'/>：Word 打开时自动更新目录域页码。"""
    settings = doc.settings.element
    tag = qn('w:updateFields')
    for old in settings.findall(tag):
        settings.remove(old)
    el = OxmlElement('w:updateFields')
    el.set(qn('w:val'), 'true')
    settings.append(el)


def front_matter(doc, spec, info, chapter_titles):
    """在第一个 Heading 1 前插入：修订记录页；目录优先沿用母版自带 TOC 域（SDT），无则新建静态目录。"""
    ref_el = None
    for p in doc.paragraphs:
        if p.style.name.startswith('Heading 1') and p.text.strip():
            ref_el = p._element
            break
    if ref_el is None:
        return {'revision': 0, 'toc': 0, 'tocExisting': False}
    toc_el = find_toc_el(doc)
    # 修订记录在目录之前：插到 目录 SDT（或第一章标题）之前
    anchor = toc_el if toc_el is not None else ref_el
    # 目录域前母版自带分页段 → 直接作为「修订记录」的起页；没有分页段时才补一个
    _page_break_before(doc, anchor)
    nrev = build_revision(doc, spec, info, anchor)
    _page_break_before(doc, anchor)
    if toc_el is not None:
        # 母版自带 Word 自动目录（TOC \o "1-3" \h \z \u，PAGEREF 域）：保留原样，打开更新域即刷新
        ntoc = len(toc_el.findall('.//' + qn('w:p')))
        set_update_fields(doc)
        return {'revision': nrev, 'toc': ntoc, 'tocExisting': True}
    ntoc = build_toc(doc, spec, chapter_titles, ref_el)
    _page_break_before(doc, ref_el)
    set_update_fields(doc)
    return {'revision': nrev, 'toc': ntoc, 'tocExisting': False}
