# -*- coding: utf-8 -*-
"""工程知识库引擎（Knowledge Hub）。

- 全量目录扫描：把工作文件库（E:\\工作文件库）逐个文件登记入库（14k+ 文件）
- 内容抽取与分块：docx / pdf / xlsx / xls / pptx / csv / txt / md 抽取正文并切块
- SQLite + FTS5(trigram) 持久化检索，支持中文关键词、按扩展名/目录/分类过滤
- 为 Open WebUI 等开源知识库提供抽取文本与同步数据源

只读取源文件，不修改原文件；所有状态保存在 knowledge-hub/knowledge.db。
"""
import os
import re
import json
import time
import sqlite3
import datetime
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
_LEGACY_WORKBENCH = r'E:\DeepSeek工作区\engineering-workbench'
WORKBENCH = os.environ.get('ENG_WORKBENCH') or _LEGACY_WORKBENCH
KB_ROOT = os.path.join(WORKBENCH, 'knowledge-hub')
DB_PATH = os.path.join(KB_ROOT, 'knowledge.db')
DOC_CACHE = os.path.join(KB_ROOT, 'doc-cache')
_LEGACY_WORKLIB = r'E:\工作文件库'
WORKLIB = os.environ.get('ENG_WORKLIB') or (_LEGACY_WORKLIB if os.path.isdir(_LEGACY_WORKLIB) else os.path.join(KB_ROOT, 'library'))
# 方案知识库范围：只收录方案编制直接相关的目录（方案模板/参考方案/管理手册/科技质量表单/根目录质量通病文件）
PLAN_FOLDERS = ('中建八局方案编制模板', '参考方案文件', '中建八局管理手册',
                '20260304_科技质量手册表单模板-2025版本', '根目录')


def in_plan_scope(folder):
    return (folder or '') in PLAN_FOLDERS

_WORD_APP = None
_WORD_PID = None
_WORD_USES = 0
DOC_TIMEOUT = 40


def _get_word():
    """惰性启动本机 Word COM，用于抽取旧版 .doc 正文（只读打开，不修改原文件）。"""
    global _WORD_APP, _WORD_PID
    if _WORD_APP is not None:
        return _WORD_APP
    import win32com.client
    import pythoncom
    try:
        import psutil
        before = set(p.pid for p in psutil.process_iter(['name']) if (p.info.get('name') or '').upper() == 'WINWORD.EXE')
    except Exception:
        before = set()
    pythoncom.CoInitialize()
    try:
        app = win32com.client.DispatchEx('Word.Application')
        app.Visible = False
        app.DisplayAlerts = 0
        try:
            app.Options.UpdateLinksAtOpen = False
        except Exception:
            pass
        pid = None
        try:
            import psutil
            after = set(p.pid for p in psutil.process_iter(['name']) if (p.info.get('name') or '').upper() == 'WINWORD.EXE')
            new = list(after - before)
            pid = new[0] if new else None
        except Exception:
            pid = None
        _WORD_APP = app
        _WORD_PID = pid
        return app
    except Exception:
        _WORD_APP = None
        _WORD_PID = None
        raise


def _kill_word():
    global _WORD_APP, _WORD_PID
    pid = _WORD_PID
    try:
        if pid:
            import psutil
            psutil.Process(pid).kill()
        else:
            try:
                if _WORD_APP is not None:
                    _WORD_APP.Quit(False)
            except Exception:
                pass
    except Exception:
        pass
    _WORD_APP = None
    _WORD_PID = None


def shutdown_word():
    global _WORD_APP, _WORD_PID
    if _WORD_APP is not None:
        try:
            _WORD_APP.Quit(False)
        except Exception:
            pass
        _WORD_APP = None
        _WORD_PID = None

CHUNK_SIZE = 700
CHUNK_OVERLAP = 80
MAX_CHARS = 120000

TEXT_EXTS = ('.docx', '.pdf', '.xlsx', '.xlsm', '.xls', '.pptx', '.csv', '.txt', '.md', '.json', '.xml', '.html', '.htm', '.rtf')
OFFICE_EXTS = ('.docx', '.doc', '.xlsx', '.xlsm', '.xls', '.pptx', '.ppt', '.pdf', '.csv', '.txt', '.md')

