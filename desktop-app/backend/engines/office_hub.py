# -*- coding: utf-8 -*-
"""办公应用中心引擎（Office Hub）。

为工程管理工作台提供 Word / Excel / PPT / PDF 在线预览与编辑能力：
  - Word(.docx/.doc/.txt/.md)：A4 版式预览、段落/表格直接编辑、插入/删除段落，按原样式回写
  - Excel(.xlsx/.xlsm/.xls/.csv)：多工作表网格、公式栏、样式、合并单元格、行列增删、单元格补丁保存
  - PPT(.pptx/.ppt)：幻灯片画布预览、文本框原位编辑、图片/表格展示
  - PDF：页面缩略图、旋转/删除页面、原文件在线预览
  - 飞书文档嵌入插件：登记飞书文档/表格/幻灯片链接，在应用内 iframe 嵌入并一键新窗口打开
  - 办公文档库：office-docs 工作区（新建/上传/编辑/另存副本/回收站），工作文件库文件只读预览、编辑时自动副本
"""
import os
import re
import csv
import io
import json
import time
import shutil
import base64
import hashlib
import threading
import datetime
import stat

from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter, range_boundaries

HERE = os.path.dirname(os.path.abspath(__file__))
WORKBENCH = os.environ.get('ENG_WORKBENCH', r'E:\DeepSeek工作区\engineering-workbench')
WORKLIB = os.environ.get('ENG_WORKLIB', r'E:\工作文件库')
OFFICE_DIR = os.path.join(WORKBENCH, 'office-docs')
BACKUP_DIR = os.path.join(OFFICE_DIR, '_backups')
TRASH_DIR = os.path.join(OFFICE_DIR, '_trash')
CACHE_DIR = os.path.join(WORKBENCH, 'office-cache')
PLUGINS_FILE = os.path.join(OFFICE_DIR, 'plugins.json')
ALLOWED_ROOTS = [OFFICE_DIR, WORKLIB, WORKBENCH]

WORD_EXTS = ('.docx', '.doc', '.txt', '.md', '.rtf')
SHEET_EXTS = ('.xlsx', '.xlsm', '.xls', '.csv')
SLIDE_EXTS = ('.pptx', '.ppt')
PDF_EXTS = ('.pdf',)
IMG_EXTS = ('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.svg')
OFFICE_EXTS = WORD_EXTS + SHEET_EXTS + SLIDE_EXTS + PDF_EXTS


def _now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def _stamp():
    return datetime.datetime.now().strftime('%Y%m%d_%H%M%S')


def _ensure_dirs():
    for d in (OFFICE_DIR, BACKUP_DIR, TRASH_DIR, CACHE_DIR):
        os.makedirs(d, exist_ok=True)


def office_abs(path):
    """校验并返回允许访问范围内的绝对路径；不存在返回 None。"""
    if not path:
        return None
    s = str(path).strip()
    if s.startswith('~'):
        return None
    if not os.path.isabs(s):
        # 相对路径优先按 office-docs 解析；不存在时按 workbench 根目录解析（台账附件、成果文件等）
        cands = [os.path.join(OFFICE_DIR, s), os.path.join(WORKBENCH, s)]
    else:
        cands = [s]
    for c in cands:
        cand = os.path.abspath(c)
        ok = False
        for root in ALLOWED_ROOTS:
            rr = os.path.abspath(root)
            try:
                if os.path.commonpath([os.path.normcase(cand), os.path.normcase(rr)]) == os.path.normcase(rr):
                    ok = True
                    break
            except Exception:
                continue
        if ok and os.path.isfile(cand):
            return cand
    return None


def _under_office(full):
    try:
        return os.path.commonpath([os.path.normcase(os.path.abspath(full)), os.path.normcase(os.path.abspath(OFFICE_DIR))]) == os.path.normcase(os.path.abspath(OFFICE_DIR))
    except Exception:
        return False


def _safe_name(name):
    s = re.sub(r'[\\/:*?"<>|\r\n]+', '_', str(name or '').strip())
    s = s.strip(' .')
    return s[:120] or ('未命名_' + _stamp())


def _unique_path(folder, name):
    base, ext = os.path.splitext(_safe_name(name))
    p = os.path.join(folder, base + ext)
    k = 2
    while os.path.exists(p):
        p = os.path.join(folder, '%s_%d%s' % (base, k, ext))
        k += 1
    return p


def _make_writable(full):
    try:
        if os.path.exists(full):
            os.chmod(full, os.stat(full).st_mode | stat.S_IWRITE | stat.S_IREAD)
    except Exception:
        pass


def _safe_replace(tmp, target):
    _make_writable(target)
    try:
        os.replace(tmp, target)
    except PermissionError:
        # 某些文件被 Office 短暂占用：清理只读属性后重试一次
        time.sleep(0.4)
        _make_writable(target)
        os.replace(tmp, target)


def _backup(full):
    _ensure_dirs()
    try:
        if os.path.isfile(full):
            base = os.path.splitext(os.path.basename(full))[0]
            ext = os.path.splitext(full)[1]
            shutil.copy2(full, os.path.join(BACKUP_DIR, '%s_%s%s' % (base, _stamp(), ext)))
    except Exception:
        pass


def ensure_editable(full, create_copy=True):
    """非 office-docs 目录内的文件：先复制到 office-docs 再编辑，保护原始文件。"""
    _ensure_dirs()
    if _under_office(full):
        return full
    if not create_copy:
        return None
    return _unique_path(OFFICE_DIR, os.path.basename(full))


def kind_of(ext):
    ext = (ext or '').lower()
    if ext in ('.docx', '.doc'): return 'word'
    if ext in ('.xlsx', '.xlsm', '.xls', '.csv'): return 'sheet'
    if ext in ('.pptx', '.ppt'): return 'slides'
    if ext == '.pdf': return 'pdf'
    if ext in ('.txt', '.md'): return 'text'
    if ext in IMG_EXTS: return 'image'
    return 'file'


def file_url(path, inline=False):
    from urllib.parse import quote
    return '/api/office/file?path=' + quote(str(path), safe='') + ('&inline=1' if inline else '')


def _desc(path):
    try:
        st = os.stat(path)
    except Exception:
        return None
    ext = os.path.splitext(path)[1].lower()
    return {'name': os.path.basename(path), 'path': path, 'ext': ext, 'kind': kind_of(ext),
            'size': st.st_size, 'mtime': st.st_mtime,
            'modified': datetime.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M'),
            'editable': _under_office(path),
            'inOffice': _under_office(path)}


# ---------------- 办公文档库 ----------------

