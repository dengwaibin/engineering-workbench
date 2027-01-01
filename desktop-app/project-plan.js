window.__ModuleLoader__.load({
  id: '@local/project-plan',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const useState = React.useState, useEffect = React.useEffect, useCallback = React.useCallback, useRef = React.useRef, useMemo = React.useMemo;
    const DSH_DESKTOP = true;
    const APP_SLUG = 'project-plan';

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
function ScheduleAuditPane(props) {
      const { lang } = props;
      const zh = lang === 'zh';
      const DEF = '[{"id":"A","name":"基础开挖","duration":3,"owner":"张工"},{"id":"B","name":"垫层养护","duration":2,"preds":["A"],"owner":"张工"},{"id":"C","name":"基础验收","duration":1,"preds":["B"],"owner":"李工"}]';
      const [text, setText] = useState(DEF);
      const [contract, setContract] = useState('');
      const [busy, setBusy] = useState(false);
      const [result, setResult] = useState(null);
      const [err, setErr] = useState('');
      const run = async () => {
        let acts;
        try { acts = JSON.parse(text); }
        catch (e) { setErr((zh ? '工序 JSON 格式错误：' : 'Invalid activity JSON: ') + (e && e.message || e)); return; }
        if (!Array.isArray(acts)) { setErr(zh ? '工序表须为 JSON 数组' : 'Activities must be a JSON array'); return; }
        setBusy(true); setErr(''); setResult(null);
        try {
          const body = { activities: acts };
          if (contract !== '') body.contractDays = Number(contract);
          const r = await hostPost(API.scheduleAudit, body);
          setResult(r && r.data ? r.data : r);
        } catch (e) { setErr(String((e && e.message) || e)); }
        setBusy(false);
      };
      const level = result && result.level;
      const checks = (result && result.checks) || [];
      return h('div', { className: 'ewb-pa' },
        h('div', { className: 'ewb-pa-head' },
          h('h3', null, zh ? '进度计划 · 关键线路 + 报审闸门' : 'Schedule · critical path + release gate'),
          h('p', { className: 'ewb-pa-sub' }, zh ? '填工序 JSON（id/name/duration/preds/owner），算 ES/EF/LS/LF/浮时与关键线路；悬空前置、循环、超合同工期一律 P0 拦截。' : 'Enter activities JSON (id/name/duration/preds/owner); computes CPM times and critical path. Dangling/cycle/over-contract block release.')),
        h('div', { className: 'ewb-pa-editor' },
          h('textarea', { className: 'ewb-pa-text', value: text, placeholder: zh ? '工序 JSON 数组…' : 'Activities JSON array…', onChange: (e) => setText(e.target.value) }),
          h('div', { className: 'ewb-pa-actions' },
            h('input', { className: 'ewb-pa-text', style: { minHeight: 'auto', width: '160px', padding: '6px 10px' }, type: 'number', value: contract, placeholder: zh ? '合同工期(天,可选)' : 'Contract days (opt)', onChange: (e) => setContract(e.target.value) }),
            h('button', { type: 'button', className: 'ewb-pa-run', onClick: run, disabled: busy }, busy ? (zh ? '计算中…' : 'Computing…') : (zh ? '计算并校验' : 'Compute & audit')))),
        err ? h('div', { className: 'ewb-pa-err' }, err) : null,
        result ? h('div', { className: 'ewb-pa-result' },
          h('div', { className: 'ewb-pa-verdict ' + (level || '') },
            h('span', { className: 'ewb-pa-level' }, String(level || '').toUpperCase()),
            h('span', null, result.releasable ? (zh ? '✓ 可报审' : 'Releasable') : (zh ? '✗ 暂不可报审（存在 P0）' : 'Blocked (P0)')),
            h('span', { className: 'ewb-pa-count' }, (zh ? '通过 ' : 'passed ') + result.passed + ' / ' + result.total)),
          h('div', { className: 'ewb-pa-count' }, (zh ? '总工期 ' : 'Duration ') + result.totalDuration + (zh ? ' 天 · 关键线路 ' : ' d · Critical path ') + ((result.criticalPath || []).join(' → ') || '-')),
          checks.length ? h('div', { className: 'ewb-pa-checks' }, checks.map((ck, i) => h('div', { key: i, className: 'ewb-pa-check ' + (ck.pass ? 'PASS' : 'FAIL') },
            h('span', { className: 'ewb-pa-badge' }, ck.level || ''),
            h('span', { className: 'ewb-pa-ckname' }, ck.label || ck.id || ''),
            h('span', { className: 'ewb-pa-ckdetail' }, ck.detail || '')))) : null,
          result.report ? h('details', { className: 'ewb-pa-report' }, h('summary', null, zh ? '查看时标表与 Markdown 报告' : 'View time-scaled table & report'), h('pre', null, String(result.report))) : null
        ) : null,
        h('div', { className: 'ewb-pa-note' }, zh ? '边界：仅纯逻辑 CPM 与文本可判定闸门；资源平衡、实测实量、赶工成本需人工或专业软件复核。' : 'Boundary: pure-logic CPM and text-checkable gate only; resource leveling and acceleration costs need manual review.')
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
              h('h1', { className: 'ewb-title' }, '计划'))),
          h('div', { className: 'ewb-shell' },
            h('div', { className: 'ewb-main' },
              h(ScheduleAuditPane, { lang: lang })))));
    }
    return DesktopApp;
  }
});