CATEGORY_RULES = [
    ('方案模板', ['模板', '范本', '样板', '范例']),
    ('管理手册', ['管理手册', '手册', '管理制度', '管理办法', '管理规定', '制度']),
    ('质量通病', ['质量通病', '质量问题', '质量防治', '预防控制', '质量标准化', '质量手册', '质量提升']),
    ('技术交底', ['交底']),
    ('应急预案', ['应急预案', '应急', '预案', '防汛', '防台', '防暑']),
    ('施工方案', ['施工方案', '专项方案', '施工组织设计', '施组', '方案']),
    ('表单台账', ['表单', '表格', '记录表', '台账', '检查表', '验收表', '会签']),
    ('测量试验', ['测量', '试验', '检测', '检验批', '送检']),
    ('图纸', ['.dwg', '图纸', '大样', '节点']),
]
TAG_WORDS = ['方案', '模板', '管理手册', '质量通病', '质量', '安全', '技术交底', '施工组织设计', '应急预案',
             '脚手架', '临时用电', '装饰装修', '室外照明', '照明亮化', '给排水', '通风空调', '消防', '智能化',
             '钢结构', '幕墙', '屋面', '防水', '测量', '试验检测', '检验批', '进度计划', '成本', 'BIM', '创优',
             '市政', '道路', '桥梁', '绿化', '景观', '基坑', '起重吊装', '机电安装', '表单', '台账']


def _now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def _connect():
    os.makedirs(KB_ROOT, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('PRAGMA synchronous=NORMAL')
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = _connect()
    con.executescript('''
    CREATE TABLE IF NOT EXISTS docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        path TEXT UNIQUE NOT NULL,
        rel_path TEXT,
        name TEXT,
        ext TEXT,
        size INTEGER DEFAULT 0,
        mtime REAL DEFAULT 0,
        folder TEXT,
        subdir TEXT,
        category TEXT,
        tags TEXT,
        priority INTEGER DEFAULT 3,
        content_status TEXT DEFAULT 'pending',
        title TEXT,
        text_len INTEGER DEFAULT 0,
        chunks INTEGER DEFAULT 0,
        indexed_at TEXT,
        error TEXT,
        created_at TEXT,
        plan_scope INTEGER DEFAULT 0
    );
    CREATE INDEX IF NOT EXISTS idx_docs_ext ON docs(ext);
    CREATE INDEX IF NOT EXISTS idx_docs_folder ON docs(folder);
    CREATE INDEX IF NOT EXISTS idx_docs_cat ON docs(category);
    CREATE INDEX IF NOT EXISTS idx_docs_status ON docs(content_status);
    CREATE INDEX IF NOT EXISTS idx_docs_priority ON docs(priority);
    CREATE TABLE IF NOT EXISTS chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_id INTEGER NOT NULL,
        seq INTEGER,
        heading TEXT,
        text TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
    CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
    ''')
    try:
        con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, doc_id UNINDEXED, chunk_id UNINDEXED, tokenize='trigram')")
    except Exception:
        try:
            con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, doc_id UNINDEXED, chunk_id UNINDEXED)")
        except Exception:
            pass
    cols = [r['name'] for r in con.execute('PRAGMA table_info(docs)').fetchall()]
    if 'plan_scope' not in cols:
        con.execute('ALTER TABLE docs ADD COLUMN plan_scope INTEGER DEFAULT 0')
    con.execute('CREATE INDEX IF NOT EXISTS idx_docs_plan ON docs(plan_scope)')
    if _meta_get(con, 'plan_scope_mig') != 2:
        marks = ','.join('?' * len(PLAN_FOLDERS))
        con.execute('UPDATE docs SET plan_scope=CASE WHEN folder IN (%s) THEN 1 ELSE 0 END' % marks, PLAN_FOLDERS)
        _meta_set(con, 'plan_scope_mig', 2)
    con.commit()
    con.close()


def _meta_get(con, k, default=None):
    r = con.execute('SELECT v FROM meta WHERE k=?', (k,)).fetchone()
    if not r:
        return default
    try:
        return json.loads(r['v'])
    except Exception:
        return r['v']


def _meta_set(con, k, v):
    con.execute('INSERT INTO meta(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v',
                (k, json.dumps(v, ensure_ascii=False)))


def classify(name, folder, ext):
    low = (name + ' ' + folder).lower()
    cat = '其他'
    if ext in ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'):
        cat = '图片素材'
    elif ext in ('.mp4', '.avi', '.mov', '.wmv', '.mkv', '.mp3', '.wav'):
        cat = '视频音频'
    elif ext in ('.zip', '.rar', '.7z', '.tar', '.gz'):
        cat = '压缩包'
    elif ext == '.dwg':
        cat = '图纸'
    else:
        for c, kws in CATEGORY_RULES:
            if any(k in low for k in kws):
                cat = c
                break
    tags = [w for w in TAG_WORDS if w in name]
    if not tags:
        tags = [cat]
    return cat, '、'.join(dict.fromkeys(tags))