def stats():
    _ensure_dirs()
    from collections import Counter
    cnt = Counter()
    total_size = 0
    total = 0
    for dp, dns, fns in os.walk(OFFICE_DIR):
        dns[:] = [d for d in dns if not d.startswith('_') and not d.startswith('.')]
        for fn in fns:
            if fn.startswith('~$') or fn == 'plugins.json' or fn.startswith('.'):
                continue
            ext = os.path.splitext(fn)[1].lower()
            total += 1
            cnt[ext] += 1
            try:
                total_size += os.path.getsize(os.path.join(dp, fn))
            except Exception:
                pass
    worklib = {'total': 0, 'office': 0, 'indexed': 0}
    try:
        import kb_hub
        st = kb_hub.stats()
        worklib = {'total': st.get('total', 0), 'sizeGB': st.get('sizeGB', 0), 'chunks': st.get('chunks', 0),
                   'indexed': (st.get('byStatus') or {}).get('indexed', 0),
                   'byExt': {x['ext']: x['count'] for x in st.get('byExt') or []},
                   'worker': st.get('worker')}
    except Exception:
        pass
    return {'officeDir': OFFICE_DIR, 'worklib': WORKLIB, 'officeCount': total,
            'officeSizeMB': round(total_size / 1024 / 1024, 2),
            'officeExts': dict(cnt.most_common(12)), 'worklibStats': worklib,
            'feishuCount': len(list_plugins().get('feishu') or [])}


def list_office(folder=''):
    _ensure_dirs()
    base = os.path.abspath(os.path.join(OFFICE_DIR, folder or ''))
    if not _under_office(base) or not os.path.isdir(base):
        return {'ok': False, 'error': '目录不存在或越界'}
    dirs, files = [], []
    try:
        for ent in sorted(os.scandir(base), key=lambda x: (not x.is_dir(), x.name)):
            if ent.name.startswith('.') or ent.name.startswith('_'):
                continue
            if ent.is_dir():
                n = 0
                try:
                    n = sum(1 for x in os.scandir(ent.path) if x.is_file())
                except Exception:
                    pass
                dirs.append({'name': ent.name, 'rel': os.path.relpath(ent.path, OFFICE_DIR).replace('\\', '/'), 'count': n})
            elif ent.is_file():
                if ent.name == 'plugins.json' or ent.name.startswith('~$'):
                    continue
                d = _desc(ent.path)
                if d:
                    d['rel'] = os.path.relpath(ent.path, OFFICE_DIR).replace('\\', '/')
                    files.append(d)
    except Exception as ex:
        return {'ok': False, 'error': str(ex)}
    rel = os.path.relpath(base, OFFICE_DIR).replace('\\', '/')
    crumbs = []
    if rel != '.':
        acc = ''
        for part in rel.split('/'):
            acc = (acc + '/' + part) if acc else part
            crumbs.append({'name': part, 'rel': acc})
    return {'ok': True, 'folder': '' if rel == '.' else rel, 'breadcrumbs': crumbs, 'dirs': dirs, 'files': files}


def recent_files(limit=30):
    _ensure_dirs()
    items = []
    for dp, dns, fns in os.walk(OFFICE_DIR):
        dns[:] = [d for d in dns if not d.startswith('_') and not d.startswith('.')]
        for fn in fns:
            if fn.startswith('~$') or fn == 'plugins.json':
                continue
            p = os.path.join(dp, fn)
            if os.path.splitext(fn)[1].lower() in OFFICE_EXTS or os.path.splitext(fn)[1].lower() in IMG_EXTS:
                d = _desc(p)
                if d:
                    items.append(d)
    items.sort(key=lambda x: x['mtime'], reverse=True)
    return items[:int(limit)]


def new_file(kind='word', name='', folder=''):
    """在 office-docs 新建空白文档。kind: word/sheet/slides/pdf/text"""
    _ensure_dirs()
    folder = (folder or '').strip().strip('/\\')
    dest_dir = os.path.abspath(os.path.join(OFFICE_DIR, folder))
    if not _under_office(dest_dir):
        dest_dir = OFFICE_DIR
    os.makedirs(dest_dir, exist_ok=True)
    kind = (kind or 'word').lower()
    ext_map = {'word': '.docx', 'sheet': '.xlsx', 'slides': '.pptx', 'pdf': '.pdf', 'text': '.md'}
    ext = ext_map.get(kind, '.docx')
    base = _safe_name(name or ('新建文档_' + _stamp()))
    if not base.lower().endswith(ext):
        base += ext
    dest = _unique_path(dest_dir, base)
    if kind == 'word':
        from docx import Document
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
        doc = Document()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run('请输入标题')
        r.font.name = '黑体'; r.font.size = Pt(20); r.bold = True
        r._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '黑体')
        p2 = doc.add_paragraph('正文段落：单击即可编辑内容。')
        doc.save(dest)
    elif kind == 'sheet':
        wb = Workbook()
        ws = wb.active
        ws.title = 'Sheet1'
        wb.save(dest)
    elif kind == 'slides':
        from pptx import Presentation
        from pptx.util import Inches, Pt
        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        s = prs.slides.add_slide(prs.slide_layouts[6])
        tb = s.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(11.7), Inches(1.2))
        tf = tb.text_frame
        tf.text = '请输入标题'
        tf.paragraphs[0].runs[0].font.size = Pt(32)
        tf.paragraphs[0].runs[0].font.bold = True
        s2 = prs.slides.add_slide(prs.slide_layouts[6])
        tb2 = s2.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(11.7), Inches(5.5))
        tb2.text_frame.text = '第二页：单击文本框即可编辑内容。'
        prs.save(dest)
    elif kind == 'pdf':
        import fitz
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 100), 'New PDF Document', fontsize=20, fontname='helv')
        doc.save(dest)
        doc.close()
    else:
        with open(dest, 'w', encoding='utf-8') as f:
            f.write('# 新建文档\n\n')
    return {'ok': True, 'path': dest, 'name': os.path.basename(dest), 'kind': kind_of(ext), 'item': _desc(dest)}


def save_upload(filename, data, folder=''):
    _ensure_dirs()
    folder = (folder or '').strip().strip('/\\')
    dest_dir = os.path.abspath(os.path.join(OFFICE_DIR, folder))
    if not _under_office(dest_dir):
        dest_dir = OFFICE_DIR
    os.makedirs(dest_dir, exist_ok=True)
    dest = _unique_path(dest_dir, _safe_name(filename))
    with open(dest, 'wb') as f:
        f.write(data)
    return {'ok': True, 'path': dest, 'name': os.path.basename(dest), 'item': _desc(dest)}


def rename_file(path, new_name):
    full = office_abs(path)
    if not full or not _under_office(full):
        return {'ok': False, 'error': '仅允许重命名 office-docs 内文件'}
    ext = os.path.splitext(full)[1]
    nn = _safe_name(new_name)
    if not nn.lower().endswith(ext.lower()):
        nn += ext
    dest = os.path.join(os.path.dirname(full), nn)
    if os.path.exists(dest) and os.path.normcase(dest) != os.path.normcase(full):
        return {'ok': False, 'error': '同名文件已存在'}
    os.replace(full, dest)
    return {'ok': True, 'path': dest, 'name': os.path.basename(dest)}


