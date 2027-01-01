window.__ModuleLoader__.load({
  id: '@local/plan-ledger',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const useState = React.useState, useEffect = React.useEffect, useCallback = React.useCallback, useRef = React.useRef;

    function api(path, body) {
      if (window.__engApi) return window.__engApi(path, body);
      return fetch(path, body === undefined ? { headers: { accept: 'application/json' } } : { method: 'POST', headers: { 'content-type': 'application/json', accept: 'application/json' }, body: JSON.stringify(body) }).then(function (r) { return r.json(); });
    }
    function toast(msg, err) { if (window.__appToast) window.__appToast(msg, !!err); }
    function curProject() {
      try { return (window.__engGetProject && window.__engGetProject()) || JSON.parse(localStorage.getItem('eng.desk.project') || 'null'); } catch (e) { return null; }
    }
    function colLetter(i) {
      let s = '';
      i = i + 1;
      while (i > 0) { const m = (i - 1) % 26; s = String.fromCharCode(65 + m) + s; i = Math.floor((i - 1) / 26); }
      return s;
    }
    function fmtSize(n) {
      if (!n) return '—';
      if (n >= 1048576) return (n / 1048576).toFixed(1) + ' MB';
      return Math.max(1, Math.round(n / 1024)) + ' KB';
    }
    function fileKind(name) {
      const m = /\.([A-Za-z0-9]+)$/.exec(String(name || ''));
      const e = m ? m[1].toLowerCase() : '';
      if (e === 'pdf') return 'PDF';
      if (e === 'doc' || e === 'docx') return 'DOC';
      if (e === 'xls' || e === 'xlsx' || e === 'csv') return 'XLS';
      if (e === 'png' || e === 'jpg' || e === 'jpeg' || e === 'gif' || e === 'webp') return 'IMG';
      return 'FILE';
    }

    const CSS = `
.mlg-root{padding:16px 20px 40px;max-width:1760px;margin:0 auto;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;color:#1e293b}
.mlg-root.mlg-embed{padding:8px 12px 10px;max-width:none}
.mlg-embed .mlg-viewhead{margin-bottom:6px;flex-wrap:nowrap}
.mlg-embed .mlg-viewhead .ttl{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mlg-hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:#fff;border-radius:14px;padding:16px 22px;display:flex;justify-content:space-between;align-items:center;gap:16px;box-shadow:0 8px 24px rgba(37,99,235,.16)}
.mlg-hero h2{margin:0 0 6px;font-size:19px}
.mlg-hero p{margin:0;font-size:12px;opacity:.92;line-height:1.6}
.mlg-bar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:12px 0 8px}
.mlg-btn{border:1px solid #cbd5e1;background:#fff;color:#334155;border-radius:8px;padding:5px 11px;font-size:12px;cursor:pointer;text-decoration:none;display:inline-block;font-family:inherit;line-height:1.4}
.mlg-btn:hover{border-color:#3b82f6;color:#2563eb}
.mlg-btn.primary{background:#2563eb;border-color:#2563eb;color:#fff;font-weight:600}
.mlg-btn.green{background:#0f766e;border-color:#0f766e;color:#fff}
.mlg-btn.danger{color:#b91c1c;border-color:#fecaca}
.mlg-btn.sm{padding:2px 7px;font-size:11px;border-radius:6px}
.mlg-btn[disabled]{opacity:.5;cursor:not-allowed}
.mlg-select{border:1px solid #cbd5e1;border-radius:8px;padding:5px 10px;font-size:12px;background:#fff;min-width:220px}
.mlg-kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:6px 0 10px}
.mlg-kpi{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:8px 12px}
.mlg-kpi .lab{font-size:11px;color:#64748b}
.mlg-kpi .val{font-size:18px;font-weight:700;margin-top:2px}
.mlg-meta{display:flex;flex-wrap:wrap;align-items:center;gap:14px;background:#fff;border:1px solid #e2e8f0;border-radius:12px 12px 0 0;padding:9px 14px;font-size:12px;color:#475569}
.mlg-meta b{color:#1e293b}
.mlg-meta input{border:0;border-bottom:1px dashed #94a3b8;background:transparent;font-size:12px;font-family:inherit;color:#1e293b;padding:2px 4px;outline:none;min-width:90px}
.mlg-meta input:focus{border-bottom-color:#2563eb;background:#eff6ff}
.mlg-meta .title{font-size:14px;font-weight:700;color:#1e3a8a}
.mlg-xlbar{display:flex;align-items:center;gap:6px;flex-wrap:wrap;padding:6px 10px;background:#f8fafc;border-left:1px solid #e2e8f0;border-right:1px solid #e2e8f0;border-top:1px solid #e2e8f0;font-size:12px}
.mlg-xlbar .sep{width:1px;height:18px;background:#cbd5e1;margin:0 4px}
.mlg-xlbar .hint{margin-left:auto;color:#64748b;font-size:11px}
.mlg-fbar{display:flex;align-items:center;gap:8px;background:#fff;border:1px solid #e2e8f0;border-top:1px solid #e2e8f0;border-bottom:1px solid #cbd5e1;padding:5px 10px}
.mlg-namebox{width:54px;text-align:center;font-weight:700;border:1px solid #cbd5e1;border-radius:4px;padding:3px 4px;background:#f8fafc;font-size:12px;color:#1e3a8a}
.mlg-fx{font-style:italic;color:#64748b;font-family:Georgia,serif;font-size:13px}
.mlg-finput{flex:1;border:1px solid #cbd5e1;border-radius:4px;padding:4px 8px;font-size:12px;font-family:inherit;color:#1e293b;outline:none;min-width:0}
.mlg-finput:focus{border-color:#2563eb;box-shadow:0 0 0 2px rgba(37,99,235,.15)}
.mlg-card{background:#fff;border:1px solid #e2e8f0;border-top:0;border-radius:0 0 12px 12px;overflow:auto;max-height:calc(100vh - 345px);min-height:440px}
@keyframes mlgspin{to{transform:rotate(360deg)}}
.mlg-sheet{border-collapse:separate;border-spacing:0;font-size:12px;width:max-content;table-layout:fixed}
.mlg-sheet th,.mlg-sheet td{border-right:1px solid #e2e8f0;border-bottom:1px solid #e2e8f0;box-sizing:border-box;padding:0;background:#fff}
.mlg-sheet thead th{position:sticky;z-index:5;background:#f1f5f9;color:#475569;font-weight:600;text-align:center;white-space:nowrap;user-select:none}
.mlg-sheet thead tr.mlg-colletters th{top:0;height:22px;font-size:10px;color:#64748b;background:#eef2f7;position:sticky}
.mlg-sheet thead tr.mlg-colnames th{top:22px;height:34px;background:#eef4ff;color:#1e3a8a;font-weight:700;font-size:12px;padding:0 6px;overflow:hidden;text-overflow:ellipsis}
.mlg-colletters th.on{background:#dbeafe;color:#1d4ed8;font-weight:700}
.mlg-corner{position:sticky;left:0;top:0;z-index:7 !important;background:#e2e8f0 !important}
.mlg-rh{position:sticky;left:0;z-index:3;width:38px;min-width:38px;max-width:38px;text-align:center;color:#64748b;font-size:11px;background:#f8fafc !important;user-select:none}
.mlg-rh.on{background:#dbeafe !important;color:#1d4ed8;font-weight:700}
.mlg-sheet td.mlg-xcell{position:relative;min-height:31px;height:31px;cursor:cell;user-select:none;vertical-align:middle}
.mlg-xcell .v{display:block;padding:5px 6px;font-size:12px;line-height:1.4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#1e293b}
.mlg-xcell.sel{background:#e8f1ff !important}
.mlg-xcell.cur{box-shadow:inset 0 0 0 2px #2563eb;z-index:2;background:#fff !important}
.mlg-xcell.att{height:auto;min-height:31px}
.mlg-xcell.att .v{padding:3px 5px;display:flex;flex-wrap:wrap;gap:3px;align-items:center;white-space:normal;overflow:visible}
.mlg-xcell input.mlg-in,.mlg-xcell select.mlg-in{position:absolute;inset:0;width:100%;height:100%;border:0;outline:0;padding:4px 6px;font-size:12px;font-family:inherit;box-sizing:border-box;background:#fff;box-shadow:inset 0 0 0 2px #2563eb;z-index:3}
.mlg-sheet tr.mlg-row-cur td.mlg-xcell,.mlg-sheet tr.mlg-row-cur td.mlg-rh{background:#fbfdff}
.mlg-sheet tr:hover td.mlg-xcell{background:#f8fbff}
.mlg-sheet tr.mlg-row-cur td.mlg-xcell{background:#f5f9ff}
.mlg-group td{background:#fff7ed !important;color:#9a3412;font-weight:700;font-size:12px;padding:6px 10px;position:sticky;left:0}
.mlg-static{padding:4px 6px !important;font-size:12px;vertical-align:middle;white-space:nowrap}
.mlg-doc a{color:#2563eb;text-decoration:none}
.mlg-doc a:hover{text-decoration:underline}
.mlg-chip{display:inline-flex;align-items:center;gap:2px;max-width:100%;font-size:11px;line-height:16px;padding:1px 5px;border-radius:4px;background:#eff6ff;color:#1d4ed8 !important;border:1px solid #bfdbfe;text-decoration:none !important;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.mlg-chip.pdf{background:#fef2f2;color:#b91c1c !important;border-color:#fecaca}
.mlg-chip:hover{filter:brightness(.97);text-decoration:underline}
.mlg-missing{color:#b45309;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%;display:inline-block;vertical-align:middle}
.mlg-addatt{margin-left:2px;border:1px dashed #93c5fd;background:#fff;color:#2563eb;border-radius:4px;width:18px;height:18px;line-height:14px;font-size:13px;padding:0;cursor:pointer;opacity:0}
.mlg-xcell:hover .mlg-addatt,.mlg-xcell.cur .mlg-addatt{opacity:1}
.mlg-opbadge{border:0;background:#dcfce7;color:#166534;border-radius:10px;font-size:10px;padding:1px 6px;cursor:pointer;white-space:nowrap}
.mlg-opbadge:hover{background:#bbf7d0}
.mlg-st{font-weight:600}
.mlg-empty{padding:34px;text-align:center;color:#64748b;font-size:13px}.mlg-listhead{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.mlg-listhead h2{margin:0;font-size:18px;color:#0f172a}
.mlg-listhead .sp,.mlg-viewhead .sp{flex:1}
.mlg-list-sub{font-size:12px;color:#64748b}
.mlg-projgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:14px}
.mlg-projcard{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:14px 16px;cursor:pointer;transition:.15s;text-align:left;font-family:inherit}
.mlg-projcard:hover{border-color:#3b82f6;box-shadow:0 6px 20px rgba(37,99,235,.1);transform:translateY(-1px)}
.mlg-projcard h3{margin:0 0 6px;font-size:15px;color:#0f172a}
.mlg-projmeta{font-size:11px;color:#64748b;margin-top:4px}
.mlg-projstats{display:flex;gap:16px;margin-top:10px;font-size:12px;color:#334155}
.mlg-projstats b{font-size:16px;color:#1d4ed8;margin-right:2px}
.mlg-projnew{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;min-height:118px;border:1.5px dashed #93c5fd;border-radius:12px;background:#f8fbff;color:#2563eb;font-weight:700;font-size:13px;cursor:pointer;font-family:inherit}
.mlg-projnew:hover{background:#eff6ff;border-color:#2563eb}
.mlg-viewhead{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.mlg-viewhead .ttl{font-size:16px;font-weight:700;color:#0f172a}
.mlg-viewhead .ttl small{font-weight:400;color:#64748b;font-size:11px;margin-left:6px}
.mlg-slim{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:9px 12px;display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:12px;color:#334155;margin-bottom:8px}
.mlg-tencent-frame{margin-top:0;background:#fff;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden}
.mlg-tencent-host{height:calc(100vh - 112px);min-height:480px;display:flex;align-items:center;justify-content:center;background:#fff}
.mlg-embed-tip{text-align:center;color:#64748b;font-size:12px;line-height:1.9}
.mlg-embed-tip .ico{font-size:38px;line-height:1;margin-bottom:8px}
.mlg-embed-tip b{display:block;color:#0f172a;font-size:14px;margin-bottom:2px}
.mlg-embed-fallback{padding:34px 20px;text-align:center;color:#64748b;font-size:13px;line-height:1.8}
.mlg-embed-fallback a{color:#2563eb;font-weight:700}
.mlg-modal{position:fixed;inset:0;background:rgba(15,23,42,.45);display:flex;align-items:center;justify-content:center;z-index:900}
.mlg-dialog{background:#fff;border-radius:14px;width:520px;max-width:94vw;padding:18px 20px;box-shadow:0 20px 50px rgba(15,23,42,.3)}
.mlg-dialog h3{margin:0 0 12px;font-size:16px}
.mlg-row{display:flex;align-items:center;gap:10px;margin-bottom:9px}
.mlg-row label{width:90px;font-size:12px;color:#475569;text-align:right;flex:0 0 90px}
.mlg-row input,.mlg-row select{flex:1;border:1px solid #cbd5e1;border-radius:8px;padding:6px 9px;font-size:12px;font-family:inherit}
.mlg-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:14px}
.mlg-note{font-size:11px;color:#64748b;line-height:1.6;margin-top:8px}
.mlg-tip{font-size:11px;color:#64748b;line-height:1.7;margin-top:8px}
.mlg-save{font-size:11px;color:#15803d}
.mlg-drawer-mask{position:fixed;inset:0;background:rgba(15,23,42,.42);z-index:950;display:flex;justify-content:flex-end}
.mlg-drawer{width:760px;max-width:96vw;height:100%;background:#f8fafc;display:flex;flex-direction:column;box-shadow:-12px 0 40px rgba(15,23,42,.25)}
.mlg-drawer-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;padding:16px 18px;background:#fff;border-bottom:1px solid #e2e8f0}
.mlg-drawer-head h3{margin:0;font-size:16px;color:#1e3a8a}
.mlg-drawer-sub{font-size:11px;color:#64748b;margin-top:5px;line-height:1.6}
.mlg-drawer-body{flex:1;overflow:auto;padding:14px 16px 30px}
.mlg-sec{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px;margin-bottom:12px}
.mlg-sec-t{font-size:13px;font-weight:700;color:#0f172a;margin-bottom:8px;display:flex;align-items:center;gap:8px}
.mlg-sec-n{font-size:11px;font-weight:500;color:#166534;background:#dcfce7;border-radius:10px;padding:1px 7px}
.mlg-ops{max-height:320px;overflow:auto;border:1px solid #e2e8f0;border-radius:8px}
.mlg-op{padding:9px 10px;border-bottom:1px solid #eef2f7;font-size:12px;line-height:1.65}
.mlg-op:last-child{border-bottom:0}
.mlg-op-h{font-size:11px;color:#2563eb;font-weight:600;margin-bottom:3px}
.mlg-op-row b{color:#334155}
.mlg-op-row span{color:#1e293b;white-space:pre-wrap;word-break:break-word}
.mlg-op-w{font-size:11px;color:#64748b;margin-top:2px}
.mlg-nom,.mlg-attempty{font-size:12px;color:#94a3b8;padding:4px 0}
.mlg-attg{margin-bottom:10px}
.mlg-attg:last-child{margin-bottom:0}
.mlg-attg-h{display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:600;color:#334155;padding:4px 0;border-bottom:1px dashed #e2e8f0}
.mlg-attg-h em{font-style:normal;color:#64748b;font-weight:400;font-size:11px}
.mlg-attrow{display:flex;align-items:center;gap:8px;padding:5px 0;border-bottom:1px solid #f1f5f9;font-size:12px}
.mlg-attrow:last-child{border-bottom:0}
.mlg-attkind{flex:0 0 38px;text-align:center;font-size:10px;font-weight:700;border-radius:4px;padding:2px 0;background:#eff6ff;color:#1d4ed8}
.mlg-attkind.pdf{background:#fef2f2;color:#b91c1c}
.mlg-attkind.doc{background:#eff6ff;color:#1d4ed8}
.mlg-attkind.xls{background:#ecfdf5;color:#047857}
.mlg-attkind.img{background:#fdf4ff;color:#a21caf}
.mlg-attname{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.mlg-attsize{flex:0 0 58px;text-align:right;color:#94a3b8;font-size:11px}
`;

    const STATUS = ['Open', '未编制', '编制中', '已编制', '已审核', '已审批'];
    const GRADES = ['A', 'B', 'C', 'D'];
    const ST_COLOR = { 'Open': '#64748b', '未编制': '#64748b', '编制中': '#b45309', '已编制': '#15803d', '已审核': '#1d4ed8', '已审批': '#6d28d9' };

    // 列定义（A~W，与腾讯文档《南A中心★方案台账★》主表列序一致）
    const COLS = [
      { k: 'seq', t: '序号', w: 46, num: true },
      { k: 'name', t: '施工方案名称', w: 170 },
      { k: 'version', t: '版本', w: 86 },
      { k: 'status', t: '状态', w: 74, sel: STATUS },
      { k: 'gradeAlt', t: '方案类别', w: 56 },
      { k: 'grade', t: '方案类别', w: 56 },
      { k: 'compiler', t: '编制人', w: 64 },
      { k: 'dueDate', t: '计划完成时间', w: 88 },
      { k: 'actualDate', t: '实际完成时间', w: 88 },
      { k: 'applyDoc', t: '报审方案文件', w: 280 },
      { k: 'reviewer', t: '方案评审人', w: 110 },
      { k: 'reviewDate', t: '联审时间（完成时间）', w: 88 },
      { k: 'reviewNote', t: '联审意见', w: 230 },
      { k: 'reviewDoc', t: '联审发文', w: 170 },
      { k: 'revisedDoc', t: '修改后方案文件', w: 280 },
      { k: 'revisedDate', t: '修订后报审时间(完成时间)', w: 96 },
      { k: 'sysApproval', t: '公司系统审批（完成时间）', w: 100 },
      { k: 'submitSupervisorDate', t: '上报监理业主时间', w: 92 },
      { k: 'ownerApproval', t: '业主审批（完成时间）', w: 92 },
      { k: 'supervisorApproval', t: '监理审批（完成时间）', w: 92 },
      { k: 'pdfScan', t: '方案PDF扫描件', w: 170 },
      { k: 'supervisorSign', t: '监理签字页', w: 100 },
      { k: 'coverPage', t: '八局方案封面页', w: 100 },
    ];
    const ATTACH_COLS = { applyDoc: 1, reviewNote: 1, reviewDoc: 1, revisedDoc: 1, pdfScan: 1, supervisorSign: 1, coverPage: 1 };
    const ATTACH_LABEL = { applyDoc: '报审方案文件', reviewNote: '联审意见及回复', reviewDoc: '联审发文', revisedDoc: '修改后方案文件', pdfScan: '方案PDF扫描件', supervisorSign: '监理签字页', coverPage: '八局方案封面页', extra: '其他过程资料' };
    const ATTACH_GROUPS = [
      { k: 'applyDoc', label: '报审方案文件' },
      { k: 'reviewNote', label: '联审意见及回复清单' },
      { k: 'reviewDoc', label: '联审发文（联审工作简报）' },
      { k: 'revisedDoc', label: '修改后方案文件' },
      { k: 'pdfScan', label: '方案PDF扫描件（归档）' },
      { k: 'supervisorSign', label: '监理签字页' },
      { k: 'coverPage', label: '八局方案封面页' },
      { k: 'extra', label: '会签/内审/交底等其他过程资料' },
    ];
    const GROUP_LABEL = { '一': '一、策划类', '二': '二、单位工程施组、分部分项工程施工方案', '三': '三、安全专项施工方案' };

    const emptyItem = () => ({
      id: '', name: '', category: '策划类', grade: 'D', gradeAlt: '', group: '', groupKey: '', schemeKey: 'cscec',
      status: 'Open', compiler: '邓外斌', reviewer: '', approver: '', dueDate: '', actualDate: '', version: 'R0_0-F-01',
      note: '', ptype: '', applyDoc: '', reviewDate: '', reviewNote: '', reviewDoc: '', revisedDoc: '', revisedDate: '',
      sysApproval: '', submitSupervisorDate: '', ownerApproval: '', supervisorApproval: '', pdfScan: '', supervisorSign: '', coverPage: '',
    });

    function DesktopApp() {
      const [projects, setProjects] = useState([]);
      const [ledgers, setLedgers] = useState([]);
      const [view, setView] = useState('list');
      const [pid, setPid] = useState('');
      const [ledger, setLedger] = useState(null);
      const [busy, setBusy] = useState('');
      const [dialog, setDialog] = useState(null);
      const [kbRep, setKbRep] = useState(null);
      const [saveTip, setSaveTip] = useState('');
      const [cur, setCur] = useState({ r: 0, c: 0 });
      const [rangeEnd, setRangeEnd] = useState(null);
      const [editing, setEditing] = useState(null);
      const [barDraft, setBarDraft] = useState('');
      const [undoTick, setUndoTick] = useState(0);
      const [widths, setWidths] = useState(() => {
        try { const s = JSON.parse(localStorage.getItem('ewb.ledger.colw') || '{}'); if (s && typeof s === 'object') return s; } catch (e) {}
        return {};
      });
      const [drawerId, setDrawerId] = useState(null);
      const [selRow, setSelRow] = useState(0);
      const selRowRef = useRef(0);
      const patchItemRef = useRef(null);
      const patchMetaRef = useRef(null);
      const setDrawerIdRef = useRef(null);
      const addBlankRowRef = useRef(null);

      const pendingRef = useRef({});
      const timerRef = useRef(null);
      const saveChainRef = useRef(Promise.resolve());
      const itemsRef = useRef([]);
      const curRef = useRef(cur);
      const editingRef = useRef(null);
      const undoRef = useRef([]);
      const redoRef = useRef([]);
      const wrapRef = useRef(null);
      const fileRef = useRef(null);
      const uploadTargetRef = useRef(null);
      const barFocusedRef = useRef(false);
      const tencentHostRef = useRef(null);

      const loadList = useCallback(() => {
        Promise.all([api('/api/projects'), api('/api/plan/ledgers')]).then((res) => {
          const pr = ((res[0] && res[0].data) || []);
          const lg = ((res[1] && res[1].data) || []);
          setProjects(pr); setLedgers(lg);
        }).catch((e) => toast('读取项目失败：' + e.message, true));
      }, []);

      useEffect(() => { loadList(); }, [loadList]);

      useEffect(() => {
        if (!pid) { setLedger(null); itemsRef.current = []; return; }
        api('/api/plan/ledger?projectId=' + encodeURIComponent(pid)).then((r) => {
          const d = r && r.data ? r.data : null;
          if (d && Array.isArray(d.items) && d.items.length) { itemsRef.current = d.items; setLedger(d); return; }
          const pr = projects.filter((x) => x.id === pid)[0] || {};
          return api('/api/plan/ledger', { op: 'init', projectId: pid, projectName: pr.name || pid }).then((r2) => {
            const d2 = (r2 && r2.data) || { projectId: pid, projectName: pr.name || pid, items: [] };
            itemsRef.current = d2.items || [];
            setLedger(d2);
            loadList();
          });
        }).catch((e) => toast('读取台账失败：' + e.message, true));
      }, [pid, projects.length]);

      useEffect(() => {
        setCur({ r: 0, c: 0 }); setRangeEnd(null); setEditing(null); editingRef.current = null;
        undoRef.current = []; redoRef.current = [];
      }, [pid]);

      useEffect(() => {
        api('/api/plan/kb-sync').then((r) => { if (r && r.ok && r.data) setKbRep(r.data); }).catch(() => {});
      }, []);

      useEffect(() => {
        try { localStorage.setItem('ewb.ledger.colw', JSON.stringify(widths)); } catch (e) {}
      }, [widths]);

      const items = (ledger && ledger.items) || [];
      itemsRef.current = items;
      curRef.current = cur;
      editingRef.current = editingRef.current && editing && editingRef.current.r === editing.r && editingRef.current.c === editing.c ? editingRef.current : editing;
      const itemSig = items.map((x) => x.id).join('|');
      const ledgerReady = !!(pid && ledger && ledger.projectId === pid);
      const tencentEmbedUrl = (ledger && ledger.external && ledger.external.url) || '';

      // 方案台账主区域原生内嵌腾讯文档：进入即显示，不依赖右侧面板按钮
      useEffect(() => {
        if (!(window.engNativeDock && window.engNativeDock.available)) return;
        if (!(view === 'ledger' && ledgerReady && tencentEmbedUrl)) {
          try { window.engNativeDock.close(); } catch (e) {}
          return;
        }
        let disposed = false;
        const rectNow = () => {
          const el = tencentHostRef.current;
          if (!el || !document.body.contains(el)) return null;
          const r = el.getBoundingClientRect();
          if (r.width < 40 || r.height < 40) return null;
          return { x: Math.round(r.left), y: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height), visible: true };
        };
        const place = (doOpen) => {
          if (disposed) return;
          const rect = rectNow();
          if (!rect) return;
          try {
            if (doOpen) window.engNativeDock.open(tencentEmbedUrl, rect, { mode: 'main' });
            else window.engNativeDock.setBounds(rect);
          } catch (e) {}
        };
        place(true);
        const timer = setInterval(() => place(false), 250);
        const onMove = () => place(false);
        window.addEventListener('resize', onMove);
        window.addEventListener('scroll', onMove, true);
        return () => {
          disposed = true;
          clearInterval(timer);
          window.removeEventListener('resize', onMove);
          window.removeEventListener('scroll', onMove, true);
          try { window.engNativeDock.close(); } catch (e) {}
        };
      }, [view, ledgerReady, pid, tencentEmbedUrl]);

      // 腾讯文档采用独立网页标签打开（不使用 iframe 嵌入，也不使用本地嵌入表格）

      // 批量自动保存（防抖 600ms）
      const queueSave = (key, payload) => {
        pendingRef.current[key] = Object.assign(pendingRef.current[key] || {}, payload);
        if (timerRef.current) clearTimeout(timerRef.current);
        timerRef.current = setTimeout(() => {
          const pend = pendingRef.current; pendingRef.current = {};
          const payloads = Object.keys(pend).map((k) => [k, pend[k]]);
          const run = () => {
            const jobs = payloads.map(([k, p]) => {
              if (k === '__meta') return api('/api/plan/ledger', Object.assign({ op: 'meta', projectId: pid }, p));
              return api('/api/plan/ledger', Object.assign({ op: 'update', projectId: pid, itemId: k }, p));
            });
            return Promise.all(jobs).then((arr) => {
              const d = new Date();
              setSaveTip('已自动保存 ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'));
              const last = arr[arr.length - 1];
              if (last && last.data && last.data.updatedAt) {
                setLedger((prev) => prev ? Object.assign({}, prev, { updatedAt: last.data.updatedAt }) : prev);
              }
            }).catch((e) => { setSaveTip('保存失败：' + e.message); toast('保存失败：' + e.message, true); });
          };
          // 串行化保存请求，保证同一单元格的修改按操作顺序落盘
          saveChainRef.current = saveChainRef.current.then(run, run);
        }, 600);
      };

      const patchItem = (id, patch) => {
        const next = itemsRef.current.map((x) => x.id === id ? Object.assign({}, x, patch) : x);
        itemsRef.current = next;
        setLedger((prev) => prev ? Object.assign({}, prev, { items: next }) : prev);
        queueSave(id, patch);
      };

      const patchMeta = (patch) => {
        setLedger((prev) => (prev ? Object.assign({}, prev, patch) : prev));
        queueSave('__meta', patch);
      };
      patchItemRef.current = patchItem;
      patchMetaRef.current = patchMeta;
      setDrawerIdRef.current = setDrawerId;
      selRowRef.current = selRow;

      const applyEdits = (updates, record) => {
        const curItems = itemsRef.current;
        const changes = [];
        updates.forEach((u) => {
          const it = curItems.filter((x) => x.id === u.id)[0];
          if (!it) return;
          const before = {}, after = {};
          Object.keys(u.patch).forEach((k) => { before[k] = it[k] == null ? '' : it[k]; after[k] = u.patch[k]; });
          changes.push({ id: u.id, before: before, after: after });
        });
        if (!changes.length) return;
        updates.forEach((u) => { if (changes.some((c) => c.id === u.id)) patchItem(u.id, u.patch); });
        if (record) {
          undoRef.current.push(changes);
          if (undoRef.current.length > 200) undoRef.current.shift();
          redoRef.current = [];
          setUndoTick((t) => t + 1);
        }
      };

      const undo = () => {
        const ch = undoRef.current.pop();
        if (!ch) return toast('没有可撤销的操作');
        applyEdits(ch.map((c) => ({ id: c.id, patch: c.before })), false);
        redoRef.current.push(ch);
        setUndoTick((t) => t + 1);
      };
      const redo = () => {
        const ch = redoRef.current.pop();
        if (!ch) return toast('没有可重做的操作');
        applyEdits(ch.map((c) => ({ id: c.id, patch: c.after })), false);
        undoRef.current.push(ch);
        setUndoTick((t) => t + 1);
      };

      const maxR = items.length - 1, maxC = COLS.length - 1;
      const moveSel = (r, c, extend) => {
        if (maxR < 0) return;
        r = Math.max(0, Math.min(maxR, r)); c = Math.max(0, Math.min(maxC, c));
        if (extend) { setRangeEnd({ r: r, c: c }); }
        else { setCur({ r: r, c: c }); setRangeEnd(null); }
      };
      const rangeRect = () => {
        const a = cur, b = rangeEnd || cur;
        return { r1: Math.min(a.r, b.r), r2: Math.max(a.r, b.r), c1: Math.min(a.c, b.c), c2: Math.max(a.c, b.c) };
      };
      const focusWrap = () => { setTimeout(() => { if (wrapRef.current) wrapRef.current.focus({ preventScroll: true }); }, 0); };

      const startEdit = (r, c, initial) => {
        const it = itemsRef.current[r];
        if (!it) return;
        const col = COLS[c];
        const val = it[col.k] == null ? '' : String(it[col.k]);
        const draft = initial !== undefined ? initial : val;
        const ed = { r: r, c: c, draft: draft };
        editingRef.current = ed;
        setCur({ r: r, c: c }); setRangeEnd(null); setEditing(ed); setBarDraft(draft);
      };

      const finishEdit = (move, cancel) => {
        const ed = editingRef.current;
        if (!ed) return;
        editingRef.current = null;
        const col = COLS[ed.c];
        const it = itemsRef.current[ed.r];
        setEditing(null);
        if (!cancel && it) {
          const oldVal = it[col.k] == null ? '' : String(it[col.k]);
          if (oldVal !== ed.draft) applyEdits([{ id: it.id, patch: { [col.k]: ed.draft } }], true);
        }
        let nr = ed.r, nc = ed.c;
        if (move === 'down') nr++; else if (move === 'up') nr--; else if (move === 'right') nc++; else if (move === 'left') nc--;
        if (move) moveSel(nr, nc, false);
        focusWrap();
      };

      const copyRange = () => {
        if (!itemsRef.current.length) return;
        const R = rangeRect();
        const lines = [];
        for (let r = R.r1; r <= R.r2; r++) {
          const it = itemsRef.current[r]; if (!it) continue;
          const cols = [];
          for (let c = R.c1; c <= R.c2; c++) { const v = it[COLS[c].k]; cols.push(v == null ? '' : String(v)); }
          lines.push(cols.join('\t'));
        }
        const text = lines.join('\n');
        const done = () => toast('已复制 ' + (R.r2 - R.r1 + 1) + ' 行 × ' + (R.c2 - R.c1 + 1) + ' 列');
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done).catch(() => { window.prompt('复制以下内容：', text); });
        else window.prompt('复制以下内容：', text);
      };

      const pasteMatrix = (text) => {
        if (!text) return;
        const rows = text.replace(/\r/g, '').split('\n');
        if (rows.length && rows[rows.length - 1] === '') rows.pop();
        const matrix = rows.map((x) => x.split('\t'));
        const start = rangeEnd ? { r: Math.min(cur.r, rangeEnd.r), c: Math.min(cur.c, rangeEnd.c) } : cur;
        const byId = {};
        let maxCols = 0;
        matrix.forEach((cells, i) => {
          const r = start.r + i; if (r > maxR) return;
          const it = itemsRef.current[r]; if (!it) return;
          maxCols = Math.max(maxCols, cells.length);
          cells.forEach((val, j) => {
            const c = start.c + j; if (c > maxC) return;
            byId[it.id] = Object.assign(byId[it.id] || {}, { [COLS[c].k]: val });
          });
        });
        const updates = Object.keys(byId).map((id) => ({ id: id, patch: byId[id] }));
        if (!updates.length) return;
        applyEdits(updates, true);
        toast('已粘贴 ' + Math.min(matrix.length, maxR - start.r + 1) + ' 行 × ' + maxCols + ' 列');
      };

      const onWrapKeyDown = (e) => {
        if (editingRef.current) return;
        if (!itemsRef.current.length) return;
        const ctrl = e.ctrlKey || e.metaKey;
        const b = rangeEnd || cur;
        if (ctrl && (e.key === 'z' || e.key === 'Z')) { e.preventDefault(); if (e.shiftKey) redo(); else undo(); return; }
        if (ctrl && (e.key === 'y' || e.key === 'Y')) { e.preventDefault(); redo(); return; }
        if (ctrl && (e.key === 'c' || e.key === 'C')) { e.preventDefault(); copyRange(); return; }
        if (e.key === 'ArrowDown') { e.preventDefault(); moveSel(b.r + 1, b.c, e.shiftKey); return; }
        if (e.key === 'ArrowUp') { e.preventDefault(); moveSel(b.r - 1, b.c, e.shiftKey); return; }
        if (e.key === 'ArrowRight') { e.preventDefault(); moveSel(b.r, b.c + 1, e.shiftKey); return; }
        if (e.key === 'ArrowLeft') { e.preventDefault(); moveSel(b.r, b.c - 1, e.shiftKey); return; }
        if (e.key === 'Tab') { e.preventDefault(); moveSel(cur.r, cur.c + (e.shiftKey ? -1 : 1), false); return; }
        if (e.key === 'Enter' || e.key === 'F2') { e.preventDefault(); startEdit(cur.r, cur.c); return; }
        if (e.key === 'Delete' || e.key === 'Backspace') {
          e.preventDefault();
          const R = rangeRect(); const updates = [];
          for (let r = R.r1; r <= R.r2; r++) {
            const it = itemsRef.current[r]; if (!it) continue;
            const patch = {};
            for (let c = R.c1; c <= R.c2; c++) { const k = COLS[c].k; if (!it[k]) continue; patch[k] = ''; }
            if (Object.keys(patch).length) updates.push({ id: it.id, patch: patch });
          }
          if (updates.length) applyEdits(updates, true);
          return;
        }
        if (e.key === 'Escape') { setRangeEnd(null); return; }
        if (e.key.length === 1 && !ctrl && !e.altKey) { e.preventDefault(); startEdit(cur.r, cur.c, e.key); }
      };

      const onWrapPaste = (e) => {
        if (editingRef.current) return;
        const text = e.clipboardData && e.clipboardData.getData('text/plain');
        if (!text) return;
        e.preventDefault();
        pasteMatrix(text);
      };

      // 附件上传 / 删除
      const triggerUpload = (itemId, field) => {
        uploadTargetRef.current = { itemId: itemId, field: field };
        if (fileRef.current) { fileRef.current.value = ''; fileRef.current.click(); }
      };
      const onFilesPicked = (e) => {
        const files = Array.prototype.slice.call(e.target.files || []);
        const tgt = uploadTargetRef.current;
        if (!tgt || !files.length || !pid) return;
        const fd = new FormData();
        fd.append('projectId', pid); fd.append('itemId', tgt.itemId); fd.append('field', tgt.field);
        files.forEach((f) => fd.append('files', f, f.name));
        setBusy('upload');
        fetch('/api/plan/ledger/upload', { method: 'POST', body: fd }).then((r) => r.json()).then((res) => {
          if (res && res.ok && res.data) {
            const si = (res.data.items || []).filter((x) => x.id === tgt.itemId)[0];
            if (si) {
              const next = itemsRef.current.map((x) => x.id === tgt.itemId ? Object.assign({}, x, { attachments: si.attachments || {}, [tgt.field]: si[tgt.field] || x[tgt.field] }) : x);
              itemsRef.current = next;
              setLedger((prev) => prev ? Object.assign({}, prev, { items: next, updatedAt: res.data.updatedAt || prev.updatedAt }) : prev);
            }
            toast('已上传 ' + files.length + ' 个附件到「' + (ATTACH_LABEL[tgt.field] || tgt.field) + '」');
          } else toast((res && res.error) || '上传失败', true);
        }).catch((err) => toast('上传失败：' + err.message, true)).then(() => setBusy(''));
      };
      const removeAttach = (itemId, field, att) => {
        if (!window.confirm('确认移除附件「' + att.name + '」？')) return;
        api('/api/plan/ledger', { op: 'remove_attach', projectId: pid, itemId: itemId, field: field, path: att.path }).then((r) => {
          if (r && r.ok && r.data) {
            const si = (r.data.items || []).filter((x) => x.id === itemId)[0];
            if (si) {
              const next = itemsRef.current.map((x) => x.id === itemId ? Object.assign({}, x, { attachments: si.attachments || {}, [field]: si[field] || '' }) : x);
              itemsRef.current = next;
              setLedger((prev) => prev ? Object.assign({}, prev, { items: next }) : prev);
            }
            toast('已移除附件');
          } else toast((r && r.error) || '移除失败', true);
        }).catch((e) => toast(e.message, true));
      };

      const selectProject = (id) => {
        setPid(id);
        const pr = projects.filter((x) => x.id === id)[0];
        if (pr) {
          const keep = curProject() || {};
          if (keep.id === id) return;
          api('/api/docs/op', { op: 'loadProject', args: { projectId: id } }).then((r) => {
            if (r && r.ok && r.data && window.__engSetProject) {
              const proj = r.data; proj.projectName = (proj.projectFields && proj.projectFields.projectName) || pr.name;
              window.__engSetProject(proj);
            }
          }).catch(() => {});
        }
      };

      const submitDialog = () => {
        if (!dialog) return;
        const d = dialog.data;
        if (dialog.mode === 'newproj') {
          if (!d.name.trim()) return toast('请输入项目名称', true);
          setBusy('newproj');
          const ver = d.version || 'GX-2018';
          const region = ver.indexOf('GD') === 0 ? '广东' : (ver.indexOf('GX') === 0 ? '广西' : '');
          api('/api/docs/op', { op: 'newProject', args: { projectFields: { projectName: d.name.trim(), version: ver, region: region } } }).then((r) => {
            if (!r || r.ok === false) throw new Error((r && r.error) || '新建失败');
            const proj = r.data; const pname = (proj.projectFields && proj.projectFields.projectName) || d.name.trim();
            proj.projectName = pname;
            try { localStorage.setItem('ewb_docpack_project_id', proj.id); } catch (e) {}
            if (window.__engSetProject) window.__engSetProject(proj);
            const tpl = ledgers.filter((x) => x.projectId && /南A/.test(String(x.projectName || '')))[0] || ledgers.filter((x) => x.total > 0)[0] || ledgers[0];
            const tplId = tpl ? tpl.projectId : '0f36ac37384da515';
            const tplName = (tpl && tpl.projectName) || '南A中心';
            return api('/api/plan/ledger', { op: 'create_from_template', projectId: proj.id, projectName: pname, templateProjectId: tplId }).then(() => ({ tplName: tplName }));
          }).then((ctx) => {
            toast('已以' + ctx.tplName + '为模板新建空白方案台账');
            setDialog(null);
            return api('/api/projects').then((r2) => {
              const list = (r2 && r2.data) || [];
              setProjects(list);
              const hit = list.filter((x) => x.name === d.name.trim())[0];
              if (hit) { setPid(hit.id); setView('ledger'); }
              loadList();
            });
          }).catch((e) => toast('新建失败：' + e.message, true)).then(() => setBusy(''));
          return;
        }
        if (dialog.mode === 'item') {
          if (!d.name.trim()) return toast('请输入方案名称', true);
          setBusy('item');
          const its = itemsRef.current || [];
          const maxSeq = Math.max.apply(null, its.map((x) => parseInt(x.seq || String(x.id || '').replace(/\D/g, '') || 0, 10) || 0).concat([0]));
          const body = {
            op: 'add', projectId: pid, projectName: (ledger && ledger.projectName) || '',
            name: d.name.trim(), category: d.category, grade: d.grade, gradeAlt: d.gradeAlt || '',
            groupKey: d.groupKey || '二', group: GROUP_LABEL[d.groupKey || '二'], schemeKey: 'cscec',
            status: d.status || 'Open', compiler: d.compiler || '', reviewer: d.reviewer || '',
            dueDate: d.dueDate || '', version: d.version || 'R0_0-F-01', ptype: d.ptype || d.category || '',
            seq: maxSeq + 1, actualDate: '', applyDoc: d.applyDoc || '',
          };
          api('/api/plan/ledger', body).then((r) => {
            if (r && r.ok && r.data) { itemsRef.current = r.data.items || []; setLedger(r.data); loadList(); toast('已新增方案条目'); setDialog(null); }
            else toast((r && r.error) || '新增失败', true);
          }).catch((e) => toast(e.message, true)).then(() => setBusy(''));
          return;
        }
        if (dialog.mode === 'sync') {
          setBusy('sync');
          api('/api/plan/kb-sync', { perBiz: 6 }).then((r) => {
            if (r && r.ok) { setKbRep(r.data || {}); toast('方案库素材已同步到知识库'); setDialog(null); }
            else toast((r && (r.error || (r.data && r.data.error))) || '同步失败', true);
          }).catch((e) => toast(e.message, true)).then(() => setBusy(''));
        }
      };

      const addRow = () => {
        if (!pid) return;
        const its = itemsRef.current || [];
        const base = its[selRowRef.current] || {};
        const maxSeq = Math.max.apply(null, its.map((x) => parseInt(x.seq || 0, 10) || 0).concat([0]));
        const body = {
          op: 'add', projectId: pid, projectName: (ledger && ledger.projectName) || '',
          name: '新方案', category: base.category || '分部分项工程施工方案', grade: base.grade || 'C', gradeAlt: base.gradeAlt || '',
          groupKey: base.groupKey || '二', group: base.group || GROUP_LABEL[base.groupKey || '二'], schemeKey: 'cscec',
          status: 'Open', compiler: base.compiler || '', seq: maxSeq + 1, version: 'R0_0-F-01',
        };
        api('/api/plan/ledger', body).then((r) => {
          if (r && r.ok && r.data) {
            itemsRef.current = r.data.items || []; setLedger(r.data); loadList();
            const nr = Math.max(0, itemsRef.current.length - 1);
            setSelRow(nr); selRowRef.current = nr; setCur({ r: nr, c: 1 }); setRangeEnd(null);
            toast('已在末尾新增一行，可直接在表格中编辑方案名称');
          } else toast((r && r.error) || '新增失败', true);
        }).catch((e) => toast(e.message, true));
      };

      const removeItem = (it, r) => {
        if (!window.confirm('确认删除台账条目「' + it.name + '」？')) return;
        api('/api/plan/ledger', { op: 'delete', projectId: pid, itemId: it.id }).then((r) => {
          if (r && r.ok && r.data) {
            itemsRef.current = r.data.items || []; setLedger(r.data); loadList();
            const nr = Math.max(0, Math.min(selRowRef.current, itemsRef.current.length - 1));
            setSelRow(nr); selRowRef.current = nr; setCur({ r: nr, c: cur.c }); setRangeEnd(null); toast('已删除');
          } else toast((r && r.error) || '删除失败', true);
        }).catch((e) => toast(e.message, true));
      };

      const exportCsv = () => {
        const its = itemsRef.current || [];
        if (!its.length) return toast('暂无数据可导出', true);
        const esc = (v) => { const s = v == null ? '' : String(v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
        const head = COLS.map((c) => c.t);
        const lines = [head.map(esc).join(',')];
        its.forEach((it) => lines.push(COLS.map((c) => esc(it[c.k])).join(',')));
        const blob = new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = ((ledger && ledger.projectName) || '项目') + '_方案台账.csv';
        document.body.appendChild(a); a.click(); document.body.removeChild(a);
        toast('已导出台账 CSV（可用 Excel 打开）');
      };

      const compileItem = (it) => {
        const pr = projects.filter((x) => x.id === pid)[0] || {};
        const pname = (ledger && ledger.projectName) || pr.name || '';
        try {
          localStorage.setItem('ewb.ledger.pick', JSON.stringify({
            projectId: pid, itemId: it.id, project: (it.name || '').replace(/工程施工方案$/, '').replace(/施工方案$/, '') || it.name,
            projectName: pname, ptype: it.ptype || it.category || '', category: it.category || '', scope: '', compiler: it.compiler || '',
          }));
          localStorage.setItem('ewb.compile.step', '4');
        } catch (e) {}
        if (window.__engGo) window.__engGo('plan-compile');
      };

      const startResize = (e, c) => {
        e.preventDefault(); e.stopPropagation();
        const key = COLS[c].k;
        const startX = e.clientX;
        const startW = widths[key] || COLS[c].w;
        const onMove = (ev) => {
          const w = Math.max(36, Math.round(startW + ev.clientX - startX));
          setWidths((prev) => Object.assign({}, prev, { [key]: w }));
        };
        const onUp = () => { document.removeEventListener('mousemove', onMove); document.removeEventListener('mouseup', onUp); };
        document.addEventListener('mousemove', onMove);
        document.addEventListener('mouseup', onUp);
      };

      // 当前活动单元格
      const activeItem = items[cur.r] || null;
      const activeCol = COLS[cur.c] || COLS[0];
      const activeVal = activeItem && activeItem[activeCol.k] != null ? String(activeItem[activeCol.k]) : '';
      useEffect(() => { setBarDraft(activeVal); }, [activeVal, cur.r, cur.c]);

      const colW = (c) => widths[COLS[c].k] || COLS[c].w;
      const rect = rangeRect();
      const inSel = (r, c) => r >= rect.r1 && r <= rect.r2 && c >= rect.c1 && c <= rect.c2;

      const cellTd = (it, r, c, col) => {
        const val = it[col.k] == null ? '' : String(it[col.k]);
        const isCur = cur.r === r && cur.c === c;
        const isEd = !!(editing && editing.r === r && editing.c === c);
        const cls = 'mlg-xcell' + (isCur ? ' cur' : '') + (inSel(r, c) ? ' sel' : '') + (ATTACH_COLS[col.k] ? ' att' : '');
        let child;
        if (isEd) {
          if (col.sel) {
            const opts = col.sel.indexOf(editing.draft) >= 0 || !editing.draft ? col.sel : [editing.draft].concat(col.sel);
            child = h('select', {
              className: 'mlg-in', autoFocus: true, value: editing.draft,
              onClick: (e) => e.stopPropagation(),
              onChange: (e) => {
                const v = e.target.value;
                editingRef.current = null; setEditing(null);
                if (val !== v) applyEdits([{ id: it.id, patch: { [col.k]: v } }], true);
                moveSel(r + 1, c, false); focusWrap();
              },
              onKeyDown: (e) => { e.stopPropagation(); if (e.key === 'Escape') { e.preventDefault(); finishEdit(null, true); } },
              onBlur: () => { if (editingRef.current && editingRef.current.r === r && editingRef.current.c === c) finishEdit(null, false); },
            }, opts.map((o) => h('option', { key: o, value: o }, o)));
          } else {
            child = h('input', {
              className: 'mlg-in', autoFocus: true, value: editing.draft,
              onClick: (e) => e.stopPropagation(),
              onChange: (e) => {
                const ed = editingRef.current;
                if (ed) { ed.draft = e.target.value; setEditing(Object.assign({}, ed)); setBarDraft(ed.draft); }
              },
              onKeyDown: (e) => {
                e.stopPropagation();
                if (e.key === 'Enter') { e.preventDefault(); finishEdit(e.shiftKey ? 'up' : 'down'); }
                else if (e.key === 'Tab') { e.preventDefault(); finishEdit(e.shiftKey ? 'left' : 'right'); }
                else if (e.key === 'Escape') { e.preventDefault(); finishEdit(null, true); }
              },
              onBlur: () => { if (editingRef.current && editingRef.current.r === r && editingRef.current.c === c) finishEdit(null, false); },
            });
          }
        } else if (ATTACH_COLS[col.k]) {
          const atts = (it.attachments && it.attachments[col.k]) || [];
          const ops = col.k === 'reviewNote' && it.reviewOpinions ? it.reviewOpinions.length : 0;
          const parts = [];
          if (ops) parts.push(h('button', { key: 'op', type: 'button', className: 'mlg-opbadge', title: '查看联审意见与回复内容', onClick: (e) => { e.stopPropagation(); setDrawerId(it.id); } }, '意见 ' + ops + ' 条'));
          atts.forEach((a, i) => {
            const kd = fileKind(a.name);
            parts.push(h('a', {
              key: 'att' + i, className: 'mlg-chip' + (kd === 'PDF' ? ' pdf' : ''), href: (a.url || '#') + (a.url && a.url.indexOf('?') >= 0 ? '&inline=1' : '?inline=1'),
              target: '_blank', rel: 'noopener', title: a.name + '（' + fmtSize(a.size) + '，点击打开/下载）',
              onClick: (e) => e.stopPropagation(), onDoubleClick: (e) => e.stopPropagation(),
            }, kd + ' · ' + a.name));
          });
          if (!atts.length && val) parts.push(h('span', { key: 'txt', className: 'mlg-missing', title: '台账记录了文件名，但尚未找到实体附件：' + val }, val));
          if (!atts.length && !val) parts.push(h('span', { key: 'nil', style: { color: '#cbd5e1' } }, '—'));
          parts.push(h('button', {
            key: 'up', type: 'button', className: 'mlg-addatt', title: '上传' + (ATTACH_LABEL[col.k] || '附件'),
            onClick: (e) => { e.stopPropagation(); triggerUpload(it.id, col.k); },
          }, '＋'));
          child = h('span', { className: 'v' }, parts);
        } else if (col.k === 'status') {
          child = h('span', { className: 'v' }, h('span', { className: 'mlg-st', style: { color: ST_COLOR[val] || '#334155' } }, val || '—'));
        } else {
          child = h('span', { className: 'v', title: val, style: col.num ? { textAlign: 'center' } : null }, val);
        }
        return h('td', {
          key: col.k + c, className: cls, style: { width: colW(c) + 'px' },
          onClick: (e) => {
            e.stopPropagation();
            if (editingRef.current) return;
            if (e.shiftKey) setRangeEnd({ r: r, c: c });
            else { setCur({ r: r, c: c }); setRangeEnd(null); }
            if (wrapRef.current) wrapRef.current.focus({ preventScroll: true });
          },
          onDoubleClick: (e) => { e.stopPropagation(); startEdit(r, c); },
        }, child);
      };

      const sheet = !pid ? h('div', { className: 'mlg-empty' }, '请先选择或新建项目。')
        : !items.length ? h('div', { className: 'mlg-empty' }, '该项目暂无台账条目，点击「＋ 新增方案条目」或工具栏「＋ 新增行」添加。')
          : h('table', { className: 'mlg-sheet' },
            h('colgroup', null,
              h('col', { style: { width: '38px' } }),
              COLS.map((c, i) => h('col', { key: c.k + i, style: { width: colW(i) + 'px' } })),
              h('col', { style: { width: '150px' } }),
              h('col', { style: { width: '160px' } })),
            h('thead', null,
              h('tr', { className: 'mlg-colletters' },
                h('th', { className: 'mlg-corner' }, ''),
                COLS.map((c, i) => h('th', { key: 'L' + c.k + i, className: cur.c === i ? 'on' : '' }, colLetter(i))),
                h('th', null, ''), h('th', null, '')),
              h('tr', { className: 'mlg-colnames' },
                h('th', { className: 'mlg-corner' }, ''),
                COLS.map((c, i) => h('th', { key: 'H' + c.k + i, title: c.t + '（拖动右边缘可调整列宽）' },
                  c.t,
                  h('span', {
                    style: { position: 'absolute', right: 0, top: 0, width: '5px', height: '100%', cursor: 'col-resize', zIndex: 4 },
                    onMouseDown: (e) => startResize(e, i),
                  }))),
                h('th', null, '成果文件'), h('th', null, '操作'))),
            h('tbody', null, (() => {
              const rows = []; let lastGroup = null;
              items.forEach((it, r) => {
                const gk = it.groupKey || (String(it.group || '').charAt(0)) || '';
                if (gk !== lastGroup) {
                  lastGroup = gk;
                  rows.push(h('tr', { key: 'grp-' + gk + '-' + r, className: 'mlg-group' },
                    h('td', { colSpan: COLS.length + 3 }, it.group || GROUP_LABEL[gk] || '未分组')));
                }
                rows.push(h('tr', { key: it.id, className: cur.r === r ? 'mlg-row-cur' : '' },
                  h('td', { className: 'mlg-rh' + (cur.r === r ? ' on' : '') }, String(r + 1)),
                  COLS.map((col, c) => cellTd(it, r, c, col)),
                  h('td', { className: 'mlg-static mlg-doc', title: it.docName || '' },
                    it.downloadUrl ? h('a', { href: it.downloadUrl, target: '_blank', download: it.docName || '' }, it.docName || '下载')
                      : (it.compiledAt ? '已编制 ' + it.compiledAt : '—')),
                  h('td', { className: 'mlg-static' },
                    h('button', { type: 'button', className: 'mlg-btn green sm', onClick: () => compileItem(it) }, '编制方案'),
                    ' ',
                    h('button', { type: 'button', className: 'mlg-btn sm', onClick: () => setDrawerId(it.id) }, '档案/意见'),
                    ' ',
                    h('button', { type: 'button', className: 'mlg-btn danger sm', onClick: () => removeItem(it, r) }, '删除'))));
              });
              return rows;
            })()));

      const metaBar = h('div', { className: 'mlg-meta' },
        h('span', { className: 'title' }, '分部分项工程施工组织设计（施工方案）台账'),
        h('span', null, '表格编号：',
          h('input', { value: (ledger && ledger.formCode) || '', style: { minWidth: '230px' }, onChange: (e) => patchMeta({ formCode: e.target.value }) })),
        h('span', null, '申报单位：',
          h('input', { value: (ledger && ledger.reportUnit) || '', style: { minWidth: '300px' }, onChange: (e) => patchMeta({ reportUnit: e.target.value }) })),
        h('span', null, '填表人：',
          h('input', { value: (ledger && ledger.filler) || '', style: { minWidth: '70px' }, onChange: (e) => patchMeta({ filler: e.target.value }) })),
        h('span', null, '填表时间：',
          h('input', { value: (ledger && ledger.fillDate) || '', style: { minWidth: '90px' }, onChange: (e) => patchMeta({ fillDate: e.target.value }) })));

      const xlBar = h('div', { className: 'mlg-xlbar' },
        h('button', { type: 'button', className: 'mlg-btn sm', title: '撤销 Ctrl+Z', onClick: undo }, '↶ 撤销'),
        h('button', { type: 'button', className: 'mlg-btn sm', title: '重做 Ctrl+Y', onClick: redo }, '↷ 重做'),
        h('span', { className: 'sep' }),
        h('button', { type: 'button', className: 'mlg-btn sm', title: '在表格末尾新增一行', onClick: addRow }, '＋ 新增行'),
        h('button', { type: 'button', className: 'mlg-btn sm', title: '删除当前选中行', onClick: () => { if (activeItem) removeItem(activeItem, cur.r); } }, '🗑 删除当前行'),
        h('button', { type: 'button', className: 'mlg-btn sm', title: '复制选中区域 Ctrl+C', onClick: copyRange }, '⧉ 复制'),
        h('button', { type: 'button', className: 'mlg-btn sm', title: '导出 CSV（可用 Excel 打开）', onClick: exportCsv }, '⇩ 导出 Excel(CSV)'),
        h('span', { className: 'hint' }, '单击选中 · 双击/回车编辑 · 方向键/Tab 切换 · 支持从 Excel 复制粘贴多单元格 · Del 清空 · Ctrl+Z 撤销'));

      const fBar = h('div', { className: 'mlg-fbar' },
        h('div', { className: 'mlg-namebox' }, colLetter(cur.c) + (cur.r + 1)),
        h('span', { className: 'mlg-fx' }, 'fx'),
        h('input', {
          className: 'mlg-finput', value: barDraft, placeholder: '在此编辑当前单元格内容，回车确认',
          onFocus: () => { barFocusedRef.current = true; },
          onChange: (e) => {
            const v = e.target.value; setBarDraft(v);
            if (activeItem) patchItem(activeItem.id, { [activeCol.k]: v });
          },
          onKeyDown: (e) => { if (e.key === 'Enter') { e.preventDefault(); if (wrapRef.current) wrapRef.current.focus({ preventScroll: true }); } },
        }));

      const dialogCard = dialog ? h('div', { className: 'mlg-modal', onClick: (e) => { if (e.target === e.currentTarget) setDialog(null); } },
        h('div', { className: 'mlg-dialog' },
          h('h3', null, dialog.mode === 'newproj' ? '新建项目' : dialog.mode === 'sync' ? '同步方案库素材到知识库' : '新增方案条目'),
          dialog.mode === 'newproj' ? h('div', null,
            h('div', { className: 'mlg-row' }, h('label', null, '项目名称'), h('input', { value: dialog.data.name || '', placeholder: '如：南A中心', onChange: (e) => setDialog(Object.assign({}, dialog, { data: Object.assign({}, dialog.data, { name: e.target.value }) })) })),
            h('div', { className: 'mlg-row' }, h('label', null, '资料版本'), h('select', { value: dialog.data.version || 'GX-2018', onChange: (e) => setDialog(Object.assign({}, dialog, { data: Object.assign({}, dialog.data, { version: e.target.value }) })) },
              ['GX-2018', 'GD-2024', 'GD-2016'].map((v) => h('option', { key: v, value: v }, v === 'GX-2018' ? 'GX-2018 · 广西' : v + ' · 广东')))),
            h('div', { className: 'mlg-note' }, '将以「南A中心」方案台账为模板，生成空白方案台账；进入项目后可绑定腾讯文档在线表格。')) : null,
          dialog.mode === 'item' ? h('div', null,
            [['方案名称', 'name', '如：室外照明工程施工方案'], ['版本', 'version', ''], ['编制人', 'compiler', ''], ['方案评审人', 'reviewer', ''], ['计划完成时间', 'dueDate', '如：2027.01.30'], ['报审方案文件', 'applyDoc', '文件名']].map((f) => h('div', { className: 'mlg-row', key: f[1] },
              h('label', null, f[0]),
              h('input', { value: dialog.data[f[1]] == null ? '' : dialog.data[f[1]], placeholder: f[2], onChange: (e) => setDialog(Object.assign({}, dialog, { data: Object.assign({}, dialog.data, { [f[1]]: e.target.value }) })) }))),
            h('div', { className: 'mlg-row' }, h('label', null, '所属分类'), h('select', { value: dialog.data.groupKey || '二', onChange: (e) => setDialog(Object.assign({}, dialog, { data: Object.assign({}, dialog.data, { groupKey: e.target.value }) })) },
              ['一', '二', '三'].map((k) => h('option', { key: k, value: k }, GROUP_LABEL[k])))),
            h('div', { className: 'mlg-row' }, h('label', null, '类别'), h('select', { value: dialog.data.category || '分部分项工程施工方案', onChange: (e) => setDialog(Object.assign({}, dialog, { data: Object.assign({}, dialog.data, { category: e.target.value }) })) },
              ['策划类', '单位工程施组', '分部分项工程施工方案', '安全专项施工方案'].map((v) => h('option', { key: v, value: v }, v)))),
            h('div', { className: 'mlg-row' }, h('label', null, '方案类别'), h('select', { value: dialog.data.gradeAlt || '', onChange: (e) => setDialog(Object.assign({}, dialog, { data: Object.assign({}, dialog.data, { gradeAlt: e.target.value }) })) },
              ['', 'A', 'B', 'C', 'D'].map((g) => h('option', { key: g, value: g }, g ? (g + ' 类') : '空')))),
            h('div', { className: 'mlg-row' }, h('label', null, '方案等级'), h('select', { value: dialog.data.grade || 'C', onChange: (e) => setDialog(Object.assign({}, dialog, { data: Object.assign({}, dialog.data, { grade: e.target.value }) })) },
              GRADES.map((g) => h('option', { key: g, value: g }, g + ' 类'))))) : null,
          dialog.mode === 'sync' ? h('div', null,
            h('div', { style: { fontSize: '13px', lineHeight: 1.7 } }, '将方案库中的方案素材按专业整理、提炼工艺要点、质量通病与编制要点，写入知识库作为后续方案编制的参考。'),
            h('div', { className: 'mlg-note' }, kbRep && kbRep.notes ? ('当前已收录：' + kbRep.notes + ' 篇；知识库条目：' + (kbRep.kbEntries || 0) + ' 条。') : '尚未同步。')) : null,
          h('div', { className: 'mlg-actions' },
            h('button', { type: 'button', className: 'mlg-btn', onClick: () => setDialog(null) }, '取消'),
            h('button', { type: 'button', className: 'mlg-btn primary', disabled: !!busy, onClick: submitDialog }, busy ? '处理中…' : (dialog.mode === 'sync' ? '开始同步' : '确定'))))) : null;

      const drawerItem = drawerId ? items.filter((x) => x.id === drawerId)[0] : null;
      const drawer = drawerItem ? h('div', { className: 'mlg-drawer-mask', onClick: (e) => { if (e.target === e.currentTarget) setDrawerId(null); } },
        h('div', { className: 'mlg-drawer' },
          h('div', { className: 'mlg-drawer-head' },
            h('div', null,
              h('h3', null, drawerItem.name || '未命名方案'),
              h('div', { className: 'mlg-drawer-sub' }, drawerItem.id + ' · 序号 ' + (drawerItem.seq || '—') + ' · 版本 ' + (drawerItem.version || '—') + ' · 状态 ' + (drawerItem.status || '—') + ' · 编制人 ' + (drawerItem.compiler || '—'))),
            h('button', { type: 'button', className: 'mlg-btn', onClick: () => setDrawerId(null) }, '关闭')),
          h('div', { className: 'mlg-drawer-body' },
            h('div', { className: 'mlg-sec' },
              h('div', { className: 'mlg-sec-t' }, '联审意见与回复', h('span', { className: 'mlg-sec-n' }, ((drawerItem.reviewOpinions || []).length) + ' 条')),
              (drawerItem.reviewOpinions || []).length
                ? h('div', { className: 'mlg-ops' }, drawerItem.reviewOpinions.map((o, i) => h('div', { key: i, className: 'mlg-op' },
                  h('div', { className: 'mlg-op-h' }, '#' + (o.no || (i + 1)) + ' · ' + (o.reviewer || '审核人') + ' · ' + (o.source || '')),
                  h('div', { className: 'mlg-op-row' }, h('b', null, '意见：'), h('span', null, o.opinion || '')),
                  h('div', { className: 'mlg-op-row' }, h('b', null, '回复：'), h('span', null, o.reply || '—')),
                  o.where ? h('div', { className: 'mlg-op-w' }, '修改位置：' + o.where) : null)))
                : h('div', { className: 'mlg-nom' }, '暂无已解析的联审意见记录。可上传联审意见回复清单 / 联审意见文件（支持 docx、pdf、图片等）。')),
            h('div', { className: 'mlg-sec' },
              h('div', { className: 'mlg-sec-t' }, '附件资料（真实文件，可打开/下载/上传）'),
              ATTACH_GROUPS.map((g) => {
                const lst = (drawerItem.attachments && drawerItem.attachments[g.k]) || [];
                if (g.k === 'extra' && !lst.length) return null;
                return h('div', { key: g.k, className: 'mlg-attg' },
                  h('div', { className: 'mlg-attg-h' },
                    h('span', null, g.label, h('em', null, '（' + lst.length + '）')),
                    h('button', { type: 'button', className: 'mlg-btn sm', onClick: () => triggerUpload(drawerItem.id, g.k) }, '＋ 上传')),
                  lst.length ? lst.map((a, i) => h('div', { key: i, className: 'mlg-attrow' },
                    h('span', { className: 'mlg-attkind ' + fileKind(a.name).toLowerCase() }, fileKind(a.name)),
                    h('span', { className: 'mlg-attname', title: a.name }, a.name),
                    h('span', { className: 'mlg-attsize' }, fmtSize(a.size)),
                    h('a', { className: 'mlg-btn sm', href: (a.url || '#') + (a.url && a.url.indexOf('?') >= 0 ? '&inline=1' : ''), target: '_blank', rel: 'noopener' }, '打开'),
                    h('a', { className: 'mlg-btn sm', href: a.url || '#', download: a.name }, '下载'),
                    h('button', { type: 'button', className: 'mlg-btn sm danger', onClick: () => removeAttach(drawerItem.id, g.k, a) }, '删除'))) : h('div', { className: 'mlg-attempty' }, '暂无附件'));
              })),
            drawerItem.downloadUrl ? h('div', { className: 'mlg-sec' },
              h('div', { className: 'mlg-sec-t' }, '成果文件'),
              h('div', { style: { fontSize: '12px' } }, h('a', { href: drawerItem.downloadUrl, target: '_blank', rel: 'noopener' }, drawerItem.docName || '打开成果文件'), h('span', { style: { color: '#64748b', marginLeft: '8px' } }, drawerItem.compiledAt || ''))) : null))) : null;

      const cnt = {
        total: items.length,
        compiled: items.filter((x) => ['已编制', '已审核', '已审批'].indexOf(x.status) >= 0 || x.compiledAt).length,
        doing: items.filter((x) => x.status === '编制中').length,
        todo: items.filter((x) => !(x.actualDate || x.compiledAt) && x.status !== '已编制' && x.status !== '已审核' && x.status !== '已审批').length,
      };
      const attTotal = items.reduce((n, it) => n + Object.keys(it.attachments || {}).reduce((m, k) => m + ((it.attachments[k] || []).length), 0), 0);
      const opTotal = items.reduce((n, it) => n + ((it.reviewOpinions || []).length), 0);
      const curPr = projects.filter((x) => x.id === pid)[0] || {};
      const ext = (ledger && ledger.external) || {};
      const kb = kbRep || {};
      const biz = kb.business || {};
      const kbText = kb.notes ? ('知识库已收录方案素材 ' + kb.notes + ' 篇（' + Object.keys(biz).join('、') + '），知识库条目 ' + (kb.kbEntries || 0) + ' 条') : '尚未同步';

      const selectedItem = items[selRow] || items[0] || null;
      const tencentUrl = tencentEmbedUrl;
      const openTencentSidebar = () => {
        if (!tencentUrl) return;
        // 方案台账右侧栏就是一个独立网页：以浏览器顶层弹窗停靠在应用右侧打开（非 iframe，可正常微信扫码登录腾讯文档）
        if (typeof window.__engOpenDockWeb === 'function') {
          window.__engOpenDockWeb(tencentUrl, (ext.name || '南A中心★方案台账★'));
          return;
        }
        const sw = window.outerWidth || window.innerWidth || 1280;
        const sh = window.outerHeight || window.innerHeight || 900;
        const w = Math.max(620, Math.round(sw * 0.48));
        const h = Math.max(600, sh - 90);
        const left = Math.round((window.screenX || 0) + sw - w);
        const top = Math.round((window.screenY || 0) + 70);
        const feat = 'popup=yes,width=' + w + ',height=' + h + ',left=' + left + ',top=' + top + ',resizable=yes,scrollbars=yes';
        let win = window.open(tencentUrl, 'eng_docked_tencent_ledger', feat);
        if (!win) win = window.open(tencentUrl, '_blank');
        if (!win) return;
        window.__engDockWin = win;
      };
      const tencentCard = h('div', { className: 'mlg-card', style: { borderRadius: '12px' } },
        h('div', { className: 'mlg-sec' },
          h('div', { className: 'mlg-sec-t' }, '腾讯文档在线台账（右侧面板内嵌）'),
          h('div', { style: { fontSize: '12.5px', lineHeight: 1.85, color: '#334155' } },
            '方案台账以腾讯文档《' + (ext.name || '南A中心★方案台账★') + '》为准。点击「在右侧面板打开腾讯文档」，腾讯文档会以原生网页视图内嵌在应用右侧预览面板中（不是 iframe），可直接微信扫码/账号登录，像在线 Excel 一样编辑并自动保存到腾讯文档云端；关闭标签页或点击应用其他区域即自动关闭。'),
          h('div', { style: { display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '10px' } },
            tencentUrl ? h('button', { type: 'button', className: 'mlg-btn primary', onClick: () => openTencentSidebar() }, '◧ 在右侧面板打开腾讯文档（内嵌，可登录编辑）') : h('button', { type: 'button', className: 'mlg-btn primary', disabled: true }, '未配置腾讯文档链接'),
            tencentUrl ? h('a', { className: 'mlg-btn', href: tencentUrl, target: '_blank', rel: 'noopener noreferrer' }, '🌐 独立网页打开（可扫码登录）') : null),
          h('div', { style: { fontSize: '11px', color: '#64748b', marginTop: '8px', lineHeight: 1.7 } },
            '提示：内嵌网页由桌面端原生承载，可直接登录并编辑腾讯文档；面板内也保留标签页与关闭按钮，点击应用内其他区域会自动全部关闭。本页附件与联审意见仍可按源文件格式在应用右侧预览栏查看/维护。'),
          h('div', { style: { display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginTop: '12px', paddingTop: '10px', borderTop: '1px dashed #e2e8f0' } },
            h('span', { style: { fontSize: '12px', color: '#475569' } }, '附件与联审意见（按台账行查看）：'),
            h('select', { className: 'mlg-select', value: selectedItem ? selectedItem.id : '', onChange: (e) => { const ix = items.findIndex((x) => x.id === e.target.value); if (ix >= 0) setSelRow(ix); } },
              items.map((it, ix) => h('option', { key: it.id, value: it.id }, '第 ' + (ix + 1) + ' 行 · ' + (it.name || '未命名方案')))),
            h('button', { type: 'button', className: 'mlg-btn sm', disabled: !selectedItem, onClick: () => { if (selectedItem) setDrawerId(selectedItem.id); } }, '📎 附件与联审意见（' + attTotal + ' 个附件 / ' + opTotal + ' 条意见）'),
            h('button', { type: 'button', className: 'mlg-btn green sm', disabled: !selectedItem, onClick: () => { if (selectedItem) compileItem(selectedItem); } }, '🧾 编制方案'))));
      const openLedger = (id) => {
        if (!id) return;
        selectProject(id);
        setView('ledger');
      };

      const listView = h('div', null,
        h('div', { className: 'mlg-listhead' },
          h('h2', null, '方案台账'),
          h('span', { className: 'mlg-list-sub' }, '选择项目进入对应方案台账'),
          h('span', { className: 'sp' }),
          h('button', { type: 'button', className: 'mlg-btn primary', onClick: () => setDialog({ mode: 'newproj', data: { name: '', version: 'GX-2018' } }) }, '＋ 新建项目')),
        h('div', { className: 'mlg-projgrid' },
          ledgers.map((lg) => {
            const prj = projects.filter((x) => x.id === lg.projectId)[0] || {};
            const nm = lg.projectName || prj.name || lg.projectId;
            return h('button', { key: lg.projectId, type: 'button', className: 'mlg-projcard', onClick: () => openLedger(lg.projectId) },
              h('h3', null, nm),
              h('div', { className: 'mlg-projmeta' }, (prj.version ? (prj.version + ' / ' + (prj.region || '')) : '项目方案台账') + (lg.updatedAt ? (' · 更新 ' + lg.updatedAt) : '')),
              h('div', { className: 'mlg-projstats' },
                h('span', null, h('b', null, lg.total || 0), ' 条方案'),
                h('span', null, h('b', null, lg.compiled || 0), ' 已编制')),
              h('div', { className: 'mlg-projmeta' }, '点击进入 →'));
          }),
          h('button', { type: 'button', className: 'mlg-projnew', onClick: () => setDialog({ mode: 'newproj', data: { name: '', version: 'GX-2018' } }) },
            h('span', { style: { fontSize: '22px', lineHeight: 1 } }, '＋'),
            h('span', null, '新建项目方案台账'),
            h('span', { style: { fontSize: '11px', fontWeight: 400 } }, '新建空白台账（腾讯文档在线表格）'))));
      if (view === 'list') {
        return h('div', { className: 'mlg-root' },
          h('style', null, CSS),
          listView, dialogCard);
      }

      const ledgerHead = h('div', { className: 'mlg-viewhead' },
        h('button', { type: 'button', className: 'mlg-btn', onClick: () => { setView('list'); setDrawerId(null); loadList(); } }, '← 返回项目列表'),
        h('span', { className: 'ttl' }, (curPr.name || (ledger && ledger.projectName) || '项目') + ' · 方案台账',
          h('small', null, curPr.version ? (curPr.version + ' / ' + (curPr.region || '')) : '')),
        h('span', { className: 'sp' }),
        tencentUrl ? h('a', { className: 'mlg-btn', href: tencentUrl, target: '_blank', rel: 'noopener noreferrer' }, '🌐 新窗口') : null,
        h('button', { type: 'button', className: 'mlg-btn', onClick: loadList }, '↻ 刷新'),
        h('span', { className: 'mlg-save' }, saveTip || '修改后自动保存'),
        busy === 'upload' ? h('span', { className: 'mlg-save' }, '附件上传中…') : null);

      const bindTencent = (url) => {
        const u = String(url || '').trim();
        if (!/^https:\/\/docs\.qq\.com\//.test(u)) { toast('请粘贴腾讯文档链接（https://docs.qq.com/...）', true); return; }
        api('/api/plan/ledger', { op: 'meta', projectId: pid, external: { url: u, name: ((ledger && ledger.projectName) || curPr.name || '方案台账') + '★方案台账★' } }).then((r) => {
          if (r && r.ok && r.data) { setLedger(r.data); toast('已绑定腾讯文档在线表格'); loadList(); }
          else toast((r && r.error) || '绑定失败', true);
        }).catch((e) => toast(e.message, true));
      };
      const nativeEmbed = !!(window.engNativeDock && window.engNativeDock.available);
      const ledgerBody = tencentUrl
        ? h('div', { className: 'mlg-tencent-frame' },
            nativeEmbed
              ? h('div', { className: 'mlg-tencent-host', ref: tencentHostRef },
                  h('div', { className: 'mlg-embed-tip' },
                    h('div', { className: 'ico' }, '🌐'),
                    h('b', null, '腾讯文档加载中…'),
                    h('div', null, '如未显示，可点击右上角「新窗口」打开')))
              : h('div', { className: 'mlg-embed-fallback' },
                  h('div', null, '当前浏览器环境无法直接内嵌腾讯文档，请使用桌面端应用，或'),
                  h('a', { href: tencentUrl, target: '_blank', rel: 'noopener noreferrer' }, '在新窗口打开腾讯文档')))
        : h('div', { className: 'mlg-card', style: { borderRadius: '12px', borderTop: '1px solid #e2e8f0' } },
            h('div', { className: 'mlg-empty', style: { padding: '48px 24px' } },
              h('div', { style: { fontSize: '15px', fontWeight: 700, color: '#0f172a', marginBottom: '8px' } }, '该项目尚未绑定腾讯文档在线表格'),
              h('div', { style: { marginBottom: '16px' } }, '在腾讯文档新建空白在线表格后，把链接粘贴到下方，即可直接内嵌显示并在线编辑。'),
              h('div', { style: { display: 'flex', gap: '8px', justifyContent: 'center', marginBottom: '12px' } },
                h('a', { className: 'mlg-btn primary', href: 'https://docs.qq.com/desktop', target: '_blank', rel: 'noopener noreferrer' }, '🌐 打开腾讯文档新建空白表格')),
              h('div', { style: { display: 'flex', gap: '8px', justifyContent: 'center', alignItems: 'center' } },
                h('input', { id: 'mlg-bind-url', className: 'mlg-finput', style: { maxWidth: '520px' }, placeholder: '粘贴腾讯文档链接 https://docs.qq.com/sheet/...' }),
                h('button', { type: 'button', className: 'mlg-btn primary', onClick: () => bindTencent((document.getElementById('mlg-bind-url') || {}).value) }, '绑定并打开'))));

      return h('div', { className: 'mlg-root' + (tencentUrl ? ' mlg-embed' : '') },
        h('style', null, CSS),
        h('input', { ref: fileRef, type: 'file', multiple: true, style: { display: 'none' }, onChange: onFilesPicked }),
        ledgerHead,
        !pid ? h('div', { className: 'mlg-card', style: { borderRadius: '12px' } }, h('div', { className: 'mlg-empty' }, '请先选择项目。'))
          : !ledgerReady ? h('div', { className: 'mlg-card', style: { borderRadius: '12px' } }, h('div', { className: 'mlg-empty' }, '正在读取台账…'))
            : ledgerBody,
        dialogCard, drawer);
    }
    return DesktopApp;
  }
});