def _priority(folder, rel):
    if folder in ('中建八局方案编制模板', '中建八局管理手册', '20260304_科技质量手册表单模板-2025版本', '根目录'):
        return 0
    if folder == '参考方案文件':
        return 1
    if folder == '微信归档':
        return 2
    return 3


def _rel_to_root(root, full):
    return os.path.relpath(full, root).replace('\\', '/')


def scan_catalog(root=None, remove_missing=True):
    """逐个扫描 root 下所有文件，登记/更新元数据。返回统计。"""
    root = os.path.abspath(root or WORKLIB)
    init_db()
    con = _connect()
    t0 = time.time()
    seen = set()
    n_new = n_upd = n_skip = 0
    total = 0
    total_size = 0
    ext_counter = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if not d.startswith('.') and d not in ('__pycache__', 'node_modules')]
        for fn in fns:
            if fn.startswith('~$') or fn.startswith('.'):
                continue
            full = os.path.join(dp, fn)
            try:
                st = os.stat(full)
            except Exception:
                continue
            if not os.path.isfile(full):
                continue
            total += 1
            total_size += st.st_size
            rel = _rel_to_root(root, full)
            seen.add(full)
            ext = os.path.splitext(fn)[1].lower()
            ext_counter[ext] = ext_counter.get(ext, 0) + 1
            parts = rel.split('/')
            folder = parts[0] if len(parts) > 1 else '根目录'
            subdir = '/'.join(parts[:-1])
            ps = 1 if in_plan_scope(folder) else 0
            row = con.execute('SELECT id, size, mtime, folder, category, tags, priority FROM docs WHERE path=?', (full,)).fetchone()
            cat, tags = classify(fn, folder, ext)
            pri = _priority(folder, rel)
            if not row:
                con.execute('''INSERT INTO docs(path, rel_path, name, ext, size, mtime, folder, subdir, category, tags, priority,
                               content_status, created_at, plan_scope) VALUES(?,?,?,?,?,?,?,?,?,?,?,'pending',?,?)''',
                            (full, rel, fn, ext, st.st_size, st.st_mtime, folder, subdir, cat, tags, pri, _now(), ps))
                n_new += 1
            else:
                changed = (int(row['size'] or 0) != st.st_size or abs(float(row['mtime'] or 0) - st.st_mtime) > 1
                           or row['folder'] != folder or row['category'] != cat or row['priority'] != pri)
                if changed:
                    con.execute('''UPDATE docs SET rel_path=?, name=?, ext=?, size=?, mtime=?, folder=?, subdir=?, category=?, tags=?, priority=?,
                                   plan_scope=?, content_status=CASE WHEN content_status='indexed' THEN 'pending' ELSE content_status END WHERE id=?''',
                                (rel, fn, ext, st.st_size, st.st_mtime, folder, subdir, cat, tags, pri, ps, row['id']))
                    n_upd += 1
                else:
                    con.execute('UPDATE docs SET plan_scope=? WHERE id=?', (ps, row['id']))
                    n_skip += 1
            if total % 1500 == 0:
                con.commit()
    removed = 0
    if remove_missing:
        rows = con.execute('SELECT id, path FROM docs').fetchall()
        for r in rows:
            if r['path'] not in seen and os.path.abspath(r['path']).startswith(root):
                con.execute('DELETE FROM chunks WHERE doc_id=?', (r['id'],))
                try:
                    con.execute('DELETE FROM chunks_fts WHERE doc_id=?', (r['id'],))
                except Exception:
                    pass
                con.execute('DELETE FROM docs WHERE id=?', (r['id'],))
                removed += 1
    summary = {'root': root, 'total': total, 'new': n_new, 'updated': n_upd, 'unchanged': n_skip,
               'removed': removed, 'sizeGB': round(total_size / 1024 ** 3, 2),
               'exts': dict(sorted(ext_counter.items(), key=lambda x: -x[1])[:24]),
               'seconds': round(time.time() - t0, 2), 'scannedAt': _now()}
    _meta_set(con, 'last_scan', summary)
    con.commit()
    con.close()
    return summary


# ---------------- 内容抽取 ----------------

def _limit(s, n=MAX_CHARS):
    s = str(s or '')
    return s if len(s) <= n else s[:n]


def extract_docx(path):
    from docx import Document
    from docx.oxml.ns import qn
    doc = Document(path)
    parts = []
    title = ''
    body = doc.element.body
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    for child in body.iterchildren():
        if child.tag == qn('w:p'):
            p = Paragraph(child, doc)
            t = (p.text or '').strip()
            if t:
                if not title and (p.style.name if p.style else '').startswith('Heading'):
                    title = t
                parts.append(t)
        elif child.tag == qn('w:tbl'):
            tb = Table(child, doc)
            rows = []
            for row in tb.rows[:120]:
                cells = [(c.text or '').replace('\n', ' ').strip() for c in row.cells]
                if any(cells):
                    rows.append(' | '.join(cells))
            if rows:
                parts.append('\n'.join(rows))
        if sum(len(x) for x in parts) > MAX_CHARS:
            break
    if not title:
        title = next((x for x in parts if 4 <= len(x) <= 80), '')
    return title, _limit('\n'.join(parts))


