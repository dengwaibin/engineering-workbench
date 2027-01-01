window.__ModuleLoader__.load({
  id: '@local/project-docs',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const useState = React.useState, useEffect = React.useEffect, useCallback = React.useCallback, useRef = React.useRef, useMemo = React.useMemo;
    const DSH_DESKTOP = true;
    const APP_SLUG = 'project-docs';

    const __G = () => window.__coreScope || {};
    const hostGet = (...a) => __G().hostGet(...a);
    const hostPost = (...a) => __G().hostPost(...a);
    const useLocaleTick = (...a) => __G().useLocaleTick(...a);
    const isZh = (...a) => __G().isZh(...a);
    const langOf = (...a) => __G().langOf(...a);
    const localT = (...a) => __G().localT(...a);
    const makeT = (...a) => __G().makeT(...a);
    const getFmtSpec = (...a) => __G().getFmtSpec(...a);
    const loadPlanData = (...a) => __G().loadPlanData(...a);
    const getPlanLib = (...a) => __G().getPlanLib(...a);
    const getModuleRules = (...a) => __G().getModuleRules(...a);
    const getPlanRulesFull = (...a) => __G().getPlanRulesFull(...a);
    const refreshPlanLibraryData = (...a) => __G().refreshPlanLibraryData(...a);
    const buildMethodPrefix = (...a) => __G().buildMethodPrefix(...a);
    const METHOD_SCHEMES = __G().METHOD_SCHEMES;
    const DEFAULT_METHOD_SCHEME = __G().DEFAULT_METHOD_SCHEME;
    const METHOD_GROUPS = __G().METHOD_GROUPS;
    const METHOD_CHAPTERS = __G().METHOD_CHAPTERS;
    const DEFAULT_METHOD_CHAPTERS = __G().DEFAULT_METHOD_CHAPTERS;
    const LM_AUDIT_CATS = __G().LM_AUDIT_CATS;
    const LM_AUDIT_SCHEMES = __G().LM_AUDIT_SCHEMES;
    const LM_AUDIT_STATUS = __G().LM_AUDIT_STATUS;
    const _planDataState = __G()._planDataState;
    const PLAN_TEMPLATE_RULE_BINDING = __G().PLAN_TEMPLATE_RULE_BINDING;
    const PLAN_FMT_FALLBACK = __G().PLAN_FMT_FALLBACK;
    const PLAN_RULELIB_EMBED = __G().PLAN_RULELIB_EMBED;
    const PLAN_DATA_PIPELINE_EMBED = __G().PLAN_DATA_PIPELINE_EMBED;
    const PLAN_DATA_FALLBACK = __G().PLAN_DATA_FALLBACK;
    const MODULE_RULES = __G().MODULE_RULES;
    const DOC_FIELDS = __G().DOC_FIELDS;
    const DOC_STEPS = __G().DOC_STEPS;
    const API = __G().API;
    const Btn = __G().Btn;
    const Field = __G().Field;
    const SectionHead = __G().SectionHead;
    const CSS = __G().CSS;
    function DocPackPane(props) {
      const { lang, project } = props || {};
      const zh = lang !== 'en';
      const [step, setStep] = useState('new');
      const [packs, setPacks] = useState([]);
      const [coverage, setCoverage] = useState([]);
      const [state, setState] = useState(null);
      const [packDetail, setPackDetail] = useState(null);
      const [info, setInfo] = useState({ projectName: '', region: '广东', version: 'GD-2024' });
      const [search, setSearch] = useState('');
      const [catCode, setCatCode] = useState('');
      const [codes, setCodes] = useState([]);
      const [partName, setPartName] = useState('');
      const [process, setProcess] = useState('');
      const [rules, setRules] = useState(null);
      const [formId, setFormId] = useState('');
      const [cellEdits, setCellEdits] = useState({});
      const [ledger, setLedger] = useState([]);
      const [archive, setArchive] = useState(null);
      const [volume, setVolume] = useState(null);
      const [html, setHtml] = useState('');
      const [busy, setBusy] = useState(false);
      const [msg, setMsg] = useState('');
      const [err, setErr] = useState('');
      const [confirmBox, setConfirmBox] = useState(null);
      const [parity, setParity] = useState(null);
      const [ruleOutline, setRuleOutline] = useState(null);
      const [procText, setProcText] = useState('');
      const [wbsNode, setWbsNode] = useState('');
      const [wbsParent, setWbsParent] = useState('');
      const [archiveKind, setArchiveKind] = useState('building');
      const [catalogLevel, setCatalogLevel] = useState('project');
      const [catalogFields, setCatalogFields] = useState('');
      const [zyMenu, setZyMenu] = useState('new');
      const [zyFind, setZyFind] = useState('');
      const [zyInfoOpen, setZyInfoOpen] = useState(false);
      const [zyPreviewOpen, setZyPreviewOpen] = useState(false);
      const [zyFont, setZyFont] = useState('宋体');
      const [zySize, setZySize] = useState('10');
      const [zyGrid, setZyGrid] = useState(true);
      const [zyLocked, setZyLocked] = useState(false);
      const [zyToolMsg, setZyToolMsg] = useState('');
      const [zySpecialOpen, setZySpecialOpen] = useState(false);
      const [zyNavTrees, setZyNavTrees] = useState({});
      const [zyOpenGroups, setZyOpenGroups] = useState({});
      const [zyCase, setZyCase] = useState(null);
      const [zyCaseCode, setZyCaseCode] = useState('');
      const [zyHelpOpen, setZyHelpOpen] = useState(false);
      const [zySpecialData, setZySpecialData] = useState(null);
      const [zySpecialFull, setZySpecialFull] = useState(null);
      const curPack = (state && state.packId) || info.version || 'GD-2024';
      /* ===== [筑业云全功能面板复刻] 顶栏 / 菜单树 / 三行表格工具栏驱动 ===== */
      const zyBtn = (label, onClick, extra) => h('button', { type: 'button', className: 'ewb-zy-btn' + (extra ? ' ' + extra : ''), onClick }, label);
      const zyRbtn = (label, onClick, on) => h('button', { type: 'button', className: 'ewb-zy-rbtn' + (on ? ' is-on' : ''), onClick }, label);
      const goMenu = (k) => { setZyMenu(k); setStep(k === 'info' ? 'new' : k === 'open' ? 'new' : k); if (k === 'info') setZyInfoOpen(true); };
      const doQuickPrint = async () => {
        if (!state || !formId) { setMsg(zh ? '请先建表并选中表格' : 'Build/select a form first'); return; }
        await doExportPdf(formId); await doPreview(formId);
      };
      const runTool = async (label) => {
        setZyToolMsg(label); setMsg(zh ? '表格工具：' + label : 'Tool: ' + label);
        if (label === '复制' && selectedForm) {
          const txt = (selectedForm.cells || []).map((c) => (c.label || '') + '\t' + (c.value || '')).join('\n');
          try { await navigator.clipboard.writeText(txt); } catch (e) {}
        } else if (label === '汇总统计') {
          if (state) { const l = await op('ledger', { projectId: state.id }); setMsg(zh ? '台账汇总：已建 ' + l.length + ' 张表' : 'Ledger ' + l.length); }
        } else if (label === '生成最小抽样' || label === '生成检验批表' || label === '生成隐蔽表') {
          setCodes([label === '生成隐蔽表' ? 'GD-C2-4111' : 'GD-C3-5121']); setStep('template'); goMenu('template');
        } else if (label === '特殊字符') { setZySpecialOpen(true); if (!zySpecialData) { try { setZySpecialData(await op('specialChars', {})); } catch (e) {} } if (!zySpecialFull) { try { setZySpecialFull(await op('specialCharFull', {})); } catch (e) {} } }
        else if (label === '锁定/解锁') { setZyLocked((v) => !v); }
        else if (label === '网格线') { setZyGrid((v) => !v); }
      };
      const ZY_MENUS = [
        { k: 'new', g: '工程', label: '新建工程项目', icon: '＋' },
        { k: 'open', g: '工程', label: '打开工程', icon: '▣' },
        { k: 'info', g: '工程', label: '工程信息（六方责任主体）', icon: 'ⓘ' },
        { k: 'template', g: '资料编制', label: '模板库（国家/广东/广西）', icon: '▤' },
        { k: 'struct', g: '资料编制', label: '单位工程 / WBS 划分', icon: '☷' },
        { k: 'ledger', g: '资料编制', label: '台账与交圈自查', icon: '☰' },
        { k: 'catalog', g: '归档', label: '归档目录树与六级著录', icon: '▥' },
        { k: 'output', g: '输出', label: '打印预览 / 快速打印 / 导出', icon: '🖨' },
      ];
      const ZY_TOOLS = [
        ['复制', '粘贴', '智能填充', '原始记录', '参考数据', '特殊字符', '汇总统计'],
        ['生成最小抽样', '生成检验批表', '生成隐蔽表', '绘制图片', '字体', '字号', '加粗', '斜体', '下划线'],
        ['左对齐', '居中', '右对齐', '折行', '行高', '合并', '锁定/解锁', '表页', '网格线', '行列标'],
      ];

      const op = async (name, args) => {
        const r = await hostPost(API.docOp, Object.assign({ op: name }, { args: args || {} }));
        return r && r.data !== undefined ? r.data : r;
      };
      const refresh = async (pid) => {
        if (!pid) return;
        const [s, l, a] = await Promise.all([op('loadProject', { projectId: pid }), op('ledger', { projectId: pid }), op('archiveCheck', { projectId: pid })]);
        setState(s); setLedger(l); setArchive(a);
        setInfo((v) => Object.assign({}, v, s.projectFields));
        return s;
      };
      useEffect(() => {
        (async () => {
          try {
            const [p, c, saved] = await Promise.all([
              hostGet(API.docPacks), hostGet(API.docCoverage),
              window.localStorage.getItem('ewb_docpack_project_id') || ''
            ]);
            setPacks((p && p.data) || []); setCoverage((c && c.data) || []);
            if (saved) await refresh(saved);
            try { setRuleOutline(await op('rulesOutline', {})); } catch (e) {}
            try { setZyNavTrees(await op('navTrees', {})); } catch (e) {}
          } catch (e) { setErr(String((e && e.message) || e)); }
        })();
      }, []);
      useEffect(() => {
        (async () => {
          try { const r = await hostGet(API.docPacks, {}); setPacks(r.data || []); } catch (e) {}
        })();
      }, []);
      const loadPack = async (pid) => {
        try {
          const d = await op('pack', { packId: pid });
          setPackDetail(d); setCatCode(''); setCodes([]); setSearch('');
        } catch (e) { setErr(String((e && e.message) || e)); }
      };
      useEffect(() => { loadPack(curPack); }, [curPack]);

      const loadParity = async (pid) => {
        if (!pid) return;
        try {
          const [lf, wt, dir] = await Promise.all([
            op('ledgerFull', { projectId: pid }), op('wbsTree', { projectId: pid }),
            op('docDirectory', { projectId: pid })
          ]);
          setParity({ ledgerFull: lf, wbsTree: wt, docDirectory: dir });
        } catch (e) { setErr(String((e && e.message) || e)); }
      };
      useEffect(() => { if (state && state.id) loadParity(state.id); }, [state && state.id]);

      const doNew = async () => {
        setBusy(true); setErr(''); setMsg('');
        try {
          const s = await op('newProject', { projectFields: info });
          setState(s); window.localStorage.setItem('ewb_docpack_project_id', s.id);
          await refresh(s.id); await loadPack(s.packId);
          setStep('struct'); setMsg(zh ? '工程已建立，模板体系已锁定：' + s.packId : 'Project created: ' + s.packId);
        } catch (e) { setErr(String((e && e.message) || e)); }
        setBusy(false);
      };
      const doSwitchRegion = async (version) => {
        if (!state) { setInfo((v) => Object.assign({}, v, { version: version, region: version.indexOf('GX') === 0 ? '广西' : '广东' })); return; }
        setConfirmBox({ title: zh ? '切换地区/模板包' : 'Switch region',
          text: zh ? '切换后已建表格按新地区口径处理，广东/广西编号不得混用。确认切换？' : 'Confirm region switch?',
          run: async () => {
            const s = await op('switchRegion', { projectId: state.id, version: version, confirm: true });
            await refresh(s.id); await loadPack(s.packId); setMsg(zh ? '已切换并锁定：' + s.packId : s.packId);
          }});
      };
      const doReplaceInfo = async () => {
        if (!state) return;
        setConfirmBox({ title: zh ? '批量替换表头' : 'Replace headers',
          text: zh ? '将工程基本信息批量替换到全部已建表格表头，确认？' : 'Replace all built form headers?',
          run: async () => {
            await op('replaceProjectFields', { projectId: state.id, patch: info, confirm: true });
            await refresh(state.id); setMsg(zh ? '已批量替换全部表格表头' : 'Headers replaced');
          }});
      };
      const addPart = async () => {
        if (!state || !partName.trim()) return;
        await op('addPart', { projectId: state.id, part: { name: partName.trim(), process: process.trim() } });
        await refresh(state.id); setPartName(''); setMsg(zh ? '部位已加入部位库' : 'Part added');
      };
      const loadRules = async () => {
        if (!state) return;
        try { setRules(await op('buildRules', { projectId: state.id })); } catch (e) { setErr(String((e && e.message) || e)); }
      };
      const doBuild = async () => {
        if (!state || !codes.length) return;
        setBusy(true); setErr('');
        try {
          const r = await op('buildForms', { projectId: state.id, codes: codes, part: { name: partName.trim() }, process: process.trim(), link: true });
          await refresh(state.id);
          if (r.created && r.created.length) setFormId(r.created[0].id);
          setMsg(zh ? '已关联新建 ' + r.created.length + ' 张表（检验批/隐蔽/施工记录/报验/材料/交底）' : 'Built ' + r.created.length + ' forms');
        } catch (e) { setErr(String((e && e.message) || e)); }
        setBusy(false);
      };
      const saveCell = async (c, value) => {
        if (!state || !formId) return;
        const v = value !== undefined ? value : (cellEdits[c.id] !== undefined ? cellEdits[c.id] : c.value);
        await op('updateCell', { projectId: state.id, formId: formId, cellId: c.id, value: v, evidence: 'user' });
        await refresh(state.id);
        setCellEdits((m) => { const n = Object.assign({}, m); delete n[c.id]; return n; });
      };
      const openCase = async (code) => {
        setZyCaseCode(code);
        try { setZyCase(await op('formExample', { packId: curPack, code: code })); } catch (e) { setErr(String((e && e.message) || e)); }
      };
      const doPreview = async (fid) => {
        if (!state) return;
        const r = await op('renderHtml', { projectId: state.id, formId: fid });
        setHtml(r.html || ''); setZyPreviewOpen(true);
      };
      const doWrite = async (rel, base64, text, overwrite) => {
        const body = { path: rel, base64: base64, content: text, overwrite: !!overwrite };
        const r = await hostPost(API.docWrite, body);
        return r && r.data ? r.data : r;
      };
      const doExportExcel = async () => {
        if (!state) return;
        const r = await op('exportExcel', { projectId: state.id });
        const rel = 'doc-output/' + state.packId + '-' + (info.projectName || '工程') + '-资料台账.xlsx';
        try {
          const w = await doWrite(rel, r.base64, '', false);
          setMsg(zh ? 'Excel 已写入：' + w.path + '（' + w.bytes + ' 字节）' : 'Excel: ' + w.path);
        } catch (e) {
          if (String(e.message || e).indexOf('已存在') >= 0) {
            setConfirmBox({ title: zh ? '文件已存在' : 'Exists', text: zh ? '覆盖 ' + rel + '？' : 'Overwrite ' + rel + '?',
              run: async () => { const w = await doWrite(rel, r.base64, '', true); setMsg(zh ? 'Excel 已覆盖：' + w.path : w.path); } });
          } else setErr(String((e && e.message) || e));
        }
      };
      const doExportPdf = async (fid) => {
        if (!state || !fid) return;
        const f = (state.forms || []).find((x) => x.id === fid);
        try {
          const r = await op('exportPdf', { projectId: state.id, formId: fid });
          const rel = 'doc-output/' + state.packId + '-' + (f ? f.formCode : 'form') + '-' + (info.projectName || '工程') + '.pdf';
          try {
            const w = await doWrite(rel, r.base64, '', false);
            setMsg(zh ? 'PDF 已写入：' + w.path + '（' + w.bytes + ' 字节）' : 'PDF: ' + w.path);
          } catch (e) {
            if (String(e.message || e).indexOf('已存在') >= 0) {
              setConfirmBox({ title: zh ? '文件已存在' : 'Exists', text: zh ? '覆盖 ' + rel + '？' : 'Overwrite ' + rel + '?',
                run: async () => { const w = await doWrite(rel, r.base64, '', true); setMsg(zh ? '已覆盖：' + w.path : w.path); } });
            } else setErr(String((e && e.message) || e));
          }
        } catch (e) {
          const m = String((e && e.message) || e);
          if (m.indexOf('不支持的操作') >= 0 || m.indexOf('HTTP 500') >= 0) {
            const r = await op('renderHtml', { projectId: state.id, formId: fid });
            const rel = 'doc-output/' + state.packId + '-' + (f ? f.formCode : 'form') + '-' + (info.projectName || '工程') + '.html';
            try {
              const w = await doWrite(rel, '', r.html, false);
              setMsg(zh ? '可打印表式已写入：' + w.path + '（浏览器打开后 Ctrl+P 打印或另存 PDF）' : 'Printable HTML: ' + w.path);
              setHtml(r.html);
            } catch (e2) {
              if (String(e2.message || e2).indexOf('已存在') >= 0) {
                setConfirmBox({ title: zh ? '文件已存在' : 'Exists', text: zh ? '覆盖 ' + rel + '？' : 'Overwrite ' + rel + '?',
                  run: async () => { const w = await doWrite(rel, '', r.html, true); setMsg(zh ? '已覆盖：' + w.path : w.path); setHtml(r.html); } });
              } else setErr(String((e2 && e2.message) || e2));
            }
          } else setErr(m);
        }
      };
      const doExportDocx = async (fid) => {
        if (!state || !fid) return;
        const f = (state.forms || []).find((x) => x.id === fid);
        try {
          const r = await op('exportDocx', { projectId: state.id, formId: fid });
          const rel = 'doc-output/' + state.packId + '-' + (f ? f.formCode : 'form') + '-' + (info.projectName || '工程') + '.docx';
          try {
            const w = await doWrite(rel, r.base64, '', false);
            setMsg(zh ? 'Word 已写入：' + w.path + '（' + w.bytes + ' 字节）' : 'Word: ' + w.path);
          } catch (e) {
            if (String(e.message || e).indexOf('已存在') >= 0) {
              setConfirmBox({ title: zh ? '文件已存在' : 'Exists', text: zh ? '覆盖 ' + rel + '？' : 'Overwrite ' + rel + '?',
                run: async () => { const w = await doWrite(rel, r.base64, '', true); setMsg(zh ? '已覆盖：' + w.path : w.path); } });
            } else setErr(String((e && e.message) || e));
          }
        } catch (e) {
          const m = String((e && e.message) || e);
          if (m.indexOf('不支持的操作') >= 0 || m.indexOf('HTTP 500') >= 0) {
            setMsg(zh ? '宿主后端未刷新：exportDocx 需重启 DSH 使新白名单生效。' : 'Restart DSH to enable exportDocx');
          } else setErr(m);
        }
      };
      const doArchiveVolume = async () => {
        if (!state) return;
        const v = await op('archiveVolume', { projectId: state.id });
        setVolume(v);
        const rel = 'doc-output/' + state.packId + '-' + (info.projectName || '工程') + '-案卷目录.json';
        try { const w = await doWrite(rel, '', JSON.stringify(v, null, 2), false); setMsg(zh ? '案卷目录已写入：' + w.path : w.path); }
        catch (e) {
          if (String(e.message || e).indexOf('已存在') >= 0) {
            setConfirmBox({ title: zh ? '文件已存在' : 'Exists', text: zh ? '覆盖 ' + rel + '？' : 'Overwrite ' + rel + '?',
              run: async () => { const w = await doWrite(rel, '', JSON.stringify(v, null, 2), true); setMsg(zh ? '已覆盖：' + w.path : w.path); } });
          } else setErr(String((e && e.message) || e));
        }
      };
      const pack = packs.find((p) => p.packId === curPack) || packs[0] || {};
      const allForms = (packDetail && packDetail.forms) || {};
      const navGroup = zyOpenGroups[curPack] || '';
      const formList = Object.keys(allForms).map((k) => allForms[k]).filter((f) => {
        if (navGroup && (f.category || '').indexOf(navGroup) < 0 && f.name.indexOf(navGroup) < 0) return false;
        const q = search.trim().toLowerCase();
        if (catCode && (f.category || '').indexOf(catCode) !== 0 && f.category !== catCode) return false;
        if (q && (String(f.formCode) + f.name + (f.officialCode || '')).toLowerCase().indexOf(q) < 0) return false;
        return true;
      });
      const selectedForm = (state && state.forms || []).find((f) => f.id === formId) || null;
      const fld = (k, label) => h('label', { className: 'ewb-dp-field' },
        h('span', null, label),
        h('input', { value: info[k] || '', disabled: !!state && step !== 'new' && k === 'version',
          onChange: (e) => setInfo((v) => Object.assign({}, v, { [k]: e.target.value })) }));
      const panel = (title, ...children) => h('div', { className: 'ewb-dp-card' },
        h('div', { className: 'ewb-dp-card-h' }, title), h('div', { className: 'ewb-dp-card-b' }, children.flat(Infinity)));

      const dpBody = h('div', { className: 'ewb-dp-inner' },
        h('div', { className: 'ewb-pa-head' },
          h('h3', null, zh ? '资料编制 · 官方模板库与编制闭环' : 'Documents · Official template packs'),
          h('p', { className: 'ewb-pa-sub' }, zh
            ? '新建工程一次填写基本信息 → 锁定广东/广西模板体系 → 按模板/工序联建 → 表格式编制 → 直接打印 / 导出 PDF / Excel / 组卷。表式逐条重建自官方公开标准，不复制筑业私有程序与数据库。'
            : 'Official public-standard forms, rebuilt table by table.')),
        h('div', { className: 'ewb-dp-steps' }, DOC_STEPS.map(([k, label]) =>
          h('button', { key: k, type: 'button', className: 'ewb-dp-step' + (step === k ? ' is-on' : ''), onClick: () => setStep(k) }, label))),
        err ? h('div', { className: 'ewb-pa-err' }, err) : null,
        msg ? h('div', { className: 'ewb-fmt-hit' }, msg) : null,
        confirmBox ? h('div', { className: 'ewb-dp-confirm' },
          h('b', null, confirmBox.title), h('span', null, confirmBox.text),
          h('button', { type: 'button', className: 'ewb-pa-run', onClick: async () => { const fn = confirmBox.run; setConfirmBox(null); try { await fn(); } catch (e) { setErr(String((e && e.message) || e)); } } }, zh ? '确认' : 'Confirm'),
          h('button', { type: 'button', onClick: () => setConfirmBox(null) }, zh ? '取消' : 'Cancel')) : null,

        step === 'new' ? h('div', { className: 'ewb-dp-grid' },
          panel(zh ? '① 工程基本信息（一次填写，全表通用）' : 'Project info',
            h('div', { className: 'ewb-dp-form' }, DOC_FIELDS.map(([k, label]) => fld(k, label)))),
          panel(zh ? '② 选择地区模板包（锁定表式体系）' : 'Region pack', [
            h('div', { className: 'ewb-dp-packs' }, packs.map((p) =>
              h('button', { key: p.packId, type: 'button',
                className: 'ewb-mc-card' + (info.version === p.packId ? ' is-on' : ''),
                onClick: () => doSwitchRegion(p.packId) },
                h('b', null, p.packId + ' · ' + p.region),
                h('span', null, p.standard),
                h('span', { className: 'ewb-mc-rulemeta' }, (zh ? '表式 ' : '') + p.formCount + (zh ? ' 张 · ' : ' · ') + p.status),
                h('span', { className: 'ewb-mc-rulemeta' }, p.effective || '')))),
            h('div', { className: 'ewb-dp-actions' },
              h('button', { type: 'button', className: 'ewb-pa-run', disabled: busy, onClick: doNew }, busy ? (zh ? '建立中…' : 'Creating…') : (zh ? '新建工程并锁定模板' : 'Create project')),
              state ? h('button', { type: 'button', onClick: doReplaceInfo }, zh ? '批量替换全部已填表头' : 'Replace all headers') : null),
            h('div', { className: 'ewb-dp-note' }, zh ? '与方案编制/方案审核共用工程概况；修改信息后点「批量替换」同步所有表格表头。' : '')
          ]),
          panel(zh ? '模板覆盖核对表（官方目录 100% 对应）' : 'Coverage',
            h('table', { className: 'ewb-dp-table' },
              h('thead', null, h('tr', null, ['地区', '官方标准/版本', '官方目录表数', '已建模板数', '无表式', '覆盖率'].map((x) => h('th', { key: x }, x)))),
              h('tbody', null, coverage.map((c) => h('tr', { key: c.packId },
                h('td', null, c.region), h('td', null, c.standard), h('td', null, c.officialCount),
                h('td', null, c.builtCount), h('td', null, c.noFormCount), h('td', null, c.coverage))))))) : null,

        step === 'struct' ? h('div', { className: 'ewb-dp-grid' },
          panel(zh ? '单位工程 → 分部 → 子分部 → 分项 → 检验批 划分（WBS）' : 'Structure', [
            h('p', { className: 'ewb-pa-sub' }, state
              ? (zh ? '当前锁定：' + state.packId + '（' + state.region + '）· 已建部位 ' + (state.parts || []).length + ' 个 · 已建表 ' + (state.forms || []).length + ' 张' : '')
              : (zh ? '请先在「① 新建工程」建立工程并锁定地区模板包' : 'Create a project first')),
            h('div', { className: 'ewb-dp-actions' },
              h('input', { value: partName, placeholder: zh ? '部位/检验批，如：首层柱、二层梁板' : 'Part', onChange: (e) => setPartName(e.target.value) }),
              h('input', { value: process, placeholder: zh ? '工序，如：钢筋隐蔽、模板安装' : 'Process', onChange: (e) => setProcess(e.target.value) }),
              h('button', { type: 'button', className: 'ewb-pa-run', disabled: !state, onClick: addPart }, zh ? '加入部位库' : 'Add part'),
              h('button', { type: 'button', disabled: !state, onClick: loadRules }, zh ? '查看本地区联建规则' : 'Build rules')),
            (state && state.parts || []).length ? h('ul', { className: 'ewb-dp-list' }, state.parts.map((p, i) =>
              h('li', { key: p.id || i }, p.name + (p.process ? ' · ' + p.process : '')))) : null,
            rules ? h('details', { className: 'ewb-pa-report' }, h('summary', null, zh ? '联建规则（本地区官方表式关键词匹配）' : 'Build rules'),
              h('pre', null, JSON.stringify(rules, null, 2))) : null,
            h('div', { className: 'ewb-dp-note' }, zh ? '部位库与流水段用于按工序一键联建整套表；Excel 导入待接入部位批次文件。' : '')
          ]),
          panel(zh ? '工序联想应出表（先划分再建表）' : 'Process → forms',
            h('div', { className: 'ewb-dp-actions' },
              h('input', { value: procText, placeholder: zh ? '输入工序，如：钢筋隐蔽 / 土方回填 / 混凝土浇筑' : 'Process', onChange: (e) => setProcText(e.target.value) }),
              h('button', { type: 'button', disabled: !state || !procText.trim(), onClick: async () => {
                try { const r = await op('processForms', { projectId: state.id, process: procText, segment: partName });
                  setMsg(zh ? '工序「' + procText + '」联想 ' + r.forms.length + ' 张官方表式' : 'Matched ' + r.forms.length);
                  setCodes(r.matchedCodes.slice(0, 1)); setStep('template');
                } catch (e) { setErr(String((e && e.message) || e)); }
              } }, zh ? '联想并去建表' : 'Suggest')),
            parity && parity.wbsTree && parity.wbsTree.count ? h('div', { className: 'ewb-dp-note' }, zh ? 'WBS 节点：' + parity.wbsTree.count + ' 个' : '') : null,
            h('div', { className: 'ewb-dp-actions' },
              h('input', { value: wbsNode, placeholder: zh ? 'WBS 节点名称，如：地基与基础分部' : 'WBS node', onChange: (e) => setWbsNode(e.target.value) }),
              h('input', { value: wbsParent, placeholder: zh ? '父节点（留空为根）' : 'Parent', onChange: (e) => setWbsParent(e.target.value) }),
              h('button', { type: 'button', disabled: !state || !wbsNode.trim(), onClick: async () => {
                await op('wbsAdd', { projectId: state.id, node: { name: wbsNode, parent: wbsParent } });
                setWbsNode(''); await loadParity(state.id); setMsg(zh ? 'WBS 节点已加入' : 'WBS added');
              } }, zh ? '加入 WBS' : 'Add WBS')),
            parity && parity.wbsTree ? h('pre', { className: 'ewb-dp-pre' }, JSON.stringify(parity.wbsTree.flat, null, 2)) : null)
          ) : null,

        step === 'template' ? h('div', { className: 'ewb-dp-grid' },
          panel(zh ? '③ 模板库目录（按编号/名称/专业筛选，勾选建表）' : 'Template catalog', [
            h('div', { className: 'ewb-dp-actions' },
              h('input', { value: search, placeholder: zh ? '搜索表号/表名称，如 GD-C3、检验批、隐蔽' : 'Search forms', onChange: (e) => setSearch(e.target.value) }),
              h('select', { value: catCode, onChange: (e) => setCatCode(e.target.value) },
                h('option', { value: '' }, zh ? '全部分类' : 'All categories'),
                (packDetail && packDetail.categories || []).map((c) => h('option', { key: c.code + c.name, value: c.code }, c.name + ' (' + c.count + ')'))),
              h('button', { type: 'button', disabled: !state || !codes.length, onClick: doBuild }, zh ? '一键联建所选（' + codes.length + '）' : 'Build selected')),
            h('div', { className: 'ewb-dp-formlist' }, formList.slice(0, 120).map((f) =>
              h('label', { key: f.formCode, className: 'ewb-dp-formrow' },
                h('input', { type: 'checkbox', checked: codes.indexOf(f.formCode) >= 0,
                  onChange: (e) => setCodes((v) => e.target.checked ? v.concat([f.formCode]) : v.filter((x) => x !== f.formCode)) }),
                h('span', { className: 'ewb-dp-code' }, f.formCode),
                h('span', null, f.name),
                h('span', { className: 'ewb-mc-rulemeta' }, f.category || '')))),
            formList.length > 120 ? h('div', { className: 'ewb-dp-note' }, zh ? '共 ' + formList.length + ' 张，仅显示前 120 张；缩小筛选范围可定位其余表式。' : '') : null,
            formList.length === 0 ? h('div', { className: 'ewb-dp-note' }, zh ? '没有匹配的表式，请调整筛选条件。' : 'No matching forms') : null
          ]),
          panel(zh ? '所见即所得表格式编辑器' : 'Form editor',
            state ? h('div', { className: 'ewb-dp-edit' },
              h('div', { className: 'ewb-dp-actions' },
                h('select', { value: formId, onChange: (e) => { setFormId(e.target.value); doPreview(e.target.value); const sf = (state.forms || []).find((x) => x.id === e.target.value); if (sf) openCase(sf.formCode); } },
                  h('option', { value: '' }, zh ? '选择已建表格' : 'Select form'),
                  (state.forms || []).map((f) => h('option', { key: f.id, value: f.id }, f.formCode + ' · ' + f.name + ((f.part || {}).name ? ' · ' + f.part.name : ''))))),
              selectedForm ? h('div', { className: 'ewb-dp-tablewrap' },
                (selectedForm.cells || []).filter((c) => c.type !== 'meta').map((c) => {
                  if (c.type === 'table') {
                    return h('div', { key: c.id, className: 'ewb-dp-subtable' },
                      h('div', { className: 'ewb-dp-subtitle' }, c.label),
                      h('table', { className: 'ewb-dp-table' },
                        h('thead', null, h('tr', null, (c.headers || []).map((x, i) => h('th', { key: i }, x)))),
                        h('tbody', null, (c.rows || []).map((r, ri) => h('tr', { key: ri },
                          (c.headers || ['项目', '填写值', '检查结果']).map((hd, hi) => {
                            const field = hi === 0 ? 'name' :
                              (hd.indexOf('规范') >= 0 ? 'spec' :
                               hd.indexOf('抽样') >= 0 ? 'sample' :
                               hd.indexOf('记录') >= 0 ? 'record' :
                               hd.indexOf('结果') >= 0 ? 'result' :
                               hd.indexOf('值') >= 0 ? 'value' : 'name');
                            const key = c.id + '.' + ri + '.' + field;
                            const val = r[field] !== undefined && r[field] !== null ? String(r[field]) : '';
                            return h('td', { key: key },
                              h('input', {
                                style: { width: '100%', minWidth: '68px' },
                                value: cellEdits[key] !== undefined ? cellEdits[key] : val,
                                placeholder: field === 'result' ? '合格/不合格' : '',
                                onChange: (e) => setCellEdits((m) => Object.assign({}, m, { [key]: e.target.value })),
                              }),
                              h('button', { type: 'button', className: 'ewb-dp-mini', onClick: () => saveCell({ id: key }) }, zh ? '存' : 'Save'));
                          }))))));
                  }
                  if (c.type === 'paragraph' || c.type === 'note') {
                    return h('div', { key: c.id, className: 'ewb-dp-note' }, c.value);
                  }
                  return h('table', { key: c.id, className: 'ewb-dp-table' },
                    h('tbody', null, h('tr', null,
                      h('th', { style: { width: '38%' } }, c.label + (c.type === 'signature' ? '（签字）' : '')),
                      h('td', null, c.type === 'select'
                        ? h('select', { value: cellEdits[c.id] !== undefined ? cellEdits[c.id] : c.value,
                            onChange: (e) => setCellEdits((m) => Object.assign({}, m, { [c.id]: e.target.value })) },
                            (c.options || ['合格', '不合格', '待补充']).map((o) => h('option', { key: o, value: o }, o)))
                        : h('input', { value: cellEdits[c.id] !== undefined ? cellEdits[c.id] : (c.value || ''),
                            onChange: (e) => setCellEdits((m) => Object.assign({}, m, { [c.id]: e.target.value })) })),
                      h('td', { className: 'ewb-dp-ev' }, (c.evidenceId || '').replace(/^projectField:/, '')),
                      h('td', null, h('button', { type: 'button', onClick: () => saveCell(c) }, zh ? '保存' : 'Save')))));
                }))
                : h('p', { className: 'ewb-pa-sub' }, zh ? '先在左侧勾选官方模板并一键联建，再点规则建表；初始值为空的字段标「待补充」，需按证据填写，不编造。' : '')) : null)) : null,

        step === 'ledger' ? h('div', { className: 'ewb-dp-grid' },
          panel(zh ? '④ 已出/未出/待签/退回台账 · 交圈自查' : 'Ledger & archive check', [
            archive ? h('div', { className: 'ewb-dp-verdict ' + (archive.ok ? 'ok' : 'warn') },
              zh ? ('归档自查：' + (archive.ok ? '通过' : '存在 ' + archive.issues.length + ' 项缺口') + ' · 已建表 ' + archive.formCount + ' 张')
                : ('Archive check: ' + (archive.ok ? 'pass' : archive.issues.length + ' gaps'))) : null,
            parity && parity.ledgerFull ? h('div', { className: 'ewb-dp-note' },
              zh ? ('台账统计：' + Object.keys(parity.ledgerFull.counts).map((k) => k + ' ' + parity.ledgerFull.counts[k]).join(' · ') +
                  (parity.ledgerFull.timeline.issues.length ? ' · 时间交圈异常 ' + parity.ledgerFull.timeline.issues.length + ' 项' : ' · 时间交圈正常')) : '') : null,
            h('table', { className: 'ewb-dp-table' },
              h('thead', null, h('tr', null, ['表号', '表名称', '部位', '状态', '验收结论', '缺口'].map((x) => h('th', { key: x }, x)))),
              h('tbody', null, ledger.map((r) => h('tr', { key: r.formId },
                h('td', null, r.formCode), h('td', null, r.name), h('td', null, r.part),
                h('td', null, r.status), h('td', null, r.result),
                h('td', null, (r.gaps || []).slice(0, 4).join('、')))))),
            h('div', { className: 'ewb-dp-actions' },
              h('button', { type: 'button', onClick: async () => { if (state) setArchive(await op('archiveCheck', { projectId: state.id })); } }, zh ? '重新归档自查' : 'Recheck'),
              h('button', { type: 'button', onClick: doArchiveVolume, disabled: !state }, zh ? '生成案卷封面/卷内目录/备考表' : 'Volume'),
              h('button', { type: 'button', disabled: !state, onClick: async () => { if (state) await loadParity(state.id); } }, zh ? '刷新台账与交圈' : 'Refresh'))]),
          volume ? panel(zh ? '案卷目录预览（GB/T 50328-2019）' : 'Volume',
            h('pre', { className: 'ewb-dp-pre' }, JSON.stringify(volume, null, 2))) : null) : null,

        step === 'catalog' ? h('div', { className: 'ewb-dp-grid' },
          panel(zh ? '⑤ 资料目录 / 归档目录树 / 六级著录' : 'Directory & Catalog', [
            h('div', { className: 'ewb-dp-actions' },
              h('select', { value: archiveKind, onChange: (e) => setArchiveKind(e.target.value) },
                h('option', { value: 'building' }, zh ? '建筑归档目录（548 节点）' : 'Building archive'),
                h('option', { value: 'municipal' }, zh ? '市政归档目录（480 节点）' : 'Municipal archive')),
              h('button', { type: 'button', onClick: async () => {
                try { const r = await op('archiveTree', { kind: archiveKind }); setArchive({ tree: r, kind: archiveKind }); }
                catch (e) { setErr(String((e && e.message) || e)); }
              } }, zh ? '加载官方归档目录树' : 'Load archive tree'),
              h('button', { type: 'button', onClick: async () => {
                try { const r = await op('trackingTree', {}); setRules({ tracking: r }); }
                catch (e) { setErr(String((e && e.message) || e)); }
              } }, zh ? '报验程序跟踪树（289 节点）' : 'Tracking tree')),
            ruleOutline && ruleOutline.archive ? h('div', { className: 'ewb-dp-note' },
              zh ? ('本机明文归档规则：建筑 ' + ruleOutline.archive.building.count + ' 节点 / 必归 ' + ruleOutline.archive.building.requiredCount +
                  '；市政 ' + ruleOutline.archive.municipal.count + ' 节点 / 必归 ' + ruleOutline.archive.municipal.requiredCount +
                  '；接收树 ' + ruleOutline.receiveCount + ' 行；报验跟踪 ' + ruleOutline.trackingCount + ' 节点。') : '') : null,
            archive && archive.tree ? h('pre', { className: 'ewb-dp-pre' }, JSON.stringify(archive.tree.roots, null, 2).slice(0, 4000)) : null,
            parity && parity.docDirectory ? h('details', { className: 'ewb-pa-report' },
              h('summary', null, zh ? '已建资料目录（' + parity.docDirectory.count + ' 项）' : 'Document directory'),
              h('pre', { className: 'ewb-dp-pre' }, JSON.stringify(parity.docDirectory.rows, null, 2))) : null,
            h('div', { className: 'ewb-dp-actions' },
              h('select', { value: catalogLevel, onChange: (e) => setCatalogLevel(e.target.value) },
                (ruleOutline && ruleOutline.catalogLevels || ['project', 'landPlanning', 'projectPlanning', 'unit', 'volume', 'file']).map((x) => h('option', { key: x, value: x }, x))),
              h('input', { value: catalogFields, placeholder: zh ? '著录字段 JSON，如 {"工程名称":"XX"}' : 'Catalog fields JSON', onChange: (e) => setCatalogFields(e.target.value) }),
              h('button', { type: 'button', disabled: !state || !catalogFields.trim(), onClick: async () => {
                try {
                  const f = JSON.parse(catalogFields);
                  await op('catalogSet', { projectId: state.id, level: catalogLevel, fields: f });
                  setMsg(zh ? '著录已保存：' + catalogLevel : 'Catalog saved'); setCatalogFields('');
                } catch (e) { setErr(String((e && e.message) || e)); }
              } }, zh ? '保存著录' : 'Save catalog'))
          ])) : null,

        step === 'output' ? h('div', { className: 'ewb-dp-grid' },
          panel(zh ? '⑥ 直接打印 / 导出 PDF / Word / Excel' : 'Print & export',
            h('p', { className: 'ewb-pa-sub' }, zh
              ? '打印预览所见即所得；PDF 由本机 PyMuPDF 直接生成，Word 经 python-docx（VN3410 强制套 HAECO 母版）；写入前弹窗确认新建/覆盖，成功后定位到 doc-output/。'
              : 'WYSIWYG print preview; write to doc-output/ with overwrite confirmation.'),
            h('div', { className: 'ewb-dp-actions' },
              zyBtn(zh ? '导出 Excel（台账 + 全部表）' : 'Export Excel', doExportExcel, !state ? '' : 'ewb-pa-run'),
              zyBtn(zh ? '导出当前表 PDF' : 'Export PDF', () => formId && doExportPdf(formId)),
              zyBtn(zh ? '导出当前表 Word' : 'Export Word', () => formId && doExportDocx(formId)),
              zyBtn(zh ? '打印预览（表格式）' : 'Preview', async () => { if (formId) await doPreview(formId); })),
            html ? h('div', { className: 'ewb-dp-preview' },
              h('div', { className: 'ewb-dp-actions' }, zyBtn(zh ? '关闭预览' : 'Close', () => setHtml(''))),
              h('iframe', { title: zh ? '打印预览' : 'Print preview', srcDoc: html, className: 'ewb-dp-iframe' })) : null)) : null
      );
      /* ===== [筑业云原生级 UI 复刻] 紫蓝标题栏 / 菜单 / 两级 Ribbon / 双表对照 / 竖排抽屉 ===== */
      const [zyLeftW, setZyLeftW] = useState(390);
      const [zySplit, setZySplit] = useState(50);
      const [zyView, setZyView] = useState('project');
      const [zyMode, setZyMode] = useState('dual');
      const [zyExampleOpen, setZyExampleOpen] = useState(true);
      const [zyDrawer, setZyDrawer] = useState('');
      const [zyMenuOpen, setZyMenuOpen] = useState('');
      const [zyCellSel, setZyCellSel] = useState('');
      const [zyAiOpen, setZyAiOpen] = useState(false);
      const [zyZoom, setZyZoom] = useState(100);
      const [zySavedAt, setZySavedAt] = useState('');
      const [zyRefLog, setZyRefLog] = useState([]);
      const [zyNote, setZyNote] = useState('');
      const leftPaneRef = useRef(null);
      const rightPaneRef = useRef(null);
      const syncLockRef = useRef(false);
      const zySvg = (shape, color) => h('svg', { className: 'ewb-zy-svg', viewBox: '0 0 24 24', 'aria-hidden': 'true' },
        shape === 'folder' ? h('path', { d: 'M2 5h8l2 2h10v13H2z', fill: color })
        : shape === 'doc' ? h('path', { d: 'M5 2h10l4 4v16H5z', fill: color })
        : shape === 'save' ? h('path', { d: 'M3 3h15l3 3v15H3z M7 3v7h9V3 M7 15h10v6H7z', fill: color })
        : shape === 'print' ? h('path', { d: 'M6 3h12v5H6z M3 9h18v8h-4v4H7v-4H3z', fill: color })
        : shape === 'search' ? h('path', { d: 'M10 3a7 7 0 1 0 4.6 12.3L21 22l-2 2-6.4-6.4A7 7 0 0 1 10 3z', fill: color })
        : shape === 'table' ? h('path', { d: 'M2 3h20v18H2z M2 9h20 M2 15h20 M9 3v18 M16 3v18', stroke: color, strokeWidth: '1.8', fill: '#fff' })
        : shape === 'chat' ? h('path', { d: 'M3 4h18v13H9l-5 4v-4H3z', fill: color })
        : shape === 'chart' ? h('path', { d: 'M3 20V4h3v13h15v3z M9 16v-5h3v5z M14 16V8h3v8z', fill: color })
        : shape === 'check' ? h('path', { d: 'M3 12l6 6L21 5l-2.5-2.5L9 13.9 5.5 10.4z', fill: color })
        : shape === 'grid' ? h('path', { d: 'M2 2h20v20H2z M2 8h20 M2 14h20 M8 2v20 M16 2v20', stroke: color, strokeWidth: '1.6', fill: 'none' })
        : shape === 'exit' ? h('path', { d: 'M10 3H3v18h7v-3H6V6h4z M13 7l6 5-6 5v-3H8v-4h5z', fill: color })
        : h('circle', { cx: 12, cy: 12, r: 9, fill: color }));
      const ZY_R1 = [
        ['打开工程','folder','#2D7DD2'],['保存工程','save','#2D7DD2'],['工程信息','doc','#3E8EDE'],['工程协同','chat','#6A61E8'],
        ['回收站','grid','#8A97A8'],['部位建表','table','#36A36B'],['流水视图','chart','#5B8DB8'],['工序建表','table','#36A36B'],
        ['分部分项▾','folder','#E19B2C'],['查找表格','search','#E19B2C'],['替换','grid','#E19B2C'],['导出表格','doc','#36A36B'],
        ['打印预览','print','#2D7DD2'],['快速打印','print','#C94F4F'],['附件管理','folder','#C98A3C'],['生成目录','doc','#D96C3C'],
        ['表格台账','table','#3E8EDE'],['试验台账','table','#5B8DB8'],['AI服务','chat','#6A61E8'],['在线服务','chat','#36A36B'],
        ['退出工程','exit','#C94F4F']
      ];
      const ZY_MENUS_NATIVE = [
        ['工程', [['新建工程', true, () => { setZyMode('steps'); setStep('new'); }], ['打开/恢复工程', true, () => { setZyMode('steps'); setStep('new'); }], ['工程信息（六方责任主体）', true, () => setZyInfoOpen(true)], ['退出工程', true, () => { setZyNote('工程数据保留在本地，已返回新建工程视图'); setZyMode('steps'); setStep('new'); }]]],
        ['工序', [['部位建表', true, () => { setZyMode('steps'); setStep('struct'); }], ['流水视图', true, () => { setZyMode('steps'); setStep('struct'); }], ['工序建表（检验批）', true, () => { runTool('生成检验批表'); setZyMode('dual'); }], ['生成隐蔽表', true, () => { runTool('生成隐蔽表'); setZyMode('dual'); }]]],
        ['云功能', [['工程协同', false, null], ['在线服务', false, null], ['云同步', false, null]]],
        ['高级', [['查找替换', true, () => setZyInfoOpen(true)], ['校验规则', true, () => setZyDrawer('analysis')], ['锁定/解锁单元格', true, () => setZyLocked((v) => !v)]]],
        ['选项', [['网格线', true, () => setZyGrid((v) => !v)], ['行列标', true, () => setZyNote('行列标常驻显示')], ['参考对照（范例表格）', true, () => setZyExampleOpen((v) => !v)]]],
        ['工具', [['特殊字符', true, () => runTool('特殊字符')], ['汇总统计', true, () => runTool('汇总统计')], ['归档目录与著录', true, () => { setZyMode('steps'); setStep('catalog'); }], ['台账与交圈自查', true, () => { setZyMode('steps'); setStep('ledger'); }]]],
        ['帮助', [['使用说明', true, () => setZyHelpOpen(true)], ['快捷键', true, () => setZyNote('Tab/方向键移动单元格；Ctrl+C/V 复制粘贴；Ctrl+Z/Y 撤销重做')], ['培训视频', false, null]]],
        ['AI服务', [['AI 智能辅助（建议/人工确认）', true, () => { setZyAiOpen(true); setZyDrawer('ai'); }], ['缺项检查', true, () => setZyDrawer('analysis')], ['专业咨询', true, () => setZyNote('专业咨询：请联系项目总工或质量负责人')]]]
      ];
      const zyAct = (label) => {
        setZyMenuOpen(''); setZyNote('');
        if (label === '打开工程' || label === '保存工程') { setZySavedAt(new Date().toLocaleTimeString('zh-CN', { hour12: false })); setZyNote(state ? ('当前工程：' + (info.projectName || state.id) + ' · 数据已本地保存') : '未打开工程，请先新建工程'); }
        else if (label === '工程信息') setZyInfoOpen(true);
        else if (label === '部位建表' || label === '流水视图') { setZyMode('steps'); setStep('struct'); goMenu('struct'); }
        else if (label === '工序建表') { runTool('生成检验批表'); setZyMode('dual'); }
        else if (label === '分部分项▾') setZyMenuOpen('分部分项');
        else if (label === '查找表格') { setZyView('template'); setZyNote('已切换左侧模板视图，可按表号/名称检索'); }
        else if (label === '替换') { setZyInfoOpen(true); setZyNote('在工程信息抽屉修改后点「保存并替换所有表头」'); }
        else if (label === '导出表格') doExportExcel();
        else if (label === '打印预览') formId ? doPreview(formId) : setZyNote('请先选择已建表格');
        else if (label === '快速打印') doQuickPrint();
        else if (label === '附件管理') setZyDrawer('service');
        else if (label === '生成目录') { setZyMode('steps'); setStep('catalog'); goMenu('catalog'); }
        else if (label === '表格台账') { setZyMode('steps'); setStep('ledger'); goMenu('ledger'); }
        else if (label === '试验台账') setZyDrawer('done');
        else if (label === 'AI服务') { setZyAiOpen(true); setZyDrawer('ai'); }
        else if (label === '退出工程') { setZyMode('steps'); setStep('new'); setZyNote('已返回新建工程视图'); }
        else setZyNote(label + '：待接入（当前版本不伪造功能）');
      };
      const zyFieldLabel = (c) => String(c.label || c.key || '').replace(/[:：]$/, '');
      const zyValOf = (c, key, fallback) => cellEdits[key] !== undefined ? String(cellEdits[key]) : String(fallback == null ? '' : fallback);

      const zyBaseRows = (readOnly) => {
        const f = selectedForm;
        const rows = [];
        rows.push({ num: '', cells: ['A','B','C','D','E'].map((x) => ({ text: x, cls: 'ewb-zy-colcell', ro: true })), colhead: true });
        rows.push({ num: '1', cells: [{ text: (f && f.name) || (zyCaseCode || '未选定表式'), span: 5, cls: 'ewb-zy-sheet-title', ro: true }] });
        rows.push({ num: '2', cells: [
          { text: '标准号：' + ((f && f.standard) || 'GB 50209-2010'), span: 2, cls: 'ewb-zy-sheet-meta', ro: true },
          { text: '表号：' + ((f && f.formCode) || zyCaseCode || '—'), cls: 'ewb-zy-sheet-meta', ro: true },
          { text: '编号：' + ((f && f.batchNo) || '□'), cls: 'ewb-zy-sheet-meta', ro: true },
          { text: '部位：' + ((f && ((f.part || {}).name)) || '—'), cls: 'ewb-zy-sheet-meta', ro: true }
        ] });
        const flds = ((f && f.cells) || []).filter((c) => c.type === 'projectField' || c.type === 'formField').slice(0, 10);
        for (let i = 0; i < flds.length; i += 2) {
          const pair = [flds[i], flds[i + 1]];
          const cells = [];
          pair.forEach((c) => {
            if (!c) return;
            cells.push({ text: zyFieldLabel(c), cls: 'ewb-zy-cell-g', ro: true });
            const v = zyValOf(c, c.id, c.value == null || c.value === '' ? '待补充' : c.value);
            cells.push({ text: v, key: c.id, editable: !readOnly && !zyLocked, empty: !v || v === '待补充', auto: c.type === 'projectField', title: c.evidenceId || '' });
          });
          cells.push({ text: '', cls: 'ewb-zy-cell-g', ro: true });
          rows.push({ num: String(rows.length + 1), cells: cells });
        }
        const tbl = ((f && f.cells) || []).find((c) => c.type === 'table');
        if (tbl) {
          const heads = (tbl.headers || ['验收项目','设计要求及规范规定','最小/实际抽样数量','检查记录','检查结果']).slice(0, 5);
          while (heads.length < 5) heads.push('');
          rows.push({ num: String(rows.length + 1), cells: heads.map((x) => ({ text: x, cls: 'ewb-zy-cell-g', ro: true })) });
          const lines = readOnly && zyCase && zyCase.text ? String(zyCase.text).split(/\r?\n/).filter((x) => x.trim()) : [];
          (tbl.rows || []).forEach((r, ri) => {
            const cells = heads.map((hd, hi) => {
              const field = hi === 0 ? 'name' : (hd.indexOf('规范') >= 0 ? 'spec' : hd.indexOf('抽样') >= 0 ? 'sample' : hd.indexOf('记录') >= 0 ? 'record' : hd.indexOf('结果') >= 0 ? 'result' : 'name');
              const key = tbl.id + '.' + ri + '.' + field;
              const base = r[field] != null ? String(r[field]) : '';
              let text = zyValOf({ id: key }, key, base || (readOnly ? (lines[(ri + hi) % Math.max(lines.length, 1)] || '—').slice(0, 24) : ''));
              if (!readOnly && !text) text = hi === 4 ? '✓' : '';
              return { text: text, key: key, editable: !readOnly && !zyLocked && hi !== 0, empty: !text, ro: hi === 0 };
            });
            rows.push({ num: String(rows.length + 1), cells: cells });
          });
        }
        rows.push({ num: String(rows.length + 1), cells: [
          { text: '专业质量检查员：', cls: 'ewb-zy-cell-g', ro: true },
          { text: zyValOf({ id: 'sig_checker' }, 'sig_checker', ''), key: 'sig_checker', editable: !readOnly && !zyLocked, empty: true },
          { text: '专业监理工程师：', cls: 'ewb-zy-cell-g', ro: true },
          { text: zyValOf({ id: 'sig_supervisor' }, 'sig_supervisor', ''), key: 'sig_supervisor', editable: !readOnly && !zyLocked, empty: true },
          { text: '日期：', cls: 'ewb-zy-cell-g', ro: true }
        ] });
        const note = ((f && f.cells) || []).filter((c) => c.type === 'note' || c.type === 'paragraph').map((c) => c.value || '').join(' ');
        rows.push({ num: String(rows.length + 1), cells: [{ text: note || (readOnly ? '来源：官方公开标准正文（只读对照，不含私有示例）' : '注：橙色为待填/需录入，灰色为系统自动带出/只读'), span: 5, cls: 'ewb-zy-cell-g', ro: true }] });
        return rows;
      };
      const zyCellNode = (cell, ri, ci) => {
        const key = cell.key || ('r' + ri + 'c' + ci);
        const cls = 'ewb-zy-cell' + (cell.cls ? ' ' + cell.cls : '') + (cell.empty && !cell.ro ? ' ewb-zy-cell-o' : '') + (cell.auto && !cell.editable ? ' ewb-zy-cell-g' : '') + (zyCellSel === key ? ' is-sel' : '');
        const attrs = { key: key, className: cls, colSpan: cell.span || 1, title: cell.title || '', onClick: () => setZyCellSel(key) };
        if (cell.editable && zyCellSel === key) return h('td', attrs,
          h('input', { value: cell.text, onChange: (e) => setCellEdits((m) => Object.assign({}, m, { [key]: e.target.value })), onBlur: () => { if (cell.key && ((selectedForm && selectedForm.cells) || []).some((x) => x.id === cell.key && (x.type === 'projectField' || x.type === 'formField'))) saveCell({ id: cell.key }, cell.text); }, onKeyDown: (e) => { if (e.key === 'Enter') { e.preventDefault(); setZyCellSel(''); } } }));
        return h('td', attrs, cell.text);
      };
      const zySheet = (readOnly) => {
        const rows = zyBaseRows(readOnly);
        return h('div', { className: 'ewb-zy-sheet', style: { zoom: zyZoom / 100 } },
          h('table', { className: 'ewb-zy-table' },
            h('tbody', null, rows.map((r, ri) => h('tr', { key: ri },
              h('th', { key: 'cn', className: 'ewb-zy-colnum' }, r.num),
              r.cells.map((c, ci) => r.colhead ? h('th', { key: ci, className: 'ewb-zy-colhead' }, c.text) : zyCellNode(c, ri, ci)))))));
      };
      const zyScrollSync = (from) => {
        if (syncLockRef.current) return;
        const a = from === 'l' ? leftPaneRef.current : rightPaneRef.current;
        const b = from === 'l' ? rightPaneRef.current : leftPaneRef.current;
        if (!a || !b) return;
        if (Math.abs(a.scrollTop - b.scrollTop) > 1 || Math.abs(a.scrollLeft - b.scrollLeft) > 1) {
          syncLockRef.current = true; b.scrollTop = a.scrollTop; b.scrollLeft = a.scrollLeft;
          setTimeout(() => { syncLockRef.current = false; }, 30);
        }
      };
      const zyCopyExample = () => {
        if (!zyCase || !zyCase.text) { setZyNote('暂无对应范例可引用'); return; }
        const key = zyCellSel || ((selectedForm && selectedForm.cells || [])[0] && selectedForm.cells[0].id);
        if (!key) { setZyNote('请先在左表选中目标单元格'); return; }
        const snippet = String(zyCase.text).split(/\r?\n/).map((x) => x.trim()).filter(Boolean)[0] || '';
        if (!snippet) { setZyNote('范例无可用条文'); return; }
        setCellEdits((m) => Object.assign({}, m, { [key]: snippet.slice(0, 120) }));
        setZyRefLog((arr) => [{ key: key, text: snippet.slice(0, 120), src: (zyCaseCode || curPack) + ' 官方公开标准正文', at: new Date().toLocaleTimeString('zh-CN', { hour12: false }) }].concat(arr || []).slice(0, 30));
        setZyNote('已引用范例条文到 ' + key + '（已留痕，可撤销）');
      };
      const zyUndoRef = () => {
        if (!zyRefLog || !zyRefLog.length) { setZyNote('无可撤销的引用'); return; }
        const last = zyRefLog[0];
        setCellEdits((m) => Object.assign({}, m, { [last.key]: '' }));
        setZyRefLog((arr) => arr.slice(1));
        setZyNote('已撤销引用：' + last.key);
      };
      const zyDrawers = [
        ['表格', 'table', () => setZyDrawer('forms')],
        ['服务', 'chat', () => setZyDrawer('service')],
        ['已完成资料', 'check', () => setZyDrawer('done')],
        ['AI智能辅助', 'chat', () => { setZyDrawer('ai'); setZyAiOpen(true); }],
        ['资料分析', 'chart', () => setZyDrawer('analysis')],
        ['资料编制', 'doc', () => { setZyDrawer(''); setZyMode('dual'); }]
      ];
      const zyDrawerBody = () => {
        if (zyDrawer === 'forms') return h('div', null,
          h('div', { style: { fontWeight: 700, marginBottom: 6 } }, '当前地区表式快速切换（' + curPack + '）'),
          formList.slice(0, 120).map((f) => h('div', { key: f.formCode, className: 'ewb-zy-tnode', onClick: () => { setCodes([f.formCode]); openCase(f.formCode); if (state) { const hit = (state.forms || []).find((x) => x.formCode === f.formCode); if (hit) setFormId(hit.id); } setZyMode('dual'); } },
            h('i', { className: 'ewb-zy-ico doc' }), h('span', { className: 'ewb-zy-node-code' }, f.formCode), h('span', null, f.name))));
        if (zyDrawer === 'service') return h('div', null,
          h('p', null, '工程协同、审批、报验流程入口（本地离线版）：'),
          h('button', { type: 'button', className: 'ewb-zy-btn', onClick: () => { setZyMode('steps'); setStep('ledger'); setZyDrawer(''); } }, '台账与交圈自查'),
          h('button', { type: 'button', className: 'ewb-zy-btn', onClick: () => { setZyMode('steps'); setStep('catalog'); setZyDrawer(''); } }, '归档目录与六级著录'),
          h('p', { style: { color: '#64748B' } }, '云端协同 / 在线报验：待接入。'));
        if (zyDrawer === 'done') return h('div', null,
          h('p', null, '已填写/已归档资料：' + ((state && state.forms) ? state.forms.length : 0) + ' 张'),
          ((state && state.forms) || []).slice(0, 80).map((f) => h('div', { key: f.id, className: 'ewb-zy-tnode', onClick: () => { setFormId(f.id); openCase(f.formCode); setZyDrawer(''); setZyMode('dual'); } },
            h('i', { className: 'ewb-zy-ico check' }, '✓'), h('span', null, f.formCode + ' · ' + f.name))));
        if (zyDrawer === 'analysis') return h('div', null,
          h('p', null, '当前表式：' + ((selectedForm && selectedForm.formCode) || zyCaseCode || '—')),
          h('p', null, '待填格：' + Object.keys(cellEdits || {}).filter((k) => !cellEdits[k]).length + ' · 引用留痕：' + ((zyRefLog || []).length)),
          h('p', null, '归档自查：' + (archive ? (archive.ok ? '通过' : archive.issues.length + ' 项缺口') : '未运行')),
          h('button', { type: 'button', className: 'ewb-zy-btn', onClick: () => { setZyMode('steps'); setStep('ledger'); } }, '运行交圈自查'));
        if (zyDrawer === 'ai') {
          const gaps = ((selectedForm && selectedForm.cells) || []).filter((c) => c.type === 'projectField' || c.type === 'formField').filter((c) => !zyValOf(c, c.id, c.value)).slice(0, 5);
          return h('div', null,
            h('p', { style: { fontWeight: 700 } }, 'AI 智能辅助（建议/批注/待确认差异，人工接受才写入）'),
            gaps.length ? gaps.map((c) => h('div', { key: c.id, className: 'ewb-zy-aisug' },
              h('div', null, '缺项：' + zyFieldLabel(c)),
              h('div', { style: { color: '#64748B' } }, '建议：依据当前工程信息与官方表式核对后填入（不静默覆盖）'),
              h('button', { type: 'button', className: 'accept', onClick: () => { setCellEdits((m) => Object.assign({}, m, { [c.id]: (info && info.projectName) || '待核对' })); setZyNote('已接受建议：' + zyFieldLabel(c)); } }, '接受'),
              h('button', { type: 'button', onClick: () => setZyNote('已驳回建议：' + zyFieldLabel(c)) }, '驳回')))
              : h('p', null, '当前表式无待确认缺项建议。'),
            h('p', { style: { color: '#64748B', fontSize: '10.5px' } }, '检查策略：auto / on-conflict / 人工确认（当前为人工确认）。'));
        }
        return h('div', null, '选择左侧竖排标签展开抽屉');
      };

      const totalDocs = state && state.forms ? state.forms.length : formList.length;
      const doneDocs = state && state.forms ? state.forms.filter((f) => f.checked || f.complete || ((f.cells || []).some((c) => c.value && c.value !== '待补充'))).length : Object.keys(cellEdits || {}).filter((k) => cellEdits[k]).length;
      const navGroups = (zyNavTrees[curPack] && zyNavTrees[curPack].groups) || [];
      const visibleForms = formList.filter((f) => !zyFind || ((f.formCode || '') + ' ' + (f.name || '')).toLowerCase().indexOf(zyFind.toLowerCase()) >= 0);
      const zyPick = (code) => { setCodes([code]); openCase(code); if (state) { const hit = (state.forms || []).find((x) => x.formCode === code); if (hit) setFormId(hit.id); } setZyMode('dual'); };
      const zyTree = zyView === 'template' ? visibleForms.slice(0, 600).map((f) => h('div', {
        key: f.formCode, className: 'ewb-zy-tnode' + (zyCaseCode === f.formCode ? ' is-on' : ''),
        title: f.formCode + ' · ' + f.name + ' · ' + curPack,
        onClick: () => zyPick(f.formCode) },
        h('i', { className: 'ewb-zy-ico check' }, '检'), h('span', { className: 'ewb-zy-node-code' }, f.formCode), h('span', null, f.name)))
        : navGroups.map((g, gi) => h('div', { key: (g.name || 'g') + gi },
          h('div', { className: 'ewb-zy-tnode is-grp' + (navGroup === g.name ? ' is-on' : ''), onClick: () => { setZyOpenGroups((m) => Object.assign({}, m, { [curPack]: navGroup === g.name ? '' : g.name })); setZyMode('dual'); } },
            h('i', { className: 'ewb-zy-ico folder' }), h('span', null, g.name), h('span', { className: 'ewb-zy-node-code', style: { marginLeft: 'auto' } }, g.count)),
          navGroup === g.name ? visibleForms.slice(0, 300).map((f) => h('div', {
            key: f.formCode, className: 'ewb-zy-tnode' + (zyCaseCode === f.formCode ? ' is-on' : ''),
            style: { paddingLeft: '20px' }, title: f.formCode + ' · ' + f.name + ' · ' + curPack,
            onClick: () => zyPick(f.formCode) },
            h('i', { className: 'ewb-zy-ico check' }, '检'), h('span', { className: 'ewb-zy-node-code' }, f.formCode), h('span', null, f.name))) : null));
      const zyLeftBar = h('aside', { className: 'ewb-zy-left', style: { width: zyLeftW, flex: '0 0 ' + zyLeftW + 'px' } },
        h('div', { className: 'ewb-zy-lhead' }, h('span', null, '模板与工程'),
          h('button', { type: 'button', style: { border: 0, background: 'transparent', cursor: 'pointer', color: '#1F5A99' }, onClick: () => setZyLeftW((w) => w > 280 ? 260 : 390) }, zyLeftW > 280 ? '⇤' : '⇥')),
        h('div', { className: 'ewb-zy-lview' },
          h('button', { type: 'button', className: 'ewb-zy-ltab' + (zyView === 'template' ? ' is-on' : ''), onClick: () => setZyView('template') }, '模板视图'),
          h('button', { type: 'button', className: 'ewb-zy-ltab' + (zyView === 'project' ? ' is-on' : ''), onClick: () => setZyView('project') }, '工程视图'),
          h('span', { className: 'ewb-zy-lstat' }, h('span', null, '资料数量：'), h('b', null, totalDocs), h('span', null, '已完成资料数量：'), h('b', null, doneDocs))),
        h('div', { className: 'ewb-zy-lops' },
          h('input', { value: zyFind, placeholder: '输入查找条件', onChange: (e) => { setZyFind(e.target.value); setSearch(e.target.value); } }),
          h('button', { type: 'button', title: '查找表格', onClick: () => { const hit = visibleForms[0]; if (hit) { zyPick(hit.formCode); setZyNote('查找命中：' + hit.formCode); } } }, 'Q'),
          h('button', { type: 'button', title: '新建工程', onClick: () => { setZyMode('steps'); setStep('new'); } }, '＋'),
          h('button', { type: 'button', title: '清除查找', onClick: () => { setZyFind(''); setSearch(''); } }, '－'),
          h('button', { type: 'button', title: '上一张表', onClick: () => { const i = visibleForms.findIndex((f) => f.formCode === zyCaseCode); const hit = visibleForms[(i <= 0 ? visibleForms.length - 1 : i - 1)]; if (hit) zyPick(hit.formCode); } }, '↑'),
          h('button', { type: 'button', title: '下一张表', onClick: () => { const i = visibleForms.findIndex((f) => f.formCode === zyCaseCode); const hit = visibleForms[(i + 1) % Math.max(visibleForms.length, 1)]; if (hit) zyPick(hit.formCode); } }, '↓')),
        h('div', { className: 'ewb-zy-tree' }, zyTree.length ? zyTree : h('div', { style: { padding: '10px', color: '#94A3B8' } }, '暂无匹配表式，请先选择地区模板包')));
      const zyPart = (selectedForm && ((selectedForm.part || {}).name)) || '';
      const zyTitle = (info.projectName || (state && state.projectName) || '未打开工程') + ' - ' + ((selectedForm && selectedForm.name) || (zyCaseCode || '未选定表式')) + ' - [' + ((selectedForm && selectedForm.formCode) || zyCaseCode || '—') + ']' + zyPart;
      const zyTitleNode = h('div', { className: 'ewb-zy-titlebar' },
        h('div', { className: 'ewb-zy-titlebar-l' }, h('span', { className: 'ewb-zy-logo' }, '工'), h('span', { className: 'ewb-zy-titlebar-t' }, zyTitle)),
        h('div', { className: 'ewb-zy-titlebar-r' },
          h('button', { type: 'button', className: 'ewb-zy-tbtn', onClick: () => setZyNote('快捷键：Tab/方向键移动；Ctrl+C/V 复制粘贴；Ctrl+Z/Y 撤销重做') }, '快捷键'),
          h('button', { type: 'button', className: 'ewb-zy-tbtn', onClick: () => setZyNote('培训视频：本地离线版暂不提供外部视频资源') }, '培训视频'),
          h('button', { type: 'button', className: 'ewb-zy-tbtn', onClick: () => setZyHelpOpen(true) }, '帮助'),
          h('button', { type: 'button', className: 'ewb-zy-tbtn', onClick: () => { setZyMode('steps'); setStep('new'); } }, '×')));
      const zyMenuNode = h('div', { className: 'ewb-zy-menubar' },
        ZY_MENUS_NATIVE.map(([label, items], i) => h('button', { key: label, type: 'button', className: 'ewb-zy-mbtn' + (zyMenuOpen === label ? ' is-on' : ''),
          onClick: () => setZyMenuOpen(zyMenuOpen === label ? '' : label), onMouseEnter: () => zyMenuOpen && setZyMenuOpen(label) }, label)),
        zyMenuOpen ? h('div', { className: 'ewb-zy-mmenu', style: { left: Math.max(6, (ZY_MENUS_NATIVE.findIndex((x) => x[0] === zyMenuOpen)) * 62) + 'px' } },
          (ZY_MENUS_NATIVE.find((x) => x[0] === zyMenuOpen) || [null, []])[1].map(([name, enabled, fn]) => h('button', { key: name, type: 'button', className: 'ewb-zy-mi', disabled: !enabled,
            onClick: () => { if (fn) fn(); setZyMenuOpen(''); } }, name, h('span', { className: 'ewb-zy-mihint' }, enabled ? '' : '待接入')))) : null,
        h('span', { style: { marginLeft: 'auto', fontSize: '11px', color: '#475569' } }, '自有产品 · 离线版'));
      const zyR1Node = h('div', { className: 'ewb-zy-ribbon1' },
        ZY_R1.map(([label, shape, color]) => h('button', { key: label, type: 'button', className: 'ewb-zy-big', title: label, onClick: () => zyAct(label) },
          zySvg(shape, color), h('span', null, label))),
        h('span', { style: { marginLeft: 'auto', textAlign: 'right', padding: '0 8px', fontSize: '10.5px', color: '#475569', flex: '0 0 96px' } },
          h('div', null, '邓外斌 · 项目总工'), h('div', null, new Date().toLocaleTimeString('zh-CN', { hour12: false }))));
      const zyR2Node = h('div', { className: 'ewb-zy-ribbon2' },
        ['格式刷','图纸','符号','原始记录','报验','计算'].map((t) => h('button', { key: t, type: 'button', className: 'ewb-zy-rbtn', onClick: () => t === '符号' ? runTool('特殊字符') : setZyNote(t + '：待接入') }, t)),
        h('span', { className: 'ewb-zy-rsep' }),
        h('select', { className: 'ewb-zy-rsel', value: zyFont, onChange: (e) => setZyFont(e.target.value) }, ['宋体','黑体','仿宋','楷体','微软雅黑'].map((f) => h('option', { key: f, value: f }, f))),
        h('select', { className: 'ewb-zy-rsel', value: zySize, onChange: (e) => setZySize(e.target.value) }, ['8','9','10','11','12','14'].map((v) => h('option', { key: v, value: v }, v))),
        ['B','I','U','X²','Xₙ','A','填充','边框','左对齐','居中','右对齐','折行','行高','合并','锁定/解锁','表页','网表格','行列表'].map((t) =>
          h('button', { key: t, type: 'button', className: 'ewb-zy-rbtn' + ((t === '锁定/解锁' && zyLocked) ? ' is-on' : ''), onClick: () => { if (t === '锁定/解锁') setZyLocked((v) => !v); else if (t === '网表格') setZyGrid((v) => !v); else setZyNote(t + '：' + (t === '合并' ? '请在编辑态使用' : '待接入')); } }, t)),
        h('span', { className: 'ewb-zy-rsep' }),
        h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: () => setZyMode(zyMode === 'dual' ? 'steps' : 'dual') }, zyMode === 'dual' ? '六步闭环' : '返回双表'),
        h('button', { type: 'button', className: 'ewb-zy-rbtn is-on', onClick: () => setZyExampleOpen((v) => !v) }, '范例表格'),
        h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: zyUndoRef }, '撤销引用'),
        h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: () => formId && doPreview(formId) }, '打印预览'),
        h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: doQuickPrint }, '快速打印'),
        h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: doExportExcel }, '导出 Excel'),
        h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: () => formId && doExportPdf(formId) }, '导出 PDF'),
        h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: () => formId && doExportDocx(formId) }, '导出 Word'));

      const zyRightPane = h('div', { key: 'rightsheet', className: 'ewb-zy-pane', ref: rightPaneRef, onScroll: () => zyScrollSync('r'), style: { flex: '0 0 ' + zySplit + '%' } },
        h('div', { className: 'ewb-zy-panebar' },
          h('button', { type: 'button', className: 'ewb-zy-rbtn is-on', onClick: () => setZyNote('范例表格：官方公开标准正文只读对照') }, '范例表格'),
          h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: zyCopyExample }, '复制范例值'),
          h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: () => { if (zyCaseCode) { setCodes([zyCaseCode]); setZyNote('已引用当前表式条文'); } } }, '引用条文'),
          h('button', { type: 'button', className: 'ewb-zy-rbtn', onClick: () => setZyExampleOpen(false) }, '关闭范例')),
        h('div', { style: { padding: '3px 8px', background: '#F7F9FC', borderBottom: '1px solid #C5D1DE', fontSize: '10.5px', color: '#475569' } }, '来源：' + (zyCaseCode || curPack) + ' · 官方公开标准正文 · 只读对照'),
        zySheet(true));
      const zySplitter = h('div', { key: 'split', className: 'ewb-zy-split', onMouseDown: (e) => {
        const center = e.currentTarget.parentElement;
        const move = (ev) => { const rect = center.getBoundingClientRect(); const pct = ((ev.clientX - rect.left) / Math.max(rect.width, 1)) * 100; setZySplit(Math.min(75, Math.max(25, pct))); };
        const up = () => { window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); };
        window.addEventListener('mousemove', move); window.addEventListener('mouseup', up);
      } });
      const zyWork = h('div', { className: 'ewb-zy-work' },
        zyLeftBar,
        h('div', { className: 'ewb-zy-center' },
          h('div', { className: 'ewb-zy-pane', ref: leftPaneRef, onScroll: () => zyScrollSync('l') },
            h('div', { className: 'ewb-zy-panebar' }, h('span', { style: { fontWeight: 700, color: '#1F5A99' } }, '当前填写表'), h('span', null, (selectedForm && selectedForm.formCode) || zyCaseCode || '—'),
              h('span', { style: { marginLeft: 'auto', color: '#475569' } }, zyCellSel ? ('选中：' + zyCellSel) : '点击单元格编辑')),
            zySheet(false)),
          zyExampleOpen ? [zySplitter, zyRightPane] : null),
        zyDrawer ? h('aside', { className: 'ewb-zy-vpanel' },
          h('div', { className: 'ewb-zy-vpanel-h' }, h('span', null, (zyDrawers.find((x) => x[0] === zyDrawer) || [''])[0]),
            h('button', { type: 'button', style: { border: 0, background: 'transparent', cursor: 'pointer' }, onClick: () => setZyDrawer('') }, '×')),
          h('div', { className: 'ewb-zy-vpanel-b' }, zyDrawerBody())) : null,
        h('aside', { className: 'ewb-zy-vdrawer' },
          zyDrawers.map(([label, shape, fn]) => h('button', { key: label, type: 'button', className: 'ewb-zy-vtab' + (zyDrawer === label ? ' is-on' : ''), onClick: () => { if (zyDrawer === label) setZyDrawer(''); else fn(); } },
            zySvg(shape, '#1F5A99'), h('span', null, label)))));
      const zyOverlay = [
        zyInfoOpen ? h('div', { key: 'info', className: 'ewb-zy-drawer' },
          h('div', { className: 'ewb-zy-drawer-h' }, h('span', null, 'ⓘ 工程信息 · 六方责任主体（一次填写，全表通用）'),
            zyBtn('保存并替换所有表头', doReplaceInfo, 'ewb-pa-run'), zyBtn('收起', () => setZyInfoOpen(false))),
          h('div', { className: 'ewb-dp-form' }, DOC_FIELDS.map(([k, label]) => fld(k, label)))) : null,
        zyPreviewOpen && html ? h('div', { key: 'preview', className: 'ewb-zy-preview' },
          h('div', { className: 'ewb-zy-preview-h' }, h('span', null, '👁 打印预览'),
            h('span', null, zyBtn('快速打印', doQuickPrint, 'ewb-zy-btn-run'), zyBtn('关闭', () => setZyPreviewOpen(false)))),
          h('iframe', { title: '打印预览', srcDoc: html })) : null,
        zySpecialOpen ? h('div', { key: 'chars', className: 'ewb-zy-drawer' },
          h('div', { className: 'ewb-zy-drawer-h' },
            h('span', null, '⌨ 筑业云特殊字符全表（' + (zySpecialFull ? zySpecialFull.groupCount + ' 组 / ' + zySpecialFull.itemCount + ' 项' : '加载中') + ' · 点击插入当前表单元格）'),
            zyBtn('收起', () => setZySpecialOpen(false))),
          h('div', { className: 'ewb-zy-chars' },
            ((zySpecialFull && zySpecialFull.groups ? zySpecialFull.groups.flatMap((g, gi) => g.items.map((x) => Object.assign({ group: gi, code: x.key }, x))) : (zySpecialData && zySpecialData.relation) || [])).map((x) =>
              h('button', { type: 'button', className: 'ewb-zy-char', key: x.code, onClick: () => {
                const key = zyCellSel || ((selectedForm && selectedForm.cells || [])[0] && selectedForm.cells[0].id);
                if (key) setCellEdits((m) => Object.assign({}, m, { [key]: ((m && m[key]) || '') + x.char }));
                setZyNote('已插入特殊字符：' + x.char + '（编码 ' + (x.code || x.key || '') + '）');
              } }, x.char)))) : null,
        zyHelpOpen ? h('div', { key: 'help', className: 'ewb-zy-drawer' },
          h('div', { className: 'ewb-zy-drawer-h' }, h('span', null, '? 功能闭环说明（工程 / 组卷 / 六级著录 / 数据检查 / 封包上报）'),
            zyBtn('收起', () => setZyHelpOpen(false))),
          h('div', { className: 'ewb-zy-help' },
            h('p', null, '按 ScreenTips.config 16 项引导与《简要使用说明》15 页重建：新建工程→勾选地区模板库→输入工程名称→查找表格→填写六方责任主体→生成检验批/隐蔽表→台账交圈自查→归档目录与六级著录→打印/PDF/Word/Excel 输出→数据检查与封包。'),
            h('p', null, '本机明文规则：建筑 548 节点/必归 445；市政 480 节点/必归 412；江苏档案对接编码 zyyzlid；接收树 8225 行；报验跟踪 289 节点；特殊字符全表 17 组 1806 项；著录结构 3 主块+1 扩展块；区县行政区划与接收树 7792 文件/433 行；系统配置 13 节。'))) : null
      ];
      const zyAi = h('div', { className: 'ewb-zy-ai' },
        zyAiOpen ? h('div', { className: 'ewb-zy-aipanel' },
          h('div', { className: 'ewb-zy-aipanel-h' }, h('span', null, 'AI 智能助手（人工确认）'), h('button', { type: 'button', style: { border: 0, background: 'transparent', color: '#fff', cursor: 'pointer' }, onClick: () => setZyAiOpen(false) }, '×')),
          h('div', { className: 'ewb-zy-aipanel-b' }, zyDrawerBody())) : null,
        ['培训','咨询','客服','透明','一键智能'].map((t) => h('button', { key: t, type: 'button', className: 'ewb-zy-aipill', onClick: () => { setZyAiOpen(true); setZyDrawer(t === '一键智能' ? 'ai' : 'service'); setZyNote(t + '：离线版容量提示，未接入外部服务'); } }, t)),
        h('button', { type: 'button', className: 'ewb-zy-aifloat', title: 'AI 助手', onClick: () => setZyAiOpen((v) => !v) }, '✦'));
      const zyStatus = h('div', { className: 'ewb-zy-status' },
        ['资料','视频讲解','专业咨询','官网'].map((t) => h('button', { key: t, type: 'button', onClick: () => setZyNote(t + '：本地离线帮助入口（不跳转外部浏览器）') }, t)),
        h('span', null, '版本 V4.0.3.05（兼容版）'),
        h('span', { className: 'st-mid' },
          h('span', null, '表号：' + ((selectedForm && selectedForm.formCode) || zyCaseCode || '—')),
          h('span', null, '校验：' + (state ? (zyDrawer === 'analysis' ? '点击查看' : '待填项 ' + (state.forms || []).length) : '未打开工程')),
          h('span', null, '保存：' + (zySavedAt || '—')),
          h('span', null, '缩放'), h('input', { type: 'range', min: 80, max: 120, step: 10, value: zyZoom, onChange: (e) => setZyZoom(Number(e.target.value)) }), h('span', null, zyZoom + '%')));
      const chrome = h('div', { className: 'ewb-zy' },
        zyTitleNode, zyMenuNode, zyR1Node, zyR2Node,
        zyMode === 'steps' ? h('div', { style: { flex: 1, minHeight: 0, overflow: 'auto', background: '#fff' } }, dpBody) : zyWork,
        zyOverlay, zyAi,
        zyNote || msg ? h('div', { className: 'ewb-zy-msg' }, zyNote || msg) : null,
        err ? h('div', { className: 'ewb-zy-msg', style: { top: '180px', borderColor: '#C94F4F', color: '#9C3535', background: '#FDE2E2' } }, err) : null,
        zyStatus);
      return chrome;
    }


    function DesktopApp() {
      useLocaleTick();
      const lang = isZh(langOf()) ? 'zh' : 'en';
      const [PROJECT_NAME] = useState('当前工程');
      return h('div', { className: 'ewb-root', style: { minHeight: '100%' } },
        h('style', null, String(CSS)),
        h('div', { className: 'ewb-page ewb-page-wide' },
          h('header', { className: 'ewb-head ewb-head-slim' },
            h('div', { className: 'ewb-head-brandline' },
              h('h1', { className: 'ewb-title' }, '资料'))),
          h('div', { className: 'ewb-shell' },
            h('div', { className: 'ewb-main' },
              h(DocPackPane, { lang: lang, project: { name: PROJECT_NAME } })))));
    }
    return DesktopApp;
  }
});