def delete_file(path):
    full = office_abs(path)
    if not full or not _under_office(full):
        return {'ok': False, 'error': '仅允许删除 office-docs 内文件'}
    _ensure_dirs()
    dest = _unique_path(TRASH_DIR, _stamp() + '_' + os.path.basename(full))
    shutil.move(full, dest)
    return {'ok': True, 'trashed': dest}


def copy_to_office(path, overwrite=False):
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在或路径非法'}
    if _under_office(full):
        return {'ok': True, 'path': full, 'copied': False}
    _ensure_dirs()
    dest = _unique_path(OFFICE_DIR, os.path.basename(full))
    shutil.copy2(full, dest)
    return {'ok': True, 'path': dest, 'copied': True, 'name': os.path.basename(dest)}


def mkdir(folder, name):
    _ensure_dirs()
    name = _safe_name(name)
    base = os.path.abspath(os.path.join(OFFICE_DIR, folder or ''))
    if not _under_office(base):
        return {'ok': False, 'error': '路径越界'}
    dest = os.path.join(base, name)
    os.makedirs(dest, exist_ok=True)
    return {'ok': True, 'rel': os.path.relpath(dest, OFFICE_DIR).replace('\\', '/'), 'name': name}


# ---------------- Feishu / 在线文档插件 ----------------

def _load_plugins():
    _ensure_dirs()
    if not os.path.isfile(PLUGINS_FILE):
        return {'feishu': []}
    try:
        d = json.load(open(PLUGINS_FILE, encoding='utf-8'))
        if not isinstance(d, dict):
            return {'feishu': []}
        d.setdefault('feishu', [])
        return d
    except Exception:
        return {'feishu': []}


def _save_plugins(d):
    _ensure_dirs()
    tmp = PLUGINS_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PLUGINS_FILE)


def list_plugins():
    return _load_plugins()


def add_plugin(url, name=''):
    url = str(url or '').strip()
    if not re.match(r'^https://([a-zA-Z0-9-]+\.)*(feishu\.cn|larksuite\.com|docs\.qq\.com)/', url):
        return {'ok': False, 'error': '请输入飞书文档链接（https://xxx.feishu.cn/...）'}
    d = _load_plugins()
    if any(x.get('url') == url for x in d['feishu']):
        return {'ok': True, 'data': d, 'existed': True}
    typ = '飞书文档'
    if '/sheets/' in url or '/sheet/' in url or 'docs.qq.com/sheet' in url:
        typ = '在线表格'
    elif '/slides/' in url:
        typ = '在线幻灯片'
    elif '/wiki/' in url:
        typ = '飞书知识库'
    elif '/file/' in url or '/drive/' in url:
        typ = '云盘文件'
    item = {'id': hashlib.md5(url.encode('utf-8')).hexdigest()[:10], 'name': _safe_name(name or (typ + '_' + _stamp())),
            'url': url, 'type': typ, 'provider': 'feishu', 'addedAt': _now()}
    d['feishu'].append(item)
    _save_plugins(d)
    return {'ok': True, 'data': d, 'item': item}


def remove_plugin(pid):
    d = _load_plugins()
    d['feishu'] = [x for x in d.get('feishu', []) if str(x.get('id')) != str(pid)]
    _save_plugins(d)
    return {'ok': True, 'data': d}


# ---------------- 旧格式转换（Word/PPT COM，可选） ----------------

def _cache_path(src, suffix):
    _ensure_dirs()
    try:
        st = os.stat(src)
        key = hashlib.md5((os.path.abspath(src) + '|' + str(st.st_mtime) + '|' + str(st.st_size)).encode('utf-8')).hexdigest()[:12]
    except Exception:
        key = hashlib.md5(src.encode('utf-8')).hexdigest()[:12]
    return os.path.join(CACHE_DIR, key + suffix)


def convert_doc_to_docx(src):
    out = _cache_path(src, '.docx')
    if os.path.isfile(out) and os.path.getsize(out) > 0:
        return out
    try:
        import win32com.client
        app = win32com.client.DispatchEx('Word.Application')
        app.Visible = False
        app.DisplayAlerts = 0
        try:
            doc = app.Documents.Open(os.path.abspath(src), ReadOnly=True, ConfirmConversions=False)
            doc.SaveAs2(out, FileFormat=16)
            doc.Close(False)
        finally:
            app.Quit()
        return out if os.path.isfile(out) else None
    except Exception:
        return None


def convert_ppt_to_pptx(src):
    out = _cache_path(src, '.pptx')
    if os.path.isfile(out) and os.path.getsize(out) > 0:
        return out
    try:
        import win32com.client
        app = win32com.client.DispatchEx('PowerPoint.Application')
        try:
            pres = app.Presentations.Open(os.path.abspath(src), ReadOnly=True, WithWindow=False)
            pres.SaveAs(out, 24)
            pres.Close()
        finally:
            try:
                app.Quit()
            except Exception:
                pass
        return out if os.path.isfile(out) else None
    except Exception:
        return None


# ---------------- Word ----------------

def read_word(full, ext):
    import plan_preview as PVP
    src = full
    converted = False
    if ext == '.doc':
        conv = convert_doc_to_docx(full)
        if not conv:
            return {'kind': 'word', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': False,
                    'error': '旧版 .doc 无法解析：本机 Word 转换不可用，请下载后另存为 .docx 再上传', 'blocks': [], 'counts': {}}
        src = conv
        converted = True
    model = PVP.preview(src)
    model['kind'] = 'word'
    model['path'] = full
    model['ext'] = ext
    model['editable'] = True
    model['convertedFrom'] = os.path.basename(full) if converted else ''
    model['downloadUrl'] = file_url(full)
    return model


def save_word(path, payload):
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在或路径非法'}
    ext = os.path.splitext(full)[1].lower()
    target = ensure_editable(full)
    if not target:
        return {'ok': False, 'error': '没有写入权限'}
    copied = os.path.normcase(target) != os.path.normcase(full)
    if copied:
        shutil.copy2(full, target)
    _make_writable(target)
    if ext == '.doc':
        # .doc 不能直接改写：转为 docx 副本后保存
        src_docx = convert_doc_to_docx(target)
        if not src_docx:
            return {'ok': False, 'error': '.doc 转换失败，无法保存'}
        target = _unique_path(OFFICE_DIR, os.path.splitext(os.path.basename(target))[0] + '.docx')
        shutil.copy2(src_docx, target)
        ext = '.docx'
    _backup(target)
    if ext in ('.txt', '.md'):
        text = payload.get('text')
        if text is None:
            text = payload.get('plainText') or ''
        with open(target, 'w', encoding='utf-8') as f:
            f.write(str(text))
        return {'ok': True, 'path': target, 'name': os.path.basename(target), 'changedCount': 1, 'changed': {'paragraphs': 1}}
    if ext != '.docx':
        return {'ok': False, 'error': '不支持保存该格式：' + ext}
    import plan_preview as PVP
    body = dict(payload or {})
    body['overwrite'] = True
    body.pop('out_dir', None)
    res = PVP.apply_edits(target, body)
    res['path'] = target
    return res