def extract_pdf(path):
    import fitz
    doc = fitz.open(path)
    parts = []
    if getattr(doc, 'needs_pass', False) or getattr(doc, 'is_encrypted', False):
        doc.close()
        return '', ''
    title = (doc.metadata or {}).get('title') or ''
    try:
        for i, page in enumerate(doc):
            if i >= 40:
                break
            t = page.get_text('text') or ''
            if t.strip():
                parts.append(t.strip())
            if sum(len(x) for x in parts) > MAX_CHARS:
                break
    finally:
        doc.close()
    if not title:
        title = next((x.strip() for x in ('\n'.join(parts)).splitlines() if 4 <= len(x.strip()) <= 80), '')
    return title, _limit('\n'.join(parts))


def extract_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    parts = []
    try:
        for ws in wb.worksheets[:20]:
            parts.append('【工作表】' + (ws.title or ''))
            n = 0
            for row in ws.iter_rows(values_only=True):
                vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
                if vals:
                    parts.append(' | '.join(vals))
                    n += 1
                if n >= 250 or sum(len(x) for x in parts) > MAX_CHARS:
                    break
            if sum(len(x) for x in parts) > MAX_CHARS:
                break
    finally:
        wb.close()
    return '', _limit('\n'.join(parts))


def extract_xls(path):
    import xlrd
    wb = xlrd.open_workbook(path)
    parts = []
    for sh in wb.sheets()[:20]:
        parts.append('【工作表】' + sh.name)
        for r in range(min(sh.nrows, 250)):
            vals = [str(v).strip() for v in sh.row_values(r) if str(v).strip()]
            if vals:
                parts.append(' | '.join(vals))
            if sum(len(x) for x in parts) > MAX_CHARS:
                break
        if sum(len(x) for x in parts) > MAX_CHARS:
            break
    return '', _limit('\n'.join(parts))


def extract_pptx(path):
    from pptx import Presentation
    prs = Presentation(path)
    parts = []
    title = ''
    for i, slide in enumerate(prs.slides):
        if i >= 120:
            break
        st = []
        for shape in slide.shapes:
            if hasattr(shape, 'text') and shape.text and shape.text.strip():
                st.append(shape.text.strip())
                if not title and len(shape.text.strip()) <= 60:
                    title = shape.text.strip()
        if st:
            parts.append('【第%d页】' % (i + 1) + '\n'.join(st))
        if sum(len(x) for x in parts) > MAX_CHARS:
            break
    return title, _limit('\n'.join(parts))


def extract_plain(path):
    for enc in ('utf-8', 'utf-8-sig', 'gb18030', 'gbk', 'latin-1'):
        try:
            with open(path, encoding=enc, errors='ignore') as f:
                return '', _limit(f.read(MAX_CHARS * 2))
        except Exception:
            continue
    return '', ''


def extract_doc(path):
    """抽取旧版 .doc 正文：优先读缓存，否则用 Word COM 只读打开提取文本并缓存。"""
    import hashlib
    st = os.stat(path)
    key = hashlib.md5((os.path.abspath(path) + '|' + str(st.st_size) + '|' + str(st.st_mtime)).encode('utf-8', 'ignore')).hexdigest()
    os.makedirs(DOC_CACHE, exist_ok=True)
    cp = os.path.join(DOC_CACHE, key + '.txt')
    if os.path.isfile(cp):
        try:
            raw = open(cp, 'r', encoding='utf-8', errors='replace').read()
            if raw:
                parts = raw.split('\n', 1)
                return (parts[0].strip() if parts else '', parts[1] if len(parts) > 1 else raw)
        except Exception:
            pass
    app = _get_word()
    doc = None
    timed_out = [False]
    timer = None
    if _WORD_PID:
        import threading
        def _on_timeout():
            timed_out[0] = True
            _kill_word()
        timer = threading.Timer(DOC_TIMEOUT, _on_timeout)
        timer.daemon = True
        timer.start()
    try:
        try:
            doc = app.Documents.Open(os.path.abspath(path), ConfirmConversions=False, ReadOnly=True,
                                     AddToRecentFiles=False, Visible=False)
        except Exception as ex:
            if timed_out[0]:
                raise TimeoutError('Word 打开超时（>%ds）' % DOC_TIMEOUT)
            _kill_word()
            raise ex
        try:
            text = doc.Content.Text or ''
        except Exception as ex:
            if timed_out[0]:
                raise TimeoutError('Word 提取超时（>%ds）' % DOC_TIMEOUT)
            raise ex
    finally:
        if timer is not None:
            timer.cancel()
        if doc is not None:
            try:
                doc.Close(False)
            except Exception:
                pass
        if timed_out[0]:
            _kill_word()
    global _WORD_USES
    _WORD_USES += 1
    if _WORD_USES >= 25:
        _WORD_USES = 0
        shutdown_word()
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\x07', '\t')
    text = re.sub(r'[\x00-\x06\x08\x0b\x0c\x0e-\x1f]', '', text)
    text = _limit(text)
    title = next((x.strip() for x in text.splitlines() if 4 <= len(x.strip()) <= 80), '')
    try:
        with open(cp, 'w', encoding='utf-8') as f:
            f.write((title + '\n' + text) if title else text)
    except Exception:
        pass
    return title, text


