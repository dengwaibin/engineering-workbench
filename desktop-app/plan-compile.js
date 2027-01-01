window.__ModuleLoader__.load({
  id: '@local/plan-compile',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const useState = React.useState, useEffect = React.useEffect, useCallback = React.useCallback, useRef = React.useRef, useMemo = React.useMemo;
    const DSH_DESKTOP = true;
    const APP_SLUG = 'plan-compile';

    const __G = () => window.__coreScope || {};
    const LM_AUDIT_CSS = __G().LM_AUDIT_CSS;
    const LM_ICON_PATHS = __G().LM_ICON_PATHS;
    const lmRuleGroupFor = (...a) => __G().lmRuleGroupFor(...a);
    const lmFlattenRows = (...a) => __G().lmFlattenRows(...a);
    const lmLoadDocxText = (...a) => __G().lmLoadDocxText(...a);
    const lmScanText = (...a) => __G().lmScanText(...a);
    const ewbResolveCompileRuleChain = (...a) => __G().ewbResolveCompileRuleChain(...a);
    const _ewbTemplateRuleSetFor = (...a) => __G()._ewbTemplateRuleSetFor(...a);
    const _ewbBindForTpl = (...a) => __G()._ewbBindForTpl(...a);
    const _ewbChaptersFromTpl = (...a) => __G()._ewbChaptersFromTpl(...a);
    const _ewbNormChapter = (...a) => __G()._ewbNormChapter(...a);
    const _ewbOneLine = (...a) => __G()._ewbOneLine(...a);
    const _ewbPickLines = (...a) => __G()._ewbPickLines(...a);
    const _ewbSharedChapterRows = (...a) => __G()._ewbSharedChapterRows(...a);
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
    const SA_KEY = 'scheme-audit';
    const PLATFORM = 'http://123.125.74.221:8080';
    const AUDIT_ENTRY = PLATFORM + '/workbench/audit/AuditFlow';
    // 编制入口地址保留作注释说明：平台编制接口 403，现改走本地面板，不再当 iframe 用。
    const COMPOSE_ENTRY = PLATFORM + '/workbench/compose';
    const USER = '17688982638';
    const PASS = 'wb199192';

    // 6 维度体检项：来自平台规则库逆向导出，写死为常量，不内联 100KB JSON。
    const DIMENSIONS = [
      { name: '结构完整性', checkFields: ['方案模板(48号文)', '缺陷清单', '专家意见'] },
      { name: '常规错误', checkFields: ['目录序号连续性', '图像序号连续性', '表格序号连续性', '标题序号连续性', '时间逻辑顺序', '错别字'] },
      { name: '上下文内容一致性', checkFields: ['机械数量', '材料数量', '工艺参数', '计算书参数', '时间前后一致性', '人名前后一致性'] },
      { name: '资源配置合理性', checkFields: ['机械数量合理性', '材料型号准确性', '材料数量合规性'] },
      { name: '引用规范完整性', checkFields: ['国家行政文件', '地方行政文件', '国家规范', '行业规范', '地方规范', '企业规范'] },
      { name: '内容合规性', checkFields: ['国家行政文件', '地方行政文件', '国家标准', '行业标准', '地方标准', '企业规范'] }
    ];
    // 方案类型下拉项：来自平台规则库精简导出 rules_compact.json 的 26 个类型
    const SCHEME_TYPES = [
      '基坑土方开挖、支护及降水施工方案（支护桩型）',
      '基坑土方开挖、支护及降水施工方案（放坡喷锚型）',
      '盘扣式脚手架模板工程施工方案',
      '扣件式脚手架模板工程施工方案',
      '工字钢悬挑脚手架施工方案',
      '施工升降机安装与拆卸施工方案',
      '履带吊安装与拆卸施工方案',
      '高处作业吊篮安装与拆卸施工方案',
      '幕墙工程施工方案',
      '钢结构安装工程施工方案',
      '临时用电施工方案',
      '附着式升降脚手架施工方案',
      '板式塔吊基础施工方案',
      '桩基础塔吊基础施工方案',
      '临时用水、临时消防施工方案',
      '大体积混凝土工程施工方案',
      '通用类施工方案',
      '住宅工程施工组织设计',
      '商业商场工程施工组织设计',
      '有限空间施工方案',
      '移动操作平台施工方案',
      '办公写字楼工程施工组织设计',
      '医疗卫生建筑施工组织设计',
      '落地式脚手架施工方案',
      '塔式起重机安装施工方案',
      '塔式起重机拆卸施工方案'
    ];

    const SA_CSS = `
.sa-wrap{display:flex;flex-direction:column;height:100%;min-height:420px;box-sizing:border-box;
  font-family:inherit;color:var(--dsw-alias-fg-default,var(--dsh-fg,inherit));}
.sa-card{margin:10px;border:1px solid var(--dsw-alias-border,rgba(128,128,128,.24));
  border-radius:10px;padding:10px 12px;background:var(--dsw-alias-bg-subtle,rgba(128,128,128,.06));flex:0 0 auto;}
.sa-title{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:600;margin-bottom:8px;}
.sa-dot{width:8px;height:8px;border-radius:50%;background:#e0a02c;display:inline-block;}
.sa-row{display:flex;align-items:center;gap:6px;font-size:12px;margin:5px 0;}
.sa-k{opacity:.7;min-width:42px;}
.sa-v{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;flex:1;word-break:break-all;}
.sa-btn{border:1px solid var(--dsw-alias-border,rgba(128,128,128,.3));
  background:var(--dsw-alias-bg-default,transparent);color:inherit;border-radius:7px;
  padding:4px 9px;font-size:12px;cursor:pointer;line-height:1.4;}
.sa-btn:hover{border-color:#3a6df0;}
.sa-btn.primary{background:#3a6df0;color:#fff;border-color:#3a6df0;}
.sa-tabs{display:flex;gap:6px;padding:0 10px 8px;flex:0 0 auto;}
.sa-tab{flex:1 1 0;text-align:center;border:1px solid var(--dsw-alias-border,rgba(128,128,128,.3));
  background:var(--dsw-alias-bg-default,transparent);color:inherit;border-radius:7px;
  padding:6px 9px;font-size:13px;cursor:pointer;line-height:1.4;}
.sa-tab:hover{border-color:#3a6df0;}
.sa-tab.active{background:#3a6df0;color:#fff;border-color:#3a6df0;font-weight:600;}
.sa-tip{font-size:11px;opacity:.72;margin-top:8px;line-height:1.6;}
.sa-toolbar{display:flex;gap:6px;flex-wrap:wrap;padding:0 10px 8px;flex:0 0 auto;}
.sa-frame-box{flex:1 1 auto;margin:0 10px 10px;border:1px solid var(--dsw-alias-border,rgba(128,128,128,.24));
  border-radius:10px;overflow:hidden;min-height:360px;background:#fff;}
.sa-frame{width:100%;height:100%;min-height:360px;border:0;display:block;}
.sa-toast{position:sticky;bottom:8px;align-self:center;background:#3a6df0;color:#fff;
  padding:6px 14px;border-radius:20px;font-size:12px;box-shadow:0 4px 16px rgba(0,0,0,.2);}
/* 本地编制面板 */
.cp-wrap{flex:1 1 auto;margin:0 10px 10px;overflow:auto;border:1px solid var(--dsw-alias-border,rgba(128,128,128,.24));
  border-radius:10px;padding:10px 12px;background:var(--dsw-alias-bg-subtle,rgba(128,128,128,.04));}
.cp-tip{font-size:11px;opacity:.78;line-height:1.6;margin-bottom:8px;}
.cp-form{display:flex;flex-direction:column;gap:8px;}
.cp-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;}
.cp-field{display:flex;flex-direction:column;gap:3px;font-size:12px;min-width:0;}
.cp-field label{opacity:.75;}
.cp-input,.cp-textarea{width:100%;box-sizing:border-box;border:1px solid var(--dsw-alias-border,rgba(128,128,128,.3));
  background:var(--dsw-alias-bg-default,transparent);color:inherit;border-radius:6px;
  padding:5px 7px;font:inherit;font-size:12px;}
.cp-textarea{min-height:140px;resize:vertical;line-height:1.5;}
.cp-row{display:flex;gap:6px;flex-wrap:wrap;}
.cp-result{margin-top:12px;border-top:1px solid var(--dsw-alias-border,rgba(128,128,128,.24));padding-top:10px;}
.cp-result-head{display:flex;align-items:center;gap:8px;margin-bottom:8px;}
.cp-result-title{font-size:13px;font-weight:600;}
.cp-tag{font-size:11px;padding:1px 7px;border-radius:10px;background:rgba(58,109,240,.14);
  color:#3a6df0;border:1px solid rgba(58,109,240,.3);}
.cp-tag.warn{background:rgba(224,160,44,.14);color:#e0a02c;border-color:rgba(224,160,44,.4);}
.cp-dim{margin:6px 0;}
.cp-dim-title{font-size:12px;font-weight:600;margin:4px 0;}
.cp-item{display:flex;gap:6px;align-items:flex-start;font-size:12px;padding:2px 0;}
.cp-item.ok .cp-mark{color:#2e9e5b;}
.cp-item.warn .cp-mark{color:#e0a02c;}
.cp-item.unknown .cp-mark{color:#9aa0a6;}
.cp-fname{min-width:110px;}
.cp-issue{flex:1;opacity:.86;line-height:1.5;word-break:break-word;}
.cp-summary{margin-top:10px;border-top:1px dashed var(--dsw-alias-border,rgba(128,128,128,.3));padding-top:8px;}
.cp-details{font-size:12px;margin-top:8px;}
.cp-md{white-space:pre-wrap;word-break:break-word;font-size:11px;line-height:1.5;
  max-height:240px;overflow:auto;background:rgba(128,128,128,.08);border-radius:6px;padding:8px;}
`;
    function MethodCompilePane(props) {
      const { lang } = props;
      const zh = lang === 'zh';
      const [scheme, setScheme] = useState('cscec');
      const [grade, setGrade] = useState('B');
      const sch = METHOD_SCHEMES[scheme] || METHOD_SCHEMES[DEFAULT_METHOD_SCHEME];
      const [chapters, setChapters] = useState(() => METHOD_SCHEMES[DEFAULT_METHOD_SCHEME].chapters.map((c) => c.id));
      const [form, setForm] = useState({ project: '', ptype: '', location: '', unit: '中建八局', author: '', date: '', scope: '', baseline: '', output_dir: '' });
      const [paramsText, setParamsText] = useState('');
      const [hazardText, setHazardText] = useState('');
      const [busy, setBusy] = useState(false);
      const [result, setResult] = useState(null);
      const [err, setErr] = useState('');
      const [ownStep, setOwnStep] = useState(0);
      const step = props.step || ownStep;
      const setStep = props.setStep || setOwnStep;
      const [selTpl, setSelTpl] = useState(null);
      const [ruleChapter, setRuleChapter] = useState('');
      /* [方案台账联动 2026-12-31] */
      const [ledgerItems, setLedgerItems] = useState([]);
      const [ledgerItemId, setLedgerItemId] = useState('');
      const [ledgerProjId, setLedgerProjId] = useState('');
      const [, setPlanDataTick] = useState(0);
      useEffect(() => {
        let alive = true;
        try {
          if (typeof loadPlanData === 'function') {
            loadPlanData().then(function () { if (alive) setPlanDataTick(function (v) { return v + 1; }); }).catch(function () {});
          }
        } catch (e) {}
        return function () { alive = false; };
      }, []);
      useEffect(() => {
        try {
          var pr = (typeof window !== 'undefined' && window.__engGetProject) ? window.__engGetProject() : null;
          var pid = pr && pr.id ? pr.id : '';
          if (!pid) return;
          setLedgerProjId(pid);
          window.__engApi('/api/plan/ledger?projectId=' + encodeURIComponent(pid)).then(function (r) {
            var d = r && r.data ? r.data : null;
            if (d && d.items) setLedgerItems(d.items);
          }).catch(function () {});
          var raw = localStorage.getItem('ewb.ledger.pick');
          if (raw) {
            localStorage.removeItem('ewb.ledger.pick');
            var pk = JSON.parse(raw);
            if (pk && pk.projectId === pid) {
              setLedgerItemId(pk.itemId || '');
              setForm(function (f) {
                return Object.assign({}, f, {
                  project: pk.project || pk.projectName || f.project,
                  ptype: pk.ptype || f.ptype,
                  scope: pk.scope || f.scope,
                  author: pk.compiler || f.author,
                  location: pk.location || f.location
                });
              });
              if (pk.itemId) window.__ewbLedgerItemId = pk.itemId;
            }
          }
        } catch (e) {}
      }, []);
      const ledgerProjName = () => {
        try { var pr = window.__engGetProject && window.__engGetProject(); return pr ? (pr.projectName || pr.name || '') : ''; } catch (e) { return ''; }
      };
      const applyLedgerItem = (iid) => {
        setLedgerItemId(iid);
        var it = (ledgerItems || []).filter(function (x) { return x.id === iid; })[0];
        if (!it) return;
        var pn = ledgerProjName() || '';
        var nm = it.name || '';
        var proj = (pn && nm.indexOf(pn) < 0 && nm.indexOf('施工组织设计') < 0) ? (pn + nm) : (nm || pn);
        setForm(function (f) {
          return Object.assign({}, f, {
            project: proj || f.project,
            ptype: it.ptype || it.category || f.ptype
          });
        });
      };
      /* [Agent 协同方案编制 2026-12-26] 中间产物与任务看板状态 */
      const [acRunId, setAcRunId] = useState('');
      const [acSpec, setAcSpec] = useState(null);
      const [acFacts, setAcFacts] = useState(null);
      const [acChapters, setAcChapters] = useState([]);
      const [acQa, setAcQa] = useState(null);
      const [acDeliver, setAcDeliver] = useState(null);
      const [acJobs, setAcJobs] = useState([]);
      const [acBusy, setAcBusy] = useState(false);
      const [drawingsText, setDrawingsText] = useState('');
      const [citationsText, setCitationsText] = useState('');
      /* [Word 预览交互编辑 2026-12-29 · 2027-01-01 增强为真实交互编制] */
      const [pvModel, setPvModel] = useState(null);
      const [pvPath, setPvPath] = useState(props.initialEditPath || '');
      const [pvBusy, setPvBusy] = useState(false);
      const [pvErr, setPvErr] = useState('');
      const [pvInfo, setPvInfo] = useState('');
      const [pvEdits, setPvEdits] = useState({});
      const [pvTableEdits, setPvTableEdits] = useState({});
      const [pvStyleEdits, setPvStyleEdits] = useState({});
      const [pvTableOps, setPvTableOps] = useState([]);
      const [pvInserts, setPvInserts] = useState([]);
      const [pvDeletes, setPvDeletes] = useState({});
      const [pvFind, setPvFind] = useState('');
      const [pvReplace, setPvReplace] = useState('');
      const [pvAudit, setPvAudit] = useState(null);
      const [pvActiveBid, setPvActiveBid] = useState(null);
      /* [Mermaid 流程图能力状态：仅用于编制链路附图，不作为独立绘图页] */
      const [dgHealth, setDgHealth] = useState(null);
      useEffect(() => {
        if (typeof hostGet !== 'function' || !API.planDiagramHealth) return;
        hostGet(API.planDiagramHealth).then((r) => {
          const d = r && r.data ? r.data : r;
          if (d && d.ok) setDgHealth(d.data || d);
        }).catch(() => {});
      }, []);
      const acPost = async (op, body) => {
        const r = await hostPost(API.agentCompile + op, body);
        if (!r || r.ok === false) throw new Error((r && r.error) || (op + ' 失败'));
        return r;
      };
      const acJob = (agent, status, detail) => setAcJobs((list) => list.concat([{ agent, status, detail, ts: Date.now() }]));
      const deliverDoc = () => {
        const a = acDeliver || null;
        if (!a) return null;
        const b = a.data ? a.data : a;
        return (b && b.data && b.data.ok) ? b.data : b;
      };
      const runAgentPipeline = async () => {
        setAcBusy(true); setErr(''); setAcJobs([]); setAcChapters([]); setAcQa(null); setAcDeliver(null);
        try {
          const runId = 'ac-' + Date.now().toString(36);
          setAcRunId(runId);
          const selectedChapterSpecs = (() => {
            const fromLm = (lmCompileRules || []).map((c, i) => Object.assign({}, c, { id: 'ch' + (i + 1), key: 'ch' + (i + 1), title: c.name }));
            const fromMethod = sch.chapters.map((c) => ({ id: c.id, key: c.id, title: c.zh, requirement: c.zhHint || '', basis: '', selfcheck: '', redline: '', tables: '' }));
            const fromRules = (rulesForGrade || []).map((c) => Object.assign({}, c, { id: 'ch' + c.seq, key: 'ch' + c.seq, title: c.name }));
            let picked = [];
            if (isTplRuleSet) {
              picked = fromRules.filter((c) => chapters.indexOf(c.id) >= 0);
              if (!picked.length) picked = fromRules.filter((c) => c.variant !== true && c.defaultOn !== false);
              if (!picked.length) picked = fromRules;
            } else {
              if (fromLm.length) picked = fromLm.filter((c) => chapters.indexOf(c.id) >= 0);
              if (!picked.length) picked = fromMethod.filter((c) => chapters.indexOf(c.id) >= 0);
              if (!picked.length) picked = fromRules.filter((c) => chapters.indexOf(c.id) >= 0);
              if (!picked.length) picked = fromLm.length ? fromLm : (fromMethod.length ? fromMethod : fromRules);
            }
            return picked.map((c, i) => Object.assign({}, c, { no: c.no || (i + 1) }));
          })();
          const chapterTitles = selectedChapterSpecs.map((c) => c.title);
          const templatePath = (curTpl && curTpl.path) || (selTpl && selTpl.path) || '';
          const templateName = (activeScheme && activeScheme.name) || (curTpl && (curTpl.name || curTpl.type)) || (selTpl && selTpl.name) || '';
          const info = Object.assign({}, form, {
            params: String(paramsText || '').split(/\r?\n/).map((x) => x.trim()).filter(Boolean).map((x) => x.split('|').map((y) => y.trim())),
            hazards: String(hazardText || '').split(/\r?\n/).map((x) => x.trim()).filter(Boolean).map((x) => x.split('|').map((y) => y.trim())),
          });
          const drawings = String(drawingsText || '').split(/\r?\n/).map((x) => x.trim()).filter(Boolean).map((x) => ({ path: x }));
          const citations = String(citationsText || '').split(/\r?\n/).map((x) => x.trim()).filter(Boolean).map((x) => ({ code: x.split('|')[0], article: x.split('|')[1] || '', excerpt: x.split('|')[2] || '' }));
          const rs = await acPost('spec', {
            runId, grade, scheme, schemeKey: lmSchemeKey, ruleGroup: (lmRuleGroup && lmRuleGroup.groupName) || '',
            schemeName: templateName, templatePath, templateName,
            chapters: selectedChapterSpecs, chapterRules: selectedChapterSpecs, chapterTitles,
            project: form.project, output_dir: form.output_dir,
          });
          const spec = rs.data; setAcSpec(spec); acJob('A1 模板解析', '完成', '章节 ' + (spec.chapters || []).length + ' · 模板 ' + (templateName || '默认母版'));
          const rf = await acPost('facts', { runId, info, drawings, citations });
          setAcFacts(rf.data); acJob('A2/A3/A4 取证', '完成', '事实 ' + ((rf.data.factBase.facts || []).length) + ' · 缺口 ' + ((rf.data.factBase.gaps || []).length) + ' · 冲突 ' + ((rf.data.factBase.conflicts || []).length));
          const chapList = [];
          for (const c of (spec.chapters || [])) {
            const rc = await acPost('chapter', { runId, chapterKey: c.key, templateSpec: spec, factBase: rf.data.factBase });
            chapList.push(rc.data); setAcChapters(chapList.slice());
            acJob('A5/A6/A7 ' + c.key, rc.data.visualPass ? '完成' : '待补表格', '证据 ' + Math.round((rc.data.evidenceCoverage || 0) * 100) + '% · 表' + rc.data.visualActual.tables);
          }
          const rq = await acPost('qa', { runId, templateSpec: spec, factBase: rf.data.factBase });
          setAcQa(rq.data); acJob('A8 合规审查', rq.data.canSubmit ? '通过' : '初稿可生成/待整改', '问题 ' + rq.data.issueCount + ' · P0 ' + rq.data.p0);
          const rd = await acPost('deliver', {
            runId, templateSpec: spec, info, drawings, citations, project: form.project, output_dir: form.output_dir,
            scheme, grade, schemeKey: lmSchemeKey, ruleGroup: (lmRuleGroup && lmRuleGroup.groupName) || '',
            templatePath, master: templatePath, templateName,
            chapters: selectedChapterSpecs.map((c) => c.id), chapterTitles, chapterSpecs: selectedChapterSpecs,
          });
          setAcDeliver(rd.data); acJob('A9 排版交付', rd.data.data && rd.data.data.ok ? '完成' : '失败', (rd.data.data && rd.data.data.name) || (rd.data.data && rd.data.data.error) || '');
          setStep(5);
        } catch (e) { setErr(String(e && e.message || e)); }
        finally { setAcBusy(false); }
      };
      const resetPvEdits = () => {
        setPvEdits({}); setPvTableEdits({}); setPvStyleEdits({}); setPvTableOps([]);
        setPvInserts([]); setPvDeletes({}); setPvAudit(null); setPvActiveBid(null);
      };
      const loadPreview = async (p) => {
        const path = p || '';
        if (!path) { setPvErr('没有可预览的 Word 文件路径'); return; }
        setPvBusy(true); setPvErr(''); setPvInfo('');
        try {
          const r = await hostGet(API.planDocxPreview, { path: path });
          const m = r && r.data ? r.data : r;
          if (!m || !m.ok) throw new Error((m && m.error) || '预览失败');
          setPvModel(m); setPvPath(m.relPath || path);
          resetPvEdits();
        } catch (e) { setPvErr(String((e && e.message) || e)); }
        setPvBusy(false);
      };
      /* 读取界面上当前可见的编辑结果（含仍在输入、尚未失焦的段落/单元格），保证 Ctrl+S 或按钮保存不丢最后一段 */
      const readLivePv = () => {
        const edits = Object.assign({}, pvEdits);
        const tableMap = {};
        const insertsMap = {};
        try {
          const blks = document.querySelectorAll('.wpv-blk[data-bid]');
          Array.prototype.forEach.call(blks, (el) => {
            const bid = String(el.getAttribute('data-bid') || '');
            if (!bid) return;
            const orig = String(el.getAttribute('data-orig') || '');
            const tx = String(el.innerText || '').replace(/\n+$/g, '');
            if (tx === orig) delete edits[bid]; else edits[bid] = tx;
          });
          const tds = document.querySelectorAll('.wpv-td[data-key]');
          Array.prototype.forEach.call(tds, (el) => {
            const k = String(el.getAttribute('data-key') || '');
            if (!k) return;
            const orig = String(el.getAttribute('data-orig') || '');
            const tx = String(el.innerText || '').replace(/\n+$/g, '');
            if (tx !== orig) tableMap[k] = tx;
          });
          const insEls = document.querySelectorAll('.wpv-ins-blk[data-ins]');
          Array.prototype.forEach.call(insEls, (el) => {
            const idx = Number(el.getAttribute('data-ins'));
            if (!isNaN(idx)) insertsMap[idx] = String(el.innerText || '').replace(/\n+$/g, '');
          });
        } catch (e) {}
        const inserts = pvInserts.map((x, i) => Object.assign({}, x, { text: insertsMap[i] != null ? insertsMap[i] : (x.text || '') }));
        return { edits: edits, tableEdits: tableMap, inserts: inserts };
      };
      /* 结构化操作前先把当前界面上的文字（含未失焦）收进状态，避免改样式/插段/增删行时丢失刚输入的内容 */
      const syncLivePv = () => {
        try {
          if (document.activeElement && document.activeElement.blur && document.activeElement.classList && (document.activeElement.classList.contains('wpv-blk') || document.activeElement.classList.contains('wpv-td'))) document.activeElement.blur();
          const live = readLivePv();
          setPvEdits(live.edits);
          setPvTableEdits(live.tableEdits);
          setPvInserts(live.inserts);
          return live;
        } catch (e) { return { edits: pvEdits, tableEdits: pvTableEdits, inserts: pvInserts }; }
      };
      const savePreview = async (withAudit) => {
        try { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); } catch (e) {}
        const live = readLivePv();
        const edits = live.edits;
        const tableEdits = Object.keys(live.tableEdits).map((k) => { const q = k.split(':'); return { b: Number(q[0]), r: Number(q[1]), c: Number(q[2]), text: live.tableEdits[k] }; });
        const inserts = live.inserts.filter((x) => String(x.text || '').trim()).map((x) => ({ after: x.after, text: x.text, style: x.style || 'p' }));
        const deletes = Object.keys(pvDeletes).filter((k) => pvDeletes[k]).map(Number);
        const blockStyles = Object.keys(pvStyleEdits).map((k) => ({ bid: Number(k), style: pvStyleEdits[k] }));
        const tableOps = pvTableOps.slice();
        const totalN = Object.keys(edits).length + tableEdits.length + inserts.length + deletes.length + blockStyles.length + tableOps.length;
        if (!totalN) { setPvInfo('没有检测到修改项，无需保存'); return; }
        const cur = pvPath || (pvModel && pvModel.relPath) || '';
        if (!cur) { setPvErr('缺少预览文件路径'); return; }
        setPvBusy(true); setPvErr(''); setPvInfo('');
        try {
          const r = await hostPost(API.planDocxEdit, { path: cur, edits: edits, tableEdits: tableEdits, inserts: inserts, deletes: deletes, blockStyles: blockStyles, tableOps: tableOps });
          const d = r && r.data ? r.data : r;
          if (!d || !d.ok) throw new Error((d && d.error) || '保存失败');
          const ch = d.changed || {};
          const msg = '已生成新版本：' + d.name + '（段落 ' + (ch.paragraphs || 0) + ' · 样式 ' + (ch.styled || 0) + ' · 表格单元格 ' + (ch.cells || 0) + ' · 表格行 +' + (ch.rowsAdded || 0) + '/-' + (ch.rowsDeleted || 0) + ' · 新增段落 ' + (ch.inserted || 0) + ' · 删除段落 ' + (ch.deleted || 0) + (ch.skipped ? ' · 跳过 ' + ch.skipped : '') + '）';
          const newRel = d.relPath || d.previewPath || '';
          const newAbs = d.file || d.absPath || '';
          setAcDeliver((old) => {
            if (!old) return old;
            const doc = old.data && old.data.ok !== undefined ? old.data : old;
            const nd = Object.assign({}, doc, { file: newRel, path: newRel, previewPath: newRel, absPath: newAbs || doc.absPath || '', downloadUrl: d.downloadUrl || doc.downloadUrl, name: d.name || doc.name, bytes: d.bytes || doc.bytes, editedFrom: doc.file || doc.path || '' });
            return old.data && old.data.ok !== undefined ? Object.assign({}, old, { data: nd }) : nd;
          });
          setResult((old) => old ? Object.assign({}, old, { file: newRel, path: newRel, previewPath: newRel, downloadUrl: d.downloadUrl || old.downloadUrl, name: d.name || old.name, bytes: d.bytes || old.bytes }) : old);
          await loadPreview(newRel);
          setPvInfo(msg);
          if (withAudit) {
            try {
              const rawAudit = await hostPost(API.planAudit, { docx: newAbs });
              const a = rawAudit && rawAudit.data ? rawAudit.data : rawAudit;
              setPvAudit(a && a.ok ? a : { ok: false, error: (a && a.error) || '体检失败' });
            } catch (ae) { setPvAudit({ ok: false, error: String((ae && ae.message) || ae) }); }
          }
        } catch (e) { setPvErr(String((e && e.message) || e)); }
        setPvBusy(false);
      };
      /* 查找替换：直接改段落/表格/新增段落，保存时统一回写 Word */
      const replaceAllInDoc = () => {
        const find = pvFind || '';
        if (!find) { setPvInfo('请先输入要查找的内容'); return; }
        try { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); } catch (e) {}
        const live = readLivePv();
        const rep = pvReplace == null ? '' : String(pvReplace);
        const blocks = (pvModel && pvModel.blocks) || [];
        let hits = 0;
        const nextEdits = Object.assign({}, live.edits);
        const nextTable = Object.assign({}, live.tableEdits);
        const countOcc = (s) => String(s || '').split(find).length - 1;
        blocks.forEach((b) => {
          if (b.type === 'image' || b.type === 'table') return;
          const orig = b.text || '';
          const cur = nextEdits[b.bid] != null ? nextEdits[b.bid] : orig;
          if (cur.indexOf(find) < 0) return;
          hits += countOcc(cur);
          const nv = cur.split(find).join(rep);
          if (nv === orig) delete nextEdits[b.bid]; else nextEdits[b.bid] = nv;
        });
        blocks.forEach((b) => {
          if (b.type !== 'table') return;
          const rows = b.rows || [];
          rows.forEach((row, r) => row.forEach((cell, c) => {
            const k = b.bid + ':' + r + ':' + c;
            const cur = nextTable[k] != null ? nextTable[k] : cell;
            if (cur.indexOf(find) < 0) return;
            hits += countOcc(cur);
            const nv = cur.split(find).join(rep);
            if (nv === cell) delete nextTable[k]; else nextTable[k] = nv;
          }));
        });
        const nextIns = live.inserts.map((x) => {
          const t = String(x.text || '');
          if (!t || t.indexOf(find) < 0) return x;
          hits += countOcc(t);
          return Object.assign({}, x, { text: t.split(find).join(rep) });
        });
        if (!hits) { setPvInfo('未找到「' + find + '」，未做替换'); return; }
        setPvEdits(nextEdits); setPvTableEdits(nextTable); setPvInserts(nextIns);
        setPvInfo('已替换 ' + hits + ' 处「' + find + '」为「' + rep + '」（尚未保存，确认后点保存生成新 Word）');
      };
      useEffect(() => {
        if (step !== 6 || pvModel || pvBusy) return;
        const dl = deliverDoc();
        const p = pvPath || (dl && (dl.previewPath || dl.file)) || '';
        if (p) loadPreview(p);
      }, [step]);
      /* [右侧栏「交互编辑」入口] 在方案编制页内直接把文档载入第 6 步编辑器 */
      useEffect(() => {
        const handler = (opts) => {
          const p = opts && (opts.path || opts.file);
          if (!p) return false;
          setPvPath(p); setPvModel(null); resetPvEdits(); setPvErr(''); setPvInfo('');
          if (step === 6) loadPreview(p); else setStep(6);
          return true;
        };
        window.__EWB_OPEN_PLAN_EDITOR__ = handler;
        return () => { if (window.__EWB_OPEN_PLAN_EDITOR__ === handler) { try { delete window.__EWB_OPEN_PLAN_EDITOR__; } catch (e) { window.__EWB_OPEN_PLAN_EDITOR__ = null; } } };
      }, [step]);
      /* Ctrl+S 保存新版本（含未失焦文字） */
      useEffect(() => {
        if (step !== 6) return;
        const onKey = (e) => {
          if ((e.ctrlKey || e.metaKey) && String(e.key || '').toLowerCase() === 's') {
            e.preventDefault();
            if (!pvBusy && pvModel) savePreview(false);
          }
        };
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
      }, [step, pvBusy, pvModel, pvPath, pvEdits, pvTableEdits, pvStyleEdits, pvTableOps, pvInserts, pvDeletes]);
      const [cdCatQuery, setCdCatQuery] = useState('');
      const [cdCatCode, setCdCatCode] = useState('');
      /* [点击模板自动进下一步 + 工作区文件识别填充 2026-12-24] */
      const [infoParse, setInfoParse] = useState(null);
      const [infoBusy, setInfoBusy] = useState(false);
      const [infoErr, setInfoErr] = useState('');
      const [wsErr, setWsErr] = useState('');
      const [selectedDoc, setSelectedDoc] = useState('');
      const pickTemplate = (tpl, goStep) => {
        setSelTpl(tpl || null);
        setCdCatCode((tpl && tpl.code && /^[CD]-\d\d$/.test(tpl.code)) ? tpl.code : '');
        const rs = (typeof _ewbTemplateRuleSetFor === 'function' && _ewbTemplateRuleSetFor({ selTpl: tpl || null })) || null;
        if (rs && rs.chapters && rs.chapters.length) {
          const defs = rs.chapters.filter((c) => c.variant !== true && c.defaultOn !== false).map((c) => 'ch' + c.seq);
          setChapters(defs.length ? defs : rs.chapters.map((c) => 'ch' + c.seq));
        }
        setRuleChapter('');
        setErr('');
        if (goStep) setStep(goStep);
      };
      /* [点击模板右侧预览 2026-12-31] 直接复用外壳右侧预览栏，按 .docx 原格式渲染模板 */
      const previewTemplate = (tpl) => {
        if (!tpl || !tpl.path) return;
        try {
          if (window.__engOpenPreview) window.__engOpenPreview({ path: tpl.path, name: tpl.name || tpl.templateName || '', ext: 'docx', editable: false });
        } catch (e) {}
      };
      const parseInfoText = (text, fname) => {
        const t = String(text || '');
        const line = (re) => { const m = t.match(re); return m ? String(m[1] || '').trim().slice(0, 160) : ''; };
        const hits = {
          project: line(/(?:工程名称|项目名称|工程|项目)[：:\s]*([^\r\n，,。；;]{2,60})/),
          ptype: line(/(?:工程类型|工程类别|结构形式|项目类型)[：:\s]*([^\r\n，,。；;]{2,40})/),
          location: line(/(?:工程地点|建设地点|项目地点|地点)[：:\s]*([^\r\n，,。；;]{2,60})/),
          unit: line(/(?:编制单位|施工单位|建设单位|总承包单位)[：:\s]*([^\r\n，,。；;]{2,60})/),
          author: line(/(?:编制人|编写人|编制人员)[：:\s]*([^\r\n，,。；;]{2,30})/),
          date: line(/(?:编制日期|日期)[：:\s]*([0-9]{4}[年./-][0-9]{1,2}[月./-][0-9]{1,2}日?)/),
          scope: line(/(?:施工范围|工程范围|承包范围|范围)[：:\s]*([^\r\n。；;]{2,120})/),
          baseline: line(/(?:进度基准|基准文件编号|基准计划)[：:\s]*([A-Za-z0-9_\-\.]{3,40})/),
        };
        const params = [];
        const paramLine = /([\u4e00-\u9fa5A-Za-z0-9_（）()·\-]{1,24})\s*[：:=]\s*([0-9]+(?:\.[0-9]+)?\s*(?:mm|cm|m|㎡|m2|m³|m3|t|kg|kN|kPa|MPa|%|天|d|层)?)/g;
        let m;
        while ((m = paramLine.exec(t)) && params.length < 12) {
          const key = m[1].trim();
          if (!/^(?:工程|项目|地点|日期|编制|施工单位|单位工程)$/.test(key)) params.push(key + '|' + (fname || '识别文件') + '|' + m[2].trim());
        }
        const hazardText = (t.match(/[^\r\n。；;]{0,30}(?:深基坑|高大模板|起重吊装|脚手架|塔吊|施工升降机|吊篮|有限空间|基坑支护|模板支撑)[^\r\n。；;]{0,40}/g) || []).slice(0, 8).join('\n');
        const filled = Object.keys(hits).filter((k) => hits[k]);
        return { hits: hits, params: params.join('\n'), hazards: hazardText, filled: filled, file: fname || '' };
      };
      const applyInfoParse = (p) => {
        if (!p) return;
        setForm((f) => Object.assign({}, f, Object.fromEntries(Object.keys(p.hits || {}).filter((k) => p.hits[k]).map((k) => [k, p.hits[k]]))));
        if (p.params) setParamsText((old) => old ? (old + '\n' + p.params) : p.params);
        if (p.hazards) setHazardText((old) => old ? (old + '\n' + p.hazards) : p.hazards);
        setInfoParse(p); setInfoErr('');
      };
      const readLocalDocx = async (file) => {
        if (!file) return;
        setInfoBusy(true); setInfoErr('');
        try {
          let text = '';
          if (typeof lmLoadDocxText === 'function') text = await lmLoadDocxText(file);
          if (!text && /\.txt|\.md$/i.test(file.name || '')) text = await file.text();          if (!text) throw new Error('未能从文件提取文字，请换 .docx 或手动填写');
          applyInfoParse(parseInfoText(text, file.name));
        } catch (e) { setInfoErr(String(e && e.message || e)); }
        finally { setInfoBusy(false); }
      };
      useEffect(() => { if (typeof window === 'undefined') return; if (step === 3) { window.__ewbRightSidebarHandlers = { pick: pickWorkspaceDoc }; return () => { if (window.__ewbRightSidebarHandlers && window.__ewbRightSidebarHandlers.pick === pickWorkspaceDoc) delete window.__ewbRightSidebarHandlers; }; } }, [step]);
      const pickWorkspaceDoc = async (file) => {
        if (!file || !file.path) return;
        setSelectedDoc(file.path); setInfoBusy(true); setInfoErr('');
        try {
          const name = file.name || '';
          const r = await lmReadWorkspaceFile(file.path);
          let text = '';
          if (/\.(txt|md)$/i.test(name)) {
            text = r.text;
          } else if (/\.docx$/i.test(name)) {
            const bytes = r.bytes;
            if (bytes && bytes.length) {
              text = await lmUnzipDocxBytes(bytes);
            }
            if (!text) throw new Error('已选中 ' + name + '（DSH 工作区文件）；点「＋ 选择电脑文件识别填充」选此文件即可识别');
          } else {
            setInfoErr('已选中 ' + name + '（图纸/模型文件）；可点「＋ 选择电脑文件识别填充」选 .docx 文档识别');
            return;
          }
          if (!text) throw new Error('文件内容为空');
          applyInfoParse(parseInfoText(text, name));
        } catch (e) { setInfoErr(String(e && e.message || e)); }
        finally { setInfoBusy(false); }
      };      /* [方案类型匹配编制规则 2026-12-24] 与方案审核共用 LM_AUDIT_SCHEMES / lmRuleGroupFor */
      const [lmCat, setLmCat] = useState('2');
      const [lmSchemeKey, setLmSchemeKey] = useState('');
      const [activeScheme, setActiveScheme] = useState(null);
      const [pmPhase, setPmPhase] = useState('init');
      const setF = (k, v) => setForm((f) => Object.assign({}, f, { [k]: v }));
      const switchScheme = (sid) => { setScheme(sid); setChapters(METHOD_SCHEMES[sid].chapters.map((c) => c.id)); };
      const startLmScheme = (sc) => {
        const scGrade = sc.planType === '施组' ? 'A' : (sc.category === '2' ? 'B' : 'C');
        setLmSchemeKey(sc.key); setLmCat(sc.category); setGrade(scGrade);
        setSelTpl(null); setCdCatCode(''); setActiveScheme(sc); setPmPhase('info');
        setChapters(Array.from({ length: sc.category === '2' ? 11 : 10 }, (_, i) => 'ch' + (i + 1)));
        const bind = (sfaBind && sfaBind.bindings || []).find((b) => (b.ruleGroups || []).some((g) => g && (g.indexOf(sc.name.replace(/施工方案|专项方案|工程施工/g, '')) >= 0 || sc.name.indexOf(g.replace(/施工方案|专项方案|规则库/g, '')) >= 0)));
        if (bind) setSelTpl({ code: bind.code, name: bind.templateName, path: bind.path, use: bind.gradeParagraph + '；绑定规则库：' + (bind.ruleGroups || []).join(' · ') });
        setStep(2);
      };
      const toggleChapter = (id) => setChapters((cs) => cs.indexOf(id) >= 0 ? cs.filter((x) => x !== id) : cs.concat([id]));
      const fullRules = getPlanRulesFull();
      const chRuleData = _planDataState.chRule;
      const chTplData = _planDataState.chTpl;
      const chSkillData = _planDataState.chSkill;
      const asArr = (v) => Array.isArray(v) ? v : (typeof v === 'string' ? [v] : []);
      const shortName = (s) => String(s || '').split(' — ')[0].replace(/^第[一二三四五六七八九十]+章\s*/, '').trim();
      const uniqLines = (s) => {
        const seen = new Set();
        return String(s || '').split('；').map((x) => x.trim()).filter((x) => {
          if (!x || seen.has(x)) return false;
          seen.add(x);
          return true;
        }).join('；');
      };
      const textOf = (v, sep) => asArr(v).map((x) => (typeof x === 'object' && x)
        ? [x.text, x.format, x.points, x.name, x.point].filter(Boolean).join(' ')
        : String(x || '')).filter(Boolean).join(sep || '；');
      const ruleSrc = (chRuleData && chRuleData.chapters && Object.values(chRuleData.chapters).length)
        ? Object.values(chRuleData.chapters).map((c, idx) => {
            const rawCid = c.chapter || ('ch' + (idx + 1));
            const cid = /^\d+$/.test(String(rawCid)) ? ('ch' + rawCid) : String(rawCid);
            const t = chTplData && chTplData.chapters && chTplData.chapters[cid];
            const sk = chSkillData && chSkillData.chapters && chSkillData.chapters[cid];
            return {
              name: shortName(c.name || (t && t.name)) || ('第' + (idx + 1) + '章'),
              requirement: uniqLines(textOf(c.requirements)),
              basis: uniqLines([t && t.source_spec, t && t.body_format, textOf(c.sections && c.sections.map((x) => x.format))].filter(Boolean).join('；')),
              selfcheck: uniqLines([textOf(sk && sk.acceptance), textOf(c.sections && c.sections.map((x) => x.points))].filter(Boolean).join('；')),
              redline: uniqLines([textOf(c.redlines), textOf(sk && sk.redline_gate)].filter(Boolean).join('；')),
              skillSteps: uniqLines(textOf(sk && sk.steps)),
              tables: asArr(t && t.tables).map((x) => (typeof x === 'object' && x) ? (x.name || x.id || '') : String(x || '')).filter(Boolean).join('、'),
              ledger: c.audit_style_ledger || null,
              elements: (chRuleData && chRuleData.audit_elements) || [],
              gates: (chRuleData && chRuleData.compile_gates) || null
            };
          })
        : ((fullRules && Array.isArray(fullRules.chapters) && fullRules.chapters.length)
          ? fullRules.chapters
          : ((getModuleRules()[grade] || {}).chapters || []).map((c) => ({ name: c.name, requirement: c.points, basis: c.basis })));
      /* [方案类型匹配编制规则 2026-12-24] 同方案审核：按方案类型取 RuleLibrary 专属规则组 + 模板绑定 */
      const lmSchemeList = (typeof LM_AUDIT_SCHEMES !== 'undefined' && LM_AUDIT_SCHEMES) ? LM_AUDIT_SCHEMES : [];
      const lmCatList = (typeof LM_AUDIT_CATS !== 'undefined' && LM_AUDIT_CATS) ? LM_AUDIT_CATS : [];
      const lmCurScheme = lmSchemeList.find((x) => x.key === lmSchemeKey && x.category === lmCat) || null;
      const lmRuleGroup = (typeof lmRuleGroupFor === 'function' && lmSchemeKey) ? lmRuleGroupFor(lmSchemeKey) : null;
      const lmFlatten = (typeof lmFlattenRows === 'function' && lmRuleGroup) ? lmFlattenRows(lmRuleGroup) : [];
      const lmTemplate = (PLAN_TEMPLATE_RULE_BINDING && PLAN_TEMPLATE_RULE_BINDING.bindings || []).find((b) => lmSchemeKey && (b.ruleGroups || []).some((g) => lmRuleGroup && g === lmRuleGroup.groupName)) || null;
      const schemeBasis = (lmFlatten || []).map((r) => r.standardCode || r.sourceBasis || r.auditElement).filter(Boolean);
      const schemeRed = (lmFlatten || []).filter((r) => r.riskLevel === 'high').map((r) => String(r.remark || '').slice(0, 120)).filter(Boolean);
      const schemeSelf = (lmFlatten || []).slice(0, 10).map((r) => String(r.remark || '').slice(0, 120)).filter(Boolean);
      const schemeAuditNames = (lmRuleGroup && lmRuleGroup.sections || []).map((s) => s.auditTypeName);
      const schemeChapters = ((activeScheme || lmCurScheme) && (activeScheme || lmCurScheme).category === '2'
          ? ['编制依据', '工程概况', '施工部署', '施工进度计划', '施工准备与资源配置计划', '主要施工方案', '施工现场平面布置', '安全保证措施', '质量保证措施', '应急救援预案', '计算书及附图']
          : ['编制依据', '工程概况', '施工部署', '施工计划', '施工工艺技术', '施工安全保证措施', '劳动力及资源配置', '验收要求', '应急处置措施', '计算书及相关图纸']);
      const lmCompileRules = lmRuleGroup ? schemeChapters.map((cname, idx) => {
        const sec = (lmRuleGroup.sections || [])[idx % Math.max(1, (lmRuleGroup.sections || []).length)] || {};
        const name = (idx + 1) + '. ' + cname;
        const specific = (idx === 0) ? ('依据《危险性较大的分部分项工程安全管理规定》(住建部令第37号)及建办质〔2021〕48号，列出' + (lmCurScheme ? lmCurScheme.name : '') + '专项适用规范、图号与合同文件；' + (sec.auditTypeName || '') + '：' + (sec.items || []).map((i) => i.itemName).join('、'))
          : (idx === 1) ? ('写清' + (lmCurScheme ? lmCurScheme.name : '') + '的工程部位、结构/地质条件、周边环境与危大判定结论；对应审核项目：' + (sec.auditTypeName || '方案内容') + ' → ' + (sec.items || []).map((i) => i.itemName).join('、'))
          : (idx >= schemeChapters.length - 2) ? ('针对' + (lmCurScheme ? lmCurScheme.name : '') + '编制专项验收指标、监测报警值、应急处置流程与计算书/节点附图；' + (sec.auditTypeName || '') + '：' + (sec.items || []).map((i) => i.itemName).join('、'))
          : ('按' + (lmCurScheme ? lmCurScheme.name : '') + '的工序与参数展开「' + cname + '」，明确责任人、材料/设备/验收标准与' + (schemeAuditNames[idx % Math.max(1, schemeAuditNames.length)] || '内容审核') + '要求。');
        return { name: name, requirement: specific,
          basis: (schemeBasis.slice(idx * 2, idx * 2 + 6).join('、') || (lmRuleGroup.groupName + ' 同源规范')),
          selfcheck: (schemeSelf.slice(idx, idx + 3).join('；') || '按审核式台账逐项自检'),
          redline: (schemeRed.slice(idx, idx + 2).join('；') || '危大红线与强制性条文不得缺项'),
          tables: (idx === 0 ? '编制依据一览表' : idx === 1 ? '工程概况/危大概况表' : cname + '相关表格') + (lmTemplate ? '；模板：' + lmTemplate.templateName : ''),
          skillSteps: (sec.auditTypeName || '专项编制') + ' · ' + (sec.items || []).length + ' 项要素',
          ledger: idx === 0 ? { ledgerCount: (lmRuleGroup.sections || []).length, elementCount: lmFlatten.length,
            risk: { high: lmFlatten.filter((r) => r.riskLevel === 'high').length, medium: lmFlatten.filter((r) => r.riskLevel === 'medium').length, low: lmFlatten.filter((r) => r.riskLevel === 'low').length },
            source: 'RuleLibrary_full.json → ' + lmRuleGroup.groupName + '（与方案审核同源）',
            sections: lmRuleGroup.sections || [] } : null };
      }) : [];

      const tplIdx = _planDataState.tplIndex || null;
      const sfaBind = PLAN_TEMPLATE_RULE_BINDING;
      const sfaList = (sfaBind && sfaBind.bindings || []).map((b) => ({
        code: b.code, name: b.templateName, path: b.path,
        gradeParagraph: b.gradeParagraph, ruleGroups: (b.ruleGroups || []).join(' · '),
        ruleCount: b.ruleCount, business: b.business,
        use: b.gradeParagraph + '；绑定规则库：' + (b.ruleGroups || []).join(' · ') + '（' + b.ruleCount + ' 条）'
      }));
      const sOf = (s) => s.filter((x) => x.code && /^S\d\d$/.test(x.code));
      const faOf = (s) => s.filter((x) => x.code && /^FA\d\d$/.test(x.code));
      const sList = sOf(sfaList);
      const faDangerList = faOf(sfaList).filter((x) => /^FA(0[1-9]|1\d|20)$/.test(x.code || ''));
      const faNonDangerList = faOf(sfaList).filter((x) => /^FA2[1-6]$/.test(x.code || ''));
      const gradeTplList = grade === 'A' ? sList : grade === 'B' ? faDangerList.concat(faNonDangerList) : [];
      const cdCommon = tplIdx && tplIdx.CD && tplIdx.CD['通用模板'];
      const commonList = Array.isArray(_planDataState.commonTpl && _planDataState.commonTpl.templates) ? _planDataState.commonTpl.templates : [];
      const cdCatDoc = _planDataState.cdCatRule || null;
      const cdCategories = (cdCatDoc && Array.isArray(cdCatDoc.categories)) ? cdCatDoc.categories.filter((c) => c.grade === grade) : [];
      const matchCdCategory = (q) => {
        const text = String(q || '').trim();
        if (!text) return { list: cdCategories, hit: null, exact: false };
        const scored = cdCategories.map((c) => {
          let score = 0;
          const words = (c.keywords || []).slice();
          words.push(c.name, c.business);
          words.forEach((w) => { if (w && text.indexOf(w) >= 0) score += (w === c.name ? 10 : 4); });
          return { cat: c, score: score };
        }).filter((x) => x.score > 0).sort((a, b) => (b.score - a.score) || (Number(a.cat.code.replace(/^[CD]-/, '')) - Number(b.cat.code.replace(/^[CD]-/, ''))));
        return { list: scored.length ? scored.map((x) => x.cat) : cdCategories, hit: scored[0] ? scored[0].cat : null, exact: scored.length > 0 };
      };
      const cdMatch = matchCdCategory(cdCatQuery);
      const curCdCat = cdCategories.find((c) => c.code === cdCatCode) || (cdMatch.exact ? cdMatch.hit : null);
      const ruleChain = ewbResolveCompileRuleChain({ grade: grade, selTpl: selTpl, cdCat: curCdCat, lmSchemeKey: lmSchemeKey, lmCat: lmCat });
      const rulesForGrade = ruleChain.chapters.filter((c) => !(c.apply && c.apply.length) || (c.apply || []).indexOf(grade) >= 0);
      const tplRuleSet = ruleChain && ruleChain.templateRuleSet || null;
      const isTplRuleSet = !!(tplRuleSet && rulesForGrade.length);
      const curRule = rulesForGrade.filter((c) => c.name === ruleChapter)[0] || rulesForGrade[0] || null;
      useEffect(() => {
        if (!isTplRuleSet) return;
        const valid = {};
        rulesForGrade.forEach((c) => { if (c.variant !== true) valid['ch' + c.seq] = c; });
        setChapters((cs) => {
          const kept = (cs || []).filter((id) => valid[id]);
          if (kept.length) return kept;
          const defs = rulesForGrade.filter((c) => c.variant !== true && c.defaultOn !== false).map((c) => 'ch' + c.seq);
          return defs.length ? defs : rulesForGrade.map((c) => 'ch' + c.seq);
        });
      }, [isTplRuleSet, ruleChain.source, grade, selTpl && selTpl.code, curCdCat && curCdCat.code]);
      const curTpl = selTpl || (curCdCat && grade !== 'A' && grade !== 'B' ? { code: curCdCat.code, type: curCdCat.name, key: curCdCat.compileRequirements.join('/'), basis: curCdCat.basis, chapters: curCdCat.chapters } : (commonList[0] || null));
      const steps = [
        [1, zh ? '① 选模板（A/B/C/D）' : '1 Template A/B/C/D'],
        [2, zh ? '② 章节编制规则' : '2 Chapter rules'],
        [3, zh ? '③ 项目信息与定值' : '3 Project & params'],
        [4, zh ? '④ 出稿与体检' : '4 Compile & audit'],
        [5, zh ? '⑤ Agent看板与交付' : '5 Agent board & delivery'],
        [6, zh ? '⑥ 交互预览编辑' : '6 Interactive preview & edit']
      ];
      const run = async () => {
        if (!form.project.trim()) { setErr(zh ? '请填写项目名称' : 'Enter project name'); return; }
        setBusy(true); setErr(''); setResult(null);
        const params = String(paramsText || '').split(/\r?\n/).map((ln) => ln.trim()).filter(Boolean).map((ln) => {
          const q = ln.split('|').map((x) => x.trim());
          return { name: q[0] || '', source: q[1] || '', value: q[2] || '' };
        });
        const hazards = String(hazardText || '').split(/\r?\n/).map((ln) => ln.trim()).filter(Boolean).map((ln) => {
          const q = ln.split('|').map((x) => x.trim());
          return { name: q[0] || '', location: q[1] || '', needExpert: q[2] || '', owner: q[3] || '', deadline: q[4] || '' };
        });
        const body = { scheme: scheme, schemeKey: lmSchemeKey, schemeName: activeScheme ? activeScheme.name : ((selTpl && selTpl.name) || ''), grade: grade, ruleGroup: (lmRuleGroup && lmRuleGroup.groupName) || '', chapters: chapters, projectId: ledgerProjId || '', ledgerItemId: ledgerItemId || '', info: Object.assign({}, form, { params: params, hazards: hazards }) };
        try {
          const r = await hostPost(API.planCompileDocx, body);
          const d = r && r.data ? r.data : r;
          if (!d || !d.ok) throw new Error((d && d.error) || (d && d.note) || (zh ? '编制失败' : 'Compile failed'));
          setResult(d);
        } catch (e) { setErr(String((e && e.message) || e)); }
        setBusy(false);
      };
      const fields = [
        ['project', zh ? '项目名称' : 'Project name', zh ? '如：墨胶路改造提升工程' : 'e.g. Mohiao Road upgrade'],
        ['ptype', zh ? '工程类型' : 'Project type', zh ? '市政道路 / 房建 / 钢结构…' : 'Municipal / building / steel…'],
        ['location', zh ? '工程地点' : 'Location', ''],
        ['unit', zh ? '编制单位' : 'Compiled by unit', ''],
        ['author', zh ? '编制人' : 'Author', ''],
        ['date', zh ? '日期' : 'Date', ''],
        ['scope', zh ? '施工范围' : 'Scope', ''],
        ['baseline', zh ? '进度基准文件编号' : 'Schedule baseline', ''],
        ['output_dir', zh ? '输出目录（留空默认）' : 'Output dir', ''],
      ];
      const errCount = result && result.issues ? result.issues.filter((x) => x.level === '错误').length : 0;
      const schemeBtns = Object.keys(METHOD_SCHEMES).map((sid) => h('button', {
        key: sid, type: 'button', className: 'ewb-pa-run',
        style: scheme === sid ? {} : { background: 'var(--glass)', color: 'var(--ink)' },
        onClick: () => switchScheme(sid),
      }, zh ? METHOD_SCHEMES[sid].zh : METHOD_SCHEMES[sid].en));
      const tplRuleChapters = isTplRuleSet ? rulesForGrade.map((c) => Object.assign({}, c, { id: 'ch' + c.seq })) : [];
      const tplSelectable = tplRuleChapters.filter((c) => c.variant !== true);
      const allChapterIds = isTplRuleSet ? tplSelectable.map((c) => c.id) : (lmCompileRules.length ? lmCompileRules.map((_, i) => 'ch' + (i + 1)) : sch.chapters.map((c) => c.id));
      const allOn = isTplRuleSet ? (tplSelectable.length > 0 && tplSelectable.every((c) => chapters.indexOf(c.id) >= 0)) : (chapters.length === allChapterIds.length);
      const selChapterCount = isTplRuleSet ? tplSelectable.filter((c) => chapters.indexOf(c.id) >= 0).length : chapters.length;
      const chapRows = isTplRuleSet ? h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '6px' } }, tplRuleChapters.map((c) => {
        const cid = c.id, on = chapters.indexOf(cid) >= 0;
        const label = (c.no ? (c.no + ' ') : '') + c.name + (c.variant ? (zh ? '（备选）' : ' (variant)') : '');
        return h('button', { key: cid, type: 'button', className: 'ewb-pa-run',
          title: c.chapterSource || c.sharedRuleName || '',
          style: { padding: '4px 10px', fontSize: '11px', background: on ? 'var(--accent,#3b82f6)' : 'var(--glass)', color: on ? '#fff' : 'var(--ink)', borderStyle: c.variant ? 'dashed' : undefined },
          onClick: () => toggleChapter(cid) }, (on ? '✓ ' : '') + label);
      })) : lmCompileRules.length ? h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '6px' } }, lmCompileRules.map((c, i) => {
        const cid = 'ch' + (i + 1), on = chapters.indexOf(cid) >= 0;
        return h('button', { key: cid, type: 'button', className: 'ewb-pa-run',
          style: { padding: '4px 10px', fontSize: '11px', background: on ? 'var(--accent,#3b82f6)' : 'var(--glass)', color: on ? '#fff' : 'var(--ink)' },
          onClick: () => toggleChapter(cid) }, (on ? '✓ ' : '') + c.name);
      })) : sch.groups.map((g) => {
        const btns = sch.chapters.filter((c) => c.group === g.id).map((c) => {
          const on = chapters.indexOf(c.id) >= 0;
          return h('button', {
            key: c.id, type: 'button', className: 'ewb-pa-run',
            style: { padding: '4px 10px', fontSize: '11px', background: on ? 'var(--accent,#3b82f6)' : 'var(--glass)', color: on ? '#fff' : 'var(--ink)' },
            title: zh ? c.zhHint : c.enHint, onClick: () => toggleChapter(c.id),
          }, (on ? '✓ ' : '') + (zh ? c.zh : c.en));
        });
        return h('div', { key: g.id, style: { display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center', marginBottom: '4px' } },
          h('b', { style: { fontSize: '11px', color: 'var(--ink2)', minWidth: '90px' } }, zh ? g.zh : g.en), btns);
      });
      const fieldRows = fields.map(([k, label, ph]) => h('div', { key: k, style: { display: 'flex', alignItems: 'center', gap: '8px' } },
        h('span', { className: 'ewb-label', style: { minWidth: '160px', fontSize: '12px' } }, label),
        h('input', { className: 'ewb-pa-text', style: { minHeight: 'auto', padding: '6px 10px', flex: 1 }, value: form[k], placeholder: ph, onChange: (e) => setF(k, e.target.value) })
      ));
      const stepBar = h('div', { className: 'ewb-mc-steps' }, steps.map(([n, label]) =>
        h('button', { key: n, type: 'button', className: 'ewb-mc-step' + (step === n ? ' is-on' : ''),
          onClick: () => { setStep(n); setErr(''); } }, String(label).replace(/^[①②③④⑤⑥]\s*/, ''))));
      const stepFooter = (prev, next) => h('div', { className: 'ewb-pa-actions', style: { marginTop: '12px' } },
        prev ? h('button', { type: 'button', className: 'ewb-pa-run', style: { background: 'var(--glass)', color: 'var(--ink)' }, onClick: () => setStep(prev) }, zh ? '← 上一步' : 'Back') : null,
        next ? h('button', { type: 'button', className: 'ewb-pa-run', onClick: () => setStep(next) }, zh ? '下一步 →' : 'Next') : null);
      const gradeTplArea = (grade === 'A' || grade === 'B')
        ? h('div', { className: 'ewb-mc-grid' }, gradeTplList.map((t) => {
            const on = curTpl && (curTpl.code === t.code || curTpl.name === t.name || curTpl.path === t.path);
            return h('button', { key: t.code, type: 'button', className: 'ewb-mc-card' + (on ? ' is-on' : ''),
              title: zh ? '点击在右侧栏预览模板，并进入章节编制规则' : 'Click to preview template on the right',
              onClick: () => { previewTemplate(t); pickTemplate(t, 2); setActiveScheme(null); } },
              h('b', null, t.name));
          }))
        : h('div', null,
            h('input', { className: 'ewb-pa-text', style: { width: '100%', marginBottom: '8px' }, value: cdCatQuery,
              placeholder: zh ? '筛选分类' : 'Filter',
              onChange: (e) => { setCdCatQuery(e.target.value); setCdCatCode(''); setSelTpl(null); } }),
            h('div', { className: 'ewb-mc-grid' }, (cdCatQuery.trim() ? cdMatch.list : cdCategories).map((c) =>
              h('button', { key: c.code, type: 'button', className: 'ewb-mc-card' + (curCdCat && curCdCat.code === c.code ? ' is-on' : ''),
                onClick: () => { pickTemplate({ code: c.code, type: c.name, key: c.compileRequirements.join('/'), basis: c.basis, chapters: c.chapters }, 2); setActiveScheme(null); } },
                h('b', null, c.code + ' · ' + c.name),
                h('span', { className: 'ewb-mc-rulemeta' }, c.basis + ' · ' + (c.chapters || []).length + ' 章')))));
      /* [五步控制面 2026-12-26] 每步返回独立 h()，不套多层三元，便于维护与校验。 */
      let body;
      if (step === 0) {
        body = h(Workbench3Pane, { lang: lang, step: step, setStep: setStep, setGrade: setGrade, setLmCat: setLmCat, setForm: setF });
      } else
      if (step === 1) {
        body = h('div', null,
          h('div', { className: 'ewb-pa-head' },
            h('h3', null, zh ? '选模板 · 模板即契约' : 'Template as contract'),
            h('p', { className: 'ewb-pa-sub' }, zh ? 'A/B 对应危大、C/D 对应一般；点击模板即在右侧栏预览，选中后先进入章节契约与规则，再取证与出稿。' : 'A/B = dangerous, C/D = general.')),
          h('div', { className: 'ewb-pa-actions', style: { marginBottom: '10px' } },
            ['A','B','C','D'].map((g) => h('button', { key: g, type: 'button', className: 'ewb-pa-run',
              style: { padding: '4px 14px', fontSize: '11px', background: grade === g ? 'var(--accent,#3b82f6)' : 'var(--glass)', color: grade === g ? '#fff' : 'var(--ink)' },
              onClick: () => { setGrade(g); setLmCat(g === 'A' || g === 'B' ? '2' : '1'); setLmSchemeKey(''); setSelTpl(null); setCdCatCode(''); setCdCatQuery(''); setActiveScheme(null); setAcSpec(null); } }, g + ' 类 · ' + ((g === 'A' || g === 'B') ? '危大' : '一般')))),
          gradeTplArea,
          stepFooter(null, 2));
      } else if (step === 2) {
        const cdRuleCard = (grade === 'C' || grade === 'D') && curCdCat ? h('div', { className: 'ewb-mc-rule', style: { marginTop: '10px', borderLeft: '3px solid #3b82f6' } },
          h('b', null, zh ? ('类别专属规则 · ' + curCdCat.code + ' ' + curCdCat.name) : ('Category rules · ' + curCdCat.code + ' ' + curCdCat.name)),
          h('div', { className: 'ewb-mc-rulemeta' }, zh ? '章节裁剪：' : 'Chapters: ', curCdCat.chapters.join('、') + (zh ? ' ｜ 专业依据：' : ' | Basis: ') + curCdCat.basis),
          h('div', null, zh ? '类别要求：' : 'Requirements: ', (curCdCat.compileRequirements || []).join('；')),
          h('div', { className: 'ewb-mc-rulemeta' }, zh ? '红线：' : 'Redlines: ', (curCdCat.redlines || []).join('；')),
          h('div', { className: 'ewb-mc-rulemeta' }, zh ? '自检：' : 'Self-check: ', (curCdCat.selfcheck || []).join('；'))) : null;
        const tplRuleCard = isTplRuleSet ? h('div', { className: 'ewb-mc-rule', style: { marginTop: '10px', borderLeft: '3px solid #0f766e' } },
          h('b', null, zh ? ((tplRuleSet.kind === 'category' ? '类别专属章节规则集 · ' : '模板专属章节规则集 · ') + tplRuleSet.code + '（' + tplRuleSet.chapterCount + ' 章 / 共用章节规则 ' + tplRuleSet.sharedRuleCount + ' 个）') : ('Template rule set · ' + tplRuleSet.code)),
          h('div', { className: 'ewb-mc-rulemeta' }, zh
            ? '规则集 = 共用章节规则（编制要求/依据/自检/红线/表格）+ 模板专属说明、真实小节、模板表名与图名。章名、章序、小节与点击选中的 Word 模板一一对应；标「备选」的并列章默认不勾选。'
            : 'Rule set = shared chapter rules + template-specific notes, sections, tables & figures.'),
          h('div', { className: 'ewb-mc-rulemeta' }, zh
            ? ('共用规则复用：' + Array.from(new Set(rulesForGrade.map((c) => (c.sharedRuleName || '') + (c.ledger && c.ledger.reuseCount ? '（' + c.ledger.reuseCount + ' 个模板/类别共用）' : '')))).filter(Boolean).join('、'))
            : ''),
          tplRuleSet.label ? h('div', { className: 'ewb-pa-note' }, tplRuleSet.label) : null) : null;
        body = h('div', null,
          h('div', { className: 'ewb-pa-head' }, h('h3', null, zh ? '模板契约与章节编制规则' : 'Template contract & chapter rules')),
          h('div', { className: 'ewb-mc-steps' }, rulesForGrade.map((m, i) =>
            h('button', { key: i, type: 'button', className: 'ewb-mc-step' + (curRule === m ? ' is-on' : ''), onClick: () => setRuleChapter(m.name) },
              (m.no || (i + 1)) + '. ' + m.name + (m.variant ? (zh ? '（备选）' : ' (variant)') : '')))),
          tplRuleCard,
          cdRuleCard,
          curRule ? h('div', { className: 'ewb-mc-rule', style: { marginTop: '10px' } },
            h('b', null, (curRule.no ? (curRule.no + ' ') : '') + curRule.name + (curRule.variant ? (zh ? '（模板备选版本）' : ' (variant)') : '')),
            curRule.chapterSource ? h('div', { className: 'ewb-pa-note', style: { margin: '4px 0' } }, curRule.chapterSource) : null,
            curRule.sharedRuleId ? h('div', { className: 'ewb-mc-rulemeta' },
              zh ? '规则来源：' : 'Rule source: ',
              (curRule.sharedRuleName || curRule.sharedRuleId) + (curRule.ledger && curRule.ledger.reuseCount ? ' · 共用 ' + curRule.ledger.reuseCount + ' 处' : '') +
              (curRule.rawNo && curRule.rawNo !== curRule.no ? ' · 模板原章号 ' + curRule.rawNo : '')) : null,
            h('div', null, zh ? '要求：' : 'Requirement: ', curRule.sharedRequirement || curRule.sharedRuleId ? (curRule.sharedRequirement || '') : (curRule.requirement || '')),
            (curRule.templateNotes && curRule.templateNotes.length) ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' }, open: true },
              h('summary', null, zh ? ('模板专属说明（' + curRule.templateNotes.length + ' 条，逐条响应）') : ('Template notes (' + curRule.templateNotes.length + ')')),
              curRule.templateNotes.map((t, k) => h('div', { key: k, className: 'ewb-pa-ckdetail' }, (k + 1) + '. ' + t))) : null,
            (curRule.sections && curRule.sections.length) ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' }, open: true },
              h('summary', null, zh ? ('模板真实小节（' + curRule.sections.length + ' 个）') : ('Template sections (' + curRule.sections.length + ')')),
              (curRule.sections || []).map((sec, k) => h('div', { key: k, className: 'ewb-pa-ckdetail', style: { paddingLeft: Math.max(0, (Number(sec.level || 2) - 2) * 12) } },
                (sec.no ? sec.no + ' ' : '') + (sec.name || '')))) : null,
            ((curRule.templateTables && curRule.templateTables.length) || (curRule.templateFigures && curRule.templateFigures.length)) ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' } },
              h('summary', null, zh ? ('模板表图（表 ' + (curRule.templateTables || []).length + ' / 图 ' + (curRule.templateFigures || []).length + '）') : 'Tables & figures'),
              (curRule.templateTables || []).map((t, k) => h('div', { key: 't' + k, className: 'ewb-pa-ckdetail' }, t)),
              (curRule.templateFigures || []).map((t, k) => h('div', { key: 'f' + k, className: 'ewb-pa-ckdetail' }, t))) : null,
            h('div', { className: 'ewb-mc-rulemeta' }, zh ? '依据：' : 'Basis: ', curRule.basis || ''),
            curRule.selfcheck ? h('div', { className: 'ewb-mc-rulemeta' }, zh ? '自检：' : 'Self-check: ', curRule.selfcheck) : null,
            curRule.redline ? h('div', { className: 'ewb-mc-rulemeta' }, zh ? '红线：' : 'Redline: ', curRule.redline) : null,
            curRule.tables ? h('div', { className: 'ewb-mc-rulemeta' }, zh ? '表格：' : 'Tables: ', curRule.tables) : null,
            curRule.skillSteps ? h('div', { className: 'ewb-mc-rulemeta' }, zh ? '编制步骤：' : 'Steps: ', curRule.skillSteps) : null,
            (curRule.ledger && curRule.ledger.ledgerCount) ? h('details', { className: 'ewb-pa-report', style: { marginTop: '10px' } },
              h('summary', null, zh ? ('审核式编制台账 · ' + curRule.ledger.ledgerCount + ' 类台账 / ' + curRule.ledger.elementCount + ' 条要素') : 'Audit ledger'),
              h('div', { className: 'ewb-pa-note' }, curRule.ledger.source),
              (curRule.ledger.sections || []).map((sec) => h('div', { key: sec.auditType, style: { marginTop: '8px' } },
                h('b', null, sec.auditTypeName),
                (sec.items || []).map((it) => h('div', { key: it.itemName, style: { marginLeft: '12px', marginTop: '4px' } },
                  h('span', { className: 'ewb-pa-count' }, it.itemName + ' · ' + it.elementCount + ' 条'),
                  (it.rows || []).slice(0, 12).map((r, k) => h('div', { key: k, className: 'ewb-pa-ckdetail' },
                    h('span', { className: 'ewb-pa-badge', style: { color: r.riskLevel === 'high' ? '#dc2626' : r.riskLevel === 'medium' ? '#d97706' : '#2563eb' } }, r.riskLevel),
                    ' ' + (r.ruleId || '') + ' ' + (r.auditElement || r.standardCode || r.sourceBasis || '') + ' · ' + String(r.remark || '').slice(0, 240))),
                  it.elementCount > 12 ? h('div', { className: 'ewb-pa-count' }, '… 另 ' + (it.elementCount - 12) + ' 条见 JSON 资产') : null)))))
              : null) : h('div', { className: 'ewb-empty' }, zh ? '该类暂无逐章规则。' : 'No chapter rules found.'),
          h('div', { className: 'ewb-mc-rule', style: { marginTop: '10px' } },
            h('b', null, zh ? '章节选择（Agent 按勾选章节逐章编制）' : 'Chapters to compile'),
            h('div', { className: 'ewb-mc-rulemeta', style: { margin: '6px 0' } },
              h('button', { type: 'button', className: 'ewb-pa-run', style: { padding: '3px 10px', fontSize: '11px' },
                onClick: () => setChapters(allOn ? [] : allChapterIds) }, allOn ? (zh ? '清空选择' : 'Clear') : (zh ? '全选章节' : 'Select all')),
              h('span', { style: { marginLeft: '8px' } }, zh ? ('已选 ' + selChapterCount + ' / ' + allChapterIds.length + ' 章' + (isTplRuleSet && rulesForGrade.length > tplSelectable.length ? '（另有备选章 ' + (rulesForGrade.length - tplSelectable.length) + ' 个可单独勾选）' : '')) : (selChapterCount + '/' + allChapterIds.length))),
            chapRows),
          h('div', { className: 'ewb-pa-actions', style: { marginTop: '10px' } },
            h('button', { type: 'button', className: 'ewb-pa-run', onClick: () => runAgentPipeline(true), disabled: acBusy },
              acBusy ? (zh ? 'Agent 执行中…' : 'Running…') : (zh ? '▶ 生成模板契约并启动全流水线' : 'Run agent pipeline')),
            acSpec ? h('span', { className: 'ewb-pa-count' }, zh ? ('契约已落盘：' + (acSpec.chapters || []).length + ' 章 · runId ' + acRunId) : 'Contract ready') : null),
          stepFooter(1, 3));
      } else if (step === 3) {
        body = h('div', null,
          h('div', { className: 'ewb-pa-head' },
            h('h3', null, zh ? '第 3 页：项目信息、定值参数与取证输入' : '3 Project info & evidence inputs'),
            h('p', { className: 'ewb-pa-sub' }, zh ? '未定参数留信息缺口，不编造；图纸走已验证 DXF 链路，规范须带条号。' : 'Unknowns stay as gaps; never fabricate.')),
          h('div', { className: 'ewb-cf-form' },
            wsErr ? h('div', { className: 'ewb-pa-err' }, wsErr) : null,
            infoErr ? h('div', { className: 'ewb-pa-err' }, infoErr) : null,
            infoParse ? h('div', { className: 'ewb-mc-rule', style: { marginBottom: '10px', borderLeft: '3px solid #2563eb' } },
              h('b', null, zh ? ('已识别并填充：' + (infoParse.file || '本地文件') + '（' + (infoParse.filled || []).length + ' 个字段）') : 'Auto-filled'),
              infoParse.filled && infoParse.filled.length ? h('div', { className: 'ewb-mc-rulemeta' }, (infoParse.filled || []).join('、')) : null) : null,
            h('div', { className: 'ewb-pa-editor' },
              ledgerItems.length ? h('div', { style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' } },
                h('span', { className: 'ewb-label', style: { minWidth: '160px', fontSize: '12px' } }, zh ? '关联方案台账条目' : 'Ledger item'),
                h('select', { className: 'ewb-pa-text', style: { flex: 1, padding: '6px 10px' }, value: ledgerItemId, onChange: (e) => applyLedgerItem(e.target.value) },
                  h('option', { value: '' }, zh ? '— 不关联 —' : '— none —'),
                  ledgerItems.map((it) => h('option', { key: it.id, value: it.id }, it.id + ' · ' + it.name + '（' + it.status + '）')))) : null,
              fieldRows,
              h('div', { style: { display: 'flex', alignItems: 'flex-start', gap: '8px' } },
                h('span', { className: 'ewb-label', style: { minWidth: '160px', fontSize: '12px' } }, zh ? '定值参数 名称|出处|值' : 'Params name|source|value'),
                h('textarea', { className: 'ewb-pa-text', style: { minHeight: '70px', flex: 1 }, value: paramsText, placeholder: '覆土厚度|结施-03|300mm', onChange: (e) => setParamsText(e.target.value) })),
              h('div', { style: { display: 'flex', alignItems: 'flex-start', gap: '8px' } },
                h('span', { className: 'ewb-label', style: { minWidth: '160px', fontSize: '12px' } }, zh ? '危大 名称|部位|论证|责任人|时限' : 'Hazards'),
                h('textarea', { className: 'ewb-pa-text', style: { minHeight: '70px', flex: 1 }, value: hazardText, placeholder: '深基坑|K1+200|是|项目总工|施工前', onChange: (e) => setHazardText(e.target.value) })),
              h('div', { style: { display: 'flex', alignItems: 'flex-start', gap: '8px', marginTop: '6px' } },
                h('span', { className: 'ewb-label', style: { minWidth: '160px', fontSize: '12px' } }, zh ? '设计图纸（每行一路径）' : 'Drawings'),
                h('textarea', { className: 'ewb-pa-text', style: { minHeight: '54px', flex: 1 }, value: drawingsText, placeholder: 'D:\\项目\\结施-03.dxf', onChange: (e) => setDrawingsText(e.target.value) })),
              h('div', { style: { display: 'flex', alignItems: 'flex-start', gap: '8px', marginTop: '6px' } },
                h('span', { className: 'ewb-label', style: { minWidth: '160px', fontSize: '12px' } }, zh ? '规范条文 号|条|原文' : 'Code citations'),
                h('textarea', { className: 'ewb-pa-text', style: { minHeight: '54px', flex: 1 }, value: citationsText, placeholder: 'GB 50666|5.2.3|原文…', onChange: (e) => setCitationsText(e.target.value) }))),
            h('div', { className: 'ewb-pa-actions', style: { marginTop: '10px' } },
              h('label', { className: 'ewb-pa-run', style: { background: '#eff6ff', color: '#1d4ed8', borderColor: '#bfdbfe', cursor: 'pointer' } },
                infoBusy ? (zh ? '识别中…' : 'Reading…') : (zh ? '＋ 选择电脑文件识别填充' : '+ Pick local file'),
                h('input', { type: 'file', accept: '.docx,.doc,.txt,.md', style: { display: 'none' }, onChange: (e) => { readLocalDocx(e.target.files && e.target.files[0]); e.target.value = ''; } })),
              h('button', { type: 'button', className: 'ewb-pa-run', onClick: () => setStep(2), style: { background: 'var(--glass)', color: 'var(--ink)' } }, zh ? '← 查看编制规则' : 'Rules'),
              h('button', { type: 'button', className: 'ewb-pa-run', onClick: () => setStep(4) }, zh ? '下一步：资料依据与看板 →' : 'Next: evidence →'))),
          stepFooter(2, 4));
      } else if (step === 4) {
        const fb = acFacts && acFacts.factBase ? acFacts.factBase : null;
        const r0 = result;
        const compileCard = (function () {
          var parts = [];
          parts.push(h('b', { key: 't' }, zh ? '直出成稿（按公司模板自动编制十章方案 · 图文结合 · 插入流程图/横道图/计算书）' : 'Direct compile'));
          parts.push(h('div', { key: 'n', className: 'ewb-pa-note', style: { margin: '6px 0' } },
            zh ? ('项目：' + (form.project || '未填写') + ' ｜ 专业：' + (form.ptype || '未填写') + (ledgerItemId ? (' ｜ 台账条目：' + ledgerItemId) : ' ｜ 未关联台账条目')) : ''));
          parts.push(h('div', { key: 'b', className: 'ewb-pa-actions', style: { marginTop: '6px' } },
            h('button', { type: 'button', className: 'ewb-pa-run', disabled: busy, onClick: function () { run(); } }, busy ? (zh ? '正在编制，请稍候…' : 'Compiling…') : (zh ? '▶ 一键直出方案（WORD）' : 'Compile to Word')),
            form.project ? null : h('span', { className: 'ewb-pa-note' }, zh ? '请先在「③ 项目信息」填写项目名称' : 'Fill project name first')));
          if (err) parts.push(h('div', { key: 'e', className: 'ewb-pa-err', style: { marginTop: '6px' } }, err));
          if (result) {
            var r0 = result;
            var errs = (r0.issues || []).filter(function (x) { return x.level === '错误'; });
            parts.push(h('div', { key: 'r', style: { marginTop: '10px' } },
              h('div', { className: 'ewb-pa-verdict ' + (errs.length ? 'red' : 'green') },
                h('span', { className: 'ewb-pa-level' }, errs.length ? 'NEEDS REVISION' : 'PASS'),
                h('span', null, zh ? ('已生成：' + (r0.name || '') + ' ｜ 专业：' + (r0.business || '通用') + ' ｜ 图 ' + ((r0.figures || []).length) + ' 张 ｜ 计算书 ' + ((r0.calc || []).length) + ' 项 ｜ 体检问题 ' + ((r0.issues || []).length) + ' 项（错误 ' + errs.length + '）') : (r0.name || ''))),
              h('div', { className: 'ewb-pa-actions', style: { marginTop: '8px' } },
                r0.downloadUrl ? h('a', { className: 'ewb-pa-run', href: r0.downloadUrl, download: r0.name || '方案.docx', style: { textDecoration: 'none', display: 'inline-block' } }, zh ? '⬇ 下载 Word 方案' : 'Download Word') : null,
                (r0.previewPath || r0.file) ? h('button', { type: 'button', className: 'ewb-pa-run', style: { background: '#0f766e', borderColor: '#0f766e' }, onClick: function () { setPvPath(r0.previewPath || r0.file); setPvModel(null); resetPvEdits(); setPvErr(''); setPvInfo(''); setStep(6); } }, zh ? '✎ 打开方案预览与交互编辑 →' : 'Plan preview & edit') : null),
              (r0.figures || []).length ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' } },
                h('summary', null, zh ? ('附图明细（' + r0.figures.length + ' 张）') : 'Figures'),
                (r0.figures || []).map(function (f, i) {
                  return h('div', { key: i, className: 'ewb-pa-ckdetail' },
                    (f.ok ? '✅ ' : '⚠️ ') + (f.caption || f.key || '') + (f.kind ? (' · ' + f.kind) : '') + (f.vsdx_url ? '  [Visio源文件]' : '') + (f.pptx_url ? '  [横道图源文件]' : ''));
                })) : null,
              (r0.calc || []).length ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' } },
                h('summary', null, zh ? ('计算书（' + r0.calc.length + ' 项验算）') : 'Calc'),
                (r0.calc || []).map(function (c, i) {
                  return h('div', { key: i, className: 'ewb-pa-ckdetail' }, (c.passed ? '✅ ' : '⚠️ ') + (i + 1) + '. ' + (c.title || '') + ' · ' + (c.result || ''));
                })) : null,
              (r0.issues || []).length ? h('details', { open: true, className: 'ewb-pa-report', style: { marginTop: '8px' } },
                h('summary', null, zh ? ('合规体检问题（' + r0.issues.length + ' 项）') : 'Audit issues'),
                (r0.issues || []).map(function (it, i) {
                  return h('div', { key: i, className: 'ewb-pa-ckdetail' }, (it.level || '') + ' · ' + (it.rule || it.code || '') + ' · ' + (it.msg || it.message || it.detail || '') + (it.where ? (' @ ' + it.where) : ''));
                })) : null,
              r0.note ? h('div', { className: 'ewb-pa-note', style: { marginTop: '6px' } }, r0.note) : null));
          }
          return h('div', { className: 'ewb-pa-result', style: { marginBottom: '12px' } }, parts);
        })();
        const evidenceCard = h('div', null,
          h('div', { className: 'ewb-pa-head' }, h('h3', null, zh ? '资料依据与看板（可选）' : 'Evidence')),
          h('div', { className: 'ewb-pa-actions', style: { marginBottom: '10px' } },
            h('button', { type: 'button', className: 'ewb-pa-run', style: { background: 'var(--glass)', color: 'var(--ink)' }, onClick: function () { setStep(3); } }, zh ? '← 上一步' : 'Back'),
            h('button', { type: 'button', className: 'ewb-pa-run', onClick: function () { runAgentPipeline(false); }, disabled: acBusy }, acBusy ? (zh ? 'Agent 执行中…' : 'Running…') : (zh ? '▶ 执行多 Agent 分工精编' : 'Run agents')),
            h('button', { type: 'button', className: 'ewb-pa-run', onClick: function () { setStep(5); }, style: { background: 'var(--glass)', color: 'var(--ink)' } }, zh ? '看板与交付 →' : 'Board →')));
        const gapRows = (gaps) => gaps.map((g) => h('div', { key: g.gapId, className: 'ewb-pa-ckdetail' }, g.gapId + ' · ' + g.field + ' · ' + g.reason));
        const conflictRows = (cs) => cs.map((c, k) => h('div', { key: k, className: 'ewb-pa-ckdetail' }, (c.name || c.value || '') + ' · ' + (c.policy || c.reason || '')));
        const factRows = (fs) => fs.map((f) => h('div', { key: f.factId, className: 'ewb-pa-ckdetail' }, f.factId + ' · ' + f.value + ' ← ' + f.sourceRef + ' @ ' + f.locator + ' [' + f.confidence + ']'));
        body = h('div', null,
          h('div', { className: 'ewb-pa-head' },
            h('h3', null, zh ? '第 4 页：出稿与体检' : '4 Compile & audit'),
            h('p', { className: 'ewb-pa-sub' }, zh ? '按项目信息与模板要求直接成稿，自动插入工艺示意图、工艺流程/组织机构图、横道图与计算书，并输出合规体检结果。' : 'Compile to Word with figures, diagrams, schedule and calculations.')),
          compileCard,
          evidenceCard,
          fb ? h('div', { className: 'ewb-pa-result', style: { marginBottom: '12px' } },
            h('b', null, zh ? ('事实 ' + (fb.facts || []).length + ' 条 · 缺口 ' + (fb.gaps || []).length + ' 项 · 冲突 ' + (fb.conflicts || []).length + ' 条') : 'Evidence summary'),
            (fb.gaps || []).length ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' } }, h('summary', null, zh ? '信息缺口清单（不编造）' : 'Gaps'), gapRows(fb.gaps)) : null,
            (fb.conflicts || []).length ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' } }, h('summary', null, zh ? '冲突与过期规范拦截' : 'Conflicts'), conflictRows(fb.conflicts)) : null,
            h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' } }, h('summary', null, zh ? '事实库明细（factId / 来源 / 定位）' : 'Facts'), factRows(fb.facts || [])))
            : h('div', { className: 'ewb-empty' }, zh ? '尚未取证，可点上方「执行多 Agent 分工精编」生成证据。' : 'Run the agent pipeline to collect evidence.'));
      } else if (step === 5) {
        const qa = acQa;
        const dl = acDeliver && acDeliver.data ? acDeliver.data : acDeliver;
        const jobRows = acJobs.map((j, k) => h('div', { key: k, className: 'ewb-pa-ckdetail' }, j.agent + ' · ' + j.status + ' · ' + j.detail));
        const chapRowsView = acChapters.map((c) => h('div', { key: c.chapterKey, style: { marginTop: '8px' } },
          h('b', null, c.no + ' ' + c.title + (c.visualPass ? ' · 可视化达标' : ' · 可视化不足')),
          (c.blocks || []).map((b, k) => {
            const pre = b.type === 'h2' ? '▣ ' : b.type === 'h3' ? '▪ ' : b.type === 'caption' ? '表题 ' : b.type === 'table' ? '表格 ' : '';
            const txt = b.text ? String(b.text).replace(/\s+/g, ' ').slice(0, 80) : '';
            return h('div', { key: k, className: 'ewb-pa-ckdetail' }, pre + (txt || ('[' + b.type + '] ' + (b.slot || ''))) + (b.rows ? ('（' + b.rows.length + ' 行）') : '') + (b.status === 'needs-evidence' ? ' · 待补证据' : ''));
          })));
        const issueRows = ((qa && qa.issues) || []).map((it, k) => h('div', { key: k, className: 'ewb-pa-ckdetail' },
          it.severity + ' · ' + it.kind + ' · ' + it.location + ' · ' + it.detail + ' → ' + it.rollback));
        body = h('div', null,
          h('div', { className: 'ewb-pa-head' },
            h('h3', null, zh ? '第 5 页：Agent 执行看板 · 质检回退 · 排版交付' : '5 Agent board · QA · delivery'),
            h('p', { className: 'ewb-pa-sub' }, zh ? '角色化串行降级：逐章中间产物落盘，质检不合格回退对应章节（≤3轮）；VN3410 强制套用项目母版。' : 'Role-serial degradation with artifacts, rollback and master enforcement.')),
          h('div', { className: 'ewb-pa-actions', style: { marginBottom: '10px' } },
            h('button', { type: 'button', className: 'ewb-pa-run', onClick: () => setStep(4), style: { background: 'var(--glass)', color: 'var(--ink)' } }, zh ? '← 上一步' : 'Back'),
            h('button', { type: 'button', className: 'ewb-pa-run', onClick: () => runAgentPipeline(false), disabled: acBusy }, acBusy ? (zh ? '执行中…' : 'Running…') : (zh ? '▶ 重新执行流水线' : 'Rerun')),
            h('button', { type: 'button', className: 'ewb-pa-run', onClick: () => setStep(1), style: { background: 'var(--glass)', color: 'var(--ink)' } }, zh ? '返回选模板' : 'Template')),
          acJobs.length ? h('div', { className: 'ewb-pa-result', style: { marginBottom: '10px' } }, h('b', null, zh ? '任务看板（A0~A9）' : 'Agent board'), jobRows) : null,
          acChapters.length ? h('details', { open: true, className: 'ewb-pa-report', style: { marginBottom: '10px' } },
            h('summary', null, zh ? ('章节成果逐章预览（' + acChapters.length + ' 章）') : 'Chapters'), chapRowsView) : null,
          qa ? h('div', { className: 'ewb-pa-result', style: { marginBottom: '10px' } },
            h('div', { className: 'ewb-pa-verdict ' + (qa.canSubmit ? 'green' : 'red') },
              h('span', { className: 'ewb-pa-level' }, qa.canSubmit ? 'PASS' : 'NEEDS REVISION'),
              h('span', null, zh ? ('质检问题 ' + qa.issueCount + ' 项；31号文九项 ' + (qa.order31 || []).filter((x) => x.pass).length + '/9' + (qa.stats ? ('；正文 ' + qa.stats.sections + ' 小节 / ' + qa.stats.tables + ' 表 / 约 ' + qa.stats.chars + ' 字') : '')) : 'QA')),
            issueRows.length ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' } }, h('summary', null, zh ? '逐条定位与回退指令' : 'Issues'), issueRows) : null) : null,
          dl && dl.library && (dl.library.matched || []).length ? h('div', { className: 'ewb-pa-result', style: { marginBottom: '10px' } },
            h('b', null, zh ? ('方案库匹配（' + (dl.library.business || '通用') + ' · 主参考 ' + dl.library.matched.length + ' 份' + ((dl.library.supplements || []).length ? (' + 专题参考 ' + dl.library.supplements.length + ' 份') : '') + ((dl.library.subitems || []).length ? (' · 覆盖分项 ' + dl.library.subitems.length + ' 个') : '') + '）') : 'Plan library'),
            dl.library.matched.map((m, i) => h('div', { key: i, className: 'ewb-pa-ckdetail' }, '📚 ' + (m.display || m.name) + (m.kind ? ' · ' + m.kind : '') + (m.grade ? ' · ' + m.grade : '') + (m.topicCounts ? (' · 流程' + (m.topicCounts.process || 0) + '/要点' + (m.topicCounts.method || 0) + '/通病' + (m.topicCounts.quality || 0)) : (m.note ? (' · ' + m.note) : '')))),
            (dl.library.supplements || []).map((m, i) => h('div', { key: 's' + i, className: 'ewb-pa-ckdetail' }, '📎 专题（' + ({ protect: '成品保护', accept: '检验批划分', test: '检测' }[m.topic] || m.topic || '专题') + '）· ' + (m.display || m.name))),
            (dl.library.subitems || []).length ? h('div', { className: 'ewb-pa-note', style: { marginTop: '4px' } }, zh ? ('已按分项工程进入表6-1/表6-4：' + dl.library.subitems.map((s) => s.cat + (s.flow ? '（有工艺流程）' : '')).join('、')) : 'Subitems') : null) : null,
          dl && dl.knowledge && ((dl.knowledge.matched || []).length || (dl.knowledge.counts && dl.knowledge.counts.entries)) ? h('div', { className: 'ewb-pa-result', style: { marginBottom: '10px' } },
            h('b', null, zh ? ('知识库匹配（扫描 ' + ((dl.knowledge.counts && dl.knowledge.counts.entries) || 0) + ' 篇 · 命中 ' + (dl.knowledge.matched || []).length + ' 篇 · 要点 ' + ((dl.knowledge.counts && dl.knowledge.counts.points) || 0) + ' 条）') : 'Knowledge base'),
            (dl.knowledge.matched || []).map((m, i) => h('div', { key: 'k' + i, className: 'ewb-pa-ckdetail' }, '📖 ' + (m.title || '') + (m.categories && m.categories.length ? (' · ' + m.categories.join('/')) : '') + (m.points && m.points.length ? (' · 要点 ' + m.points.length + ' 条') : '') + (m.points && m.points.length ? (' ｜ ' + String(m.points[0]).slice(0, 60)) : '')))) : null,
          dl && dl.library && dl.library._err ? h('div', { className: 'ewb-pa-err' }, '方案库：' + dl.library._err) : null,
          dl && (dl.figures || []).length ? h('details', { open: true, className: 'ewb-pa-report', style: { marginBottom: '10px' } },
            h('summary', null, zh ? ('附图（' + dl.figures.length + ' 张）· 展开查看与下载源文件') : 'Figures'),
            dl.figures.map((f, i) => h('div', { key: i, className: 'ewb-pa-ckdetail' },
              (f.ok ? '✅ ' : '⚠️ ') + (f.caption || f.key) + ' · ' + (f.engine || '') + (f.kind ? (' · ' + f.kind) : '') + (f.w_in ? (' ' + Number(f.w_in).toFixed(1) + '×' + Number(f.h_in).toFixed(1) + ' in') : ''),
              f.vsdx_url ? h('a', { href: f.vsdx_url, target: '_blank', style: { marginLeft: '8px', color: '#2563eb' } }, zh ? '下载 Visio 源文件(.vsdx)' : '.vsdx') : null,
              f.pptx_url ? h('a', { href: f.pptx_url, target: '_blank', style: { marginLeft: '8px', color: '#2563eb' } }, zh ? '下载横道图源文件(.pptx)' : '.pptx') : null,
              f.png_url ? h('a', { href: f.png_url, target: '_blank', style: { marginLeft: '6px', color: '#2563eb' } }, zh ? '查看原图' : 'PNG') : null))) : null,
          dl && (dl.calc || []).length ? h('details', { open: true, className: 'ewb-pa-report', style: { marginBottom: '10px' } },
            h('summary', null, zh ? ('计算书（' + dl.calc.length + ' 项验算 · 开源计算引擎 ' + (dl.calcEngine || 'handcalcs') + ' · 已插入第10章）') : 'Calculation book'),
            dl.calc.map((c, i) => h('div', { key: 'c' + i, className: 'ewb-pa-ckdetail' },
              (c.passed ? '✅ ' : '⚠️ ') + (i + 1) + '. ' + (c.title || '') + ' · ' + (c.result || '') + (c.error ? (' · ' + c.error) : '')))) : null,
          dl ? h('div', { className: 'ewb-pa-result' },
            h('div', { className: 'ewb-pa-verdict ' + (dl.ok ? 'green' : 'red') }, h('span', { className: 'ewb-pa-level' }, dl.ok ? 'DELIVERED' : 'FAIL'), h('span', null, dl.name || (dl.error || ''))),
            dl.master ? h('div', { className: 'ewb-pa-note' }, zh ? ('母版：' + (dl.master.master || '默认八局母版') + (dl.master.forced ? '（项目强制）' : '')) : 'Master') : null,
            dl.file ? h('div', { className: 'ewb-pa-note' }, (zh ? '输出：' : 'Output: ') + dl.file) : null,
            dl.downloadUrl ? h('div', { style: { margin: '8px 0' } },
              h('a', { className: 'ewb-pa-run', href: dl.downloadUrl, download: dl.name || '方案.docx', style: { textDecoration: 'none', display: 'inline-block' } }, zh ? '下载生成的 Word 方案' : 'Download Word')) : null,
            (dl.downloadUrl || dl.file) ? h('button', { type: 'button', className: 'ewb-pa-run', style: { marginLeft: '8px', background: '#0f766e', borderColor: '#0f766e' }, onClick: () => { setPvPath(dl.previewPath || dl.file || ''); setPvModel(null); resetPvEdits(); setPvErr(''); setPvInfo(''); setStep(6); } }, zh ? '✎ 打开方案预览与交互编辑 →' : 'Plan preview & edit →') : null,
            dl.format && dl.format.masterWarning ? h('div', { className: 'ewb-pa-err' }, dl.format.masterWarning) : null,
            dl.sha256 ? h('div', { className: 'ewb-pa-count' }, 'SHA256 ' + dl.sha256 + ' · ' + Math.round((dl.bytes || 0) / 1024) + ' KB') : null,
            dl.artifactsDir ? h('div', { className: 'ewb-pa-note' }, zh ? ('中间产物：' + dl.artifactsDir + '（可在本机目录查看）') : 'Artifacts') : null,
            dl.report ? h('details', { className: 'ewb-pa-report', style: { marginTop: '8px' } }, h('summary', null, zh ? '合规体检报告' : 'Audit'), h('pre', null, String(dl.report))) : null)
            : h('div', { className: 'ewb-empty' }, zh ? '尚未出稿，点「▶ 执行多 Agent 分工精编」。' : 'Not delivered yet.'));
      } else if (step === 6) {
        const dl = deliverDoc();
        const model = pvModel;
        const blocks = (model && model.blocks) || [];
        const counts = (model && model.counts) || {};
        const dirtyN = Object.keys(pvEdits).length + Object.keys(pvTableEdits).length + Object.keys(pvStyleEdits).length + pvTableOps.length + pvInserts.filter((x) => String(x.text || '').trim()).length + Object.keys(pvDeletes).filter((k) => pvDeletes[k]).length;
        const docLink = (model && model.downloadUrl) || (dl && dl.downloadUrl) || '';
        const docName = (model && model.name) || (dl && dl.name) || '方案.docx';
        const baseTypeOf = (b) => {
          if (b.type === 'h1' || b.type === 'h2' || b.type === 'h3') return b.type;
          if (b.role === 'caption') return 'caption';
          return 'p';
        };
        const styleCls = (typ) => (typ === 'caption' ? 'cap' : (typ === 'h1' || typ === 'h2' || typ === 'h3' ? typ : 'p'));
        const styleOpts = [['p', zh ? '正文' : 'Body'], ['h1', zh ? '一级标题' : 'H1'], ['h2', zh ? '二级标题' : 'H2'], ['h3', zh ? '三级标题' : 'H3'], ['caption', zh ? '图题/表题' : 'Caption']];
        const addInsert = (after, style) => { syncLivePv(); setPvInserts((list) => list.concat([{ after: after, text: '', style: style || 'p' }])); };
        const updInsert = (idx, patch) => setPvInserts((list) => list.map((x, i) => i === idx ? Object.assign({}, x, patch) : x));
        const remInsert = (idx) => { syncLivePv(); setPvInserts((list) => list.filter((x, i) => i !== idx)); };
        const toggleDelete = (bid) => { syncLivePv(); setPvDeletes((m) => { const n = Object.assign({}, m); if (n[bid]) delete n[bid]; else n[bid] = true; return n; }); };
        const setBlockStyle = (b, typ) => { syncLivePv(); setPvStyleEdits((m) => { const n = Object.assign({}, m); if (typ === baseTypeOf(b)) delete n[b.bid]; else n[b.bid] = typ; return n; }); };
        const tableAdds = (bid) => (pvTableOps || []).filter((op) => op.b === bid && op.op === 'addRow').length;
        const tableDels = (bid) => (pvTableOps || []).filter((op) => op.b === bid && op.op === 'delRow').length;
        const dropRowEdits = (bid, rowIdx) => setPvTableEdits((m) => {
          const n = Object.assign({}, m);
          Object.keys(n).forEach((k) => { const q = k.split(':'); if (Number(q[0]) === bid && Number(q[1]) === rowIdx) delete n[k]; });
          return n;
        });
        const addTableRow = (bid) => { syncLivePv(); setPvTableOps((list) => list.concat([{ b: bid, op: 'addRow' }])); };
        const delTableRow = (bid, origN) => {
          syncLivePv();
          const list = pvTableOps || [];
          const adds = tableAdds(bid);
          if (adds > 0) {
            for (let i = list.length - 1; i >= 0; i--) {
              if (list[i].b === bid && list[i].op === 'addRow') {
                dropRowEdits(bid, origN + adds - 1);
                setPvTableOps(list.slice(0, i).concat(list.slice(i + 1)));
                return;
              }
            }
          }
          const dels = tableDels(bid);
          if (origN - dels <= 1) { setPvInfo('表格至少保留 1 行，不能再删'); return; }
          const r = origN - 1 - dels;
          dropRowEdits(bid, r);
          setPvTableOps(list.concat([{ b: bid, op: 'delRow', r: r }]));
        };
        const jumpTo = (bid) => {
          setPvActiveBid(bid);
          try { const el = document.getElementById('wpv-' + bid); if (el && el.scrollIntoView) el.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) {}
        };
        const outline = blocks.filter((b) => b.type === 'h1' || b.type === 'h2').map((b) => ({
          bid: b.bid, level: b.type,
          text: String(pvEdits[b.bid] != null ? pvEdits[b.bid] : (b.text || '')).replace(/\s+/g, ' ').trim() || ('标题 #' + b.bid)
        }));
        const blkEls = [];
        blocks.forEach((b) => {
          if (b.type === 'image') {
            blkEls.push(h('div', { key: 'b' + b.bid, className: 'wpv-figwrap' },
              (b.images || []).map((src, i) => h('img', { key: i, src: src, className: 'wpv-img', alt: 'figure' })),
              h('div', { className: 'wpv-meta' }, '图块 #' + b.bid + ' · 流程图为 Visio 导出、图表为数据生成；编辑正文/表格不影响图片')));
            return;
          }
          if (b.type === 'table') {
            const rows = b.rows || [];
            const origN = rows.length;
            const cols = b.cols || (rows[0] ? rows[0].length : 0);
            const addN = tableAdds(b.bid);
            const delN = tableDels(b.bid);
            const keepN = Math.max(1, origN - delN);
            const rowIdx = [];
            for (let r = 0; r < keepN; r++) rowIdx.push(r);
            for (let r = 0; r < addN; r++) rowIdx.push(origN + r);
            blkEls.push(h('div', { key: 'b' + b.bid, className: 'wpv-tblwrap', id: 'wpv-' + b.bid },
              h('div', { className: 'wpv-tblbar' },
                h('span', { className: 'wpv-tblname' }, '表 #' + b.bid),
                h('button', { type: 'button', className: 'wpv-tblbtn', onClick: () => addTableRow(b.bid), title: '在表格末尾增加一行' }, zh ? '＋ 增加行' : '+ Row'),
                h('button', { type: 'button', className: 'wpv-tblbtn', onClick: () => delTableRow(b.bid, origN), title: '删除表格末尾一行' }, zh ? '－ 删除末行' : '- Last row'),
                h('span', { className: 'wpv-tblinfo' }, (zh ? ('原 ' + origN + ' 行') : (origN + ' rows')) + (addN ? (zh ? (' · 新增 ' + addN + ' 行') : (' · +' + addN)) : '') + (delN ? (zh ? (' · 删除 ' + delN + ' 行') : (' · -' + delN)) : ''))),
              h('table', { className: 'wpv-tbl' },
                h('tbody', null, rowIdx.map((r, ri) => h('tr', { key: 'r' + r + '-' + ri, className: ri < keepN ? '' : 'wpv-tr-new' }, (cols ? Array.from({ length: cols }) : (rows[r] || [])).map((_, c) => {
                  const k = b.bid + ':' + r + ':' + c;
                  const origCell = r < origN && rows[r] && rows[r][c] != null ? rows[r][c] : '';
                  const dirtyCell = pvTableEdits[k] != null;
                  const val = dirtyCell ? pvTableEdits[k] : origCell;
                  return h('td', { key: k + (dirtyCell ? ':d' : ':o'), className: 'wpv-td' + (dirtyCell ? ' is-dirty' : ''), contentEditable: true, suppressContentEditableWarning: true,
                    'data-key': k, 'data-orig': origCell,
                    onInput: (e) => { try { e.currentTarget.classList.add('is-dirty'); } catch (_e) {} },
                    onBlur: (e) => { const tx = String(e.currentTarget.innerText || '').replace(/\n+$/g, ''); setPvTableEdits((m) => { const n = Object.assign({}, m); if (tx === origCell) delete n[k]; else n[k] = tx; return n; }); } }, val);
                }))))),
              h('div', { className: 'wpv-meta' }, '表 #' + b.bid + ' · ' + origN + ' 行 × ' + cols + ' 列 · 点击单元格直接改字；可在表尾增删行')));
            return;
          }
          const del = !!pvDeletes[b.bid];
          const orig = b.text || '';
          const dirty = pvEdits[b.bid] != null;
          const val = dirty ? pvEdits[b.bid] : orig;
          const baseTyp = baseTypeOf(b);
          const effTyp = pvStyleEdits[b.bid] || baseTyp;
          const insList = pvInserts.map((it, i) => ({ it: it, i: i })).filter((x) => x.it.after === b.bid);
          blkEls.push(h('div', { key: 'b' + b.bid, id: 'wpv-' + b.bid, className: 'wpv-row' + (del ? ' is-del' : '') + (pvActiveBid === b.bid ? ' is-active' : '') },
            h('div', { key: 'blk-' + b.bid + '-' + (dirty ? 'd' : 'o') + '-' + effTyp, className: 'wpv-blk wpv-' + styleCls(effTyp) + (dirty || pvStyleEdits[b.bid] ? ' is-dirty' : ''),
              contentEditable: true, suppressContentEditableWarning: true,
              'data-bid': b.bid, 'data-orig': orig,
              title: zh ? ('块 #' + b.bid + ' · 样式 ' + (b.style || '')) : ('Block #' + b.bid + ' · ' + (b.style || '')),
              onInput: (e) => { try { e.currentTarget.classList.add('is-dirty'); } catch (_e) {} },
              onBlur: (e) => { const tx = String(e.currentTarget.innerText || '').replace(/\n+$/g, ''); setPvEdits((m) => { const n = Object.assign({}, m); if (tx === orig) delete n[b.bid]; else n[b.bid] = tx; return n; }); } }, val),
            h('span', { className: 'wpv-tools' },
              h('select', { className: 'wpv-style', title: zh ? '切换段落样式' : 'Block style', value: effTyp, onChange: (e) => setBlockStyle(b, e.target.value) },
                styleOpts.map(([v, l]) => h('option', { key: v, value: v }, l))),
              h('button', { type: 'button', className: 'wpv-tool', title: zh ? '在该段落后插入新段落' : 'Insert after', onClick: () => addInsert(b.bid, 'p') }, '＋'),
              h('button', { type: 'button', className: 'wpv-tool', title: del ? (zh ? '恢复该段' : 'Restore') : (zh ? '删除该段（保存后生效）' : 'Delete'), onClick: () => toggleDelete(b.bid) }, del ? '↺' : '×'))));
          insList.forEach((x) => {
            const iTyp = x.it.style || 'p';
            blkEls.push(h('div', { key: 'ins' + x.i, className: 'wpv-row wpv-newrow' },
              h('div', { className: 'wpv-newtag' }, zh ? '新增' : 'NEW'),
              h('div', { key: 'insblk-' + x.i + '-' + iTyp, className: 'wpv-blk wpv-' + styleCls(iTyp) + ' wpv-ins-blk', contentEditable: true, suppressContentEditableWarning: true,
                'data-ins': x.i, 'data-orig': x.it.text || '',
                'data-ph': zh ? '输入新增段落内容，点击其它位置生效…' : 'Type new paragraph…',
                onBlur: (e) => updInsert(x.i, { text: String(e.currentTarget.innerText || '').replace(/\n+$/g, '') }) }, x.it.text || ''),
              h('span', { className: 'wpv-tools' },
                h('select', { className: 'wpv-style', title: zh ? '新增段落样式' : 'New block style', value: iTyp, onChange: (e) => updInsert(x.i, { style: e.target.value }) },
                  styleOpts.map(([v, l]) => h('option', { key: v, value: v }, l))),
                h('button', { type: 'button', className: 'wpv-tool', onClick: () => remInsert(x.i), title: zh ? '取消新增' : 'Remove' }, '×'))));
          });
        });
        const pvCss = [
          '.wpv-bar{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:8px;font-family:sans-serif}',
          '.wpv-bar .wpv-stat{font-size:12px;color:#475569}',
          '.wpv-bar .wpv-dirty{font-size:12px;color:#b45309;font-weight:700}',
          '.wpv-layout{display:grid;grid-template-columns:220px minmax(0,1fr);gap:12px;align-items:start}',
          '.wpv-outline{position:sticky;top:8px;max-height:calc(100vh - 240px);overflow:auto;background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:10px 8px;font-family:sans-serif}',
          '.wpv-out-title{font-size:12px;font-weight:700;color:#334155;margin-bottom:6px;padding:0 4px}',
          '.wpv-out{display:block;width:100%;text-align:left;border:0;background:transparent;padding:4px 6px;border-radius:5px;font-size:12px;line-height:1.45;color:#475569;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
          '.wpv-out:hover{background:#f1f5f9;color:#1d4ed8}',
          '.wpv-out.is-on{background:#eff6ff;color:#1d4ed8;font-weight:700}',
          '.wpv-out.lv2{padding-left:18px;font-size:11px;color:#64748b}',
          '.wpv-outstat{margin-top:8px;padding:6px 4px 0;border-top:1px dashed #e2e8f0;font-size:11px;color:#94a3b8;line-height:1.5}',
          '.wpv-mainpane{min-width:0}',
          '.wpv-toolbar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:10px;font-family:sans-serif}',
          '.wpv-toolbar .wpv-find{display:flex;flex-wrap:wrap;gap:6px;align-items:center}',
          '.wpv-toolbar input{height:28px;padding:0 8px;border:1px solid #cbd5e1;border-radius:6px;font-size:12px;width:128px;box-sizing:border-box;background:#fff}',
          '.wpv-toolbar .wpv-tbtn{padding:5px 10px;font-size:12px;border:1px solid #cbd5e1;border-radius:6px;background:#fff;color:#334155;cursor:pointer}',
          '.wpv-toolbar .wpv-tbtn:hover{border-color:#3b82f6;color:#1d4ed8}',
          '.wpv-toolbar .wpv-tbtn.pri{background:#2563eb;border-color:#2563eb;color:#fff}',
          '.wpv-hint{font-size:11px;color:#64748b}',
          '.wpv-paper{background:#fff;border:1px solid #e2e8f0;border-radius:6px;box-shadow:0 2px 10px rgba(15,23,42,.08);padding:32px 40px;max-width:920px;margin:0 auto;color:#111;font-family:"SimSun","宋体",serif;font-size:14px;line-height:1.85}',
          '.wpv-row{position:relative;display:flex;align-items:flex-start;border-radius:4px;padding:0 74px 0 4px;scroll-margin-top:80px}',
          '.wpv-row:hover{background:#f8fafc}',
          '.wpv-row.is-active{background:#eff6ff;outline:1px solid #bfdbfe}',
          '.wpv-row.is-del .wpv-blk{opacity:.35;text-decoration:line-through}',
          '.wpv-blk{flex:1;min-height:1.4em;outline:none;white-space:pre-wrap;word-break:break-word;padding:2px 4px;border-radius:4px;cursor:text}',
          '.wpv-blk:focus,.wpv-td:focus{background:#eff6ff;box-shadow:0 0 0 2px #bfdbfe}',
          '.wpv-blk.is-dirty,.wpv-td.is-dirty{background:#fffbeb;box-shadow:inset 2px 0 0 #f59e0b}',
          '.wpv-h1{font-family:"SimHei","黑体",sans-serif;font-size:20px;font-weight:700;text-align:center;line-height:1.5;margin:18px 0 12px;text-indent:0}',
          '.wpv-h2{font-family:"SimHei","黑体",sans-serif;font-size:16px;font-weight:700;line-height:1.5;margin:14px 0 8px;text-indent:0}',
          '.wpv-h3{font-family:"SimHei","黑体",sans-serif;font-size:14px;font-weight:700;line-height:1.5;margin:10px 0 6px;text-indent:0}',
          '.wpv-p{text-indent:2em;text-align:justify}',
          '.wpv-cap{text-align:center;font-size:12px;font-weight:700;color:#1e293b;text-indent:0}',
          '.wpv-toc{color:#64748b;font-size:12px;text-indent:0}',
          '.wpv-tools{position:absolute;right:0;top:2px;display:none;gap:2px;align-items:center;background:#fff;border-radius:5px;padding:1px 2px;box-shadow:0 1px 4px rgba(15,23,42,.12)}',
          '.wpv-row:hover .wpv-tools,.wpv-row:focus-within .wpv-tools{display:flex}',
          '.wpv-style{height:20px;max-width:70px;font-size:10px;border:1px solid #cbd5e1;border-radius:4px;background:#fff;color:#475569;padding:0 1px;font-family:sans-serif}',
          '.wpv-tool{width:20px;height:20px;line-height:18px;padding:0;border:1px solid #cbd5e1;border-radius:4px;background:#fff;color:#475569;font-size:12px;cursor:pointer}',
          '.wpv-tool:hover{border-color:#3b82f6;color:#2563eb}',
          '.wpv-newrow{background:#f0fdf4;border-left:3px solid #22c55e;padding-left:14px}',
          '.wpv-newtag{position:absolute;left:2px;top:4px;font-size:10px;color:#15803d;font-family:sans-serif;writing-mode:vertical-rl;letter-spacing:1px}',
          '.wpv-ins-blk:empty:before{content:attr(data-ph);color:#94a3b8}',
          '.wpv-figwrap{text-align:center;margin:12px 0}',
          '.wpv-img{max-width:100%;border:1px solid #e2e8f0;background:#fff}',
          '.wpv-tblwrap{overflow-x:auto;margin:10px 0;scroll-margin-top:80px}',
          '.wpv-tblbar{display:flex;align-items:center;gap:6px;margin-bottom:4px;font-family:sans-serif}',
          '.wpv-tblname{font-size:11px;color:#64748b}',
          '.wpv-tblbtn{font-size:11px;padding:2px 7px;border:1px solid #cbd5e1;border-radius:4px;background:#fff;color:#334155;cursor:pointer}',
          '.wpv-tblbtn:hover{border-color:#3b82f6;color:#1d4ed8}',
          '.wpv-tblinfo{font-size:11px;color:#94a3b8}',
          '.wpv-tbl{border-collapse:collapse;width:100%;font-size:12px}',
          '.wpv-tbl td{border:1px solid #333;padding:4px 6px;vertical-align:middle;min-width:36px;outline:none;white-space:pre-wrap;word-break:break-word;cursor:text}',
          '.wpv-tbl tr:first-child td{background:#f1f5f9;font-weight:700;text-align:center}',
          '.wpv-tbl tr.wpv-tr-new td{background:#f0fdf4}',
          '.wpv-meta{font-size:11px;color:#94a3b8;font-family:sans-serif;text-align:right;margin-top:2px}',
          '.wpv-audit{margin-bottom:8px;padding:8px 12px;border-radius:8px;border:1px solid #e2e8f0;background:#f8fafc;font-size:12px;color:#334155;line-height:1.7}',
          '.wpv-audit.ok{border-left:3px solid #16a34a}',
          '.wpv-audit.bad{border-left:3px solid #dc2626}',
          '.wpv-empty{padding:40px;text-align:center;color:#64748b}',
          '@media(max-width:1100px){.wpv-layout{grid-template-columns:1fr}.wpv-outline{position:static;max-height:180px}}'
        ].join('\n');
        body = h('div', null,
          h('style', null, pvCss),
          h('div', { className: 'ewb-pa-head' },
            h('h3', null, zh ? '第 6 页：方案预览 · 交互编制' : '6 Plan preview & interactive editing'),
            h('p', { className: 'ewb-pa-sub' }, zh ? '这里不只是静态预览：可按章节导航，直接改标题/正文/表格，改段落样式、增删段落、在表尾增删行、全文查找替换；所有修改先记为草稿，保存时按原 Word 样式回写并生成新版本（不覆盖原件），可一键重新体检。' : 'Interactive editor: edit text, tables, styles, insert/delete paragraphs and rows; save as a new Word version and re-audit.')),
          h('div', { className: 'ewb-pa-actions', style: { marginBottom: '10px' } },
            h('button', { type: 'button', className: 'ewb-pa-run', style: { background: 'var(--glass)', color: 'var(--ink)' }, onClick: () => setStep(5) }, zh ? '← 返回交付看板' : 'Back'),
            h('button', { type: 'button', className: 'ewb-pa-run', style: { background: '#fff', color: '#334155', border: '1px solid #e2e8f0' }, disabled: pvBusy, onClick: () => { setPvModel(null); loadPreview(pvPath || (dl && (dl.previewPath || dl.file)) || ''); } }, pvBusy ? (zh ? '加载中…' : 'Loading…') : (zh ? '↻ 重新加载' : 'Reload')),
            h('button', { type: 'button', className: 'ewb-pa-run', onClick: () => savePreview(false), disabled: pvBusy || !model }, pvBusy ? (zh ? '保存中…' : 'Saving…') : (zh ? '💾 保存修改并生成新 Word' : 'Save as new Word')),
            h('button', { type: 'button', className: 'ewb-pa-run', style: { background: '#0f766e', borderColor: '#0f766e' }, onClick: () => savePreview(true), disabled: pvBusy || !model }, zh ? '💾 保存并重新体检' : 'Save & re-audit'),
            h('button', { type: 'button', className: 'ewb-pa-run', style: { background: '#fff', color: '#334155', border: '1px solid #e2e8f0' }, disabled: !dirtyN || pvBusy, onClick: () => { resetPvEdits(); setPvInfo('已撤销未保存修改'); } }, zh ? '撤销未保存修改' : 'Reset edits'),
            docLink ? h('a', { className: 'ewb-pa-run', href: docLink, download: docName, style: { textDecoration: 'none', display: 'inline-block', background: '#0f766e', borderColor: '#0f766e' } }, zh ? '⬇ 下载当前 Word' : 'Download Word') : null),
          pvErr ? h('div', { className: 'ewb-pa-err', style: { marginBottom: '8px' } }, pvErr) : null,
          pvInfo ? h('div', { className: 'ewb-pa-result', style: { marginBottom: '8px', padding: '8px 12px' } }, pvInfo) : null,
          pvAudit ? h('div', { className: 'wpv-audit ' + (pvAudit.ok === false ? 'bad' : (pvAudit.releasable ? 'ok' : 'bad')) },
            pvAudit.ok === false ? (zh ? ('体检失败：' + (pvAudit.error || '未知错误')) : ('Audit failed: ' + (pvAudit.error || 'unknown'))) :
              h('span', null, zh
                ? ('保存后体检结论：' + (pvAudit.releasable ? '可报审' : '存在 P0 阻断') + '（通过 ' + (pvAudit.passed || 0) + ' / ' + ((pvAudit.passed || 0) + (pvAudit.failed || 0)) + '，P0 阻断 ' + (pvAudit.blocking || 0) + '）')
                : ('Audit: ' + (pvAudit.releasable ? 'releasable' : 'blocked') + ' (' + (pvAudit.passed || 0) + '/' + ((pvAudit.passed || 0) + (pvAudit.failed || 0)) + ')')),
            pvAudit.ok !== false && (pvAudit.checks || []).filter((c) => !c.pass).slice(0, 8).map((c, i) => h('div', { key: i, style: { color: c.level === 'P0' ? '#b91c1c' : '#b45309', fontSize: '11px' } },
              (c.level || '') + ' · ' + (c.label || '') + ' · ' + (c.detail || '')))) : null,
          model ? h('div', { className: 'wpv-bar' },
            h('span', { className: 'wpv-stat' }, '文件：' + docName + '（' + (pvPath || model.relPath || '') + '）'),
            h('span', { className: 'wpv-stat' }, '标题 ' + (counts.headings || 0) + ' · 段落 ' + (counts.paras || 0) + ' · 表格 ' + (counts.tables || 0) + ' · 图片 ' + (counts.images || 0) + ' · ' + (counts.chars || 0) + ' 字'),
            dirtyN ? h('span', { className: 'wpv-dirty' }, '未保存修改 ' + dirtyN + ' 处') : h('span', { className: 'wpv-stat' }, '暂无修改')) : null,
          model ? h('div', { className: 'wpv-layout' },
            h('aside', { className: 'wpv-outline' },
              h('div', { className: 'wpv-out-title' }, zh ? '章节导航（点击跳转）' : 'Outline'),
              outline.length ? outline.map((o, i) => h('button', { key: i, type: 'button', className: 'wpv-out' + (o.level === 'h2' ? ' lv2' : '') + (pvActiveBid === o.bid ? ' is-on' : ''), title: o.text, onClick: () => jumpTo(o.bid) }, o.text)) : h('div', { className: 'wpv-outstat' }, zh ? '未识别到标题层级' : 'No headings'),
              h('div', { className: 'wpv-outstat' }, zh ? ('共 ' + blocks.length + ' 块 · 标题 ' + outline.length + ' 个') : (blocks.length + ' blocks'))),
            h('div', { className: 'wpv-mainpane' },
              h('div', { className: 'wpv-toolbar' },
                h('button', { type: 'button', className: 'wpv-tbtn pri', disabled: !blocks.length, onClick: () => { if (blocks.length) addInsert(blocks[blocks.length - 1].bid, 'p'); } }, zh ? '＋ 文末新增段落' : '+ Paragraph at end'),
                h('span', { className: 'wpv-find' },
                  h('input', { placeholder: zh ? '查找内容' : 'Find', value: pvFind, onChange: (e) => setPvFind(e.target.value) }),
                  h('input', { placeholder: zh ? '替换为（可留空）' : 'Replace with', value: pvReplace, onChange: (e) => setPvReplace(e.target.value) }),
                  h('button', { type: 'button', className: 'wpv-tbtn', onClick: () => replaceAllInDoc() }, zh ? '全部替换' : 'Replace all')),
                h('span', { className: 'wpv-hint' }, zh ? 'Ctrl+S 保存新版本；悬停段落右上角可改样式/插入/删除' : 'Ctrl+S saves; hover a block for style/insert/delete')),
              h('div', { className: 'wpv-paper' }, blkEls.length ? blkEls : h('div', { className: 'wpv-empty' }, zh ? '文档为空' : 'Empty'))))
            : (pvBusy ? h('div', { className: 'ewb-empty' }, zh ? '正在加载 Word 预览…' : 'Loading…') : h('div', { className: 'ewb-empty' }, zh ? '尚无已生成的 Word，请先在「看板与交付」执行流水线生成方案，再打开本页；或从右侧预览栏点「交互编辑」。' : 'No Word yet.')));
      }
      const lmNav = (label, target, isOn) => h('button', {
        type: 'button', className: 'lm-nav-item' + (isOn ? ' is-on' : ''),
        onClick: () => { if (target === 'audit') { try { window.__EWB_SET_TAB__ && window.__EWB_SET_TAB__('schemeAudit'); } catch (e) {} } else { setStep(target); setErr(''); } }
      }, label);
      const lmStepTabs = steps.map(([n, label]) => h('span', {
        key: n, className: 'lm-tab' + (step === n ? ' is-on' : ''), style: { cursor: 'pointer' },
        onClick: () => { setStep(n); setErr(''); }
      }, String(label).replace(/^[①②③④⑤⑥]\s*/, '')));
      /* [K6 清理 2026-12-26] 不自建左侧栏/顶栏，外层单棵 .ewb-navtree + 原生右栏统一承载；
         瓴眸浅色样式覆盖 LM_AUDIT_CSS 中的 .lm-* 残留。 */
      return h('div', { className: 'lm-audit-root lm-compile-root', style: { padding: '0 0 24px' } },
        h('style', null, (typeof LM_AUDIT_CSS === 'string' ? LM_AUDIT_CSS : '') + '\n' + `
          .lm-compile-root .lm-shell{display:block!important;width:100%;min-height:0}
          .lm-compile-root .lm-sidebar,.lm-compile-root .lm-topbar{display:none!important}
          .lm-compile-root .lm-main{display:block!important;min-height:0}
          .lm-compile-root .lm-content{padding:0 16px 24px!important;display:block!important;min-height:0}
          .lm-compile-root .ewb-mc-steps{display:flex!important;flex-wrap:wrap;gap:8px;margin-bottom:16px}
          .lm-compile-root .ewb-mc-step,.lm-compile-root .ewb-pa-run{padding:8px 16px;border:1px solid #e2e8f0;border-radius:8px;background:#fff;color:#334155;font-size:13px;cursor:pointer}
          .lm-compile-root .ewb-mc-step.is-on{background:#eff6ff;border-color:#3b82f6;color:#2563eb;font-weight:700}
          .lm-compile-root .ewb-pa-run{background:#2563eb;border-color:#2563eb;color:#fff;font-weight:600}
          .lm-compile-root .ewb-pa-text,.lm-compile-root textarea{background:#fff!important;color:#1e293b!important;border:1px solid #e2e8f0!important;border-radius:8px!important;box-sizing:border-box!important;font-size:13px!important}
          .lm-compile-root .ewb-label,.lm-compile-root .ewb-mc-rulemeta,.lm-compile-root .ewb-pa-note{color:#475569!important}
          .lm-compile-root .ewb-mc-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
          .lm-compile-root .ewb-mc-card,.lm-compile-root .ewb-mc-rule{background:#fff!important;border:1px solid #e2e8f0!important;border-radius:12px!important;padding:14px 16px!important;box-shadow:none!important;color:#1e293b!important;display:flex;flex-direction:column;gap:6px;text-align:left;cursor:pointer}
          .lm-compile-root .ewb-mc-card.is-on{border-color:#3b82f6!important;background:#eff6ff!important;box-shadow:0 0 0 2px #dbeafe!important}
          .lm-compile-root .ewb-mc-card b,.lm-compile-root .ewb-mc-rule b{color:#1e293b!important;font-size:14px!important;display:block}
          .lm-compile-root .ewb-mc-card:hover{border-color:#93c5fd}
          .lm-compile-root .ewb-pa-result,.lm-compile-root .ewb-pa-editor{background:#fff!important;border:1px solid #e2e8f0!important;border-radius:12px!important;padding:16px!important;color:#1e293b!important}
          .lm-compile-root .ewb-pa-report{background:#f8fafc!important;border:1px solid #e2e8f0!important;color:#1e293b!important;border-radius:8px!important}
          .lm-compile-root .ewb-pa-actions{gap:8px;flex-wrap:wrap}
          @media(max-width:1100px){.lm-compile-root .ewb-mc-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
        `),
        h('div', { className: 'lm-shell' },
          h('div', { className: 'lm-main' },
            h('div', { className: 'lm-content' },
              stepBar,
              body))));


    }


    function DesktopApp() {
      useLocaleTick();
      const lang = isZh(langOf()) ? 'zh' : 'en';
      const initEdit = (function () {
        try {
          var sp = new URLSearchParams(location.search || '');
          if (sp.get('edit') === '1' || sp.get('edit') === 'docx') return sp.get('path') || sp.get('file') || '';
        } catch (e) {}
        return '';
      })();
      const [appStep, setAppStep] = useState(() => {
        if (initEdit) return 6;
        try { var v = localStorage.getItem('ewb.compile.step'); if (v) { localStorage.removeItem('ewb.compile.step'); var n = parseInt(v, 10); if (n >= 1 && n <= 6) return n; } } catch (e) {}
        return 1;
      });
      return h('div', { className: 'ewb-root', style: { minHeight: '100%' } },
        h('style', null, String(CSS)),
        h('div', { className: 'ewb-page ewb-page-wide' },
          h('header', { className: 'ewb-head ewb-head-slim' },
            h('div', { className: 'ewb-head-brandline' },
              h('h1', { className: 'ewb-title' }, '方案编制'))),
          h('div', { className: 'ewb-shell' },
            h('div', { className: 'ewb-main' },
              h(MethodCompilePane, { lang: lang, step: appStep, setStep: setAppStep, initialEditPath: initEdit })))));
    }
    return DesktopApp;
  }
});