# ---------------- Excel ----------------

def _json_val(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, datetime.datetime):
        return v.strftime('%Y-%m-%d %H:%M:%S') if (v.hour or v.minute or v.second) else v.strftime('%Y-%m-%d')
    if isinstance(v, datetime.date):
        return v.strftime('%Y-%m-%d')
    if isinstance(v, datetime.time):
        return v.strftime('%H:%M:%S')
    return str(v)


def _color_hex(c):
    try:
        if c is None:
            return ''
        t = getattr(c, 'type', None)
        if t == 'rgb' and getattr(c, 'rgb', None):
            s = str(c.rgb)
            if len(s) >= 6 and s[-6:].upper() not in ('000000',):
                return '#' + s[-6:]
        if t == 'indexed' and getattr(c, 'indexed', None) is not None:
            idx = c.indexed
            palette = {0: '#000000', 1: '#FFFFFF', 2: '#FF0000', 3: '#00FF00', 4: '#0000FF', 5: '#FFFF00', 6: '#FF00FF', 7: '#00FFFF',
                       8: '#000000', 9: '#FFFFFF', 10: '#FF0000', 11: '#00FF00', 12: '#0000FF', 13: '#FFFF00', 14: '#FF00FF', 15: '#00FFFF',
                       16: '#800000', 17: '#008000', 18: '#000080', 22: '#C0C0C0', 23: '#808080', 64: '#000000', 65: '#FFFFFF'}
            if idx in palette:
                return palette[idx]
    except Exception:
        pass
    return ''


def _style_from_cell(cell):
    s = {}
    try:
        f = cell.font
        if f is not None:
            if f.bold: s['b'] = 1
            if f.italic: s['i'] = 1
            if f.underline: s['u'] = 1
            if f.size and abs(float(f.size) - 11) > 0.01:
                s['sz'] = round(float(f.size), 1)
            col = _color_hex(f.color)
            if col and col.upper() != '#000000':
                s['c'] = col
        fill = cell.fill
        if fill is not None and getattr(fill, 'fill_type', None) == 'solid':
            bg = _color_hex(fill.fgColor)
            if bg and bg.upper() != '#FFFFFF':
                s['bg'] = bg
        al = cell.alignment
        if al is not None:
            if al.horizontal and al.horizontal != 'general':
                s['al'] = al.horizontal
            if al.vertical and al.vertical not in ('bottom',):
                s['va'] = al.vertical
            if al.wrap_text:
                s['w'] = 1
        bd = cell.border
        if bd is not None and any(getattr(bd, k, None) and getattr(bd, k).style for k in ('left', 'right', 'top', 'bottom')):
            s['bd'] = 1
    except Exception:
        pass
    return s


def _to_num(v):
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    try:
        s = str(v).strip()
        if s and re.match(r'^-?\d+(\.\d+)?%?$', s):
            return float(s[:-1]) / 100.0 if s.endswith('%') else float(s)
    except Exception:
        pass
    return None


def _cell_num(ws, ref, depth=0):
    try:
        v = ws[ref].value
    except Exception:
        return None
    if isinstance(v, str) and v.startswith('='):
        return _eval_formula(ws, v, depth + 1)
    return _to_num(v)


def _fmt_num(n):
    if n is None:
        return None
    if isinstance(n, float) and abs(n - round(n)) < 1e-9:
        return int(round(n))
    if isinstance(n, float):
        return round(n, 6)
    return n


def _eval_formula(ws, formula, depth=0):
    """轻量公式求值：支持 SUM/AVERAGE/MIN/MAX/COUNT 与单元格四则运算（用于无缓存值的新写入公式预览）。"""
    if depth > 8:
        return None
    try:
        expr = str(formula or '').strip()
        if not expr.startswith('='):
            return None
        expr = expr[1:].strip()
        func_pat = re.compile(r'([A-Za-z]+)\(([^()]*)\)')
        guard = 0
        while func_pat.search(expr) and guard < 12:
            guard += 1
            m = func_pat.search(expr)
            fn = m.group(1).upper()
            args = m.group(2)
            vals = []
            for part in args.split(','):
                part = part.strip()
                if not part:
                    continue
                if ':' in part:
                    try:
                        cells = ws[part]
                        if not isinstance(cells, tuple):
                            cells = ((cells,),)
                        for row in cells:
                            if not isinstance(row, tuple):
                                row = (row,)
                            for c in row:
                                v = c.value
                                n = _eval_formula(ws, v, depth + 1) if isinstance(v, str) and v.startswith('=') else _to_num(v)
                                if n is not None:
                                    vals.append(n)
                    except Exception:
                        pass
                elif re.match(r'^\$?[A-Za-z]{1,3}\$?\d+$', part):
                    n = _cell_num(ws, part.replace('$', ''), depth)
                    if n is not None:
                        vals.append(n)
                else:
                    n = _to_num(part)
                    if n is not None:
                        vals.append(n)
            if fn == 'SUM':
                r = sum(vals)
            elif fn in ('AVERAGE', 'AVG'):
                r = (sum(vals) / len(vals)) if vals else 0
            elif fn == 'MIN':
                r = min(vals) if vals else 0
            elif fn == 'MAX':
                r = max(vals) if vals else 0
            elif fn == 'COUNT':
                r = len(vals)
            elif fn == 'ROUND' and vals:
                r = round(vals[0], int(vals[1]) if len(vals) > 1 else 0)
            else:
                return None
            expr = expr[:m.start()] + repr(_fmt_num(r)) + expr[m.end():]
        if not re.match(r'^[0-9eE+\-*/().\s]+$', expr):
            return None
        r = eval(expr, {'__builtins__': {}}, {})
        if isinstance(r, bool) or not isinstance(r, (int, float)):
            return None
        return _fmt_num(r)
    except Exception:
        return None