def extract_text(path, ext):
    if ext == '.doc':
        return extract_doc(path)
    if ext == '.docx':
        return extract_docx(path)
    if ext == '.pdf':
        return extract_pdf(path)
    if ext in ('.xlsx', '.xlsm'):
        return extract_xlsx(path)
    if ext == '.xls':
        return extract_xls(path)
    if ext == '.pptx':
        return extract_pptx(path)
    if ext in ('.csv', '.txt', '.md', '.json', '.xml', '.html', '.htm', '.rtf'):
        return extract_plain(path)
    return None, ''


def _split_chunks(text):
    text = re.sub(r'[ \t]+', ' ', str(text or '')).strip()
    if not text:
        return []
    paras = [p.strip() for p in re.split(r'\n{1,}', text) if p.strip()]
    chunks, buf, blen = [], [], 0
    heading = ''
    for p in paras:
        if len(p) <= 45 and (re.match(r'^(第[一二三四五六七八九十0-9]+[章节篇]|[0-9]+(\.[0-9]+)*[、.．\s]|[一二三四五六七八九十]+、)', p)):
            heading = p[:80]
        if blen + len(p) + 1 > CHUNK_SIZE and buf:
            chunks.append((heading, '\n'.join(buf)))
            # overlap: keep last ~ CHUNK_OVERLAP chars
            tail = '\n'.join(buf)[-CHUNK_OVERLAP:]
            buf = [tail] if tail else []
            blen = len(tail)
        buf.append(p)
        blen += len(p) + 1
    if buf:
        chunks.append((heading, '\n'.join(buf)))
    return [(h, c[:CHUNK_SIZE * 2]) for h, c in chunks if c.strip()]


def index_doc(doc_id, con=None):
    own = con is None
    if own:
        con = _connect()
    row = con.execute('SELECT * FROM docs WHERE id=?', (doc_id,)).fetchone()
    if not row:
        if own:
            con.close()
        return None
    path, ext = row['path'], (row['ext'] or '').lower()
    res = {'id': doc_id, 'status': 'metadata', 'chunks': 0, 'text_len': 0}
    try:
        if not os.path.isfile(path):
            raise FileNotFoundError('文件不存在')
        if ext in TEXT_EXTS or ext == '.doc':
            title, text = extract_text(path, ext)
            title = (title or '').strip() or os.path.splitext(row['name'])[0]
            chunks = _split_chunks(text)
            con.execute('DELETE FROM chunks WHERE doc_id=?', (doc_id,))
            try:
                con.execute('DELETE FROM chunks_fts WHERE doc_id=?', (doc_id,))
            except Exception:
                pass
            for seq, (hd, ck) in enumerate(chunks):
                cur = con.execute('INSERT INTO chunks(doc_id, seq, heading, text) VALUES(?,?,?,?)',
                                  (doc_id, seq, hd or '', ck))
                cid = cur.lastrowid
                try:
                    con.execute('INSERT INTO chunks_fts(text, doc_id, chunk_id) VALUES(?,?,?)', (ck, doc_id, cid))
                except Exception:
                    pass
            status = 'indexed' if chunks else 'empty'
            con.execute('UPDATE docs SET title=?, content_status=?, text_len=?, chunks=?, indexed_at=?, error=? WHERE id=?',
                        (title[:160], status, len(text or ''), len(chunks), _now(), '', doc_id))
            res = {'id': doc_id, 'status': status, 'chunks': len(chunks), 'text_len': len(text or '')}
        else:
            con.execute('UPDATE docs SET content_status=?, indexed_at=?, error=? WHERE id=?',
                        ('metadata', _now(), '', doc_id))
    except Exception as ex:
        con.execute('UPDATE docs SET content_status=?, indexed_at=?, error=? WHERE id=?',
                    ('error', _now(), str(ex)[:300], doc_id))
        res = {'id': doc_id, 'status': 'error', 'error': str(ex)[:180], 'chunks': 0, 'text_len': 0}
    con.commit()
    if own:
        con.close()
    return res


