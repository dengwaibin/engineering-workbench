window.__ModuleLoader__.load({
  id: '@local/plan-audit',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const useState = React.useState, useEffect = React.useEffect, useCallback = React.useCallback, useRef = React.useRef, useMemo = React.useMemo;
    const DSH_DESKTOP = true;
    const APP_SLUG = 'plan-audit';

    const __G = () => window.__coreScope || {};
    const LmIcon = __G().LmIcon;
    const LM_AUDIT_CSS = __G().LM_AUDIT_CSS;
    const LM_ICON_PATHS = __G().LM_ICON_PATHS;
    const lmRuleGroupFor = (...a) => __G().lmRuleGroupFor(...a);
    const lmFlattenRows = (...a) => __G().lmFlattenRows(...a);
    const lmLoadDocxText = (...a) => __G().lmLoadDocxText(...a);
    const lmScanText = (...a) => __G().lmScanText(...a);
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
function LmAuditPane({ lang }) {
  const zh = lang !== 'en';
  const [view, setView] = useState('flow'); // flow | config | stage | records
  const [cat, setCat] = useState('2');
  const [schemeType, setSchemeType] = useState('');
  const [schemeLevel, setSchemeLevel] = useState('2');
  const [file, setFile] = useState(null);
  const [docText, setDocText] = useState('');
  const [selectedItems, setSelectedItems] = useState([]);
  const [showItems, setShowItems] = useState(false);
  const [busy, setBusy] = useState(false);
  const [report, setReport] = useState(null);
  const [records, setRecords] = useState(() => { try { return JSON.parse(localStorage.getItem('lm.audit.records') || '[]'); } catch (e) { return []; } });
  const list = LM_AUDIT_SCHEMES.filter(x => x.category === cat);
  const catLabel = (LM_AUDIT_CATS.find(x => x.key === cat) || {}).label || '';
  const curScheme = LM_AUDIT_SCHEMES.find(x => x.key === schemeType) || null;
  const group = lmRuleGroupFor(schemeType);
  const rows = lmFlattenRows(group);
  const secs = (group && group.sections) || [];
  const allItems = secs.flatMap(sec => (sec.items || []).map(it => Object.assign({ auditType: sec.auditType, auditTypeName: sec.auditTypeName, enabledElementCount: (it.rows || []).length }, it)));
  const matchedCount = allItems.filter(it => selectedItems.indexOf(it.itemCode) >= 0).reduce((a, it) => a + (Number(it.enabledElementCount) || 0), 0);
  const saveRecords = (arr) => { setRecords(arr); try { localStorage.setItem('lm.audit.records', JSON.stringify(arr.slice(0, 50))); } catch (e) {} };

  const startConfig = (sc) => {
    setSchemeType(sc.key); setSchemeLevel(sc.category); setView('config'); setFile(null); setDocText('');
    setSelectedItems(allItemsFor(sc.key).map(it => it.itemCode));
  };
  const allItemsFor = (key) => {
    const g = lmRuleGroupFor(key);
    return ((g && g.sections) || []).flatMap(sec => (sec.items || []).map(it => Object.assign({ auditType: sec.auditType, auditTypeName: sec.auditTypeName, enabledElementCount: (it.rows || []).length }, it)));
  };
  const chooseFile = async (f) => {
    if (!f) return;
    setFile(f); setBusy(true);
    try { const txt = await lmLoadDocxText(f); setDocText(txt); }
    catch (e) { setDocText(''); }
    setBusy(false);
  };
  const runAudit = async () => {
    if (!file) { alert(zh ? '请先上传 .docx 施工方案文档' : 'Upload a .docx first'); return; }
    setBusy(true); setView('stage');
    try {
      const active = rows.filter(r => selectedItems.indexOf(r.itemCode) >= 0);
      const localIssues = lmScanText(docText, active);
      let deep = null;
      try {
        const fd = new FormData(); fd.append('docx', file);
        const resp = await fetch('/api/plan/audit-upload', { method: 'POST', body: fd });
        deep = await resp.json();
      } catch (e) {}
      const issues = localIssues.slice();
      const checks = (deep && deep.checks) || [];
      for (const c of checks) {
        if (!c.pass) issues.push({ level: c.level, code: c.id, text: c.label + '：' + c.detail, itemCode: c.id });
      }
      const rec = { id: Date.now(), name: (file && file.name) || '未命名方案', schemeType: schemeType, schemeName: curScheme && curScheme.name,
        schemeLevel: schemeLevel, levelLabel: schemeLevel === '2' ? '危大' : '一般', status: deep && deep.blocking ? 2 : 3, time: new Date().toLocaleString('zh-CN'),
        docChars: docText.length, ruleCount: active.length + checks.length, issues: issues, deep: deep,
        report: (deep && deep.report) || '',
        counts: { P0: issues.filter(x => x.level === 'P0').length, P1: issues.filter(x => x.level === 'P1').length, P2: issues.filter(x => x.level === 'P2').length } };
      setReport(rec); saveRecords([rec].concat(records));
      if (window.__appToast) window.__appToast('审核完成：P0 ' + rec.counts.P0 + ' / P1 ' + rec.counts.P1 + '，共 ' + issues.length + ' 项');
    } catch (e) {
      if (window.__appToast) window.__appToast('审核失败：' + (e && e.message || e), true);
    } finally { setBusy(false); }
  };

  return h('div', { className: 'lm-audit-root', style: { padding: '0 0 24px' } },
    h('style', null, LM_AUDIT_CSS + '\n' + `
      .lm-audit-root{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;color:#1e293b;background:#f8fafc;min-height:100%}
      .lm-shell{display:flex;min-height:100%}
      .lm-sidebar{width:232px;flex:0 0 232px;background:#fff;border-right:1px solid #e2e8f0;padding:0}
      .lm-brand{display:flex;align-items:center;gap:10px;padding:18px 20px;border-bottom:1px solid #f1f5f9}
      .lm-brand-logo{width:38px;height:38px;border-radius:10px;background:linear-gradient(135deg,#2563eb,#1d4ed8);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:16px}
      .lm-brand-name{font-size:16px;font-weight:700;line-height:1.2}
      .lm-brand-sub{font-size:11px;color:#64748b;margin-top:2px}
      .lm-nav{padding:10px 10px}
      .lm-nav-group{font-size:12px;color:#94a3b8;padding:12px 10px 6px;display:flex;justify-content:space-between;align-items:center}
      .lm-nav-item{display:flex;align-items:center;gap:8px;width:100%;padding:10px 12px;border:0;border-radius:8px;background:transparent;color:#334155;font-size:14px;cursor:pointer;text-align:left}
      .lm-nav-item:hover{background:#f1f5f9}
      .lm-nav-item.is-on{background:#eff6ff;color:#2563eb;font-weight:600}
      .lm-main{flex:1;min-width:0}
      .lm-topbar{height:64px;background:#fff;border-bottom:1px solid #e2e8f0;display:flex;align-items:center;justify-content:space-between;padding:0 28px}
      .lm-tabs{display:flex;gap:6px;align-items:center}
      .lm-tab{display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border:1px solid #e2e8f0;border-radius:6px;background:#fff;color:#64748b;font-size:13px;cursor:pointer}
      .lm-tab.is-on{background:#eff6ff;border-color:#bfdbfe;color:#2563eb}
      .lm-user{display:flex;align-items:center;gap:8px;font-size:13px;color:#334155}
      .lm-avatar{width:30px;height:30px;border-radius:50%;background:#dbeafe;color:#2563eb;display:flex;align-items:center;justify-content:center;font-weight:700}
      .lm-content{padding:24px 28px 48px}
      .stage-banner{background:linear-gradient(90deg,#2563eb,#1d4ed8);border-radius:14px;padding:24px 28px;color:#fff;box-shadow:0 8px 24px rgba(37,99,235,.18);margin-bottom:20px}
      .stage-banner__title{font-size:26px;font-weight:800;margin:0 0 8px}
      .stage-banner__desc{font-size:14px;margin:0;color:rgba(255,255,255,.92)}
      .category-switch{display:inline-flex;gap:8px;margin-bottom:12px}
      .category-tab{padding:8px 24px;border:1px solid #dbeafe;border-radius:8px;background:#fff;color:#334155;font-size:14px;cursor:pointer}
      .category-tab.active{background:#eff6ff;border-color:#3b82f6;color:#2563eb;font-weight:700}
      .category-tip{font-size:13px;color:#64748b;margin:0 0 14px}
      .scheme-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}
      .base-card__icon svg{width:24px;height:24px}
      .base-card__availability{background:#eff6ff;color:#2563eb;font-size:12px;padding:4px 12px;border-radius:999px;margin-top:10px;display:inline-flex;align-items:center;gap:6px}
      .base-card__availability-dot{width:6px;height:6px;border-radius:50%;background:#2563eb}
      .lm-upload-zone{border:1px dashed #60a5fa;background:linear-gradient(180deg,#f8fbff,#fff);border-radius:14px;padding:34px 16px;min-height:240px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;cursor:pointer}
      .lm-upload-zone:hover{background:#eff6ff}
      .lm-upload-title{margin-top:8px;font-size:18px;font-weight:700;color:#1e293b}
      .lm-upload-desc{margin-top:6px;font-size:13px;color:#64748b}
      .lm-upload-tip{margin-top:8px;font-size:12px;color:#94a3b8}
      .lm-config-card{border:1px solid #e2e8f0;border-radius:14px;background:#fff;margin-top:16px;overflow:hidden}
      .lm-config-head{padding:16px 18px;border-bottom:1px solid #f1f5f9;font-size:19px;font-weight:700}
      .lm-config-body{padding:18px}
      .lm-config-grid{display:grid;grid-template-columns:1fr 1fr 1.35fr 42px;gap:14px;align-items:end;margin-bottom:16px}
      .lm-label{display:block;font-size:14px;color:#64748b;margin-bottom:6px}
      .lm-readonly{min-height:42px;border:1px solid #e2e8f0;border-radius:8px;background:#f8fafc;padding:9px 10px;font-size:14px;box-sizing:border-box;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
      .lm-picker{width:42px;height:42px;border:1px solid #e2e8f0;border-radius:8px;background:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center}
      .lm-items-panel{border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px;background:#fafbfc}
      .lm-items-panel .t{font-size:14px;font-weight:700;margin-bottom:4px}
      .lm-items-panel .d{font-size:12px;color:#64748b;line-height:1.5;margin-bottom:10px}
      .lm-items-panel .c{font-size:13px;color:#475569;font-weight:600}
      .lm-btn-primary{padding:10px 22px;border:0;border-radius:8px;background:#2563eb;color:#fff;font-size:14px;font-weight:600;cursor:pointer}
      .lm-btn-primary:hover{background:#1d4ed8}
      .lm-dialog-mask{position:fixed;inset:0;background:rgba(15,23,42,.5);z-index:9999;display:flex;align-items:center;justify-content:center}
      .lm-dialog{width:680px;max-width:94vw;max-height:82vh;overflow:auto;background:#fff;border-radius:14px;box-shadow:0 24px 60px rgba(15,23,42,.25);padding:20px 24px}
      .lm-dialog-hd{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #f1f5f9;padding-bottom:12px;margin-bottom:12px}
      .lm-dialog-hd b{font-size:18px}
      .lm-dialog-sec{border:1px solid #e2e8f0;border-radius:10px;padding:10px;margin-bottom:10px}
      .lm-dialog-sec-t{font-weight:700;font-size:14px;display:flex;justify-content:space-between;margin-bottom:8px}
      .lm-check{display:flex;align-items:flex-start;gap:8px;padding:8px 10px;border:1px solid #eef2f7;border-radius:8px;margin-bottom:6px;cursor:pointer}
      .lm-check input{margin-top:3px}
      .lm-check b{font-size:13px;display:block}
      .lm-check span{font-size:12px;color:#64748b;line-height:1.5}
      .lm-dialog-ft{display:flex;justify-content:flex-end;gap:8px;margin-top:12px}
      .lm-btn-ghost{padding:9px 18px;border:1px solid #e2e8f0;border-radius:8px;background:#fff;cursor:pointer}
      @media(max-width:1100px){.scheme-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
    `),
    h('div', { className: 'lm-shell' },
      h('aside', { className: 'lm-sidebar' },
        h('div', { className: 'lm-brand' },
          h('div', { className: 'lm-brand-logo' }, '瓴'),
          h('div', null, h('div', { className: 'lm-brand-name' }, '瓴眸'), h('div', { className: 'lm-brand-sub' }, '施工方案智能编审平台'))),
        h('nav', { className: 'lm-nav' },
          h('div', { className: 'lm-nav-group' }, '工作台'),
          h('button', { className: 'lm-nav-item' + (view === 'flow' || view === 'config' || view === 'stage' ? ' is-on' : ''), onClick: () => setView('flow') }, '方案审核'),
          h('button', { className: 'lm-nav-item' + (view === 'records' ? ' is-on' : ''), onClick: () => setView('records') }, '审核记录'),
          h('div', { className: 'lm-nav-group' }, '资源配置'),
          h('button', { className: 'lm-nav-item', onClick: () => { try { window.__EWB_SET_TAB__ && window.__EWB_SET_TAB__('planRules'); } catch (e) {} } }, '审查规则库')))),
      h('div', { className: 'lm-main' },
        h('div', { className: 'lm-topbar' },
          h('div', { className: 'lm-tabs' },
            h('span', { className: 'lm-tab' }, '首页'),
            h('span', { className: 'lm-tab is-on' }, (view === 'config' ? '文档上传' : view === 'records' ? '审核记录' : '方案审核') + ' ×')),
          h('div', { className: 'lm-user' }, h('div', { className: 'lm-avatar' }, '邓'), '邓外斌')),
        h('div', { className: 'lm-content' },
          (view === 'flow') ? h('div', null,
              h('div', { className: 'stage-banner' },
                h('h2', { className: 'stage-banner__title' }, '快速开始审核'),
                h('p', { className: 'stage-banner__desc' }, ' 先选择上级分类（危大 / 一般），再选择方案种类，一键上传并自动AI智能审核。 ')),
              h('div', { className: 'category-switch' }, [...LM_AUDIT_CATS].reverse().map(c =>
                h('button', { key: c.key, type: 'button', className: 'category-tab' + (cat === c.key ? ' active' : ''), onClick: () => setCat(c.key) }, c.label))),
              h('p', { className: 'category-tip' }, ' 当前分类：' + catLabel + '（共 ' + list.length + ' 个方案种类） '),
              h('div', { className: 'scheme-grid' }, list.map((sc, i) =>
                h('div', { key: sc.key + i, className: 'base-card', onClick: () => startConfig(sc) },
                  h('div', { className: 'base-card__head' }, h('div', { className: 'base-card__icon' }, h(LmIcon, { name: sc.icon, size: 24 }))),
                  h('div', { className: 'base-card__title' }, sc.name),
                  h('div', { className: 'base-card__subtitle' }, sc.planType),
                  h('div', { className: 'base-card__availability' }, h('span', { className: 'base-card__availability-dot' }), sc.available ? '可使用' : '暂不可用')))))
            : (view === 'config') ? h('div', { className: 'page-layout', style: { padding: '0' } },
                h('div', { className: 'page-head', style: { display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' } },
                  h('button', { className: 'page-back-btn', onClick: () => setView('flow') }, '‹'),
                  h('div', null, h('h1', { className: 'page-head__title', style: { margin: 0 } }, '文档上传'), h('p', { className: 'page-head__desc', style: { margin: '4px 0 0' } }, '上传施工方案文档，配置审核参数后开始AI智能审核。'))),
                h('label', { className: 'lm-upload-zone' },
                  h('input', { type: 'file', accept: '.docx', style: { display: 'none' }, onChange: (e) => chooseFile(e.target.files && e.target.files[0]) }),
                  h('div', { style: { fontSize: '42px', color: '#94a3b8' } }, '☁'),
                  h('div', { className: 'lm-upload-title' }, file ? file.name : '拖拽文件到此处'),
                  h('div', { className: 'lm-upload-desc' }, '或点击选择文件'),
                  h('div', { className: 'lm-upload-tip' }, '支持格式：.docx ｜ 文件不超过 100MB')),
                h('div', { className: 'lm-config-card' },
                  h('div', { className: 'lm-config-head' }, '审核配置'),
                  h('div', { className: 'lm-config-body' },
                    h('div', { className: 'lm-config-grid' },
                      h('div', null, h('span', { className: 'lm-label' }, '方案类型'), h('div', { className: 'lm-readonly' }, curScheme && curScheme.name || '')),
                      h('div', null, h('span', { className: 'lm-label' }, '方案性质'), h('div', { className: 'lm-readonly' }, schemeLevel === '2' ? '危大' : '一般')),
                      h('div', null, h('span', { className: 'lm-label' }, '适用审查规则'), h('div', { className: 'lm-readonly' }, group && group.groupName || '')),
                      h('button', { className: 'lm-picker', title: '查看审核项目', onClick: () => setShowItems(true) }, '☰')),
                    h('div', { className: 'lm-items-panel' },
                      h('div', { className: 't' }, '审核项目'),
                      h('div', { className: 'd' }, '规则来源于审查规则库，按当前方案类型自动匹配；点击右侧清单图标查看并勾选参与本次审核的项目。'),
                      h('div', { className: 'c' }, '审核项目：已选 ' + selectedItems.length + ' / ' + allItems.length + ' 项，已匹配审查要素：' + matchedCount + ' 项')),
                    h('div', { style: { display: 'flex', justifyContent: 'flex-end', marginTop: '16px' } },
                      h('button', { className: 'lm-btn-primary', disabled: busy, onClick: runAudit }, busy ? '审核中…' : '⚡ 开始审核')))))
            : (view === 'stage') ? h('div', null,
                h('div', { className: 'page-head', style: { display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' } },
                  h('button', { className: 'page-back-btn', onClick: () => setView('config') }, '‹'),
                  h('div', null, h('h1', { className: 'page-head__title', style: { margin: 0 } }, '审核结果'), h('p', { className: 'page-head__desc', style: { margin: '4px 0 0' } }, (report && report.name) || '')),),
                report ? h('div', null,
                  h('div', { style: { display: 'flex', gap: '12px', marginBottom: '16px' } },
                    h('div', { className: 'lm-config-card', style: { flex: 1, margin: 0, padding: '16px' } }, h('b', null, '状态'), h('div', null, LM_AUDIT_STATUS[report.status])),
                    h('div', { className: 'lm-config-card', style: { flex: 1, margin: 0, padding: '16px' } }, h('b', null, 'P0 严重'), h('div', { style: { color: '#dc2626' } }, report.counts.P0)),
                    h('div', { className: 'lm-config-card', style: { flex: 1, margin: 0, padding: '16px' } }, h('b', null, 'P1 重要'), h('div', { style: { color: '#d97706' } }, report.counts.P1)),
                    h('div', { className: 'lm-config-card', style: { flex: 1, margin: 0, padding: '16px' } }, h('b', null, '已扫描要素'), h('div', null, report.ruleCount))),
                  h('div', { className: 'lm-config-card' }, h('div', { className: 'lm-config-head' }, '审核问题清单（' + report.issues.length + ' 条）'),
                    h('div', { className: 'lm-config-body' }, report.issues.length ? report.issues.map((it, i) =>
                      h('div', { key: i, className: 'lm-check', style: { cursor: 'default' } },
                        h('span', { style: { color: it.level === 'P0' ? '#dc2626' : it.level === 'P1' ? '#d97706' : '#2563eb', fontWeight: 700 } }, it.level),
                        h('div', null, h('b', null, it.itemName + ' · ' + it.label), h('span', null, it.detail), h('span', null, '依据：' + it.basis))))
                      : h('div', { className: 'lm-items-panel', style: { color: '#16a34a' } }, '本地体检未检出确定性违规；正式 AI 审核请点击源平台「开始审核」。'))))
                : h('div', { className: 'lm-items-panel' }, '正在解析文档并逐项匹配审查要素…'))
            : (view === 'records') ? h('div', null,
                h('div', { className: 'stage-banner' }, h('h2', { className: 'stage-banner__title' }, '审核记录'), h('p', { className: 'stage-banner__desc' }, '本地审核记录与报告留痕，可追溯方案类型、审查要素与问题清单。')),
                h('div', { className: 'lm-config-card' }, h('div', { className: 'lm-config-head' }, '共 ' + records.length + ' 条'),
                  h('div', { className: 'lm-config-body' }, records.length ? records.map((r, i) =>
                    h('div', { key: r.id || i, className: 'lm-check', onClick: () => { setReport(r); setView('stage'); } },
                      h('div', null, h('b', null, r.name + ' · ' + (r.schemeName || '')),
                        h('span', null, r.time + ' ｜ ' + r.levelLabel + ' ｜ P0 ' + r.counts.P0 + ' / P1 ' + r.counts.P1 + ' / P2 ' + r.counts.P2))))
                    : h('div', { className: 'lm-items-panel' }, '暂无审核记录'))))
            : null),
    showItems ? h('div', { className: 'lm-dialog-mask', onClick: () => setShowItems(false) },
      h('div', { className: 'lm-dialog', onClick: (e) => e.stopPropagation() },
        h('div', { className: 'lm-dialog-hd' }, h('b', null, '审核项目'), h('button', { className: 'lm-picker', onClick: () => setShowItems(false) }, '×')),
        h('p', { style: { margin: '0 0 12px', fontSize: '13px', color: '#64748b' } }, '以下为当前审查规则下可勾选的审核项目；勾选结果将用于本次「开始审核」统计。'),
        secs.map((sec) => h('div', { key: sec.auditType, className: 'lm-dialog-sec' },
          h('div', { className: 'lm-dialog-sec-t' }, h('span', null, sec.auditTypeName), h('span', null, (sec.items || []).length + ' 项')),
          (sec.items || []).map((it) => {
            const on = selectedItems.indexOf(it.itemCode) >= 0;
            const desc = '包含' + (Number(it.rows && it.rows.length) || it.enabledElementCount || 0) + '项审核内容：' + (it.remark || '');
            return h('label', { key: it.itemCode, className: 'lm-check' },
              h('input', { type: 'checkbox', checked: on, onChange: (e) => setSelectedItems((prev) => e.target.checked ? prev.concat([it.itemCode]) : prev.filter(x => x !== it.itemCode)) }),
              h('div', null, h('b', null, it.itemName), h('span', null, desc)));
          }))),
        h('div', { className: 'lm-dialog-ft' },
          h('button', { className: 'lm-btn-ghost', onClick: () => setShowItems(false) }, '取消'),
          h('button', { className: 'lm-btn-primary', onClick: () => setShowItems(false) }, '完成'))))
      : null)
  );
}


    function DesktopApp() {
      useLocaleTick();
      const lang = isZh(langOf()) ? 'zh' : 'en';
      
      return h('div', { className: 'ewb-root', style: { minHeight: '100%' } },
        h('style', null, String(CSS)),
        h('div', { className: 'ewb-page ewb-page-wide' },
          h('header', { className: 'ewb-head ewb-head-slim' },
            h('div', { className: 'ewb-head-brandline' },
              h('h1', { className: 'ewb-title' }, '方案审核'))),
          h('div', { className: 'ewb-shell' },
            h('div', { className: 'ewb-main' },
              h(LmAuditPane, { lang: lang })))));
    }
    return DesktopApp;
  }
});
