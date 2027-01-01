# -*- coding: utf-8 -*-
"""工程管理应用 · 网页桌面端本机服务。

零外部依赖（Python 标准库），提供：
  - 静态单文件应用（index.html + 四个业务页）
  - 资料编制引擎（docpack_engine.py：官方模板库、表格、台账、导出、组卷）
  - 方案编制引擎（plan_compile.py）
  - Agent 协同流水线（agent_compile.py：A1~A9）
  - 方案体检引擎（plan_audit.py：文字闸门 + audit_plan.py 结构体检）
  - 进度计划引擎（schedule_cpm.py：CPM + 报审闸门）
  - 统一工程上下文、产物输出与下载
"""
import os, io, re, sys, json, glob, base64, shutil, subprocess, traceback, datetime, mimetypes, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE) if os.path.basename(HERE) == 'backend' else HERE
# 开源分发包可放 config.json 覆盖数据目录、共享知识库地址等（环境变量优先）
_CONFIG_FILE = os.path.join(APP, 'config.json')
if os.path.isfile(_CONFIG_FILE):
    try:
        _cfg = json.load(open(_CONFIG_FILE, encoding='utf-8'))
        for _envk, _cfgk in (('ENG_WORKBENCH', 'workbench'), ('ENG_WORKLIB', 'worklib'),
                             ('ENG_SHARED_KB_URL', 'sharedKbUrl'), ('ENG_SHARED_KB_TOKEN', 'sharedKbToken'),
                             ('ENG_SHARED_KB_GITHUB', 'sharedKbGithubIndexUrl')):
            if _cfg.get(_cfgk) and not os.environ.get(_envk):
                os.environ[_envk] = str(_cfg[_cfgk])
    except Exception:
        pass
WEB = next((p for p in [os.path.join(HERE, 'web'), os.path.join(APP, 'web'), os.path.join(APP, 'desktop', 'web')]
            if os.path.isdir(os.path.join(p, 'index.html'))), os.path.join(HERE, 'web'))
BACKEND = os.path.join(HERE, 'backend') if os.path.isdir(os.path.join(HERE, 'backend')) else HERE
ENGINES = os.path.join(BACKEND, 'engines')
PLAN_DATA = os.path.join(ENGINES, 'plan-data')
_LEGACY_WORKBENCH = r'E:\DeepSeek工作区\engineering-workbench'
def _resolve_workbench():
    """兼容旧本机路径，同时支持开源分发包把 data/ 放在应用目录内。"""
    for cand in (os.environ.get('ENG_WORKBENCH'), os.path.join(APP, 'data'),
                 os.path.join(HERE, 'data'), _LEGACY_WORKBENCH):
        if cand and os.path.isdir(os.path.join(cand, 'zy-doc')):
            return os.path.abspath(cand)
    return os.environ.get('ENG_WORKBENCH') or os.path.join(APP, 'data')
WORKBENCH = _resolve_workbench()
os.environ.setdefault('ENG_WORKBENCH', WORKBENCH)
os.makedirs(os.path.join(WORKBENCH, 'doc-data'), exist_ok=True)
ZYZ = os.path.join(WORKBENCH, 'zy-doc')
DOCPACK = os.path.join(ZYZ, 'docpack_engine.py')
DATA_DIR = os.path.join(WORKBENCH, 'doc-data')
OUTPUT_DIR = os.path.join(WORKBENCH, 'output')
ARTIFACTS = os.path.join(HERE, 'artifacts')
STATE_FILE = os.path.join(HERE, 'state.json')
PY = sys.executable
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(ARTIFACTS, exist_ok=True)
if ENGINES not in sys.path:
    sys.path.insert(0, ENGINES)

PAGES = {'/': 'index.html', '/index.html': 'index.html', '/overview.html': 'overview.html',
         '/plan-compile.html': 'plan-compile.html', '/plan-ledger.html': 'plan-ledger.html', '/plan-audit.html': 'plan-audit.html',
         '/project-plan.html': 'project-plan.html', '/project-docs.html': 'project-docs.html',
         '/knowledge.html': 'knowledge.html'}


def _pid_alive(pid):
    try:
        pid = int(pid)
    except Exception:
        return False
    try:
        if os.name == 'nt':
            import ctypes
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if h:
                ctypes.windll.kernel32.CloseHandle(h)
                return True
            return False
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def _kb_worker_state():
    import kb_hub as KB
    pidf = os.path.join(KB.KB_ROOT, 'worker.pid')
    pid = None
    if os.path.isfile(pidf):
        try:
            pid = int(open(pidf, encoding='utf-8').read().strip())
        except Exception:
            pid = None
    return {'pid': pid, 'running': bool(pid and _pid_alive(pid))}


def run_engine(script, payload, cwd=None, timeout=180):
    r = subprocess.run([PY, '-X', 'utf8', script],
                       input=json.dumps(payload, ensure_ascii=False),
                       capture_output=True, text=True, encoding='utf-8', timeout=timeout,
                       env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'ENG_WORKBENCH': WORKBENCH},
                       cwd=cwd or os.path.dirname(script))
    line = (r.stdout or '').strip().split('\n')[-1] if (r.stdout or '').strip() else ''
    if not line:
        raise RuntimeError('引擎无输出：' + (r.stderr or '')[-600:])
    try:
        return json.loads(line)
    except Exception:
        raise RuntimeError('引擎输出非 JSON：' + line[-600:] + ' / ' + (r.stderr or '')[-300:])


def docop(op, args):
    return run_engine(DOCPACK, {'op': op, 'args': args or {}}, cwd=ZYZ)


