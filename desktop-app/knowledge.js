window.__ModuleLoader__.load({
  id: '@local/knowledge-hub',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const useState = React.useState, useEffect = React.useEffect, useCallback = React.useCallback, useRef = React.useRef;

    function api(path, body) {
      if (window.__engApi) return window.__engApi(path, body);
      return fetch(path, body === undefined ? { headers: { accept: 'application/json' } } : { method: 'POST', headers: { 'content-type': 'application/json', accept: 'application/json' }, body: JSON.stringify(body) }).then(function (r) { return r.json(); });
    }
    function toast(msg, err) { if (window.__appToast) window.__appToast(msg, !!err); }
    function fmtSize(n) { if (!n && n !== 0) return '—'; if (n >= 1048576) return (n / 1048576).toFixed(1) + ' MB'; if (n >= 1024) return Math.round(n / 1024) + ' KB'; return n + ' B'; }
    function extLabel(ext) { const e = String(ext || '').replace('.', '').toLowerCase(); if (['docx', 'doc'].indexOf(e) >= 0) return 'Word'; if (['xlsx', 'xlsm', 'xls', 'csv'].indexOf(e) >= 0) return 'Excel'; if (['pptx', 'ppt'].indexOf(e) >= 0) return 'PPT'; if (e === 'pdf') return 'PDF'; if (['jpg', 'jpeg', 'png', 'gif', 'webp'].indexOf(e) >= 0) return '图片'; if (e === 'dwg') return '图纸'; if (['mp4', 'mp3', 'wav', 'avi', 'mov', 'wmv'].indexOf(e) >= 0) return '音视频'; if (e === 'zip' || e === 'rar' || e === '7z') return '压缩包'; return (e || '文件').toUpperCase(); }
    function statusLabel(s) { return ({ pending: '待抽取', indexing: '抽取中', indexed: '已索引', empty: '无正文', metadata: '仅目录', error: '抽取异常', skipped: '已跳过' }[s] || s || '—'); }
    function escRe(s) { return String(s || '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
    function highlight(text, q) {
      const tx = String(text || '');
      const qq = String(q || '').trim();
      if (!qq || qq.length < 2) return tx;
      try {
        const parts = tx.split(new RegExp('(' + escRe(qq) + ')', 'gi'));
        return parts.map((p, i) => i % 2 ? h('mark', { key: i, style: { background: '#fef08a', padding: '0 1px' } }, p) : p);
      } catch (e) { return tx; }
    }

    const CSS = `
.kbh-root{padding:14px 18px 36px;max-width:1840px;margin:0 auto;color:#1e293b;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif}
.kbh-hero{background:linear-gradient(135deg,#312e81,#1d4ed8 55%,#0e7490);color:#fff;border-radius:14px;padding:15px 22px;display:flex;justify-content:space-between;align-items:center;gap:16px;box-shadow:0 8px 24px rgba(49,46,129,.2)}
.kbh-hero h2{margin:0 0 5px;font-size:19px}
.kbh-hero p{margin:0;font-size:12px;opacity:.93;line-height:1.6}
.kbh-kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:10px 0}
.kbh-kpi{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:8px 12px}
.kbh-kpi .lab{font-size:11px;color:#64748b}
.kbh-kpi .val{font-size:17px;font-weight:700;margin-top:2px}
.kbh-btn{border:1px solid #cbd5e1;background:#fff;color:#334155;border-radius:8px;padding:5px 11px;font-size:12px;cursor:pointer;display:inline-flex;align-items:center;gap:4px;font-family:inherit;line-height:1.4}
.kbh-btn:hover{border-color:#2563eb;color:#1d4ed8}
.kbh-btn.primary{background:#1d4ed8;border-color:#1d4ed8;color:#fff;font-weight:600}
.kbh-btn.green{background:#0f766e;border-color:#0f766e;color:#fff;font-weight:600}
.kbh-btn.danger{color:#b91c1c;border-color:#fecaca}
.kbh-btn.sm{padding:2px 7px;font-size:11px}
.kbh-btn[disabled]{opacity:.5;cursor:not-allowed}
.kbh-bar{display:flex;flex-wrap:wrap;align-items:center;gap:7px;margin:9px 0}
.kbh-layout{display:block}
.kbh-side{background:#fff;border:1px solid #e2e8f0;border-radius:12px;display:flex;flex-direction:column;max-height:calc(100vh - 230px);min-height:500px;overflow:hidden}
.kbh-sidehead{padding:9px;border-bottom:1px solid #e2e8f0;background:#f8fafc}
.kbh-input{width:100%;border:1px solid #cbd5e1;border-radius:7px;padding:6px 8px;font-size:12px;outline:none;font-family:inherit;color:#1e293b;background:#fff;box-sizing:border-box}
.kbh-input:focus{border-color:#2563eb;box-shadow:0 0 0 2px rgba(37,99,235,.12)}
.kbh-chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.kbh-chip{border:1px solid #e2e8f0;background:#fff;border-radius:99px;padding:2px 8px;font-size:11px;cursor:pointer;color:#475569}
.kbh-chip.on{background:#eff6ff;border-color:#60a5fa;color:#1d4ed8;font-weight:600}
.kbh-list{flex:1;overflow:auto;padding:6px}
.kbh-item{padding:7px 34px 7px 9px;border-radius:8px;border:1px solid transparent;cursor:pointer;margin-bottom:3px;position:relative}
.kbh-item:hover{background:#f8fafc;border-color:#e2e8f0}
.kbh-item.on{background:#eff6ff;border-color:#93c5fd}
.kbh-pv{position:absolute;right:5px;top:5px;border:1px solid #e2e8f0;background:#fff;border-radius:5px;font-size:11px;color:#475569;cursor:pointer;padding:1px 5px;line-height:1.5;font-family:inherit}
.kbh-pv:hover{border-color:#2563eb;color:#1d4ed8;background:#eff6ff}
.kbh-item .t{font-size:12px;font-weight:600;line-height:1.45;word-break:break-all}
.kbh-item .m{font-size:10px;color:#64748b;margin-top:3px;display:flex;gap:5px;flex-wrap:wrap;align-items:center}
.kbh-item .sn{font-size:11px;color:#475569;margin-top:4px;line-height:1.5;max-height:3.1em;overflow:hidden}
.kbh-badge{display:inline-block;font-size:10px;padding:1px 5px;border-radius:4px;background:#e2e8f0;color:#475569}
.kbh-badge.ok{background:#dcfce7;color:#15803d}.kbh-badge.warn{background:#fef3c7;color:#b45309}.kbh-badge.err{background:#fee2e2;color:#b91c1c}.kbh-badge.blue{background:#dbeafe;color:#1d4ed8}
.kbh-main{background:#fff;border:1px solid #e2e8f0;border-radius:12px;min-height:500px;display:flex;flex-direction:column;overflow:hidden;max-height:calc(100vh - 230px)}
.kbh-mhead{padding:9px 13px;border-bottom:1px solid #e2e8f0;background:#f8fafc;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.kbh-mhead .fn{font-weight:700;font-size:13px;max-width:520px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.kbh-mbody{flex:1;overflow:auto;padding:13px 16px}
.kbh-empty{padding:46px 20px;text-align:center;color:#64748b;font-size:13px;line-height:1.8}
.kbh-detail h3{margin:0 0 8px;font-size:16px}
.kbh-meta{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px 16px;font-size:12px;margin-bottom:12px;padding:10px 12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px}
.kbh-meta b{color:#475569;font-weight:600}
.kbh-path{font-size:11px;color:#64748b;word-break:break-all;font-family:Consolas,monospace}
.kbh-chunk{border:1px solid #e2e8f0;border-radius:8px;padding:10px 12px;margin-bottom:8px;background:#fff}
.kbh-chunk .hd{font-size:11px;color:#1d4ed8;font-weight:700;margin-bottom:4px}
.kbh-chunk .tx{font-size:12px;line-height:1.75;white-space:pre-wrap;word-break:break-word;color:#334155}
.kbh-section-title{font-size:13px;font-weight:700;margin:12px 0 7px;color:#0f172a}
.kbh-owui{border:1px solid #c7d2fe;background:linear-gradient(135deg,#eef2ff,#ecfeff);border-radius:12px;padding:12px 14px;margin-top:10px}
.kbh-owui h3{margin:0 0 4px;font-size:14px;color:#312e81}
.kbh-owui p{margin:0 0 8px;font-size:12px;color:#475569;line-height:1.6}
.kbh-progress{height:8px;background:#e2e8f0;border-radius:99px;overflow:hidden;margin:6px 0}
.kbh-progress i{display:block;height:100%;background:linear-gradient(90deg,#2563eb,#0d9488);border-radius:99px}
.kbh-frame{width:100%;height:540px;border:1px solid #c7d2fe;border-radius:10px;background:#fff;margin-top:8px}
.kbh-pmask{position:fixed;inset:0;z-index:9998;background:rgba(15,23,42,.62);display:flex;align-items:center;justify-content:center;padding:22px}
.kbh-pmodal{width:94vw;height:92vh;max-width:1560px;background:#fff;border-radius:12px;box-shadow:0 24px 70px rgba(0,0,0,.4);display:flex;flex-direction:column;overflow:hidden}
.kbh-pmodal .hd{display:flex;align-items:center;gap:9px;padding:9px 13px;border-bottom:1px solid #e2e8f0;background:#f8fafc;flex:0 0 auto}
.kbh-pmodal .hd .fn{font-weight:700;font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:60vw}
.kbh-pmodal .bd{flex:1;min-height:0;display:flex;flex-direction:column;background:#525659}
.kbh-pmodal .bd iframe{width:100%;flex:1;border:0;display:block;background:#525659}
.kbh-pmodal .bd .img{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;background:#0f172a;padding:12px}
.kbh-pmodal .bd .img img{max-width:100%;max-height:100%;object-fit:contain;background:#fff}
.kbh-pmodal .bd .tx{flex:1;overflow:auto;margin:0;padding:16px 20px;background:#fff;font:12.5px/1.75 Consolas,'Microsoft YaHei',monospace;white-space:pre-wrap;word-break:break-word;color:#1e293b}
.kbh-pmodal .bd .ph{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#e2e8f0;font-size:13px;gap:10px;padding:24px;text-align:center;line-height:1.8}
.kbh-sharebox{background:#fff;border:1px solid #bfdbfe;border-radius:12px;padding:12px 14px;margin-bottom:10px}
.kbh-sharebox .top{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:8px}
.kbh-sharebox .title{font-size:13px;font-weight:700;color:#1e3a8a}
.kbh-sharebox .row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.kbh-sharebox .row .kbh-input{flex:1;min-width:220px}
.kbh-sharebox select.kbh-input{flex:0 0 140px;min-width:0}
.kbh-share-grid{display:grid;grid-template-columns:360px minmax(0,1fr);gap:12px;align-items:start}
.kbh-share-grid .kbh-side,.kbh-share-grid .kbh-main{max-height:calc(100vh - 360px);min-height:420px}
.kbh-doc-body{font-size:13px;line-height:1.85;white-space:pre-wrap;word-break:break-word;color:#1e293b;background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:14px 16px}
.kbh-share-link{margin-left:4px;border:1px solid #cbd5e1;background:#fff;color:#1d4ed8;border-radius:5px;font-size:10px;padding:1px 6px;cursor:pointer;font-family:inherit}
.kbh-share-link:hover{background:#eff6ff;border-color:#93c5fd}
@media(max-width:1100px){.kbh-kpis{grid-template-columns:repeat(2,1fr)}.kbh-share-grid{grid-template-columns:1fr}}
@media(max-width:800px){.kbh-layout{grid-template-columns:1fr}}
`;
    const KCSS = CSS;

    function KnowledgeApp() {
      const [stats, setStats] = useState(null);
      const [q, setQ] = useState('');
      const [folder, setFolder] = useState('');
      const [category, setCategory] = useState('');
      const [ext, setExt] = useState('');
      const [data, setData] = useState(null);
      const [busy, setBusy] = useState(false);
      const [tab, setTab] = useState('catalog');
      const [owui, setOwui] = useState(null);
      const [owuiBusy, setOwuiBusy] = useState(false);
      const [frameOn, setFrameOn] = useState(false);
      const [scanning, setScanning] = useState(false);
      const [shared, setShared] = useState(null);
      const [sharedData, setSharedData] = useState(null);
      const [sharedBusy, setSharedBusy] = useState(false);
      const [sharedQ, setSharedQ] = useState('');
      const [sharedDoc, setSharedDoc] = useState(null);
      const [cfgSource, setCfgSource] = useState('github');
      const [cfgUrl, setCfgUrl] = useState('');
      const [cfgToken, setCfgToken] = useState('');
      const [cfgGithub, setCfgGithub] = useState('');
      const autoRef = useRef(null);

      const loadStats = useCallback(() => fetch('/api/kb/stats?scope=plan').then((r) => r.json()).then((r) => { if (r && r.ok) setStats(r.data); }).catch(() => {}), []);
      const loadOwui = useCallback(() => fetch('/api/kb/owui/status').then((r) => r.json()).then((r) => { if (r && r.ok) setOwui(r.data); }).catch(() => {}), []);
      const applySharedConfig = useCallback((s) => {
        if (!s) return;
        setCfgSource(s.source || 'github');
        setCfgUrl(s.serverUrl || '');
        setCfgGithub(s.githubIndexUrl || '');
      }, []);
      const loadShared = useCallback(() => fetch('/api/kb/shared/status').then((r) => r.json()).then((r) => {
        if (r && r.ok) { setShared(r.data); applySharedConfig(r.data); }
      }).catch(() => {}), [applySharedConfig]);
      const searchShared = useCallback((qv) => {
        const query = qv === undefined ? sharedQ : qv;
        setSharedBusy(true);
        const qs = 'q=' + encodeURIComponent(query || '') + '&limit=100';
        fetch('/api/kb/shared/list?' + qs).then((r) => r.json()).then((r) => {
          setSharedBusy(false);
          if (r && r.ok) setSharedData(r.data);
        }).catch(() => { setSharedBusy(false); });
      }, [sharedQ]);
      const search = useCallback((over) => {
        const opt = Object.assign({ q: q, folder: folder, category: category, ext: ext }, over || {});
        setBusy(true);
        const qs = 'q=' + encodeURIComponent(opt.q || '') + '&folder=' + encodeURIComponent(opt.folder || '') + '&category=' + encodeURIComponent(opt.category || '') + '&ext=' + encodeURIComponent(opt.ext || '') + '&scope=plan&limit=60&offset=0';
        fetch('/api/kb/search?' + qs).then((r) => r.json()).then((r) => { setBusy(false); if (r && r.ok) setData(r.data); }).catch((e) => { setBusy(false); toast('检索失败：' + e.message, true); });
      }, [q, folder, category, ext]);

      useEffect(() => { loadStats(); loadOwui(); search({ q: '', folder: '', category: '', ext: '' }); loadShared(); searchShared(''); }, []);
      useEffect(() => {
        if (tab !== 'catalog') return;
        loadStats(); loadOwui();
        if (autoRef.current) clearInterval(autoRef.current);
        autoRef.current = setInterval(() => { loadStats(); loadOwui(); }, 4000);
        return () => { if (autoRef.current) clearInterval(autoRef.current); };
      }, [tab]);
      useEffect(() => { if (tab === 'shared') { loadShared(); searchShared(); } }, [tab]);

      const openPreview = (it) => {
        if (!it) return;
        if (window.__engOpenPreview) window.__engOpenPreview({ path: it.path, name: it.name, ext: it.ext });
        else toast('右侧预览栏未就绪，请刷新页面后重试', true);
      };
      const doScan = () => {
        if (scanning) return;
        setScanning(true);
        setBusy(true);
        api('/api/kb/scan', {}).then((r) => {
          setScanning(false); setBusy(false);
          if (r && r.ok) { toast('扫描完成：' + r.data.total + ' 个文件（新增 ' + r.data.new + '，更新 ' + r.data.updated + '，移除 ' + r.data.removed + '）'); loadStats(); search(); }
          else toast('扫描失败：' + ((r && r.error) || ''), true);
        }).catch((e) => { setScanning(false); setBusy(false); toast('扫描失败：' + e.message, true); });
      };
      const startIndex = () => {
        api('/api/kb/index/start', {}).then((r) => { if (r && r.ok) { toast('已启动后台索引任务'); loadStats(); } else toast('启动失败：' + ((r && r.error) || ''), true); });
      };
      const stopIndex = () => {
        api('/api/kb/index/stop', {}).then((r) => { if (r && r.ok) toast('已发送停止指令，当前文档完成后退出'); loadStats(); });
      };
      const owuiAction = (action) => {
        setOwuiBusy(true);
        api('/api/kb/owui/' + action, { priorityOnly: true, limit: 200 }).then((r) => {
          setOwuiBusy(false);
          if (r && r.ok) { if (action === 'sync') toast(r.data && r.data.synced != null ? ('已同步 ' + r.data.synced + ' 篇文档到 Open WebUI 知识库') : '同步任务已启动'); loadOwui(); }
          else toast('操作失败：' + ((r && r.error) || ''), true);
        }).catch((e) => { setOwuiBusy(false); toast('操作失败：' + e.message, true); });
      };

      const saveSharedCfg = () => {
        setSharedBusy(true);
        api('/api/kb/shared/config', { source: cfgSource, serverUrl: cfgUrl, token: cfgToken, githubIndexUrl: cfgGithub }).then((r) => {
          setSharedBusy(false);
          if (r && r.ok) {
            setShared(r.data); setCfgToken('');
            toast('共享知识库配置已保存');
            searchShared();
          } else toast('保存失败：' + ((r && r.error) || ''), true);
        }).catch((e) => { setSharedBusy(false); toast('保存失败：' + e.message, true); });
      };
      const syncShared = () => {
        setSharedBusy(true);
        api('/api/kb/shared/sync', {}).then((r) => {
          setSharedBusy(false);
          if (r && r.ok) {
            toast('共享知识已同步：拉取 ' + (r.data.synced || 0) + ' 篇，缓存共 ' + (r.data.cached || 0) + ' 篇');
            loadShared(); searchShared();
          } else toast('同步失败：' + ((r && r.error) || ''), true);
        }).catch((e) => { setSharedBusy(false); toast('同步失败：' + e.message, true); });
      };
      const openSharedDoc = (it) => {
        if (!it) return;
        const qs = (it.id ? ('id=' + encodeURIComponent(it.id)) : '') + (it.slug ? ('&slug=' + encodeURIComponent(it.slug)) : '');
        fetch('/api/kb/shared/doc?' + qs).then((r) => r.json()).then((r) => {
          if (r && r.ok) setSharedDoc(r.data);
          else toast('打开失败：' + ((r && r.error) || ''), true);
        }).catch((e) => toast('打开失败：' + e.message, true));
      };
      const publishLocal = (it, e) => {
        if (e) e.stopPropagation();
        api('/api/kb/shared/publish', { localDocId: it.id, category: it.category || '通用', tags: it.tags || '', author: '' }).then((r) => {
          if (r && r.ok) {
            toast(r.data && r.data.remote ? ('已发布到共享知识库：' + (r.data.title || it.name)) : ((r.data && r.data.message) || '已保存到本地共享库'));
            loadShared(); searchShared();
          } else toast('发布失败：' + ((r && r.error) || ''), true);
        }).catch((e2) => toast('发布失败：' + e2.message, true));
      };

      const st = stats || {};
      const byStatus = st.byStatus || {};
      const byFolder = (st.byFolder || []);
      const byCat = (st.byCategory || []);
      const total = Number(st.total || 0);
      const indexed = Number(byStatus.indexed || 0);
      const pct = st.lastScan ? Math.min(100, Math.round(((st.worker && st.worker.done) || 0) / Math.max(1, (st.worker && st.worker.total) || 1) * 100)) : 0;
      const worker = st.worker || {};
      const itemList = (data && data.items) || [];

      const hero = h('div', { className: 'kbh-hero' },
        h('div', null,
          h('h2', null, '方案知识库 · 共享检索中心'),
          h('p', null, '本地方案知识库负责管理本机工作文件；共享知识库支持连接团队共享服务或 GitHub 公共镜像，让所有安装应用的人共享同一份知识；支持原版预览、全文检索与离线缓存。')),
        h('div', { style: { textAlign: 'right', fontSize: '12px', opacity: .92, lineHeight: 1.7 } },
          h('div', null, '本地知识库目录：' + (st.root || 'E:\\工作文件库')),
          h('div', null, '索引库：knowledge.db · 共享缓存：shared-cache')));

      const kpis = h('div', { className: 'kbh-kpis' },
        h('div', { className: 'kbh-kpi' }, h('div', { className: 'lab' }, '本地方案库文件'), h('div', { className: 'val' }, total ? total.toLocaleString() : '—'), h('div', { className: 'lab' }, (st.sizeGB || 0) + ' GB · 已排除非方案文件 ' + Math.max(0, Number(st.allTotal || total) - total).toLocaleString())),
        h('div', { className: 'kbh-kpi' }, h('div', { className: 'lab' }, '已抽取索引'), h('div', { className: 'val', style: { color: '#15803d' } }, indexed.toLocaleString()), h('div', { className: 'lab' }, '待抽取 ' + ((byStatus.pending || 0) + (byStatus.indexing || 0)).toLocaleString())),
        h('div', { className: 'kbh-kpi' }, h('div', { className: 'lab' }, '正文分块'), h('div', { className: 'val' }, Number(st.chunks || 0).toLocaleString()), h('div', { className: 'lab' }, 'FTS5 trigram 中文检索')),
        h('div', { className: 'kbh-kpi' }, h('div', { className: 'lab' }, '后台索引任务'), h('div', { className: 'val', style: { color: st.workerRunning ? '#0f766e' : '#94a3b8' } }, st.workerRunning ? '运行中' : '已停止'), h('div', { className: 'lab' }, worker.current ? ('当前：' + String(worker.current).slice(0, 18)) : '按 模板→参考方案→微信归档 依次抽取')),
        h('div', { className: 'kbh-kpi' }, h('div', { className: 'lab' }, '共享知识库'), h('div', { className: 'val', style: { color: shared && shared.connected ? '#15803d' : '#64748b', fontSize: '15px', marginTop: '5px' } }, shared ? (shared.connected ? ('在线 · ' + (shared.total || 0) + ' 篇') : '未连接') : '检测中…'), h('div', { className: 'lab' }, shared ? (shared.modeLabel + ' · 缓存 ' + (shared.cached || 0) + ' 篇') : 'GitHub / 团队服务')));

      const bar = h('div', { className: 'kbh-bar' },
        h('button', { className: 'kbh-btn primary', disabled: scanning, onClick: doScan }, scanning ? '正在逐个扫描…' : '↻ 重新扫描工作文件库'),
        st.workerRunning ? h('button', { className: 'kbh-btn danger', onClick: stopIndex }, '■ 停止后台索引') : h('button', { className: 'kbh-btn green', onClick: startIndex }, '▶ 继续后台索引'),
        h('button', { className: 'kbh-btn', onClick: () => { loadStats(); search(); loadOwui(); loadShared(); } }, '刷新状态'),
        h('span', { style: { flex: 1 } }),
        h('button', { className: 'kbh-btn' + (tab === 'catalog' ? ' primary' : ''), onClick: () => setTab('catalog') }, '文件知识库'),
        h('button', { className: 'kbh-btn' + (tab === 'shared' ? ' primary' : ''), onClick: () => { setTab('shared'); loadShared(); searchShared(); } }, '共享知识库'),
        h('button', { className: 'kbh-btn' + (tab === 'owui' ? ' primary' : ''), onClick: () => { setTab('owui'); loadOwui(); } }, 'Open WebUI 知识引擎'));

      const progress = h('div', null,
        h('div', { style: { fontSize: '11px', color: '#475569', display: 'flex', justifyContent: 'space-between' } },
          h('span', null, '索引进度：已索引 ' + indexed.toLocaleString() + ' / ' + total.toLocaleString() + '（' + (total ? Math.round(indexed / total * 100) : 0) + '%）'),
          h('span', null, worker.done ? ('本轮 ' + worker.done + ' / ' + worker.total + ' · 成功 ' + (worker.ok || 0) + ' · 异常 ' + (worker.error || 0)) : '')),
        h('div', { className: 'kbh-progress' }, h('i', { style: { width: Math.max(2, Math.round(indexed / Math.max(1, total) * 100)) + '%' } })));

      let content = null;
      if (tab === 'owui') {
        const running = owui && owui.running;
        content = h('div', { className: 'kbh-layout' },
          h('div', { className: 'kbh-side' },
            h('div', { className: 'kbh-sidehead' }, h('div', { style: { fontSize: '12px', fontWeight: 700 } }, '开源企业知识库 · Open WebUI')),
            h('div', { style: { padding: '12px' } },
              h('div', { className: 'kbh-owui' },
                h('h3', null, 'Open WebUI ' + ((owui && owui.version) ? ('v' + owui.version) : '')),
                h('p', null, 'Open WebUI 是开源的企业级 AI 知识库/问答平台；本机可作为独立 sidecar 服务启动，与共享知识库互补。'),
                h('div', { style: { fontSize: '12px', lineHeight: 1.8 } },
                  h('div', null, '安装状态：', h('span', { className: 'kbh-badge ' + (owui && owui.installed ? 'ok' : 'err') }, owui && owui.installed ? '已安装' : (owui ? '未安装' : '检测中'))),
                  h('div', null, '运行状态：', h('span', { className: 'kbh-badge ' + (running ? 'ok' : 'warn') }, running ? '运行中' : '未启动')),
                  h('div', null, '服务地址：', h('span', { className: 'kbh-path' }, (owui && owui.url) || 'http://127.0.0.1:8090')),
                  h('div', null, '知识库：', (owui && owui.knowledgeName) || '工程管理知识库', '（已同步 ' + ((owui && owui.synced) || 0) + ' 篇）')),
                h('div', { style: { display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '9px' } },
                  !running ? h('button', { className: 'kbh-btn green', disabled: owuiBusy || (owui && owui.installed === false), onClick: () => owuiAction('start') }, owuiBusy ? '启动中…' : '▶ 启动 Open WebUI') : null,
                  running ? h('button', { className: 'kbh-btn primary', onClick: () => setFrameOn(!frameOn) }, frameOn ? '收起内嵌知识库' : '打开内嵌知识库') : null,
                  running ? h('a', { className: 'kbh-btn', href: (owui && owui.url) || 'http://127.0.0.1:8090', target: '_blank', rel: 'noopener' }, '↗ 新窗口打开') : null,
                  running ? h('button', { className: 'kbh-btn', disabled: owuiBusy, onClick: () => owuiAction('sync') }, owuiBusy ? '同步中…' : '⇪ 同步精选文档到 Open WebUI') : null),
                owui && owui.lastSync ? h('div', { style: { fontSize: '11px', color: '#64748b', marginTop: '6px' } }, '最近同步：' + owui.lastSync) : null))),
          h('div', { className: 'kbh-main' },
            h('div', { className: 'kbh-mhead' }, h('span', { className: 'fn' }, 'Open WebUI 企业知识库工作台'), h('span', { style: { flex: 1 } }), running ? h('span', { className: 'kbh-badge ok' }, '服务运行中') : h('span', { className: 'kbh-badge warn' }, '未启动')),
            h('div', { className: 'kbh-mbody', style: { padding: 0, display: 'flex', flexDirection: 'column' } },
              running && frameOn ? h('iframe', { className: 'kbh-frame', style: { flex: 1, height: '100%', minHeight: '560px', border: 0, borderRadius: 0 }, src: (owui && owui.embedUrl) || (owui && owui.url) || 'http://127.0.0.1:8090', title: 'Open WebUI' })
              : h('div', { className: 'kbh-empty' },
                h('div', { style: { fontSize: '40px', marginBottom: '8px' } }, '🧠'),
                h('div', { style: { fontWeight: 700, fontSize: '15px', color: '#1e293b', marginBottom: '6px' } }, running ? '点击「打开内嵌知识库」在应用内使用 Open WebUI' : 'Open WebUI 已安装但尚未启动'),
                h('div', null, 'Open WebUI 是开源的企业级 AI 知识库平台，可作为本地私有化知识库与问答引擎；'),
                h('div', null, '本应用已把它作为独立 sidecar 服务整合：可一键启动、同步工作文件库精选文档，并在页面内嵌工作台。')))));
      } else if (tab === 'shared') {
        const s = shared || {};
        const shItems = (sharedData && sharedData.items) || [];
        const cfgBox = h('div', { className: 'kbh-sharebox' },
          h('div', { className: 'top' },
            h('span', { className: 'title' }, '共享知识库连接'),
            h('span', { className: 'kbh-badge ' + (s.connected ? 'ok' : (s.error ? 'err' : 'warn')) }, s.connected ? '已连接' : (s.error ? '连接失败' : '检测中')),
            h('span', { style: { fontSize: '11px', color: '#64748b' } }, (s.modeLabel || '') + (s.name ? ' · ' + s.name : '') + ' · 在线 ' + (s.total || 0) + ' 篇 / 本地缓存 ' + (s.cached || 0) + ' 篇'),
            s.lastSync ? h('span', { style: { fontSize: '11px', color: '#94a3b8' } }, '最近同步：' + s.lastSync) : null,
            s.error ? h('span', { style: { fontSize: '11px', color: '#b45309' } }, s.error) : null),
          h('div', { className: 'row' },
            h('select', { className: 'kbh-input', value: cfgSource, onChange: (e) => setCfgSource(e.target.value) },
              h('option', { value: 'github' }, 'GitHub 公共镜像（免部署）'),
              h('option', { value: 'server' }, '团队共享服务（可发布）'),
              h('option', { value: 'local' }, '仅本地共享库')),
            cfgSource === 'server' ? h('input', { className: 'kbh-input', placeholder: '共享服务地址，例如 https://kb.example.com', value: cfgUrl, onChange: (e) => setCfgUrl(e.target.value) }) : null,
            cfgSource === 'server' ? h('input', { className: 'kbh-input', type: 'password', placeholder: s.tokenConfigured ? '写入口令已配置（留空不修改）' : '写入口令（可选）', value: cfgToken, onChange: (e) => setCfgToken(e.target.value) }) : null,
            cfgSource === 'github' ? h('input', { className: 'kbh-input', placeholder: 'index.json 地址', value: cfgGithub, onChange: (e) => setCfgGithub(e.target.value) }) : null,
            h('button', { className: 'kbh-btn', disabled: sharedBusy, onClick: saveSharedCfg }, '保存配置'),
            h('button', { className: 'kbh-btn green', disabled: sharedBusy, onClick: syncShared }, sharedBusy ? '处理中…' : '⇅ 同步到本地缓存')),
          h('div', { style: { fontSize: '11px', color: '#64748b', marginTop: '6px', lineHeight: 1.6 } },
            cfgSource === 'github'
              ? '默认从开源仓库读取公共共享知识，所有安装者看到同一份内容；无需服务器、支持离线缓存。'
              : cfgSource === 'server'
                ? '连接团队自建共享服务（shared_kb_server.py / Docker 一键部署），配置写入口令后可直接发布本地方案知识给团队成员。'
                : '不连接远程，仅把发布内容保存在本机共享缓存，适合离线演示。'));

        const listPane = h('aside', { className: 'kbh-side' },
          h('div', { className: 'kbh-sidehead' },
            h('div', { style: { display: 'flex', gap: '5px' } },
              h('input', { className: 'kbh-input', placeholder: '搜索共享知识标题、标签或正文', value: sharedQ, onChange: (e) => setSharedQ(e.target.value), onKeyDown: (e) => { if (e.key === 'Enter') searchShared(sharedQ); } }),
              h('button', { className: 'kbh-btn primary', disabled: sharedBusy, onClick: () => searchShared(sharedQ) }, sharedBusy ? '…' : '搜索')),
            h('div', { style: { display: 'flex', gap: '5px', flexWrap: 'wrap', marginTop: '6px' } },
              (sharedData && sharedData.categories || []).slice(0, 8).map((c) => h('button', { key: c.name, className: 'kbh-chip', onClick: () => { setSharedQ(''); fetch('/api/kb/shared/list?category=' + encodeURIComponent(c.name) + '&limit=100').then((r) => r.json()).then((r) => { if (r && r.ok) setSharedData(r.data); }); } }, c.name + ' ' + c.count)))),
          h('div', { className: 'kbh-list' },
            sharedBusy ? h('div', { className: 'kbh-empty', style: { padding: '20px' } }, '加载共享知识…') : null,
            !sharedBusy && sharedData ? h('div', { style: { fontSize: '11px', color: '#64748b', padding: '2px 6px 6px' } }, '共享知识 ' + (sharedData.total || 0) + ' 条' + (sharedData.source ? (' · 来源 ' + sharedData.source) : '')) : null,
            shItems.map((it) => h('div', { key: (it.slug || it.id || it.title), className: 'kbh-item' + (sharedDoc && (sharedDoc.slug === it.slug || String(sharedDoc.id) === String(it.id)) ? ' on' : ''), onClick: () => openSharedDoc(it) },
              h('div', { className: 't' }, it.title || it.name || '(未命名)'),
              h('div', { className: 'm' },
                h('span', { className: 'kbh-badge blue' }, it.category || '通用'),
                it.author ? h('span', null, it.author) : null,
                h('span', null, 'v' + (it.version || 1)),
                h('span', null, String(it.updated_at || '').slice(0, 10))),
              it.snippet ? h('div', { className: 'sn' }, it.snippet) : null)),
            !sharedBusy && sharedData && !shItems.length ? h('div', { className: 'kbh-empty' }, '共享知识库暂无内容', h('br'), '请检查连接配置或点击「同步到本地缓存」。') : null));

        const detailPane = h('div', { className: 'kbh-main' },
          h('div', { className: 'kbh-mhead' },
            h('span', { className: 'fn' }, sharedDoc ? (sharedDoc.title || '共享知识') : '共享知识正文'),
            h('span', { style: { flex: 1 } }),
            sharedDoc ? h('span', { className: 'kbh-badge blue' }, sharedDoc.category || '通用') : null,
            sharedDoc ? h('span', { className: 'kbh-badge' }, 'v' + (sharedDoc.version || 1)) : null,
            sharedDoc && sharedDoc.author ? h('span', { className: 'kbh-badge' }, sharedDoc.author) : null),
          h('div', { className: 'kbh-mbody' },
            sharedDoc
              ? h('div', null,
                  h('div', { style: { fontSize: '11px', color: '#64748b', marginBottom: '8px', lineHeight: 1.7 } },
                    (sharedDoc.updated_at ? ('更新于 ' + sharedDoc.updated_at + ' · ') : '') + (sharedDoc.tags ? ('标签：' + sharedDoc.tags + ' · ') : '') + (sharedDoc.license ? ('许可：' + sharedDoc.license) : '')),
                  h('div', { className: 'kbh-doc-body' }, sharedDoc.content || '(暂无正文)'))
              : h('div', { className: 'kbh-empty' },
                  h('div', { style: { fontSize: '38px', marginBottom: '8px' } }, '🌐'),
                  h('div', { style: { fontWeight: 700, color: '#1e293b', marginBottom: '6px' } }, '共享知识库已就绪'),
                  h('div', null, '左侧选择知识条目即可在此查看正文；在「文件知识库」列表中点击“共享”可把本地方案发布到团队共享服务。'),
                  h('div', null, '没有自建服务器时，可保留 GitHub 公共镜像模式，开箱即可共享同一份知识。'))));

        content = h('div', null, cfgBox, h('div', { className: 'kbh-share-grid' }, listPane, detailPane));
      } else {
        const folders = byFolder.slice(0, 8);
        const cats = byCat.slice(0, 10);
        const left = h('aside', { className: 'kbh-side' },
          h('div', { className: 'kbh-sidehead' },
            h('div', { style: { display: 'flex', gap: '5px' } },
              h('input', { className: 'kbh-input', placeholder: '搜索文件名或正文（如：室外照明 质量通病 模板）', value: q, onChange: (e) => setQ(e.target.value), onKeyDown: (e) => { if (e.key === 'Enter') search(); } }),
              h('button', { className: 'kbh-btn primary', disabled: busy, onClick: () => search() }, busy ? '…' : '搜索')),
            h('div', { className: 'kbh-chips' },
              h('button', { className: 'kbh-chip' + (!folder ? ' on' : ''), onClick: () => { setFolder(''); search({ folder: '' }); } }, '全部目录'),
              folders.map((f) => h('button', { key: f.name, className: 'kbh-chip' + (folder === f.name ? ' on' : ''), onClick: () => { setFolder(f.name); search({ folder: f.name }); } }, (f.name === '根目录' ? '根目录' : f.name) + ' ' + f.count))),
            h('div', { className: 'kbh-chips' },
              h('button', { className: 'kbh-chip' + (!category ? ' on' : ''), onClick: () => { setCategory(''); search({ category: '' }); } }, '全部分类'),
              cats.slice(0, 8).map((c) => h('button', { key: c.name, className: 'kbh-chip' + (category === c.name ? ' on' : ''), onClick: () => { setCategory(c.name); search({ category: c.name }); } }, c.name + ' ' + c.count))),
            h('div', { className: 'kbh-chips' },
              [['', '全部格式'], ['.docx,.doc', 'Word'], ['.xlsx,.xlsm,.xls,.csv', 'Excel'], ['.pptx,.ppt', 'PPT'], ['.pdf', 'PDF']].map(([k, lab]) => h('button', { key: k, className: 'kbh-chip' + (ext === k ? ' on' : ''), onClick: () => { setExt(k); search({ ext: k }); } }, lab)))),
          h('div', { className: 'kbh-list' },
            busy ? h('div', { className: 'kbh-empty', style: { padding: '20px' } }, '检索中…') : null,
            !busy && data ? h('div', { style: { fontSize: '11px', color: '#64748b', padding: '2px 6px 6px' } }, '命中 ' + data.total + ' 条' + (q ? (' · 关键词「' + q + '」') : '')) : null,
            itemList.map((it) => h('div', { key: it.id, className: 'kbh-item', 'data-rside-keep': '1', onClick: () => openPreview(it) },
              h('button', { type: 'button', className: 'kbh-pv', title: '在右侧预览栏打开原文件（源文件格式）', onClick: (e) => { e.stopPropagation(); openPreview(it); } }, '◫'),
              h('div', { className: 't' }, highlight(it.name, q)),
              h('div', { className: 'm' },
                h('span', { className: 'kbh-badge blue' }, extLabel(it.ext)),
                h('span', { className: 'kbh-badge ' + (it.content_status === 'indexed' ? 'ok' : it.content_status === 'error' ? 'err' : 'warn') }, statusLabel(it.content_status)),
                h('span', null, fmtSize(it.size)),
                h('span', null, it.folder || '根目录'),
                it.content_status === 'indexed' ? h('button', { type: 'button', className: 'kbh-share-link', title: '把该文档正文发布到共享知识库', onClick: (e) => publishLocal(it, e) }, '⇪ 共享') : null),
              it.snippet ? h('div', { className: 'sn' }, highlight(it.snippet, q)) : null,
              it.tags ? h('div', { className: 'm' }, h('span', null, '标签：' + it.tags)) : null)),
            !busy && data && !itemList.length ? h('div', { className: 'kbh-empty' }, '没有匹配的文档', h('br'), '试试更换关键词或清空筛选。') : null));

        content = h('div', null,
          h('div', { style: { background: '#fff', border: '1px solid #e2e8f0', borderRadius: '12px', padding: '9px 13px', marginBottom: '10px' } }, progress,
            h('div', { style: { display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '6px', fontSize: '11px', color: '#475569' } },
              [['indexed', '已索引'], ['pending', '待抽取'], ['indexing', '抽取中'], ['metadata', '仅目录'], ['empty', '无正文'], ['error', '异常'], ['skipped', '已跳过']].map(([k, lab]) => h('span', { key: k, className: 'kbh-badge ' + (k === 'indexed' ? 'ok' : k === 'error' ? 'err' : '') }, lab + ' ' + Number(byStatus[k] || 0).toLocaleString())),
              h('span', null, '最近扫描：' + (st.lastScan && st.lastScan.scannedAt ? st.lastScan.scannedAt : '') + ' · 方案知识库仅保留方案模板/参考方案/管理手册/科技质量表单与质量通病措施'))),
          h('div', { className: 'kbh-layout' }, left));
      }

      return h('div', { className: 'kbh-root' },
        h('style', null, KCSS),
        hero, kpis, bar,
        tab === 'catalog' && scanning ? h('div', { className: 'kbh-owui', style: { marginTop: '6px' } }, h('p', { style: { margin: 0 } }, '正在逐个扫描工作文件库（约 1.4 万个文件，约 20 秒），请稍候…')) : null,
        content);
    }

    return KnowledgeApp;
  }
});