def pending_count(plan_only=True):
    init_db()
    con = _connect()
    w = "content_status IN ('pending','indexing')" + (' AND plan_scope=1' if plan_only else '')
    n = con.execute('SELECT COUNT(*) c FROM docs WHERE ' + w).fetchone()['c']
    con.close()
    return n


def run_index(limit=None, priorities=None, skip_over_mb=80, reset_stuck=True, progress=None, stop_flag=None, include_errors=False, plan_only=True):
    """后台索引 worker 调用：按优先级抽取正文并分块。默认仅处理方案知识库范围内文档。"""
    init_db()
    con = _connect()
    if reset_stuck:
        con.execute("UPDATE docs SET content_status='pending' WHERE content_status='indexing' AND plan_scope=1" if plan_only else "UPDATE docs SET content_status='pending' WHERE content_status='indexing'")
        con.commit()
    if include_errors:
        where = ["content_status IN ('pending','error')"]
    else:
        where = ["content_status='pending'"]
    if plan_only:
        where.append('plan_scope=1')
    args = []
    if priorities is not None:
        ph = ','.join('?' * len(priorities))
        where.append('priority IN (%s)' % ph)
        args += list(priorities)
    sql = 'SELECT id, name, ext, size FROM docs WHERE ' + ' AND '.join(where)
    sql += ' ORDER BY priority ASC, size ASC, id ASC'
    if limit:
        sql += ' LIMIT %d' % int(limit)
    rows = con.execute(sql, args).fetchall()
    done = ok = err = 0
    t0 = time.time()
    if progress is None:
        _meta_set(con, 'worker', {'running': True, 'startedAt': _now(), 'total': len(rows), 'done': 0,
                                  'current': '', 'ok': 0, 'error': 0, 'progressAt': _now()})
        con.commit()
    for r in rows:
        if stop_flag is not None and stop_flag():
            break
        ext = (r['ext'] or '').lower()
        if ext not in TEXT_EXTS and ext != '.doc':
            con.execute("UPDATE docs SET content_status='metadata', indexed_at=? WHERE id=?", (_now(), r['id']))
            con.commit()
            done += 1
            if progress:
                try:
                    progress(done, len(rows), r['name'], {'status': 'metadata'})
                except Exception:
                    pass
            continue
        if ext == '.pdf' and (r['size'] or 0) > skip_over_mb * 1024 * 1024:
            con.execute("UPDATE docs SET content_status='skipped', indexed_at=?, error=? WHERE id=?",
                        (_now(), '文件超过 %dMB，仅登记目录' % skip_over_mb, r['id']))
            con.commit()
            done += 1
            if progress:
                try:
                    progress(done, len(rows), r['name'], {'status': 'skipped'})
                except Exception:
                    pass
            continue
        con.execute("UPDATE docs SET content_status='indexing' WHERE id=?", (r['id'],))
        con.commit()
        out = index_doc(r['id'], con=con)
        done += 1
        if out and out.get('status') == 'error':
            err += 1
        else:
            ok += 1
        if progress:
            try:
                progress(done, len(rows), r['name'], out)
            except Exception:
                pass
        elif done % 25 == 0:
            _meta_set(con, 'worker', {'running': True, 'startedAt': _now(), 'total': len(rows), 'done': done,
                                      'current': r['name'], 'ok': ok, 'error': err, 'progressAt': _now()})
            con.commit()
    summary = {'running': False, 'total': len(rows), 'done': done, 'ok': ok, 'error': err,
               'seconds': round(time.time() - t0, 1), 'finishedAt': _now()}
    if progress is None:
        _meta_set(con, 'worker', summary)
        con.commit()
    con.close()
    return summary


# ---------------- 检索与统计 ----------------

def _doc_dict(r):
    keys = r.keys()
    return {k: r[k] for k in keys}


