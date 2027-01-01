# -*- coding: utf-8 -*-
"""共享知识库客户端：让桌面端连接远程共享知识库（自建服务 / GitHub 静态镜像），
并支持离线缓存、同步、检索、发布本地知识。

配置保存在 knowledge-hub/shared-config.json；缓存保存在 knowledge-hub/shared-cache/。
"""
import datetime as _dt
import hashlib
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request

import kb_hub

DEFAULT_GITHUB_INDEX = ('https://raw.githubusercontent.com/dengwaibin/engineering-workbench/'
                        'main/desktop-app/shared-kb/index.json')

DEFAULT_CONFIG = {
    'source': 'github',          # server | github | local
    'serverUrl': '',
    'token': '',
    'githubIndexUrl': DEFAULT_GITHUB_INDEX,
    'lastSync': None,
    'updatedAt': None,
}


def _dt_now():
    return _dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def _root():
    os.makedirs(kb_hub.KB_ROOT, exist_ok=True)
    return kb_hub.KB_ROOT


def _cache_dir():
    d = os.path.join(_root(), 'shared-cache')
    os.makedirs(d, exist_ok=True)
    return d


def _config_path():
    return os.path.join(_root(), 'shared-config.json')


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    p = _config_path()
    if os.path.isfile(p):
        try:
            with open(p, encoding='utf-8') as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                cfg.update({k: v for k, v in saved.items() if k in DEFAULT_CONFIG or k in ('lastError', 'lastSyncCount')})
        except Exception:
            pass
    # 环境变量优先，便于容器 / 安装脚本注入
    if os.environ.get('ENG_SHARED_KB_URL'):
        cfg['source'] = 'server'
        cfg['serverUrl'] = os.environ['ENG_SHARED_KB_URL'].strip()
        if os.environ.get('ENG_SHARED_KB_TOKEN'):
            cfg['token'] = os.environ['ENG_SHARED_KB_TOKEN'].strip()
    if os.environ.get('ENG_SHARED_KB_GITHUB'):
        cfg['githubIndexUrl'] = os.environ['ENG_SHARED_KB_GITHUB'].strip()
    return cfg


def save_config(patch):
    cfg = load_config()
    for k in ('source', 'serverUrl', 'token', 'githubIndexUrl'):
        if k in patch and patch[k] is not None:
            cfg[k] = str(patch[k]).strip()
    if cfg.get('source') not in ('server', 'github', 'local'):
        cfg['source'] = 'github'
    cfg['serverUrl'] = (cfg.get('serverUrl') or '').rstrip('/')
    cfg['updatedAt'] = _dt_now()
    _write_config(cfg)
    return cfg


def _write_config(cfg):
    p = _config_path()
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def _cache_connect():
    con = sqlite3.connect(os.path.join(_cache_dir(), 'shared.db'), timeout=15)
    con.row_factory = sqlite3.Row
    con.executescript('''
    CREATE TABLE IF NOT EXISTS docs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      remote_id TEXT,
      slug TEXT UNIQUE,
      title TEXT NOT NULL,
      summary TEXT DEFAULT '',
      category TEXT DEFAULT '通用',
      tags TEXT DEFAULT '',
      content TEXT DEFAULT '',
      author TEXT DEFAULT '',
      source_url TEXT DEFAULT '',
      license TEXT DEFAULT '',
      version INTEGER DEFAULT 1,
      updated_at TEXT DEFAULT '',
      source TEXT DEFAULT '',
      synced_at TEXT DEFAULT ''
    );
    CREATE INDEX IF NOT EXISTS idx_shared_updated ON docs(updated_at);
    ''')
    return con


def _github_api_url(url):
    """把 raw.githubusercontent.com 地址转换为 GitHub Contents API 地址（raw 被网络阻断时的回退）。"""
    m = re.match(r'^https?://raw\.githubusercontent\.com/([^/]+)/([^/]+)/([^/]+)/(.+)$', str(url or ''))
    if not m:
        return ''
    owner, repo, branch, path = m.groups()
    return 'https://api.github.com/repos/%s/%s/contents/%s?ref=%s' % (owner, repo, path, branch)


