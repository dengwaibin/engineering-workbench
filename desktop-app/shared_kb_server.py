# -*- coding: utf-8 -*-
"""工程管理共享知识库 · 零依赖独立服务端。

任何人都可以在自己的服务器 / 云主机 / 容器中启动本服务，作为团队共享知识库：
  python shared_kb_server.py 8790

环境变量：
  SHARED_KB_DATA   数据目录（默认 ./shared-kb-data）
  SHARED_KB_TOKEN  发布/导入口令；设置后写入接口需要 Authorization: Bearer <token>；留空表示允许匿名写入
  SHARED_KB_NAME   知识库名称（默认“工程管理共享知识库”）

接口：
  GET  /api/health
  GET  /api/kb/stats
  GET  /api/kb/list?q=&category=&limit=&offset=
  GET  /api/kb/doc?id=<id>&slug=<slug>
  GET  /api/kb/export
  POST /api/kb/publish   {title, content, summary?, category?, tags?, author?, source_url?, license?, slug?}
  POST /api/kb/import    {docs:[...]} 或 export 输出包
  GET  /                 浏览 / 检索页面
"""
import base64
import datetime as _dt
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get('SHARED_KB_DATA') or os.path.join(HERE, 'shared-kb-data')
DB_PATH = os.path.join(DATA_DIR, 'shared-kb.db')
TOKEN = os.environ.get('SHARED_KB_TOKEN', '').strip()
KB_NAME = os.environ.get('SHARED_KB_NAME', '工程管理共享知识库')
WRITE_LOCK = threading.Lock()


def now():
    return _dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def connect():
    os.makedirs(DATA_DIR, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=20)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = connect()
    con.executescript('''
    CREATE TABLE IF NOT EXISTS docs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      slug TEXT NOT NULL UNIQUE,
      title TEXT NOT NULL,
      summary TEXT DEFAULT '',
      category TEXT DEFAULT '通用',
      tags TEXT DEFAULT '',
      content TEXT NOT NULL,
      author TEXT DEFAULT '',
      source_url TEXT DEFAULT '',
      license TEXT DEFAULT '',
      version INTEGER DEFAULT 1,
      sha256 TEXT DEFAULT '',
      created_at TEXT,
      updated_at TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_docs_category ON docs(category);
    CREATE INDEX IF NOT EXISTS idx_docs_updated ON docs(updated_at);
    CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
    ''')
    con.commit()
    con.close()


def _slugify(text):
    text = str(text or '').strip().lower()
    text = re.sub(r'\s+', '-', text)
    text = re.sub(r'[\\/:*?"<>|#%&{}$!\'@+`=]+', '', text)
    text = re.sub(r'-+', '-', text).strip('-')
    return text[:80] or ('doc-' + hashlib.sha1((text or now()).encode('utf-8')).hexdigest()[:10])


def _norm_tags(tags):
    if isinstance(tags, list):
        return ','.join(str(x).strip() for x in tags if str(x).strip())
    return ','.join(x.strip() for x in re.split(r'[,，;；]', str(tags or '')) if x.strip())


def _summary(text, given=''):
    given = str(given or '').strip()
    if given:
        return given[:300]
    s = re.sub(r'[#>*`\[\]()]+', ' ', str(text or ''))
    s = re.sub(r'\s+', ' ', s).strip()
    return s[:160] + ('…' if len(s) > 160 else '')


def _snippet(text, q=''):
    text = re.sub(r'\s+', ' ', str(text or '')).strip()
    if q:
        pos = text.lower().find(str(q).lower())
        if pos >= 0:
            return text[max(0, pos - 40): pos + 180]
    return text[:200] + ('…' if len(text) > 200 else '')


def _row_meta(r, q=''):
    return {
        'id': r['id'],
        'slug': r['slug'],
        'title': r['title'],
        'summary': r['summary'] or '',
        'category': r['category'] or '通用',
        'tags': r['tags'] or '',
        'author': r['author'] or '',
        'source_url': r['source_url'] or '',
        'license': r['license'] or '',
        'version': r['version'] or 1,
        'sha256': r['sha256'] or '',
        'created_at': r['created_at'] or '',
        'updated_at': r['updated_at'] or '',
        'snippet': _snippet(r['content'] if q else (r['summary'] or r['content']), q),
    }


def _row_full(r):
    d = _row_meta(r)
    d['content'] = r['content']
    return d