def stats(scope=None):
    init_db()
    con = _connect()
    w = ' WHERE plan_scope=1' if scope == 'plan' else ''
    total = con.execute('SELECT COUNT(*) c, COALESCE(SUM(size),0) s FROM docs' + w).fetchone()
    by_status = {r['content_status']: r['c'] for r in con.execute('SELECT content_status, COUNT(*) c FROM docs' + w + ' GROUP BY content_status')}
    by_cat = [{'name': r['category'], 'count': r['c']} for r in con.execute('SELECT category, COUNT(*) c FROM docs' + w + ' GROUP BY category ORDER BY c DESC')]
    by_folder = [{'name': r['folder'], 'count': r['c'], 'size': r['s']} for r in con.execute(
        'SELECT folder, COUNT(*) c, COALESCE(SUM(size),0) s FROM docs' + w + ' GROUP BY folder ORDER BY c DESC LIMIT 12')]
    by_ext = [{'ext': r['ext'], 'count': r['c']} for r in con.execute('SELECT ext, COUNT(*) c FROM docs' + w + ' GROUP BY ext ORDER BY c DESC LIMIT 20')]
    chunks = con.execute('SELECT COUNT(*) c FROM chunks' + (' WHERE doc_id IN (SELECT id FROM docs WHERE plan_scope=1)' if scope == 'plan' else '')).fetchone()['c']
    plan_total = con.execute('SELECT COUNT(*) c FROM docs WHERE plan_scope=1').fetchone()['c']
    all_total = con.execute('SELECT COUNT(*) c FROM docs').fetchone()['c']
    last_scan = _meta_get(con, 'last_scan')
    worker = _meta_get(con, 'worker')
    owui = _meta_get(con, 'owui')
    con.close()
    return {'dbPath': DB_PATH, 'root': WORKLIB, 'scope': scope or 'all', 'planTotal': plan_total, 'allTotal': all_total,
            'total': total['c'], 'sizeGB': round((total['s'] or 0) / 1024 ** 3, 2),
            'chunks': chunks, 'byStatus': by_status, 'byCategory': by_cat, 'byFolder': by_folder, 'byExt': by_ext,
            'lastScan': last_scan, 'worker': worker, 'owui': owui, 'at': _now()}


def search(q='', limit=30, offset=0, ext=None, folder=None, category=None, status=None, scope=None):
    init_db()
    con = _connect()
    q = (q or '').strip()
    limit = max(1, min(int(limit or 30), 100))
    offset = max(0, int(offset or 0))
    filters, args = [], []
    if scope == 'plan':
        filters.append('d.plan_scope=1')
    if ext:
        exts = [x.strip().lower() for x in str(ext).split(',') if x.strip()]
        filters.append('d.ext IN (%s)' % ','.join('?' * len(exts)))
        args += exts
    if folder:
        filters.append('d.folder=?')
        args.append(folder)
    if category:
        filters.append('d.category=?')
        args.append(category)
    if status:
        filters.append('d.content_status=?')
        args.append(status)
    out = []
    if q:
        like = '%' + q.replace('%', '').replace('_', '') + '%'
        # 1) 先按正文 FTS 命中（trigram，需 >=3 字符），聚合每个文档的最佳片段
        hit_ids = {}
        if len(q) >= 3:
            try:
                rows = con.execute('''SELECT f.doc_id, f.chunk_id, bm25(chunks_fts) AS score, snippet(chunks_fts, 0, '<mark>', '</mark>', '…', 18) AS sn
                                      FROM chunks_fts f WHERE chunks_fts MATCH ? ORDER BY score LIMIT 300''',
                                   ('"' + q.replace('"', '""') + '"',)).fetchall()
                for r in rows:
                    did = r['doc_id']
                    if did not in hit_ids:
                        hit_ids[did] = {'score': float(r['score'] or 0), 'snippet': r['sn'] or ''}
            except Exception:
                hit_ids = {}
        elif len(q) >= 1:
            # 1~2 字短词：trigram 不支持，退化为 chunks 正文 LIKE 命中
            try:
                rows = con.execute('SELECT doc_id, text FROM chunks WHERE text LIKE ? LIMIT 300', (like,)).fetchall()
                for r in rows:
                    did = r['doc_id']
                    if did not in hit_ids:
                        tx = r['text'] or ''
                        pos = tx.find(q)
                        sn = tx[max(0, pos - 40): pos + 140] if pos >= 0 else tx[:180]
                        hit_ids[did] = {'score': 0.0, 'snippet': sn + ('…' if len(tx) > 180 else '')}
            except Exception:
                hit_ids = {}
        # 2) 标题/路径 LIKE 命中
        tfilters = list(filters)
        targs = list(args)
        tfilters.append('(d.name LIKE ? OR d.rel_path LIKE ? OR d.tags LIKE ?)')
        targs += [like, like, like]
        trows = con.execute('SELECT d.* FROM docs d WHERE ' + ' AND '.join(tfilters) +
                            ' ORDER BY d.priority ASC, d.mtime DESC LIMIT 200', targs).fetchall()
        tmap = {r['id']: r for r in trows}
        # 合并排序：标题命中优先，再正文命中
        ordered = []
        for r in trows:
            ordered.append((0 if r['name'] and q in r['name'] else 1, r['id']))
        for did, info in hit_ids.items():
            if did not in tmap:
                fro = []
                fa = []
                if ext:
                    exts = [x.strip().lower() for x in str(ext).split(',') if x.strip()]
                    fro.append('ext IN (%s)' % ','.join('?' * len(exts))); fa += exts
                if folder: fro.append('folder=?'); fa.append(folder)
                if category: fro.append('category=?'); fa.append(category)
                if status: fro.append('content_status=?'); fa.append(status)
                if scope == 'plan': fro.append('plan_scope=1')
                row = con.execute('SELECT * FROM docs WHERE id=? ' + (' AND ' + ' AND '.join(fro) if fro else ''), [did] + fa).fetchone()
                if row:
                    tmap[did] = row
            ordered.append((2, did))
        seen = set()
        for _, did in ordered:
            if did in seen or did not in tmap:
                continue
            seen.add(did)
            r = tmap[did]
            info = hit_ids.get(did) or {}
            snip = info.get('snippet') or ''
            if not snip:
                ck = con.execute('SELECT text FROM chunks WHERE doc_id=? LIMIT 1', (did,)).fetchone()
                snip = (ck['text'][:180] + '…') if ck else ''
            item = _doc_dict(r)
            item['snippet'] = snip
            item['contentHit'] = did in hit_ids
            out.append(item)
            if len(out) >= limit:
                break
        total = len(ordered)
    else:
        where = (' WHERE ' + ' AND '.join(filters)) if filters else ''
        total = con.execute('SELECT COUNT(*) c FROM docs d' + where, args).fetchone()['c']
        rows = con.execute('SELECT d.* FROM docs d' + where +
                           ' ORDER BY d.priority ASC, d.mtime DESC LIMIT ? OFFSET ?', args + [limit, offset]).fetchall()
        out = [_doc_dict(r) for r in rows]
    con.close()
    return {'q': q, 'total': total, 'items': out, 'limit': limit, 'offset': offset}