def _read_xlsx_sheet(wb, wb_val, ws, max_rows=600, max_cols=80):
    max_row = ws.max_row or 0
    max_col = ws.max_column or 0
    rows = min(max_row, max_rows)
    cols = min(max_col, max_cols)
    cells = {}
    if rows and cols:
        for r in range(1, rows + 1):
            for c in range(1, cols + 1):
                cell = ws.cell(row=r, column=c)
                v = cell.value
                f = ''
                style = _style_from_cell(cell)
                if cell.data_type == 'f' or (isinstance(v, str) and v.startswith('=')):
                    f = str(v)
                    cv = None
                    if wb_val is not None:
                        try:
                            cv = wb_val[ws.title].cell(row=r, column=c).value
                        except Exception:
                            cv = None
                    v = _json_val(cv) if cv is not None else None
                    if v is None:
                        ev = _eval_formula(ws, f)
                        v = _fmt_num(ev) if ev is not None else ''
                elif v is not None:
                    v = _json_val(v)
                if v is None and not f and not style:
                    continue
                rec = {'v': v}
                if f:
                    rec['f'] = f
                if style:
                    rec['s'] = style
                cells['%d,%d' % (r - 1, c - 1)] = rec
    merges = []
    try:
        for mr in ws.merged_cells.ranges:
            c1, r1, c2, r2 = mr.min_col, mr.min_row, mr.max_col, mr.max_row
            if r1 <= max_rows and c1 <= max_cols:
                merges.append([r1 - 1, c1 - 1, min(r2, max_rows) - 1, min(c2, max_cols) - 1])
    except Exception:
        pass
    colw = {}
    try:
        for k, dim in (ws.column_dimensions or {}).items():
            if dim.width:
                idx = None
                try:
                    from openpyxl.utils import column_index_from_string
                    idx = column_index_from_string(k) - 1
                except Exception:
                    idx = None
                if idx is not None and idx < max_cols:
                    colw[str(idx)] = round(float(dim.width), 1)
    except Exception:
        pass
    rowh = {}
    try:
        for k, dim in (ws.row_dimensions or {}).items():
            if dim.height and int(k) - 1 < max_rows:
                rowh[str(int(k) - 1)] = round(float(dim.height), 1)
    except Exception:
        pass
    freeze = ''
    try:
        if ws.freeze_panes:
            freeze = str(ws.freeze_panes)
    except Exception:
        pass
    return {'name': ws.title, 'maxRow': max_row, 'maxCol': max_col, 'rows': rows, 'cols': cols,
            'truncated': (max_row > rows or max_col > cols), 'cells': cells, 'merges': merges,
            'colWidths': colw, 'rowHeights': rowh, 'freeze': freeze}