def upsert_doc(body):
    title = str(body.get('title') or '').strip()
    content = str(body.get('content') or '').strip()
    if not title:
        raise ValueError('title 不能为空')
    if not content:
        raise ValueError('content 不能为空')
    slug = _slugify(body.get('slug') or title)
    tags = _norm_tags(body.get('tags'))
    category = str(body.get('category') or '通用').strip() or '通用'
    summary = _summary(content, body.get('summary'))
    author = str(body.get('author') or '').strip()
    source_url = str(body.get('source_url') or '').strip()
    license_name = str(body.get('license') or '').strip()
    sha = hashlib.sha256(content.encode('utf-8')).hexdigest()
    t = now()
    with WRITE_LOCK:
        con = connect()
        row = con.execute('SELECT * FROM docs WHERE slug=?', (slug,)).fetchone()
        if row:
            version = int(row['version'] or 1) + 1
            con.execute('''UPDATE docs SET title=?, summary=?, category=?, tags=?, content=?, author=?,
                           source_url=?, license=?, version=?, sha256=?, updated_at=? WHERE id=?''',
                        (title, summary, category, tags, content, author or row['author'] or '',
                         source_url or row['source_url'] or '', license_name or row['license'] or '',
                         version, sha, t, row['id']))
            doc_id = row['id']
        else:
            cur = con.execute('''INSERT INTO docs(slug,title,summary,category,tags,content,author,source_url,license,
                                 version,sha256,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                              (slug, title, summary, category, tags, content, author, source_url,
                               license_name, 1, sha, t, t))
            doc_id = cur.lastrowid
            version = 1
        con.commit()
        r = con.execute('SELECT * FROM docs WHERE id=?', (doc_id,)).fetchone()
        out = _row_meta(r)
        out['version'] = version
        con.close()
    return out


def list_docs(q='', category='', limit=50, offset=0):
    q = str(q or '').strip()
    category = str(category or '').strip()
    limit = max(1, min(int(limit or 50), 500))
    offset = max(0, int(offset or 0))
    con = connect()
    where, args = [], []
    if category:
        where.append('category=?')
        args.append(category)
    if q:
        like = '%' + q.replace('%', '').replace('_', '') + '%'
        where.append('(title LIKE ? OR summary LIKE ? OR tags LIKE ? OR content LIKE ? OR author LIKE ?)')
        args += [like, like, like, like, like]
    w = (' WHERE ' + ' AND '.join(where)) if where else ''
    total = con.execute('SELECT COUNT(*) c FROM docs' + w, args).fetchone()['c']
    rows = con.execute('SELECT * FROM docs' + w + ' ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?',
                       args + [limit, offset]).fetchall()
    cats = [{'name': r['category'], 'count': r['c']} for r in
            con.execute('SELECT category, COUNT(*) c FROM docs GROUP BY category ORDER BY c DESC')]
    con.close()
    return {'total': total, 'items': [_row_meta(r, q) for r in rows], 'limit': limit, 'offset': offset,
            'categories': cats, 'query': q}


def get_doc(doc_id=None, slug=None):
    con = connect()
    row = None
    if doc_id:
        try:
            row = con.execute('SELECT * FROM docs WHERE id=?', (int(doc_id),)).fetchone()
        except Exception:
            row = None
    if row is None and slug:
        row = con.execute('SELECT * FROM docs WHERE slug=?', (slug,)).fetchone()
    con.close()
    return _row_full(row) if row else None


def stats():
    con = connect()
    total = con.execute('SELECT COUNT(*) c FROM docs').fetchone()['c']
    chars = con.execute('SELECT COALESCE(SUM(LENGTH(content)),0) s FROM docs').fetchone()['s']
    cats = [{'name': r['category'], 'count': r['c']} for r in
            con.execute('SELECT category, COUNT(*) c FROM docs GROUP BY category ORDER BY c DESC')]
    last = con.execute('SELECT title, updated_at FROM docs ORDER BY updated_at DESC LIMIT 1').fetchone()
    con.close()
    return {'name': KB_NAME, 'total': total, 'chars': chars, 'categories': cats,
            'lastDoc': dict(last) if last else None}


def export_pack():
    con = connect()
    rows = con.execute('SELECT * FROM docs ORDER BY id').fetchall()
    con.close()
    return {'format': 'eng-shared-kb-v1', 'name': KB_NAME, 'exported_at': now(),
            'docs': [_row_full(r) for r in rows]}


INDEX_HTML = r'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>工程管理共享知识库</title>
<style>
:root{--ink:#0f172a;--muted:#64748b;--line:#e2e8f0;--blue:#2563eb;--bg:#f4f7fb}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,'Segoe UI','Microsoft YaHei',sans-serif;background:var(--bg);color:var(--ink)}
.wrap{max-width:1120px;margin:0 auto;padding:28px 20px 60px}
header{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:20px}
h1{font-size:22px;margin:0}.sub{color:var(--muted);font-size:13px;margin-top:4px}
.search{display:flex;gap:8px;margin:18px 0}.search input{flex:1;padding:11px 14px;border:1px solid var(--line);border-radius:10px;font-size:14px;outline:none}
.search input:focus{border-color:var(--blue);box-shadow:0 0 0 3px #dbeafe}.search button{padding:0 20px;border:0;border-radius:10px;background:var(--blue);color:#fff;font-weight:600;cursor:pointer}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}.chip{padding:5px 12px;border-radius:99px;background:#fff;border:1px solid var(--line);font-size:12px;cursor:pointer}
.chip.on{background:#eff6ff;color:var(--blue);border-color:#bfdbfe;font-weight:600}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:16px}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px}
.item{padding:13px 10px;border-bottom:1px solid #f1f5f9;cursor:pointer;border-radius:8px}.item:hover{background:#f8fafc}
.item h3{font-size:14px;margin:0 0 5px}.item p{margin:0;font-size:12.5px;color:var(--muted);line-height:1.65}
.meta{display:flex;gap:8px;flex-wrap:wrap;font-size:11px;color:var(--muted);margin-top:6px}
.badge{background:#eff6ff;color:#2563eb;padding:1px 7px;border-radius:99px}
.detail{position:sticky;top:20px;max-height:calc(100vh - 40px);overflow:auto;white-space:pre-wrap;line-height:1.8;font-size:13.5px}
.detail h2{font-size:17px;margin:0 0 8px}.empty{color:var(--muted);padding:20px;font-size:13px}
@media(max-width:860px){.layout{grid-template-columns:1fr}.detail{position:static;max-height:none}}
</style></head><body><div class="wrap">
<header><div><h1 id="name">工程管理共享知识库</h1><div class="sub" id="sub">正在加载…</div></div></header>
<div class="search"><input id="q" placeholder="搜索知识标题、标签或正文，例如：危大工程、脚手架、方案审核" onkeydown="if(event.key==='Enter')load()"><button onclick="load()">搜索</button></div>
<div class="chips" id="cats"></div>
<div class="layout"><div class="card" id="list"><div class="empty">加载中…</div></div><div class="card detail" id="detail"><div class="empty">点击左侧知识条目查看正文</div></div></div>
</div><script>
let curCat='';
const esc=s=>String(s||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function load(){
  const q=document.getElementById('q').value.trim();
  const r=await fetch('/api/kb/list?limit=100&q='+encodeURIComponent(q)+'&category='+encodeURIComponent(curCat)).then(x=>x.json());
  const st=await fetch('/api/kb/stats').then(x=>x.json());
  document.getElementById('name').textContent=st.name||'工程管理共享知识库';
  document.getElementById('sub').textContent='共 '+st.total+' 篇知识 · 最近更新：'+((st.lastDoc&&st.lastDoc.updated_at)||'-');
  const cats=document.getElementById('cats'); cats.innerHTML='<button class="chip '+(curCat?'':'on')+'" onclick="setCat(\'\')">全部</button>'+((r.categories||[]).map(c=>'<button class="chip '+(curCat===c.name?'on':'')+'" onclick="setCat(\''+esc(c.name)+'\')">'+esc(c.name)+' '+c.count+'</button>').join(''));
  const list=document.getElementById('list');
  if(!r.items.length){list.innerHTML='<div class="empty">没有匹配的知识条目</div>';return;}
  list.innerHTML=r.items.map(it=>'<div class="item" onclick="openDoc('+it.id+')"><h3>'+esc(it.title)+'</h3><p>'+esc(it.snippet||it.summary||'')+'</p><div class="meta"><span class="badge">'+esc(it.category)+'</span>'+(it.tags?'<span>'+esc(it.tags)+'</span>':'')+(it.author?'<span>'+esc(it.author)+'</span>':'')+'<span>v'+it.version+' · '+esc(it.updated_at)+'</span></div></div>').join('');
}
function setCat(c){curCat=c;load();}
async function openDoc(id){
  const d=await fetch('/api/kb/doc?id='+id).then(x=>x.json());
  if(!d.ok){alert(d.error||'加载失败');return;}
  const it=d.data;
  document.getElementById('detail').innerHTML='<h2>'+esc(it.title)+'</h2><div class="meta" style="margin-bottom:12px"><span class="badge">'+esc(it.category)+'</span>'+(it.author?'<span>作者：'+esc(it.author)+'</span>':'')+'<span>v'+it.version+'</span><span>'+esc(it.updated_at)+'</span>'+(it.license?'<span>'+esc(it.license)+'</span>':'')+'</div><div>'+esc(it.content)+'</div>';
}
load();
</script></body></html>'''


class Handler(BaseHTTPRequestHandler):
    server_version = 'EngSharedKB/1.0'

    def log_message(self, fmt, *args):
        sys.stderr.write('[shared-kb] ' + (fmt % args) + '\n')

    def _send(self, code, body, ctype='application/json; charset=utf-8'):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        elif isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, ok=True, data=None, error=None):
        payload = {'ok': ok}
        if data is not None:
            payload['data'] = data
        if error:
            payload['error'] = error
        self._send(code, payload)

    def _read_json(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n <= 0:
            return {}
        raw = self.rfile.read(n)
        try:
            return json.loads(raw.decode('utf-8'))
        except Exception as e:
            raise ValueError('请求 JSON 解析失败：%s' % e)

    def _auth_ok(self):
        if not TOKEN:
            return True
        h = self.headers.get('Authorization') or ''
        if h.startswith('Bearer '):
            return h[7:].strip() == TOKEN
        return False

    def do_OPTIONS(self):
        self._send(204, b'')

    def do_GET(self):
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        if u.path in ('/', '/index.html'):
            return self._send(200, INDEX_HTML, 'text/html; charset=utf-8')
        try:
            if u.path == '/api/health':
                return self._json(200, True, {'service': 'eng-shared-kb', 'version': 1, 'name': KB_NAME,
                                              'time': now(), 'authRequired': bool(TOKEN)})
            if u.path == '/api/kb/stats':
                return self._json(200, True, stats())
            if u.path == '/api/kb/list':
                return self._json(200, True, list_docs(
                    q=(qs.get('q') or [''])[0], category=(qs.get('category') or [''])[0],
                    limit=(qs.get('limit') or [50])[0], offset=(qs.get('offset') or [0])[0]))
            if u.path == '/api/kb/doc':
                doc = get_doc((qs.get('id') or [None])[0], (qs.get('slug') or [None])[0])
                if not doc:
                    return self._json(404, False, error='知识条目不存在')
                return self._json(200, True, doc)
            if u.path == '/api/kb/export':
                return self._json(200, True, export_pack())
            return self._json(404, False, error='未知接口')
        except Exception as e:
            return self._json(500, False, error=str(e))

    def do_POST(self):
        u = urlparse(self.path)
        try:
            if u.path in ('/api/kb/publish', '/api/kb/import'):
                if not self._auth_ok():
                    return self._json(401, False, error='需要写入口令（Authorization: Bearer <token>）')
                body = self._read_json()
                if u.path == '/api/kb/publish':
                    return self._json(200, True, upsert_doc(body))
                docs = body.get('docs') if isinstance(body, dict) else None
                if not isinstance(docs, list):
                    return self._json(400, False, error='缺少 docs 列表')
                out = []
                for d in docs:
                    if isinstance(d, dict):
                        out.append(upsert_doc(d))
                return self._json(200, True, {'imported': len(out), 'items': out})
            return self._json(404, False, error='未知接口')
        except Exception as e:
            return self._json(400 if isinstance(e, ValueError) else 500, False, error=str(e))


def main():
    global DATA_DIR, DB_PATH, TOKEN, KB_NAME
    args = sys.argv[1:]
    port = int(args[0]) if args else int(os.environ.get('SHARED_KB_PORT', '8790'))
    if not os.path.isabs(DATA_DIR):
        DATA_DIR = os.path.abspath(DATA_DIR)
    DB_PATH = os.path.join(DATA_DIR, 'shared-kb.db')
    init_db()
    srv = ThreadingHTTPServer(('0.0.0.0', port), Handler)
    print('engineering shared kb server: http://127.0.0.1:%d  (data=%s, writeAuth=%s)' % (
        port, DATA_DIR, 'token' if TOKEN else 'open'), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == '__main__':
    main()