def list_projects():
    out = []
    for p in sorted(glob.glob(os.path.join(DATA_DIR, '*.json')), key=os.path.getmtime, reverse=True):
        try:
            s = json.load(open(p, encoding='utf-8'))
            if not isinstance(s, dict) or 'projectFields' not in s:
                continue
            pf = s.get('projectFields') or {}
            out.append({'id': s.get('id') or os.path.splitext(os.path.basename(p))[0],
                        'name': pf.get('projectName') or s.get('name') or '未命名工程',
                        'version': s.get('version') or pf.get('version') or '',
                        'region': s.get('region') or pf.get('region') or '',
                        'forms': len(s.get('forms') or []),
                        'updated': datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M:%S')})
        except Exception:
            continue
    return out


LEDGER_DIR = os.path.join(WORKBENCH, 'plan-ledger')

LEDGER_SEED = [
    ('施工组织设计（总）', '施工组织设计', 'A', 'cscec', '开工前'),
    ('临时用电施工组织设计', '临时用电', 'B', 'cscec', '开工前'),
    ('脚手架及操作平台专项施工方案', '脚手架与操作平台', 'B', 'cscec', '相应工序施工前'),
    ('起重吊装专项施工方案', '起重吊装', 'B', 'cscec', '吊装作业前'),
    ('装饰装修工程施工方案', '装饰装修', 'C', 'cscec', '装饰装修施工前'),
    ('室外照明工程施工方案', '室外照明', 'C', 'cscec', '照明施工前'),
    ('室外给排水及管线工程施工方案', '室外配套', 'C', 'cscec', '管线施工前'),
    ('质量通病防治专项方案', '质量管理', 'C', 'cscec', '分项施工前'),
    ('安全文明施工及消防应急预案', '安全应急', 'C', 'cscec', '开工前'),
    ('雨季及高温季节施工方案', '季节性施工', 'C', 'cscec', '相应季节前'),
]


def _ledger_id(text):
    return re.sub(r'[\\/:*?"<>|\s]+', '_', str(text or '').strip())[:60] or 'project'


def _ledger_path(project_id):
    return os.path.join(LEDGER_DIR, _ledger_id(project_id) + '.json')


def _ledger_seed_items(project_name='', ptype=''):
    out = []
    for i, (name, cat, grade, sk, due) in enumerate(LEDGER_SEED, 1):
        nm = name if not project_name or name.startswith(project_name) else ('%s%s' % (project_name, name) if i == 1 else name)
        out.append({'id': 'PL-%02d' % i, 'name': nm, 'category': cat, 'grade': grade, 'schemeKey': sk,
                    'status': '未编制', 'compiler': '', 'reviewer': '', 'approver': '',
                    'dueDate': due, 'version': 'V1.0', 'docName': '', 'docPath': '', 'downloadUrl': '',
                    'compiledAt': '', 'note': '', 'ptype': ''})
    return out


_LEDGER_LOCK = threading.RLock()


def ledger_load(project_id):
    fp = _ledger_path(project_id)
    with _LEDGER_LOCK:
        if os.path.isfile(fp):
            try:
                with open(fp, encoding='utf-8') as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    return d
            except Exception as ex:
                # 文件损坏：保留一份带时间戳的坏文件副本，并尝试从最近一次有效备份恢复
                try:
                    bad = fp + '.corrupt-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S') + '.bak'
                    if not os.path.exists(bad):
                        shutil.copy2(fp, bad)
                    print('[ledger] corrupt ledger backed up -> %s (%s)' % (bad, ex), file=sys.stderr)
                except Exception:
                    pass
                for b in sorted(glob.glob(fp + '.bak*'), key=os.path.getmtime, reverse=True):
                    try:
                        with open(b, encoding='utf-8') as f:
                            d = json.load(f)
                        if isinstance(d, dict) and isinstance(d.get('items'), list):
                            print('[ledger] recovered from backup: %s' % b, file=sys.stderr)
                            return d
                    except Exception:
                        continue
        return {'projectId': project_id, 'projectName': '', 'items': [], 'updatedAt': ''}


def ledger_save(d):
    with _LEDGER_LOCK:
        os.makedirs(LEDGER_DIR, exist_ok=True)
        d['updatedAt'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        fp = _ledger_path(d.get('projectId'))
        # 覆盖前把仍可解析的旧文件存为滚动备份
        if os.path.isfile(fp):
            try:
                with open(fp, encoding='utf-8') as f:
                    json.load(f)
                shutil.copy2(fp, fp + '.bak')
            except Exception:
                pass
        tmp = fp + '.tmp.' + str(os.getpid()) + '.' + str(threading.get_ident())
        try:
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(d, f, ensure_ascii=False, indent=2)
                f.flush()
                try:
                    os.fsync(f.fileno())
                except Exception:
                    pass
            os.replace(tmp, fp)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except Exception:
                    pass
    return d


def ledger_op(body):
    # 读-改-写整体串行化，避免多线程并发 POST 互相覆盖造成 JSON 损坏
    with _LEDGER_LOCK:
        return _ledger_op_impl(body)


def _ledger_op_impl(body):
    op = str(body.get('op') or 'get')
    pid = str(body.get('projectId') or '').strip()
    if not pid and op != 'list':
        return {'ok': False, 'error': '缺少 projectId'}
    if op == 'list':
        out = []
        if os.path.isdir(LEDGER_DIR):
            for f in sorted(glob.glob(os.path.join(LEDGER_DIR, '*.json'))):
                try:
                    d = json.load(open(f, encoding='utf-8'))
                    items = d.get('items') or []
                    out.append({'projectId': d.get('projectId'), 'projectName': d.get('projectName'),
                                'total': len(items), 'compiled': sum(1 for x in items if str(x.get('status')) == '已编制'),
                                'updatedAt': d.get('updatedAt')})
                except Exception:
                    continue
        return {'ok': True, 'data': out}
    if op == 'create_from_template':
        tpl_id = str(body.get('templateProjectId') or '').strip()
        tpl = ledger_load(tpl_id) if tpl_id else {'items': []}
        pname = str(body.get('projectName') or '').strip()
        if not pname:
            for pr in list_projects():
                if pr.get('id') == pid:
                    pname = pr.get('name') or ''
                    break
        items = []
        clone_keys = ('seq', 'group', 'groupKey', 'name', 'category', 'gradeAlt', 'grade', 'schemeKey', 'ptype')
        for i, src in enumerate(tpl.get('items') or [], 1):
            it = {k: src.get(k, '') for k in clone_keys if k in src}
            it['id'] = src.get('id') or ('PL-%02d' % i)
            it.setdefault('seq', i)
            it['status'] = '未编制'
            it['version'] = 'R0_0-F-01'
            it['compiler'] = ''
            it['reviewer'] = ''
            it['approver'] = ''
            it['dueDate'] = ''
            it['actualDate'] = ''
            it['applyDoc'] = ''
            it['reviewDate'] = ''
            it['reviewNote'] = ''
            it['reviewDoc'] = ''
            it['revisedDoc'] = ''
            it['revisedDate'] = ''
            it['sysApproval'] = ''
            it['submitSupervisorDate'] = ''
            it['ownerApproval'] = ''
            it['supervisorApproval'] = ''
            it['pdfScan'] = ''
            it['supervisorSign'] = ''
            it['coverPage'] = ''
            it['docName'] = ''
            it['docPath'] = ''
            it['downloadUrl'] = ''
            it['compiledAt'] = ''
            it['note'] = ''
            items.append(it)
        led = {'projectId': pid, 'projectName': pname or pid, 'reportUnit': '', 'formCode': '',
               'fillDate': '', 'filler': '', 'ptype': '', 'items': items,
               'templateProjectId': tpl_id, 'templateProjectName': tpl.get('projectName') or ''}
        ledger_save(led)
        return {'ok': True, 'data': led}
    led = ledger_load(pid)
    if op == 'init':
        if not led.get('items'):
            pname = body.get('projectName') or ''
            if not pname:
                for pr in list_projects():
                    if pr.get('id') == pid:
                        pname = pr.get('name') or ''
                        break
            led = {'projectId': pid, 'projectName': pname or pid, 'ptype': body.get('ptype') or '',
                   'items': _ledger_seed_items(pname, body.get('ptype') or '')}
            ledger_save(led)
        return {'ok': True, 'data': led}
    if op == 'add':
        items = led.setdefault('items', [])
        nid = body.get('id') or ('PL-%02d' % (max([int(re.sub(r'\D', '', str(x.get('id') or '0')) or 0) for x in items] + [0]) + 1))
        items.append({'id': nid, 'name': body.get('name') or '未命名方案', 'category': body.get('category') or '专项施工方案',
                      'grade': body.get('grade') or 'C', 'gradeAlt': body.get('gradeAlt') or '',
                      'group': body.get('group') or '', 'groupKey': body.get('groupKey') or '',
                      'seq': body.get('seq') if body.get('seq') is not None else len(items) + 1,
                      'schemeKey': body.get('schemeKey') or 'cscec',
                      'status': body.get('status') or '未编制', 'compiler': body.get('compiler') or '',
                      'reviewer': body.get('reviewer') or '', 'approver': body.get('approver') or '',
                      'dueDate': body.get('dueDate') or '', 'actualDate': body.get('actualDate') or '',
                      'version': body.get('version') or 'V1.0',
                      'applyDoc': body.get('applyDoc') or '', 'reviewDate': body.get('reviewDate') or '',
                      'reviewNote': body.get('reviewNote') or '', 'reviewDoc': body.get('reviewDoc') or '',
                      'revisedDoc': body.get('revisedDoc') or '', 'revisedDate': body.get('revisedDate') or '',
                      'sysApproval': '', 'submitSupervisorDate': '', 'ownerApproval': '', 'supervisorApproval': '',
                      'pdfScan': '', 'supervisorSign': '', 'coverPage': '',
                      'docName': '', 'docPath': '', 'downloadUrl': '', 'compiledAt': '', 'note': body.get('note') or '',
                      'ptype': body.get('ptype') or ''})
        if body.get('projectName'):
            led['projectName'] = body.get('projectName')
        ledger_save(led)
        return {'ok': True, 'data': led}
    if op == 'meta':
        if isinstance(body.get('external'), dict):
            ext = body['external']
            url = str(ext.get('url') or '').strip()
            if not url:
                return {'ok': False, 'error': '请填写腾讯文档链接'}
            if not re.match(r'^https://docs\.qq\.com/', url):
                return {'ok': False, 'error': '仅支持腾讯文档链接（https://docs.qq.com/...）'}
            m = re.search(r'/(sheet|doc|slide|smartsheet|form)/([A-Za-z0-9]+)', url)
            led['external'] = {
                'type': 'tencent-' + (m.group(1) if m else 'sheet'),
                'name': str(ext.get('name') or '腾讯文档方案台账').strip(),
                'url': url,
                'fileId': str(ext.get('fileId') or (m.group(2) if m else '')),
                'tab': str(ext.get('tab') or ''),
            }
        for k in ('reportUnit', 'formCode', 'fillDate', 'filler'):
            if k in body and body[k] is not None:
                led[k] = str(body[k]).strip()
        if body.get('projectName') and str(body.get('projectName')).strip():
            led['projectName'] = str(body.get('projectName')).strip()
        ledger_save(led)
        return {'ok': True, 'data': led}
    if op in ('update', 'link', 'delete'):
        items = led.setdefault('items', [])
        iid = str(body.get('itemId') or body.get('id') or '')
        it = next((x for x in items if str(x.get('id')) == iid), None)
        if not it:
            return {'ok': False, 'error': '台账条目不存在：' + iid}
        if op == 'delete':
            items.remove(it)
        elif op == 'update':
            for k in ('seq', 'name', 'category', 'grade', 'gradeAlt', 'group', 'groupKey', 'schemeKey', 'status',
                      'compiler', 'reviewer', 'approver', 'dueDate', 'actualDate', 'version', 'note', 'ptype',
                      'applyDoc', 'reviewDate', 'reviewNote', 'reviewDoc', 'revisedDoc', 'revisedDate',
                      'sysApproval', 'submitSupervisorDate', 'ownerApproval', 'supervisorApproval',
                      'pdfScan', 'supervisorSign', 'coverPage', 'docName', 'downloadUrl'):
                if k in body and body[k] is not None:
                    it[k] = body[k]
        else:
            it['status'] = body.get('status') or '已编制'
            for k in ('docName', 'docPath', 'downloadUrl', 'compiledAt', 'version', 'compiler', 'ptype'):
                if body.get(k):
                    it[k] = body[k]
            if not it.get('compiledAt'):
                it['compiledAt'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
        ledger_save(led)
        return {'ok': True, 'data': led}
    if op == 'get':
        return {'ok': True, 'data': led}
    if op == 'remove_attach':
        iid = str(body.get('itemId') or '')
        field = str(body.get('field') or '')
        relp = str(body.get('path') or '')
        it = next((x for x in led.get('items') or [] if str(x.get('id')) == iid), None)
        if not it:
            return {'ok': False, 'error': '台账条目不存在：' + iid}
        att = it.get('attachments') or {}
        lst = att.get(field) or []
        keep = [a for a in lst if str(a.get('path') or '') != relp]
        if keep:
            att[field] = keep
        else:
            att.pop(field, None)
        it['attachments'] = att
        # 只允许删除台账附件目录内的文件
        att_root = os.path.abspath(os.path.join(LEDGER_DIR, 'attachments'))
        fp = os.path.abspath(os.path.join(WORKBENCH, relp)) if relp else ''
        if fp and fp.startswith(att_root + os.sep) and os.path.isfile(fp):
            try:
                os.remove(fp)
            except Exception:
                pass
        ledger_save(led)
        return {'ok': True, 'data': led}
    if op == 'upload_attach':
        iid = str(body.get('itemId') or '')
        field = str(body.get('field') or 'extra')
        allowed = ('applyDoc', 'reviewNote', 'reviewDoc', 'revisedDoc', 'pdfScan', 'supervisorSign', 'coverPage', 'extra')
        if field not in allowed:
            return {'ok': False, 'error': '不支持的附件字段：' + field}
        it = next((x for x in led.get('items') or [] if str(x.get('id')) == iid), None)
        if not it:
            return {'ok': False, 'error': '台账条目不存在：' + iid}
        saved = []
        for item in (body.get('files') or []):
            fname, data = item.get('name'), item.get('data')
            if not fname or data is None:
                continue
            safe_name = re.sub(r'[\\/:*?"<>|]', '_', os.path.basename(str(fname)))
            dst_dir = os.path.join(LEDGER_DIR, 'attachments', _ledger_id(pid), _ledger_id(iid), field)
            os.makedirs(dst_dir, exist_ok=True)
            dst = os.path.join(dst_dir, safe_name)
            with open(dst, 'wb') as f:
                f.write(data)
            relp = os.path.relpath(dst, WORKBENCH).replace('\\', '/')
            rec = {'name': safe_name, 'path': relp, 'url': '/api/download?path=' + relp,
                   'size': len(data), 'modified': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}
            lst = it.setdefault('attachments', {}).setdefault(field, [])
            lst[:] = [a for a in lst if a.get('name') != safe_name]
            lst.append(rec)
            saved.append(rec)
        if field in ('applyDoc', 'revisedDoc', 'reviewNote', 'reviewDoc', 'pdfScan', 'supervisorSign', 'coverPage') and saved:
            it[field] = saved[-1]['name']
        ledger_save(led)
        return {'ok': True, 'data': led, 'saved': saved}
    return {'ok': False, 'error': '未知操作：' + op}


def safe_rel_path(rel, roots):
    s = str(rel or '')
    if not s or '..' in s or s.startswith('/') or re.match(r'^[A-Za-z]:', s):
        return None
    for root in roots:
        full = os.path.abspath(os.path.join(root, s))
        if full.startswith(os.path.abspath(root) + os.sep):
            return full
    return None


def save_output(filename, data, sub=''):
    safe = re.sub(r'[\\/:*?"<>|]', '_', str(filename or 'output.bin'))
    d = os.path.join(OUTPUT_DIR, sub) if sub else OUTPUT_DIR
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, safe)
    with open(path, 'wb') as f:
        f.write(data)
    rel = os.path.relpath(path, WORKBENCH).replace('\\', '/')
    return {'path': rel, 'bytes': len(data), 'downloadUrl': '/api/download?path=' + rel}


def _doc_abs(p):
    """把相对（WORKBENCH/ARTIFACTS）或绝对路径解析为可访问的 docx 绝对路径。"""
    s = str(p or '')
    if not s:
        return None
    roots = [os.path.abspath(WORKBENCH), os.path.abspath(ARTIFACTS)]
    if os.path.isabs(s):
        ap = os.path.abspath(s)
        if any(ap.startswith(r + os.sep) for r in roots) and os.path.isfile(ap):
            return ap
        return None
    full = safe_rel_path(s, [WORKBENCH, ARTIFACTS])
    return full if full and os.path.isfile(full) else None


def _rel_url(abs_path):
    ap = os.path.abspath(abs_path)
    for root in (WORKBENCH, ARTIFACTS):
        r = os.path.abspath(root)
        if ap.startswith(r + os.sep):
            return os.path.relpath(ap, r).replace('\\', '/')
    return ''


def _publish_figures(doc_result):
    """为附图补齐相对路径与下载 URL（figures 在 WORKBENCH 下才可下载）。"""
    if not isinstance(doc_result, dict):
        return
    for f in doc_result.get('figures') or []:
        if not isinstance(f, dict):
            continue
        for k in ('vsdx', 'pptx', 'png', 'word_png'):
            fp = f.get(k)
            if fp and os.path.isfile(fp):
                rel = _rel_url(fp)
                if rel:
                    f[k + '_rel'] = rel
                    f[k + '_url'] = '/api/download?path=' + rel


def _has_handcalcs():
    """计算书开源库 handcalcs / latex2mathml 是否已安装到当前 Python 环境。"""
    try:
        import importlib.util
        return bool(importlib.util.find_spec('handcalcs'))
    except Exception:
        return False


RULE_FILES = [
    '编制规则.json', '章节编制规则.json', '版式规范.json', '模板索引.json',
    '常用方案模板.json', 'pipeline_contract.json', '审核规则.json',
    'RuleLibrary_full.json', 'TemplateRuleBinding.json',
    'template_chapter_rules.json',
]


def load_plan_rules(name=''):
    if name:
        if name not in RULE_FILES and os.path.basename(name) != name:
            return None
        p = os.path.join(PLAN_DATA, name)
        if not os.path.isfile(p):
            return None
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    data = {}
    for fname in RULE_FILES:
        p = os.path.join(PLAN_DATA, fname)
        if not os.path.isfile(p):
            data[fname] = {'_missing': True}
            continue
        try:
            with open(p, encoding='utf-8') as f:
                data[fname] = json.load(f)
        except Exception as e:
            data[fname] = {'_error': str(e)}
    return data


def plan_rules_health():
    files = []
    for fname in RULE_FILES:
        p = os.path.join(PLAN_DATA, fname)
        item = {'name': fname, 'exists': os.path.isfile(p), 'bytes': os.path.getsize(p) if os.path.isfile(p) else 0}
        if item['exists']:
            try:
                with open(p, encoding='utf-8') as f:
                    obj = json.load(f)
                item['jsonOk'] = True
                item['topLevel'] = list(obj.keys())[:12] if isinstance(obj, dict) else type(obj).__name__
            except Exception as e:
                item['jsonOk'] = False
                item['error'] = str(e)
        else:
            item['jsonOk'] = False
        files.append(item)
    required = ['编制规则.json', '章节编制规则.json', '版式规范.json', '模板索引.json']
    ok = all(any(x['name'] == n and x.get('jsonOk') for x in files) for n in required)
    return {'ok': ok, 'dir': PLAN_DATA, 'files': files}


def plan_rules_audit():
    health = plan_rules_health()
    rules = load_plan_rules()
    issues = []
    chapter_rule = rules.get('章节编制规则.json') or {}
    chapters = chapter_rule.get('chapters') if isinstance(chapter_rule, dict) else None
    chapter_count = len(chapters) if isinstance(chapters, (list, dict)) else 0
    if chapter_count == 0:
        issues.append({'level': 'P0', 'field': '章节编制规则.json', 'detail': '缺少 chapters 章节规则对象或数组'})
    elif chapter_count < 9:
        issues.append({'level': 'P1', 'field': '章节编制规则.json', 'detail': '章节规则少于 9 章，可能无法覆盖 A/B/C/D 类方案'})
    compile_rule = rules.get('编制规则.json') or {}
    for key in ('skeleton_AB', 'skeleton_CD', 'hardRules'):
        if not compile_rule.get(key):
            issues.append({'level': 'P1', 'field': '编制规则.json', 'detail': '缺少 ' + key})
    template_index = rules.get('模板索引.json') or {}
    for key in ('AB', 'CD'):
        if not template_index.get(key):
            issues.append({'level': 'P1', 'field': '模板索引.json', 'detail': '缺少 ' + key + ' 模板索引'})
    layout = rules.get('版式规范.json') or {}
    if not layout.get('chapter1') or not layout.get('chapter2'):
        issues.append({'level': 'P1', 'field': '版式规范.json', 'detail': '缺少前两章版式规范'})
    return {'ok': not any(x['level'] == 'P0' for x in issues), 'health': health, 'issueCount': len(issues), 'issues': issues}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write('[desktop] ' + (fmt % args) + '\n')

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('content-type', 'application/json; charset=utf-8')
        self.send_header('cache-control', 'no-store')
        self.send_header('access-control-allow-origin', '*')
        self.send_header('content-length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _raw(self, code, data, mime='application/octet-stream', filename=None, inline=False):
        self.send_response(code)
        self.send_header('content-type', mime)
        self.send_header('cache-control', 'no-store')
        self.send_header('access-control-allow-origin', '*')
        if filename:
            from urllib.parse import quote
            disp = 'inline' if inline else 'attachment'
            self.send_header('content-disposition', disp + "; filename*=UTF-8''" + quote(filename))
        self.send_header('content-length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get('content-length') or '0')
        try:
            return json.loads((self.rfile.read(n) if n else b'{}').decode('utf-8') or '{}')
        except Exception:
            return {}

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('access-control-allow-origin', '*')
        self.send_header('access-control-allow-headers', 'content-type')
        self.end_headers()

    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if p == '/favicon.ico':
                self.send_response(204)
                self.end_headers()
                return
            if p in PAGES:
                data = io.open(os.path.join(WEB, PAGES[p]), 'rb').read()
                return self._raw(200, data, 'text/html; charset=utf-8')
            if p == '/api/health':
                return self._send(200, {'ok': True, 'apps': ['总览', '方案编制', '方案审核', '计划', '资料'],
                                        'mode': 'web-desktop', 'workbench': WORKBENCH,
                                        'engines': {k: os.path.isfile(os.path.join(ENGINES, k))
                                                    for k in ['plan_compile.py', 'plan_audit.py', 'schedule_cpm.py', 'agent_compile.py', 'plan_diagram.py',
                                                              'plan_photos.py', 'plan_gantt.py', 'plan_calc.py']},
                                        'diagramSkill': os.path.isfile(os.path.expanduser(r'~\.dsh\skills\mermaid-diagram-generator\SKILL.md')),
                                        'visioSkill': os.path.isfile(os.path.expanduser(r'~\.dsh\skills\visio-flowchart\SKILL.md')),
                                        'ganttSkill': os.path.isfile(os.path.expanduser(r'~\.dsh\skills\gantt-planner\scripts\render_gantt_word.js')),
                                        'calcLib': _has_handcalcs(),
                                        'mermaidAsset': os.path.isfile(os.path.join(APP, 'assets', 'mermaid.min.js'))})
            if p == '/assets/mermaid.min.js':
                f = os.path.join(APP, 'assets', 'mermaid.min.js')
                if not os.path.isfile(f):
                    return self._send(404, {'ok': False, 'error': 'mermaid 资源不存在'})
                return self._raw(200, open(f, 'rb').read(), 'application/javascript; charset=utf-8')
            if p.startswith('/vendor/luckysheet/'):
                root = os.path.abspath(os.path.join(HERE, 'vendor', 'luckysheet'))
                full = os.path.abspath(os.path.join(root, p[len('/vendor/luckysheet/'):].replace('/', os.sep)))
                if not full.startswith(root + os.sep) or not os.path.isfile(full):
                    return self._send(404, {'ok': False, 'error': '资源不存在'})
                mime = mimetypes.guess_type(full)[0] or 'application/octet-stream'
                if full.endswith('.js'): mime = 'application/javascript; charset=utf-8'
                elif full.endswith('.css'): mime = 'text/css; charset=utf-8'
                return self._raw(200, open(full, 'rb').read(), mime)
            if p.startswith('/vendor/office-preview/'):
                root = os.path.abspath(os.path.join(HERE, 'vendor', 'office-preview'))
                full = os.path.abspath(os.path.join(root, p[len('/vendor/office-preview/'):].replace('/', os.sep)))
                if not full.startswith(root + os.sep) or not os.path.isfile(full):
                    return self._send(404, {'ok': False, 'error': '资源不存在'})
                mime = mimetypes.guess_type(full)[0] or 'application/octet-stream'
                if full.endswith('.js'): mime = 'application/javascript; charset=utf-8'
                elif full.endswith('.css'): mime = 'text/css; charset=utf-8'
                return self._raw(200, open(full, 'rb').read(), mime)
            if p == '/api/plan/diagram-health':
                return self._send(200, {'ok': True, 'data': {'engine': os.path.join(ENGINES, 'plan_diagram.py'),
                                                              'mmdc': bool(shutil.which('mmdc')),
                                                              'fallback': 'matplotlib'}})
            if p == '/api/docs/packs':
                return self._send(200, {'ok': True, 'data': docop('packs', {}).get('data')})
            if p == '/api/docs/coverage':
                return self._send(200, {'ok': True, 'data': docop('coverage', {}).get('data')})
            if p == '/api/projects':
                return self._send(200, {'ok': True, 'data': list_projects()})
            if p == '/api/plan/ledger':
                if q.get('op') == 'list' or not q.get('projectId'):
                    return self._send(200, ledger_op({'op': 'list'}))
                return self._send(200, ledger_op({'op': 'get', 'projectId': q.get('projectId')}))
            if p == '/api/plan/ledgers':
                return self._send(200, ledger_op({'op': 'list'}))
            if p == '/api/plan/kb-sync':
                rep = {}
                fp = os.path.join(WORKBENCH, 'agent-compile', 'kb-sync-report.json')
                if os.path.isfile(fp):
                    try: rep = json.load(open(fp, encoding='utf-8'))
                    except Exception: rep = {}
                return self._send(200, {'ok': True, 'data': rep})
            if p == '/api/state':
                st = {}
                if os.path.isfile(STATE_FILE):
                    try: st = json.load(open(STATE_FILE, encoding='utf-8'))
                    except Exception: pass
                return self._send(200, {'ok': True, 'data': st})
            if p == '/api/agent-compile/health':
                return self._send(200, {'ok': True, 'data': {'version': 'agent-compile-web-1',
                                                             'artifactsDir': ARTIFACTS, 'order31': 9,
                                                             'engine': os.path.join(ENGINES, 'agent_compile.py')}})
            if p == '/api/agent-compile/run':
                rid = q.get('runId', '')
                if not re.match(r'^[A-Za-z0-9_-]{3,80}$', rid):
                    return self._send(400, {'ok': False, 'error': '非法 runId'})
                d = os.path.join(ARTIFACTS, rid)
                out = {}
                for f in sorted(glob.glob(os.path.join(d, '*.json'))):
                    try: out[os.path.splitext(os.path.basename(f))[0]] = json.load(open(f, encoding='utf-8'))
                    except Exception: pass
                return self._send(200, {'ok': True, 'runId': rid, 'dir': d, 'data': out})
            if p in ('/api/plan/audit-docx', '/api/plan/audit-docx-file'):
                return self._send(405, {'ok': False, 'error': '请使用 POST 提交 DOCX 路径或上传文件'})
            if p == '/api/plan/audit-health':
                return self._send(200, {'ok': True, 'data': {'engine': os.path.join(ENGINES, 'plan_audit.py'),
                                                             'auditPlanPy': os.path.isfile(r'C:\Users\dengw\.dsh\skills\engineering-review\scripts\audit_plan.py')}})
            if p == '/api/plan/rules':
                name = q.get('name', '')
                data = load_plan_rules(name)
                if data is None:
                    return self._send(404, {'ok': False, 'error': '规则文件不存在或未允许读取：' + name})
                return self._send(200, {'ok': True, 'data': data})
            if p == '/api/plan/rules-health':
                return self._send(200, {'ok': True, 'data': plan_rules_health()})
            if p == '/api/plan/rules-audit':
                return self._send(200, {'ok': True, 'data': plan_rules_audit()})
            if p == '/api/plan/docx-preview':
                full = _doc_abs(q.get('path', ''))
                if not full:
                    return self._send(404, {'ok': False, 'error': '文件不存在或路径非法'})
                import plan_preview as PVP
                model = PVP.preview(full)
                rel = _rel_url(full)
                model['relPath'] = rel
                model['downloadUrl'] = '/api/download?path=' + rel if rel else ''
                return self._send(200, {'ok': True, 'data': model})
            if p == '/api/office/file':
                import office_hub as OH
                full = OH.office_abs(q.get('path', ''))
                if not full:
                    return self._send(404, {'ok': False, 'error': '文件不存在或路径非法'})
                mime = mimetypes.guess_type(full)[0] or 'application/octet-stream'
                if full.lower().endswith(('.docx', '.xlsx', '.pptx', '.doc', '.xls', '.ppt')) and q.get('inline'):
                    pass
                inline = str(q.get('inline') or '') in ('1', 'true', 'yes')
                return self._raw(200, open(full, 'rb').read(), mime, os.path.basename(full), inline=inline)
            if p == '/api/kb/stats':
                import kb_hub as KB
                st = KB.stats(scope=q.get('scope') or None)
                st['workerRunning'] = _kb_worker_state().get('running')
                return self._send(200, {'ok': True, 'data': st})
            if p == '/api/kb/search':
                import kb_hub as KB
                data = KB.search(q.get('q', ''), limit=q.get('limit') or 30, offset=q.get('offset') or 0,
                                 ext=q.get('ext'), folder=q.get('folder'), category=q.get('category'), status=q.get('status'),
                                 scope=q.get('scope') or None)
                return self._send(200, {'ok': True, 'data': data})
            if p == '/api/kb/doc':
                import kb_hub as KB
                d = KB.doc_detail(doc_id=q.get('id'), path=q.get('path'))
                if not d:
                    return self._send(404, {'ok': False, 'error': '知识库中没有该文档'})
                return self._send(200, {'ok': True, 'data': d})
            if p == '/api/kb/files':
                import kb_hub as KB
                data = KB.files_by_folder(folder=q.get('folder') or None, exts=q.get('ext') or None,
                                          limit=q.get('limit') or 120, offset=q.get('offset') or 0,
                                          scope=q.get('scope') or None)
                return self._send(200, {'ok': True, 'data': data})
            if p == '/api/kb/shared/status':
                import kb_shared as SKB
                return self._send(200, {'ok': True, 'data': SKB.status()})
            if p == '/api/kb/shared/list':
                import kb_shared as SKB
                data = SKB.list_docs(q.get('q', ''), category=q.get('category', ''),
                                     limit=q.get('limit') or 60, offset=q.get('offset') or 0)
                return self._send(200, {'ok': True, 'data': data})
            if p == '/api/kb/shared/doc':
                import kb_shared as SKB
                d = SKB.get_doc(doc_id=q.get('id'), slug=q.get('slug'))
                if not d:
                    return self._send(404, {'ok': False, 'error': '共享知识库中没有该条目'})
                return self._send(200, {'ok': True, 'data': d})
            if p == '/api/kb/shared/export':
                import kb_shared as SKB
                return self._send(200, {'ok': True, 'data': SKB.export_pack()})
            if p == '/api/download':
                full = safe_rel_path(q.get('path', ''), [WORKBENCH, ARTIFACTS])
                if not full or not os.path.isfile(full):
                    return self._send(404, {'ok': False, 'error': '文件不存在或路径非法'})
                mime = mimetypes.guess_type(full)[0] or 'application/octet-stream'
                inline = str(q.get('inline') or '') in ('1', 'true', 'yes')
                return self._raw(200, open(full, 'rb').read(), mime, os.path.basename(full), inline=inline)
            if p == '/api/files/list':
                sub = q.get('sub', '')
                root = safe_rel_path(sub, [WORKBENCH]) or OUTPUT_DIR
                if not os.path.isdir(root): root = OUTPUT_DIR
                items = [{'name': os.path.basename(x), 'bytes': os.path.getsize(x),
                          'modified': datetime.datetime.fromtimestamp(os.path.getmtime(x)).strftime('%Y-%m-%d %H:%M:%S'),
                          'downloadUrl': '/api/download?path=' + os.path.relpath(x, WORKBENCH).replace('\\', '/')}
                         for x in sorted(glob.glob(os.path.join(root, '*')), key=os.path.getmtime, reverse=True) if os.path.isfile(x)]
                return self._send(200, {'ok': True, 'data': items})
            return self._send(404, {'ok': False, 'error': '未知接口：' + p})
        except Exception as e:
            return self._send(500, {'ok': False, 'error': str(e), 'trace': traceback.format_exc()[-700:]})

    def do_POST(self):
        u = urlparse(self.path)
        p = u.path
        try:
            ct = self.headers.get('content-type') or ''
            if 'multipart/form-data' in ct:
                n = int(self.headers.get('content-length') or '0')
                raw = self.rfile.read(n)
                m = re.search(rb'boundary=([^;]+)', ct.encode('utf-8'))
                boundary = m.group(1).strip(b'"') if m else b'----boundary'
                parts = raw.split(b'--' + boundary)
                fields, files, file_list = {}, {}, []
                for part in parts:
                    if b'\r\n\r\n' not in part:
                        continue
                    head, payload = part.split(b'\r\n\r\n', 1)
                    payload = payload.rstrip(b'\r\n')
                    hm = re.search(rb'name="([^"]+)"', head)
                    if not hm:
                        continue
                    field = hm.group(1).decode('utf-8', 'replace')
                    fm = re.search(rb'filename="([^"]*)"', head)
                    if fm:
                        fname = fm.group(1).decode('utf-8', 'replace')
                        if fname and payload:
                            if p in ('/api/plan/ledger/upload', '/api/office/upload'):
                                file_list.append({'field': field, 'name': fname, 'data': payload})
                            safe = re.sub(r'[\\/:*?"<>|]', '_', fname)
                            dest = os.path.join(ARTIFACTS, datetime.datetime.now().strftime('%Y%m%d%H%M%S') + '_' + safe)
                            if p not in ('/api/plan/ledger/upload', '/api/office/upload'):
                                open(dest, 'wb').write(payload)
                            files[field] = {'name': fname, 'path': dest, 'bytes': len(payload)}
                    else:
                        fields[field] = payload.decode('utf-8', 'replace')
                body = {'fields': fields, 'files': files}
                if p == '/api/plan/ledger/upload':
                    if not file_list:
                        return self._send(400, {'ok': False, 'error': '未收到附件文件'})
                    res = ledger_op({'op': 'upload_attach', 'projectId': fields.get('projectId'),
                                     'itemId': fields.get('itemId'), 'field': fields.get('field') or 'extra',
                                     'files': [{'name': x['name'], 'data': x['data']} for x in file_list]})
                    return self._send(200 if res.get('ok') else 400, res)
                if p == '/api/office/upload':
                    if not file_list:
                        return self._send(400, {'ok': False, 'error': '未收到上传文件'})
                    import office_hub as OH
                    saved = []
                    for it in file_list:
                        saved.append(OH.save_upload(it['name'], it['data'], fields.get('folder') or ''))
                    return self._send(200, {'ok': True, 'data': saved, 'item': saved[-1] if saved else None})
                if p == '/api/plan/audit-upload':
                    doc = files.get('docx') or next(iter(files.values()), None)
                    if not doc:
                        return self._send(400, {'ok': False, 'error': '未收到 .docx 文件'})
                    return self._send(200, run_engine(os.path.join(ENGINES, 'plan_audit.py'),
                                                      {'docx': doc['path'], 'fileName': doc['name'], 'text': fields.get('text', '')}))
                return self._send(400, {'ok': False, 'error': '不支持的 multipart 接口：' + p})
            body = self._body()
            if p == '/api/office/op':
                import office_hub as OH
                op = str(body.get('op') or '')
                path = body.get('path') or ''
                if op == 'stats':
                    return self._send(200, {'ok': True, 'data': OH.stats()})
                if op == 'list':
                    return self._send(200, OH.list_office(body.get('folder') or ''))
                if op == 'recent':
                    return self._send(200, {'ok': True, 'data': OH.recent_files(int(body.get('limit') or 30))})
                if op == 'read':
                    return self._send(200, OH.read_file(path))
                if op == 'preview_pdf':
                    return self._send(200, OH.render_preview_pdf(path))
                if op == 'save_word':
                    return self._send(200, OH.save_word(path, body))
                if op == 'save_sheet':
                    return self._send(200, OH.save_sheet(path, body.get('patches'), body.get('ops')))
                if op == 'save_slides':
                    return self._send(200, OH.save_slides(path, body.get('patches')))
                if op == 'pdf_op':
                    return self._send(200, OH.pdf_op(path, body.get('action') or 'rotate', body.get('page'), body.get('deg', 90)))
                if op == 'new':
                    return self._send(200, OH.new_file(body.get('kind') or 'word', body.get('name') or '', body.get('folder') or ''))
                if op == 'rename':
                    return self._send(200, OH.rename_file(path, body.get('name') or ''))
                if op == 'delete':
                    return self._send(200, OH.delete_file(path))
                if op == 'copy_to_office':
                    return self._send(200, OH.copy_to_office(path))
                if op == 'mkdir':
                    return self._send(200, OH.mkdir(body.get('folder') or '', body.get('name') or '新建文件夹'))
                if op == 'xls_to_xlsx':
                    return self._send(200, OH.xls_to_xlsx(path))
                if op == 'plugins':
                    return self._send(200, {'ok': True, 'data': OH.list_plugins()})
                if op == 'add_plugin':
                    return self._send(200, OH.add_plugin(body.get('url'), body.get('name')))
                if op == 'remove_plugin':
                    return self._send(200, OH.remove_plugin(body.get('id')))
                return self._send(400, {'ok': False, 'error': '未知办公操作：' + op})
            if p == '/api/kb/scan':
                import kb_hub as KB
                summary = KB.scan_catalog(body.get('root') or None)
                return self._send(200, {'ok': True, 'data': summary})
            if p == '/api/kb/index/start':
                import kb_hub as KB
                st = _kb_worker_state()
                if st.get('running'):
                    return self._send(200, {'ok': True, 'data': dict(st, started=False)})
                try:
                    if os.path.exists(os.path.join(KB.KB_ROOT, 'kb_worker.stop')):
                        os.remove(os.path.join(KB.KB_ROOT, 'kb_worker.stop'))
                except Exception:
                    pass
                worker = os.path.join(ENGINES, 'kb_worker.py')
                cmd = [PY, '-X', 'utf8', worker]
                pr = body.get('priorities')
                if pr:
                    cmd += ['--only-priority', ','.join(str(x) for x in pr)]
                kwargs = {'cwd': ENGINES, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
                if os.name == 'nt':
                    kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
                sub = subprocess.Popen(cmd, **kwargs)
                return self._send(200, {'ok': True, 'data': {'started': True, 'pid': sub.pid}})
            if p == '/api/kb/index/stop':
                import kb_hub as KB
                open(os.path.join(KB.KB_ROOT, 'kb_worker.stop'), 'w', encoding='utf-8').write('stop')
                return self._send(200, {'ok': True, 'data': {'stopping': True}})
            if p == '/api/kb/shared/config':
                import kb_shared as SKB
                cfg = SKB.save_config(body)
                return self._send(200, {'ok': True, 'data': SKB.status(), 'config': {
                    'source': cfg.get('source'), 'serverUrl': cfg.get('serverUrl'),
                    'githubIndexUrl': cfg.get('githubIndexUrl'), 'tokenConfigured': bool(cfg.get('token'))}})
            if p == '/api/kb/shared/sync':
                import kb_shared as SKB
                try:
                    return self._send(200, {'ok': True, 'data': SKB.sync()})
                except Exception as e:
                    return self._send(400, {'ok': False, 'error': str(e)})
            if p == '/api/kb/shared/publish':
                import kb_shared as SKB
                try:
                    return self._send(200, {'ok': True, 'data': SKB.publish(body)})
                except Exception as e:
                    return self._send(400, {'ok': False, 'error': str(e)})
            if p == '/api/state':
                if os.path.isfile(STATE_FILE):
                    st = json.load(open(STATE_FILE, encoding='utf-8'))
                else:
                    st = {}
                st.update(body)
                with open(STATE_FILE, 'w', encoding='utf-8') as f:
                    json.dump(st, f, ensure_ascii=False, indent=2)
                return self._send(200, {'ok': True, 'data': st})
            if p == '/api/plan/ledger':
                return self._send(200, ledger_op(body))
            if p == '/api/plan/kb-sync':
                r = run_engine(os.path.join(ENGINES, 'plan_kb_sync.py'),
                               {'perBiz': int(body.get('perBiz') or 6), 'biz': body.get('biz') or None}, timeout=280)
                return self._send(200, r if isinstance(r, dict) else {'ok': False, 'error': '同步失败'})
            if p == '/api/docs/op':
                op = body.get('op')
                if op == 'projectList':
                    return self._send(200, {'ok': True, 'data': list_projects()})
                return self._send(200, docop(op, body.get('args')))
            if p == '/api/docs/export':
                op = body.get('op') or 'exportExcel'
                args = body.get('args') or {}
                r = docop(op, args)
                if not r.get('ok'):
                    return self._send(200, r)
                data = r.get('data') or {}
                b64 = data.get('base64') or (r.get('base64'))
                ext = {'exportExcel': 'xlsx', 'exportPdf': 'pdf', 'exportDocx': 'docx', 'renderHtml': 'html'}.get(op, 'bin')
                mime = {'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                        'pdf': 'application/pdf',
                        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                        'html': 'text/html; charset=utf-8'}[ext]
                name = (body.get('filename') or ('资料导出_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))) + '.' + ext
                raw = base64.b64decode(b64) if b64 else str(data.get('html') or '').encode('utf-8')
                saved = save_output(name, raw)
                return self._send(200, {'ok': True, 'data': dict(data, **saved, filename=name, mime=mime)})
            if p == '/api/docs/write':
                rel = str(body.get('path') or '')
                if not rel or '..' in rel or os.path.isabs(rel):
                    return self._send(400, {'ok': False, 'error': '非法路径'})
                dest = os.path.join(WORKBENCH, rel)
                if not os.path.abspath(dest).startswith(os.path.abspath(WORKBENCH)):
                    return self._send(400, {'ok': False, 'error': '越界路径'})
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                data = base64.b64decode(body['base64']) if body.get('base64') else str(body.get('content') or '').encode('utf-8')
                open(dest, 'wb').write(data)
                return self._send(200, {'ok': True, 'path': rel, 'bytes': len(data),
                                        'downloadUrl': '/api/download?path=' + rel})
            if p == '/api/plan/diagram/render':
                code = body.get('code', '')
                if not code.strip():
                    return self._send(400, {'ok': False, 'error': '请填写 Mermaid 流程图代码'})
                if len(code) > 200000:
                    return self._send(400, {'ok': False, 'error': '流程图代码过长'})
                r = run_engine(os.path.join(ENGINES, 'plan_diagram.py'),
                               {'op': body.get('op', 'render'), 'code': code,
                                'format': body.get('format', 'svg'), 'title': body.get('title', ''),
                                'docxPath': body.get('docxPath', '')}, timeout=120)
                if body.get('savePng'):
                    png = r.get('pngBase64')
                    if png:
                        saved = save_output(body.get('filename') or ('流程图_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '.png'), base64.b64decode(png))
                        r.update(saved)
                if body.get('insertDocx'):
                    dp = _doc_abs(body.get('insertDocx', ''))
                    png = r.get('pngBase64')
                    if dp and png:
                        import plan_diagram as PD
                        out = PD.insert_png_to_docx(dp, base64.b64decode(png), body.get('title', ''))
                        rel = _rel_url(out)
                        r['insertedDocx'] = rel
                        r['insertedDownloadUrl'] = '/api/download?path=' + rel if rel else ''
                return self._send(200, r)
            if p == '/api/plan/compile-docx':
                r = run_engine(os.path.join(ENGINES, 'plan_compile.py'), body, timeout=300)
                if r.get('ok') and r.get('file') and os.path.isfile(r['file']):
                    abs_src = r['file']
                    raw = open(abs_src, 'rb').read()
                    r.update(save_output(r.get('name') or '方案.docx', raw))
                    r['file'] = r['path']
                    r['absPath'] = os.path.join(WORKBENCH, r['path'])
                    r['previewPath'] = r['path']
                    r['sourcePath'] = abs_src
                    _publish_figures(r)
                    try:
                        pid = body.get('projectId'); iid = body.get('ledgerItemId')
                        if pid and iid:
                            body2 = {'op': 'link', 'projectId': pid, 'itemId': iid,
                                     'docName': r.get('name') or '', 'docPath': r.get('path') or '',
                                     'downloadUrl': r.get('downloadUrl') or '',
                                     'compiledAt': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
                                     'ptype': body.get('ptype') or (body.get('info') or {}).get('ptype') or ''}
                            ledger_op(body2)
                    except Exception:
                        pass
                return self._send(200, r)
            if p == '/api/plan/docx-edit':
                full = _doc_abs(body.get('path', ''))
                if not full:
                    return self._send(404, {'ok': False, 'error': '文件不存在或路径非法'})
                import plan_preview as PVP
                res = PVP.apply_edits(full, body)
                rel = _rel_url(res['file'])
                res['relPath'] = rel
                res['previewPath'] = rel
                res['downloadUrl'] = '/api/download?path=' + rel if rel else ''
                return self._send(200, {'ok': True, 'data': res})
            if p in ('/api/plan/audit', '/api/plan/audit-docx'):
                r = run_engine(os.path.join(ENGINES, 'plan_audit.py'), body)
                return self._send(200, r)
            if p == '/api/schedule/analyze':
                r = run_engine(os.path.join(ENGINES, 'schedule_cpm.py'), body)
                return self._send(200, r)
            m = re.match(r'^/api/agent-compile/(spec|facts|chapter|qa|deliver)$', p)
            if m:
                op = m.group(1)
                r = run_engine(os.path.join(ENGINES, 'agent_compile.py'), {'op': op, 'body': body}, timeout=300 if op == 'deliver' else 120)
                if op == 'deliver' and r.get('ok'):
                    wrapper = r.get('data') if isinstance(r.get('data'), dict) else {}
                    doc_result = wrapper.get('data') if isinstance(wrapper, dict) else None
                    if isinstance(doc_result, dict) and doc_result.get('ok') and doc_result.get('file') and os.path.isfile(doc_result['file']):
                        with open(doc_result['file'], 'rb') as f:
                            raw = f.read()
                        saved = save_output(doc_result.get('name') or '方案.docx', raw)
                        doc_result.update(saved)
                        doc_result['file'] = saved['path']
                        doc_result['downloadUrl'] = saved['downloadUrl']
                        doc_result['absPath'] = os.path.join(WORKBENCH, saved['path'])
                        doc_result['previewPath'] = saved['path']
                        doc_result['sourcePath'] = doc_result.get('sourcePath') or ''
                        _publish_figures(doc_result)
                return self._send(200, r)
            return self._send(404, {'ok': False, 'error': '未知接口：' + p})
        except Exception as e:
            return self._send(500, {'ok': False, 'error': str(e), 'trace': traceback.format_exc()[-700:]})


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18766
    srv = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print('engineering web-desktop server http://127.0.0.1:%d (web=%s, workbench=%s)' % (port, WEB, WORKBENCH), flush=True)
    srv.serve_forever()