def _http_json(url, timeout=6, method='GET', body=None, token=None):
    headers = {'User-Agent': 'EngineeringWorkbenchDesktop/1.0', 'Accept': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode('utf-8')
        headers['Content-Type'] = 'application/json; charset=utf-8'
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
        return json.loads(raw.decode('utf-8'))
    except Exception:
        if method == 'GET' and body is None and _github_api_url(url):
            return json.loads(_http_text(url, timeout=timeout + 4))
        raise


_RAW_BLOCKED_UNTIL = 0.0


def _http_text(url, timeout=8):
    global _RAW_BLOCKED_UNTIL
    api_url = _github_api_url(url)
    # raw.githubusercontent.com 在本机网络可能被重置：一次失败后 10 分钟内直接走 Contents API，
    # 避免同步每篇文档都白等一次超时。
    if api_url and time.time() < _RAW_BLOCKED_UNTIL:
        req2 = urllib.request.Request(api_url, headers={
            'User-Agent': 'EngineeringWorkbenchDesktop/1.0',
            'Accept': 'application/vnd.github.raw',
        })
        with urllib.request.urlopen(req2, timeout=timeout + 4) as r:
            return r.read().decode('utf-8')
    req = urllib.request.Request(url, headers={'User-Agent': 'EngineeringWorkbenchDesktop/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode('utf-8')
    except Exception as first:
        if not api_url:
            raise
        _RAW_BLOCKED_UNTIL = time.time() + 600
        req2 = urllib.request.Request(api_url, headers={
            'User-Agent': 'EngineeringWorkbenchDesktop/1.0',
            'Accept': 'application/vnd.github.raw',
        })
        try:
            with urllib.request.urlopen(req2, timeout=timeout + 4) as r:
                return r.read().decode('utf-8')
        except Exception:
            raise first


_INDEX_MEM = {'url': '', 'at': 0.0, 'data': None}


def _github_index(cfg, use_cache=True):
    url = (cfg.get('githubIndexUrl') or DEFAULT_GITHUB_INDEX).strip()
    if use_cache and _INDEX_MEM['data'] is not None and _INDEX_MEM['url'] == url \
            and time.time() - _INDEX_MEM['at'] < 60:
        return _INDEX_MEM['data'], False, ''
    cache = os.path.join(_cache_dir(), 'index.json')
    try:
        data = _http_json(url, timeout=8)
        if isinstance(data, dict) and isinstance(data.get('docs'), list):
            try:
                with open(cache, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False)
            except Exception:
                pass
            _INDEX_MEM.update({'url': url, 'at': time.time(), 'data': data})
            return data, False, ''
        return {'docs': []}, True, '共享索引格式不正确'
    except Exception as e:
        if use_cache and os.path.isfile(cache):
            try:
                with open(cache, encoding='utf-8') as f:
                    return json.load(f), True, str(e)
            except Exception:
                pass
        return {'docs': []}, True, str(e)


def _resolve_content_url(index_url, item, base=None):
    u = item.get('contentUrl') or item.get('content_url') or ''
    if u:
        full = urllib.parse.urljoin(index_url, u)
    else:
        slug = item.get('slug') or ''
        full = urllib.parse.urljoin(index_url, 'docs/' + urllib.parse.quote(slug) + '.md')
    # 中文件名等非 ASCII 字符必须百分号编码，否则 urllib 会报 UnicodeEncodeError
    return urllib.parse.quote(full, safe=':/?&=#%+')


def _cache_upsert(con, doc, source=''):
    slug = doc.get('slug') or ''
    if not slug:
        slug = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', str(doc.get('title') or '')).strip('-')[:80]
    content = str(doc.get('content') or '')
    con.execute('''INSERT INTO docs(remote_id,slug,title,summary,category,tags,content,author,source_url,license,
                    version,updated_at,source,synced_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(slug) DO UPDATE SET
                    remote_id=excluded.remote_id,title=excluded.title,summary=excluded.summary,
                    category=excluded.category,tags=excluded.tags,content=excluded.content,
                    author=excluded.author,source_url=excluded.source_url,license=excluded.license,
                    version=excluded.version,updated_at=excluded.updated_at,source=excluded.source,
                    synced_at=excluded.synced_at''',
                (str(doc.get('id') or ''), slug, doc.get('title') or slug,
                 doc.get('summary') or '', doc.get('category') or '通用', doc.get('tags') or '',
                 content, doc.get('author') or '', doc.get('source_url') or doc.get('sourceUrl') or '',
                 doc.get('license') or '', int(doc.get('version') or 1),
                 doc.get('updated_at') or doc.get('updatedAt') or '', source, _dt_now()))


def _cache_list(q='', category='', limit=60):
    con = _cache_connect()
    w, args = [], []
    if category:
        w.append('category=?')
        args.append(category)
    if q:
        like = '%' + q.replace('%', '').replace('_', '') + '%'
        w.append('(title LIKE ? OR summary LIKE ? OR tags LIKE ? OR content LIKE ? OR author LIKE ?)')
        args += [like, like, like, like, like]
    where = (' WHERE ' + ' AND '.join(w)) if w else ''
    total = con.execute('SELECT COUNT(*) c FROM docs' + where, args).fetchone()['c']
    rows = con.execute('SELECT * FROM docs' + where + ' ORDER BY updated_at DESC, id DESC LIMIT ?',
                       args + [max(1, min(int(limit or 60), 300))]).fetchall()
    cats = [{'name': r['category'], 'count': r['c']} for r in
            con.execute('SELECT category, COUNT(*) c FROM docs GROUP BY category ORDER BY c DESC')]
    out = []
    for r in rows:
        d = dict(r)
        snip = (d.get('summary') or '')[:200]
        if q and not snip:
            pos = (d.get('content') or '').lower().find(q.lower())
            tx = d.get('content') or ''
            snip = tx[max(0, pos - 30): pos + 160] if pos >= 0 else tx[:180]
        d['snippet'] = snip or ((d.get('content') or '')[:180])
        d['id'] = d.get('remote_id') or d.get('id')
        d.pop('content', None)
        out.append(d)
    con.close()
    return {'total': total, 'items': out, 'limit': len(out), 'categories': cats, 'source': 'cache'}


def _cache_count():
    con = _cache_connect()
    n = con.execute('SELECT COUNT(*) c FROM docs').fetchone()['c']
    con.close()
    return n


def status():
    cfg = load_config()
    out = {
        'source': cfg.get('source', 'github'),
        'serverUrl': cfg.get('serverUrl', ''),
        'githubIndexUrl': cfg.get('githubIndexUrl', ''),
        'tokenConfigured': bool(cfg.get('token')),
        'lastSync': cfg.get('lastSync'),
        'cached': _cache_count(),
        'connected': False,
        'error': '',
        'name': '',
        'total': 0,
        'modeLabel': '',
    }
    src = cfg.get('source', 'github')
    if src == 'server':
        out['modeLabel'] = '团队共享服务'
        url = (cfg.get('serverUrl') or '').rstrip('/')
        if not url:
            out['error'] = '尚未填写共享服务地址'
            return out
        try:
            h = _http_json(url + '/api/health', timeout=4)
            s = _http_json(url + '/api/kb/stats', timeout=4)
            if h.get('ok') and s.get('ok'):
                out['connected'] = True
                out['name'] = (s.get('data') or {}).get('name') or h.get('data', {}).get('name') or ''
                out['total'] = (s.get('data') or {}).get('total') or 0
            else:
                out['error'] = h.get('error') or s.get('error') or '共享服务返回异常'
        except Exception as e:
            out['error'] = '无法连接共享服务：' + str(e)
    elif src == 'local':
        out['modeLabel'] = '仅本地共享库'
        out['connected'] = True
        con = _cache_connect()
        out['name'] = '本地共享库'
        out['total'] = con.execute('SELECT COUNT(*) c FROM docs').fetchone()['c']
        con.close()
    else:
        out['modeLabel'] = 'GitHub 公共镜像'
        idx, failed, err = _github_index(cfg, use_cache=True)
        docs = idx.get('docs') or []
        out['total'] = len(docs)
        out['name'] = idx.get('name') or '工程管理共享知识库'
        out['connected'] = not failed
        if not failed:
            out['lastSync'] = out['lastSync'] or idx.get('updatedAt')
        elif err:
            out['error'] = '远程索引暂不可用，已回退本地缓存：' + err
    return out


def list_docs(q='', category='', limit=60, offset=0):
    cfg = load_config()
    src = cfg.get('source', 'github')
    q = str(q or '').strip()
    category = str(category or '').strip()
    if src == 'server' and (cfg.get('serverUrl') or '').strip():
        url = cfg['serverUrl'].rstrip('/') + '/api/kb/list?' + urllib.parse.urlencode(
            {'q': q, 'category': category, 'limit': limit, 'offset': offset})
        try:
            r = _http_json(url, timeout=6)
            if r.get('ok'):
                data = r.get('data') or {}
                data['source'] = 'server'
                return data
        except Exception:
            pass
    if src == 'github':
        idx, failed, _err = _github_index(cfg, use_cache=True)
        items = idx.get('docs') or []
        if category:
            items = [x for x in items if (x.get('category') or '通用') == category]
        if q:
            ql = q.lower()
            items = [x for x in items if ql in ' '.join(str(x.get(k) or '') for k in
                                                      ('title', 'summary', 'tags', 'author', 'content')).lower()]
        cats = {}
        for x in (idx.get('docs') or []):
            c = x.get('category') or '通用'
            cats[c] = cats.get(c, 0) + 1
        total = len(items)
        items = items[max(0, int(offset)): max(0, int(offset)) + max(1, min(int(limit or 60), 300))]
        out_items = []
        for x in items:
            d = dict(x)
            d['snippet'] = d.get('summary') or ''
            d['id'] = d.get('id') or d.get('slug')
            d.pop('content', None)  # 列表不传正文；正文由 get_doc 按需取（索引已内嵌时无需再联网）
            out_items.append(d)
        return {'total': total, 'items': out_items, 'limit': len(out_items), 'offset': offset,
                'categories': [{'name': k, 'count': v} for k, v in sorted(cats.items(), key=lambda kv: -kv[1])],
                'source': 'github'}
    return _cache_list(q, category, limit)


def get_doc(doc_id=None, slug=None):
    cfg = load_config()
    src = cfg.get('source', 'github')
    if src == 'server' and (cfg.get('serverUrl') or '').strip():
        qs = {'id': doc_id} if doc_id else {'slug': slug}
        try:
            r = _http_json(cfg['serverUrl'].rstrip('/') + '/api/kb/doc?' + urllib.parse.urlencode(qs), timeout=6)
            if r.get('ok'):
                return r.get('data')
        except Exception:
            pass
    if src == 'github':
        idx, _failed, _err = _github_index(cfg, use_cache=True)
        items = idx.get('docs') or []
        found = None
        for x in items:
            if (doc_id and str(x.get('id')) == str(doc_id)) or (slug and x.get('slug') == slug):
                found = x
                break
        if found:
            d = dict(found)
            if not d.get('content'):
                url = _resolve_content_url(cfg.get('githubIndexUrl') or DEFAULT_GITHUB_INDEX, d)
                try:
                    d['content'] = _http_text(url)
                except Exception as e:
                    cached = _cache_get(d.get('slug'))
                    if cached:
                        return cached
                    d['content'] = ''
                    d['error'] = '正文拉取失败：' + str(e)
            return d
    return _cache_get(slug or doc_id)


def _cache_get(key):
    if not key:
        return None
    con = _cache_connect()
    row = con.execute('SELECT * FROM docs WHERE slug=? OR remote_id=? OR id=? LIMIT 1',
                      (str(key), str(key), int(key) if str(key).isdigit() else -1)).fetchone()
    con.close()
    if not row:
        return None
    d = dict(row)
    d['id'] = d.get('remote_id') or d.get('id')
    return d


def sync():
    cfg = load_config()
    src = cfg.get('source', 'github')
    docs = []
    source_tag = src
    if src == 'server' and (cfg.get('serverUrl') or '').strip():
        r = _http_json(cfg['serverUrl'].rstrip('/') + '/api/kb/export', timeout=15)
        if not r.get('ok'):
            raise RuntimeError(r.get('error') or '共享服务导出失败')
        pack = r.get('data') or {}
        docs = pack.get('docs') or []
    elif src == 'github':
        idx, failed, err = _github_index(cfg, use_cache=False)
        if failed:
            raise RuntimeError('无法获取共享索引：' + err)
        base_url = cfg.get('githubIndexUrl') or DEFAULT_GITHUB_INDEX
        for item in (idx.get('docs') or []):
            d = dict(item)
            if not d.get('content'):
                try:
                    d['content'] = _http_text(_resolve_content_url(base_url, d))
                except Exception as e:
                    d['content'] = ''
                    d['error'] = str(e)
            docs.append(d)
        source_tag = 'github'
    else:
        con = _cache_connect()
        n = con.execute('SELECT COUNT(*) c FROM docs').fetchone()['c']
        con.close()
        return {'synced': 0, 'total': n, 'source': 'local', 'message': '当前为本地共享库模式，无远程更新'}

    con = _cache_connect()
    ok = 0
    for d in docs:
        if d.get('content'):
            _cache_upsert(con, d, source_tag)
            ok += 1
    con.commit()
    total = con.execute('SELECT COUNT(*) c FROM docs').fetchone()['c']
    con.close()
    cfg['lastSync'] = _dt_now()
    cfg.pop('lastError', None)
    _write_config(cfg)
    return {'synced': ok, 'total': len(docs), 'cached': total, 'source': source_tag, 'at': cfg['lastSync']}


def _build_local_content(local_doc_id):
    detail = kb_hub.doc_detail(doc_id=local_doc_id)
    if not detail:
        raise ValueError('本地知识条目不存在')
    chunks = detail.get('chunkPreview') or []
    parts = []
    for c in chunks:
        h = (c.get('heading') or '').strip()
        t = (c.get('text') or '').strip()
        if h:
            parts.append('## ' + h)
        if t:
            parts.append(t)
    content = '\n\n'.join(parts).strip()
    if not content:
        raise ValueError('该本地文档尚未抽取正文，请先在“文件知识库”中完成索引后再发布')
    title = os.path.splitext(os.path.basename(detail.get('rel_path') or detail.get('name') or '未命名'))[0]
    return title, content, detail


def publish(payload):
    payload = dict(payload or {})
    title = str(payload.get('title') or '').strip()
    content = str(payload.get('content') or '').strip()
    if payload.get('localDocId'):
        title0, content0, detail = _build_local_content(int(payload['localDocId']))
        title = title or title0
        content = content or content0
        payload.setdefault('summary', detail.get('summary') or '')
    if not title or not content:
        raise ValueError('标题和正文不能为空')
    doc = {
        'title': title,
        'slug': payload.get('slug') or '',
        'summary': payload.get('summary') or '',
        'category': payload.get('category') or '通用',
        'tags': payload.get('tags') or '',
        'content': content,
        'author': payload.get('author') or '',
        'source_url': payload.get('source_url') or '',
        'license': payload.get('license') or '',
    }
    cfg = load_config()
    src = cfg.get('source', 'github')
    if src == 'server' and (cfg.get('serverUrl') or '').strip():
        url = cfg['serverUrl'].rstrip('/') + '/api/kb/publish'
        r = _http_json(url, timeout=12, method='POST', body=doc, token=cfg.get('token') or None)
        if not r.get('ok'):
            raise RuntimeError(r.get('error') or '发布失败')
        data = r.get('data') or {}
        data['published'] = True
        data['remote'] = True
        return data
    # 没有配置远程服务：保存到本地缓存（本地共享库）
    slug = doc['slug'] or hashlib.sha1((title + _dt_now()).encode('utf-8')).hexdigest()[:12]
    doc['slug'] = slug
    doc['summary'] = doc['summary'] or content[:160]
    doc['id'] = 'local-' + slug
    doc['updated_at'] = _dt_now()
    con = _cache_connect()
    _cache_upsert(con, doc, 'local')
    con.commit()
    con.close()
    return {'id': doc['id'], 'slug': slug, 'published': True, 'remote': False,
            'message': '未配置共享服务，已保存到本地共享库；配置团队共享服务后可发布给其他人'}


def export_pack():
    con = _cache_connect()
    rows = con.execute('SELECT * FROM docs ORDER BY id').fetchall()
    con.close()
    docs = []
    for r in rows:
        d = dict(r)
        d['id'] = d.get('remote_id') or d.get('id')
        d.pop('synced_at', None)
        docs.append(d)
    return {'format': 'eng-shared-kb-v1', 'name': '工程管理共享知识库',
            'exported_at': _dt_now(), 'docs': docs}