def doc_detail(doc_id=None, path=None):
    init_db()
    con = _connect()
    row = None
    if doc_id:
        row = con.execute('SELECT * FROM docs WHERE id=?', (int(doc_id),)).fetchone()
    elif path:
        row = con.execute('SELECT * FROM docs WHERE path=?', (os.path.abspath(path),)).fetchone()
    if not row:
        con.close()
        return None
    chunks = [{'seq': r['seq'], 'heading': r['heading'], 'text': r['text']}
              for r in con.execute('SELECT seq, heading, text FROM chunks WHERE doc_id=? ORDER BY seq LIMIT 200', (row['id'],))]
    item = _doc_dict(row)
    item['chunkPreview'] = chunks[:30]
    con.close()
    return item


def files_by_folder(folder=None, exts=None, limit=120, offset=0, scope=None):
    init_db()
    con = _connect()
    where, args = [], []
    if scope == 'plan':
        where.append('plan_scope=1')
    if folder:
        where.append('folder=?')
        args.append(folder)
    if exts:
        el = [x.strip().lower() for x in exts.split(',') if x.strip()]
        where.append('ext IN (%s)' % ','.join('?' * len(el)))
        args += el
    w = (' WHERE ' + ' AND '.join(where)) if where else ''
    total = con.execute('SELECT COUNT(*) c FROM docs' + w, args).fetchone()['c']
    rows = con.execute('SELECT * FROM docs' + w + ' ORDER BY priority ASC, mtime DESC LIMIT ? OFFSET ?',
                       args + [int(limit), int(offset)]).fetchall()
    con.close()
    return {'total': total, 'items': [_doc_dict(r) for r in rows]}


def recent_docs(limit=30, scope=None):
    init_db()
    con = _connect()
    w = "content_status IN ('indexed','empty')" + (' AND plan_scope=1' if scope == 'plan' else '')
    rows = con.execute('SELECT * FROM docs WHERE ' + w + ' ORDER BY indexed_at DESC LIMIT ?',
                       (int(limit),)).fetchall()
    con.close()
    return [_doc_dict(r) for r in rows]


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    args = sys.argv[1:]
    if args and args[0] == 'scan':
        print(json.dumps(scan_catalog(), ensure_ascii=False, indent=2))
    elif args and args[0] == 'index':
        lim = int(args[1]) if len(args) > 1 else None
        print(json.dumps(run_index(limit=lim), ensure_ascii=False))
    elif args and args[0] == 'stats':
        print(json.dumps(stats(), ensure_ascii=False, indent=2))
    elif args and args[0] == 'search':
        print(json.dumps(search(' '.join(args[1:]), 10), ensure_ascii=False, indent=2))
    else:
        print('usage: kb_hub.py scan|index [limit]|stats|search <q>')