def read_xlsx(full, ext):
    wb_val = None
    try:
        wb = load_workbook(full, data_only=False)
    except Exception as ex:
        return {'kind': 'sheet', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': False, 'error': '无法打开工作簿：' + str(ex)[:160], 'sheets': []}
    try:
        if os.path.getsize(full) < 20 * 1024 * 1024:
            try:
                wb_val = load_workbook(full, data_only=True, read_only=True)
            except Exception:
                wb_val = None
    except Exception:
        wb_val = None
    sheets = []
    for ws in wb.worksheets[:30]:
        try:
            sheets.append(_read_xlsx_sheet(wb, wb_val, ws))
        except Exception as ex:
            sheets.append({'name': ws.title, 'maxRow': 0, 'maxCol': 0, 'rows': 0, 'cols': 0, 'cells': {}, 'error': str(ex)[:120]})
    try:
        wb.close()
    except Exception:
        pass
    if wb_val is not None:
        try:
            wb_val.close()
        except Exception:
            pass
    return {'kind': 'sheet', 'path': full, 'name': os.path.basename(full), 'ext': ext,
            'editable': True, 'sheets': sheets, 'active': 0, 'downloadUrl': file_url(full)}


def read_xls(full):
    import xlrd
    try:
        wb = xlrd.open_workbook(full)
    except Exception as ex:
        return {'kind': 'sheet', 'path': full, 'name': os.path.basename(full), 'ext': '.xls', 'editable': False, 'error': str(ex)[:160], 'sheets': []}
    sheets = []
    for sh in wb.sheets()[:30]:
        rows = min(sh.nrows, 600)
        cols = min(sh.ncols, 80)
        cells = {}
        for r in range(rows):
            for c in range(cols):
                try:
                    cell = sh.cell(r, c)
                    v = cell.value
                    if cell.ctype == 3:
                        try:
                            dt = xlrd.xldate_as_datetime(v, wb.datemode)
                            v = dt.strftime('%Y-%m-%d') if dt.hour == 0 and dt.minute == 0 else dt.strftime('%Y-%m-%d %H:%M')
                        except Exception:
                            pass
                    if v is None or v == '':
                        continue
                    s = {}
                    try:
                        xf = wb.xf_list[cell.xf_index]
                        font = wb.font_list[xf.font_index]
                        if font.bold: s['b'] = 1
                        if font.italic: s['i'] = 1
                    except Exception:
                        pass
                    rec = {'v': _json_val(v)}
                    if s:
                        rec['s'] = s
                    cells['%d,%d' % (r, c)] = rec
                except Exception:
                    continue
        sheets.append({'name': sh.name, 'maxRow': sh.nrows, 'maxCol': sh.ncols, 'rows': rows, 'cols': cols,
                       'truncated': sh.nrows > rows or sh.ncols > cols, 'cells': cells, 'merges': [],
                       'colWidths': {}, 'rowHeights': {}, 'freeze': ''})
    return {'kind': 'sheet', 'path': full, 'name': os.path.basename(full), 'ext': '.xls', 'editable': False,
            'readonlyReason': '旧版 .xls 为只读预览，点击「转为 .xlsx 副本」后可编辑', 'sheets': sheets, 'active': 0,
            'downloadUrl': file_url(full)}


def read_csv(full):
    raw = None
    for enc in ('utf-8-sig', 'utf-8', 'gb18030', 'gbk', 'latin-1'):
        try:
            raw = open(full, 'r', encoding=enc, newline='').read()
            break
        except Exception:
            continue
    if raw is None:
        raw = ''
    rows = list(csv.reader(io.StringIO(raw)))
    maxr = min(len(rows), 600)
    maxc = max([len(r) for r in rows[:maxr]] + [0])
    maxc = min(maxc, 80)
    cells = {}
    for r in range(maxr):
        for c in range(min(len(rows[r]), maxc)):
            if rows[r][c] != '':
                cells['%d,%d' % (r, c)] = {'v': rows[r][c]}
    return {'kind': 'sheet', 'path': full, 'name': os.path.basename(full), 'ext': '.csv', 'editable': True,
            'sheets': [{'name': 'CSV', 'maxRow': len(rows), 'maxCol': max([len(r) for r in rows] + [0]),
                        'rows': maxr, 'cols': maxc, 'truncated': len(rows) > maxr,
                        'cells': cells, 'merges': [], 'colWidths': {}, 'rowHeights': {}, 'freeze': ''}],
            'active': 0, 'downloadUrl': file_url(full)}


def read_sheet(full, ext):
    if ext in ('.xlsx', '.xlsm'):
        return read_xlsx(full, ext)
    if ext == '.xls':
        return read_xls(full)
    if ext == '.csv':
        return read_csv(full)
    return {'kind': 'sheet', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': False, 'error': '不支持的表格格式', 'sheets': []}


def _apply_style(cell, s):
    if not isinstance(s, dict):
        return
    f = cell.font
    color = s.get('c') or (f.color.rgb[-6:] if f and f.color and getattr(f.color, 'type', '') == 'rgb' and f.color.rgb else None)
    font_kwargs = {'name': f.name if f else None, 'bold': bool(s.get('b', False)), 'italic': bool(s.get('i', False)),
                   'underline': 'single' if s.get('u') else None,
                   'size': s.get('sz') if s.get('sz') else (float(f.size) if f and f.size else 11)}
    if color:
        font_kwargs['color'] = color if str(color).startswith('#') or len(str(color)) == 6 else str(color).lstrip('#')
        # openpyxl accepts 'RRGGBB' or '#'? use RRGGBB
        if str(font_kwargs['color']).startswith('#'):
            font_kwargs['color'] = str(font_kwargs['color'])[1:]
    cell.font = Font(**font_kwargs)
    if s.get('bg'):
        bg = str(s['bg']).lstrip('#')
        cell.fill = PatternFill('solid', fgColor=bg)
    al = s.get('al') or 'general'
    cell.alignment = Alignment(horizontal=(None if al == 'general' else al), vertical=s.get('va') or None,
                               wrap_text=bool(s.get('w')))
    if s.get('bd'):
        thin = Side(style='thin', color='FF000000')
        cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)


def save_sheet(path, patches=None, ops=None):
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在或路径非法'}
    ext = os.path.splitext(full)[1].lower()
    if ext == '.xls':
        return {'ok': False, 'error': '旧版 .xls 只读，请先转为 .xlsx 副本再编辑'}
    target = ensure_editable(full)
    copied = os.path.normcase(target) != os.path.normcase(full)
    if copied:
        shutil.copy2(full, target)
    _make_writable(target)
    _backup(target)
    patches = patches or []
    ops = ops or []
    if ext == '.csv':
        rows = [list(r) for r in csv.reader(io.StringIO(open(target, 'r', encoding='utf-8-sig', errors='replace').read()))]
        for p in patches:
            r, c = int(p.get('r', 0)), int(p.get('c', 0))
            while len(rows) <= r: rows.append([])
            while len(rows[r]) <= c: rows[r].append('')
            rows[r][c] = '' if p.get('v') is None else str(p.get('v'))
        with open(target, 'w', encoding='utf-8-sig', newline='') as f:
            csv.writer(f).writerows(rows)
        return {'ok': True, 'path': target, 'name': os.path.basename(target), 'changed': len(patches)}
    wb = load_workbook(target, keep_vba=(ext == '.xlsm'), data_only=False)
    changed = 0
    for op in ops:
        typ = op.get('type')
        ws = wb[op.get('sheet')] if op.get('sheet') in wb.sheetnames else wb.active
        idx = int(op.get('index', 0)) + 1
        cnt = max(1, int(op.get('count', 1)))
        try:
            if typ == 'insert_row':
                ws.insert_rows(idx, cnt)
            elif typ == 'delete_row':
                ws.delete_rows(idx, cnt)
            elif typ == 'insert_col':
                ws.insert_cols(idx, cnt)
            elif typ == 'delete_col':
                ws.delete_cols(idx, cnt)
            elif typ == 'add_sheet':
                name = op.get('name') or ('Sheet%d' % (len(wb.sheetnames) + 1))
                wb.create_sheet(title=name[:31])
            elif typ == 'delete_sheet':
                if len(wb.sheetnames) > 1:
                    wb.remove(ws)
            changed += 1
        except Exception:
            pass
    for p in patches:
        sname = p.get('sheet')
        ws = wb[sname] if sname in wb.sheetnames else wb.active
        r, c = int(p.get('r', 0)) + 1, int(p.get('c', 0)) + 1
        if r < 1 or c < 1 or r > 100000 or c > 1000:
            continue
        cell = ws.cell(row=r, column=c)
        if p.get('f'):
            fv = str(p.get('f'))
            if not fv.startswith('='):
                fv = '=' + fv
            cell.value = fv
        elif 'v' in p:
            v = p.get('v')
            if isinstance(v, str) and re.match(r'^-?\d+(\.\d+)?$', v.strip()) and len(v.strip()) < 15:
                try:
                    v = float(v) if '.' in v else int(v)
                except Exception:
                    pass
            cell.value = v
        if 's' in p:
            try:
                _apply_style(cell, p.get('s'))
            except Exception:
                pass
        changed += 1
    tmp = target + '.tmp.xlsx'
    wb.save(tmp)
    try:
        wb.close()
    except Exception:
        pass
    _safe_replace(tmp, target)
    return {'ok': True, 'path': target, 'name': os.path.basename(target), 'changed': changed}


def xls_to_xlsx(path):
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在或路径非法'}
    import xlrd
    wb0 = xlrd.open_workbook(full)
    wb = Workbook()
    wb.remove(wb.active)
    for sh in wb0.sheets()[:30]:
        ws = wb.create_sheet(title=sh.name[:31] or 'Sheet')
        for r in range(sh.nrows):
            for c in range(sh.ncols):
                cell = sh.cell(r, c)
                v = cell.value
                if cell.ctype == 3:
                    try:
                        dt = xlrd.xldate_as_datetime(v, wb0.datemode)
                        v = dt.strftime('%Y-%m-%d') if dt.hour == 0 and dt.minute == 0 else dt.strftime('%Y-%m-%d %H:%M')
                    except Exception:
                        pass
                if v not in (None, ''):
                    ws.cell(row=r + 1, column=c + 1, value=v)
    _ensure_dirs()
    dest = _unique_path(OFFICE_DIR, os.path.splitext(os.path.basename(full))[0] + '.xlsx')
    wb.save(dest)
    return {'ok': True, 'path': dest, 'name': os.path.basename(dest)}


# ---------------- PPT ----------------

def _ppt_color(c):
    try:
        if c is None:
            return ''
        if getattr(c, 'type', None) == 'RGB' and getattr(c, 'rgb', None):
            return '#' + str(c.rgb)
    except Exception:
        pass
    return ''


def read_pptx(full, ext):
    from pptx import Presentation
    from pptx.util import Emu
    src = full
    converted = False
    if ext == '.ppt':
        conv = convert_ppt_to_pptx(full)
        if not conv:
            return {'kind': 'slides', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': False,
                    'error': '旧版 .ppt 无法解析：本机 PowerPoint 转换不可用，请下载后另存为 .pptx 再上传', 'slides': []}
        src = conv
        converted = True
    try:
        prs = Presentation(src)
    except Exception as ex:
        return {'kind': 'slides', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': False, 'error': str(ex)[:160], 'slides': []}
    W = float(prs.slide_width or 12192000)
    H = float(prs.slide_height or 6858000)
    slides = []
    for idx, slide in enumerate(prs.slides):
        if idx >= 100:
            break
        bg = '#ffffff'
        try:
            fill = slide.background.fill
            if fill.type is not None:
                c = _ppt_color(getattr(fill, 'fore_color', None))
                if c:
                    bg = c
        except Exception:
            pass
        shapes = []
        for sh in slide.shapes:
            try:
                rec = {'id': sh.shape_id, 'name': sh.name, 'x': round(float(sh.left or 0) / W, 4), 'y': round(float(sh.top or 0) / H, 4),
                       'w': round(float(sh.width or 0) / W, 4), 'h': round(float(sh.height or 0) / H, 4), 'kind': 'other', 'text': ''}
                if sh.shape_type == 13 or sh.__class__.__name__ == 'Picture':
                    rec['kind'] = 'pic'
                    try:
                        img = sh.image
                        if len(img.blob) <= 2 * 1024 * 1024:
                            rec['img'] = 'data:%s;base64,%s' % (img.content_type or 'image/png', base64.b64encode(img.blob).decode('ascii'))
                    except Exception:
                        pass
                elif getattr(sh, 'has_text_frame', False) and sh.has_text_frame:
                    tf = sh.text_frame
                    txt = tf.text or ''
                    rec['kind'] = 'text'
                    rec['text'] = txt
                    rec['paragraphs'] = [{'text': p.text, 'level': p.level,
                                          'align': str(p.alignment) if p.alignment is not None else ''} for p in tf.paragraphs]
                    font_style = {}
                    try:
                        if tf.paragraphs and tf.paragraphs[0].runs:
                            r0 = tf.paragraphs[0].runs[0]
                            if r0.font.size:
                                font_style['sizePt'] = round(r0.font.size.pt, 1)
                            if r0.font.bold:
                                font_style['bold'] = 1
                            col = _ppt_color(r0.font.color) if r0.font.color else ''
                            if col:
                                font_style['color'] = col
                            if r0.font.name:
                                font_style['font'] = r0.font.name
                        if tf.paragraphs:
                            p0 = tf.paragraphs[0]
                            if p0.alignment is not None:
                                font_style['align'] = 'center' if str(p0.alignment).startswith('CENTER') else ('right' if str(p0.alignment).startswith('RIGHT') else 'left')
                    except Exception:
                        pass
                    rec['font'] = font_style
                    rec['anchor'] = str(tf.vertical_anchor) if getattr(tf, 'vertical_anchor', None) is not None else ''
                elif getattr(sh, 'has_table', False) and sh.has_table:
                    rec['kind'] = 'table'
                    rec['rows'] = [[c.text or '' for c in row.cells] for row in sh.table.rows]
                shapes.append(rec)
            except Exception:
                continue
        notes = ''
        try:
            if slide.has_notes_slide:
                notes = slide.notes_slide.notes_text_frame.text or ''
        except Exception:
            pass
        slides.append({'index': idx, 'bg': bg, 'shapes': shapes, 'notes': notes})
    return {'kind': 'slides', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': True,
            'widthIn': round(W / 914400.0, 2), 'heightIn': round(H / 914400.0, 2),
            'convertedFrom': os.path.basename(full) if converted else '',
            'slides': slides, 'slideCount': len(prs.slides), 'downloadUrl': file_url(full)}


def save_slides(path, patches=None):
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在或路径非法'}
    ext = os.path.splitext(full)[1].lower()
    if ext == '.ppt':
        return {'ok': False, 'error': '旧版 .ppt 只读，请另存为 .pptx 副本后编辑'}
    target = ensure_editable(full)
    copied = os.path.normcase(target) != os.path.normcase(full)
    if copied:
        shutil.copy2(full, target)
    _make_writable(target)
    _backup(target)
    from pptx import Presentation
    prs = Presentation(target)
    changed = 0
    for p in patches or []:
        try:
            si = int(p.get('slide'))
            sid = p.get('shapeId')
            sname = p.get('shapeName')
            if si < 0 or si >= len(prs.slides):
                continue
            slide = prs.slides[si]
            shape = None
            for sh in slide.shapes:
                if (sid is not None and str(sh.shape_id) == str(sid)) or (sname and sh.name == sname):
                    shape = sh
                    break
            if shape is None or not getattr(shape, 'has_text_frame', False) or not shape.has_text_frame:
                continue
            text = str(p.get('text') if p.get('text') is not None else '')
            if (shape.text_frame.text or '') == text:
                continue
            # 保留原首段字体格式
            font_snap = {}
            try:
                if shape.text_frame.paragraphs and shape.text_frame.paragraphs[0].runs:
                    r0 = shape.text_frame.paragraphs[0].runs[0]
                    font_snap = {'size': r0.font.size, 'bold': r0.font.bold, 'name': r0.font.name,
                                 'color': (r0.font.color.rgb if r0.font.color and r0.font.color.type == 'RGB' else None)}
            except Exception:
                pass
            shape.text_frame.text = text
            if font_snap:
                try:
                    for para in shape.text_frame.paragraphs:
                        for run in para.runs:
                            if font_snap.get('size') is not None: run.font.size = font_snap['size']
                            if font_snap.get('bold') is not None: run.font.bold = font_snap['bold']
                            if font_snap.get('name'): run.font.name = font_snap['name']
                            if font_snap.get('color'):
                                from pptx.dml.color import RGBColor
                                run.font.color.rgb = font_snap['color']
                except Exception:
                    pass
            changed += 1
        except Exception:
            continue
    tmp = target + '.tmp.pptx'
    prs.save(tmp)
    _safe_replace(tmp, target)
    return {'ok': True, 'path': target, 'name': os.path.basename(target), 'changed': changed}


# ---------------- PDF ----------------

def read_pdf(full, ext):
    import fitz
    try:
        doc = fitz.open(full)
    except Exception as ex:
        return {'kind': 'pdf', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': False, 'error': str(ex)[:160], 'pages': 0, 'thumbs': []}
    pages = doc.page_count
    thumbs = []
    max_thumb = 40
    for i in range(min(pages, max_thumb)):
        try:
            page = doc[i]
            rect = page.rect
            zoom = 120.0 / max(1.0, rect.width)
            pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            thumbs.append({'i': i, 'w': round(rect.width, 1), 'h': round(rect.height, 1),
                           'rot': page.rotation or 0,
                           'img': 'data:image/png;base64,' + base64.b64encode(pix.tobytes('png')).decode('ascii')})
        except Exception:
            continue
    info = {}
    try:
        info = {k: v for k, v in (doc.metadata or {}).items() if k in ('title', 'author', 'subject', 'creator', 'producer') and v}
    except Exception:
        pass
    doc.close()
    return {'kind': 'pdf', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': True,
            'pages': pages, 'thumbs': thumbs, 'thumbLimit': max_thumb, 'meta': info,
            'url': file_url(full, inline=True), 'downloadUrl': file_url(full), 'size': os.path.getsize(full)}


def pdf_op(path, op, page=None, deg=90):
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在或路径非法'}
    if os.path.splitext(full)[1].lower() != '.pdf':
        return {'ok': False, 'error': '不是 PDF 文件'}
    target = ensure_editable(full)
    copied = os.path.normcase(target) != os.path.normcase(full)
    if copied:
        shutil.copy2(full, target)
    _make_writable(target)
    _backup(target)
    import fitz
    doc = fitz.open(target)
    try:
        page = int(page) if page is not None else 0
        if op == 'rotate':
            if 0 <= page < doc.page_count:
                doc[page].set_rotation((doc[page].rotation + int(deg)) % 360)
        elif op == 'delete':
            if 0 <= page < doc.page_count and doc.page_count > 1:
                doc.delete_page(page)
        elif op == 'rotate_all':
            for p in doc:
                p.set_rotation((p.rotation + int(deg)) % 360)
        elif op == 'insert_blank':
            idx = max(0, min(page + 1, doc.page_count))
            doc.new_page(pno=idx, width=595, height=842)
        tmp = target + '.tmp.pdf'
        doc.save(tmp, garbage=3, deflate=True)
    finally:
        doc.close()
    _safe_replace(tmp, target)
    return {'ok': True, 'path': target, 'name': os.path.basename(target)}


# ---------------- 原版式预览（Office 导出 PDF） ----------------

def _office_procs():
    try:
        import psutil
        return set(p.pid for p in psutil.process_iter(['name']) if (p.info.get('name') or '').upper() in ('WINWORD.EXE', 'EXCEL.EXE', 'POWERPNT.EXE'))
    except Exception:
        return set()


def _cleanup_new_office(before):
    try:
        import psutil
        time.sleep(0.35)
        new = _office_procs() - set(before or [])
        for pid in new:
            try:
                p = psutil.Process(pid)
                p.kill()
            except Exception:
                pass
    except Exception:
        pass


_PREVIEW_LOCK = threading.Lock()


def render_preview_pdf(path):
    """串行执行 Office 原版式 PDF 转换，避免并发启动多个 Word/Excel/PowerPoint COM 实例冲突。"""
    with _PREVIEW_LOCK:
        return _render_preview_pdf_impl(path)


def _render_preview_pdf_impl(path):
    """用本机 Office 将 Word/Excel/PPT 按源文件原版式导出为 PDF（带缓存），用于原版预览。"""
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在或路径非法'}
    ext = os.path.splitext(full)[1].lower()
    if ext not in ('.docx', '.doc', '.xlsx', '.xlsm', '.xls', '.pptx', '.ppt'):
        return {'ok': False, 'error': '该格式不支持原版式 PDF 预览'}
    _ensure_dirs()
    pdir = os.path.join(CACHE_DIR, 'preview-pdf')
    os.makedirs(pdir, exist_ok=True)
    try:
        st = os.stat(full)
        key = hashlib.md5((os.path.abspath(full) + '|' + str(st.st_size) + '|' + str(st.st_mtime)).encode('utf-8', 'ignore')).hexdigest()
    except Exception as ex:
        return {'ok': False, 'error': str(ex)}
    out = os.path.join(pdir, key + '.pdf')
    if not (os.path.isfile(out) and os.path.getsize(out) > 0):
        tmp = out + '.tmp.pdf'
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
            try:
                import pythoncom
                pythoncom.CoInitialize()
            except Exception:
                pass
            before_office = _office_procs()
            if ext in ('.docx', '.doc'):
                import win32com.client
                app = win32com.client.DispatchEx('Word.Application')
                app.Visible = False
                app.DisplayAlerts = 0
                doc = None
                try:
                    try:
                        app.Options.UpdateLinksAtOpen = False
                    except Exception:
                        pass
                    doc = app.Documents.Open(os.path.abspath(full), ConfirmConversions=False, ReadOnly=True,
                                             AddToRecentFiles=False, Visible=False)
                    doc.ExportAsFixedFormat(OutputFileName=tmp, ExportFormat=17, OpenAfterExport=False, OptimizeFor=0)
                finally:
                    if doc is not None:
                        try:
                            doc.Close(False)
                        except Exception:
                            pass
                    try:
                        app.Quit(False)
                    except Exception:
                        pass
                    _cleanup_new_office(before_office)
            elif ext in ('.xlsx', '.xlsm', '.xls'):
                import win32com.client
                app = win32com.client.DispatchEx('Excel.Application')
                app.Visible = False
                app.DisplayAlerts = False
                wb = None
                try:
                    wb = app.Workbooks.Open(os.path.abspath(full), ReadOnly=True, UpdateLinks=0)
                    wb.ExportAsFixedFormat(0, tmp)
                finally:
                    if wb is not None:
                        try:
                            wb.Close(False)
                        except Exception:
                            pass
                    try:
                        app.Quit()
                    except Exception:
                        pass
                    _cleanup_new_office(before_office)
            else:
                import win32com.client
                app = win32com.client.DispatchEx('PowerPoint.Application')
                pres = None
                try:
                    pres = app.Presentations.Open(os.path.abspath(full), ReadOnly=True, Untitled=False, WithWindow=False)
                    try:
                        pres.ExportAsFixedFormat(tmp, 2)
                    except Exception:
                        pres.SaveAs(tmp, 32)
                finally:
                    if pres is not None:
                        try:
                            pres.Close()
                        except Exception:
                            pass
                    try:
                        app.Quit()
                    except Exception:
                        pass
                    _cleanup_new_office(before_office)
            if not (os.path.isfile(tmp) and os.path.getsize(tmp) > 0):
                return {'ok': False, 'error': 'Office 原版式导出未生成 PDF'}
            os.replace(tmp, out)
        except Exception as ex:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except Exception:
                pass
            return {'ok': False, 'error': '原版式预览转换失败：' + str(ex)[:240]}
    url = file_url(out, inline=True)
    pages = 0
    try:
        import fitz
        d = fitz.open(out)
        pages = d.page_count
        d.close()
    except Exception:
        pass
    return {'ok': True, 'path': out, 'url': url, 'pages': pages, 'name': os.path.basename(full), 'sourcePath': full, 'sourceExt': ext}


# ---------------- 统一读取入口 ----------------

def read_file(path):
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在或路径非法'}
    ext = os.path.splitext(full)[1].lower()
    try:
        if ext == '.docx' or ext == '.doc':
            model = read_word(full, ext)
        elif ext in SHEET_EXTS:
            model = read_sheet(full, ext)
        elif ext in SLIDE_EXTS:
            model = read_pptx(full, ext)
        elif ext in PDF_EXTS:
            model = read_pdf(full, ext)
        elif ext in ('.txt', '.md'):
            enc = 'utf-8'
            txt = open(full, 'r', encoding=enc, errors='replace').read()
            model = {'kind': 'text', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': True,
                     'text': txt, 'downloadUrl': file_url(full)}
        elif ext in IMG_EXTS:
            model = {'kind': 'image', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': False,
                     'url': file_url(full, inline=True), 'downloadUrl': file_url(full)}
        else:
            model = {'kind': 'file', 'path': full, 'name': os.path.basename(full), 'ext': ext, 'editable': False,
                     'error': '该格式暂不支持在线预览，请下载后使用本机软件打开', 'downloadUrl': file_url(full)}
        model['ok'] = True
        model['displayPath'] = os.path.relpath(full, WORKBENCH).replace('\\', '/') if _under_office(full) or full.startswith(os.path.abspath(WORKBENCH)) else full
        model['inOffice'] = _under_office(full)
        return model
    except Exception as ex:
        import traceback
        return {'ok': False, 'error': str(ex), 'trace': traceback.format_exc()[-800:]}


def open_external_note(path):
    full = office_abs(path)
    if not full:
        return {'ok': False, 'error': '文件不存在'}
    return {'ok': True, 'path': full}
