# -*- coding: utf-8 -*-
"""生成网页桌面端单文件应用（index.html + 四个独立 app 页）。

统一外壳：左侧导航 + 顶部工程上下文 + 五个业务视图（总览/方案编制/方案审核/计划/资料）。
所有 bundle 内联，脱离 DSH 插件宿主；后端为同目录 server.py。
"""
import io, os, shutil, json

DESK = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(DESK)
WEB = os.path.join(DESK, 'web')
os.makedirs(WEB, exist_ok=True)

def rd(name):
    return io.open(os.path.join(DESK, name), encoding='utf-8').read()

assets = {
    'react': rd('react.js'),
    'react-dom': rd('react-dom.js'),
    'core': rd('desktop-core.js'),
    'plan-compile': rd('plan-compile.js'),
    'plan-ledger': rd('plan-ledger.js'),
    'plan-audit': rd('plan-audit.js'),
    'project-plan': rd('project-plan.js'),
    'project-docs': rd('project-docs.js'),
    'knowledge': rd('knowledge.js'),
}

APPS = [
    ('overview', '总览工作台', None),
    ('plan-compile', '方案编制', 'bundle-plan-compile'),
    ('plan-ledger', '方案台账', 'bundle-plan-ledger'),
    ('knowledge', '知识库', 'bundle-knowledge'),
    ('plan-audit', '方案审核', 'bundle-plan-audit'),
    ('project-plan', '计划', 'bundle-project-plan'),
    ('project-docs', '资料', 'bundle-project-docs'),
]

TEMPLATE = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>工程管理工作台 · 网页桌面端</title>
<style>
:root{--bg:#f4f6fa;--panel:#fff;--line:#e4e8f0;--ink:#1e293b;--muted:#64748b;--accent:#2563eb;--accent-soft:#eff6ff;--ok:#0f9d58;--warn:#d97706;--danger:#dc2626}
*{box-sizing:border-box}
html,body{margin:0;padding:0;height:100%;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;background:var(--bg);color:var(--ink);overflow:hidden}
#boot{position:fixed;inset:0;z-index:9999;background:var(--bg);display:flex;align-items:center;justify-content:center;flex-direction:column;gap:10px;color:var(--muted);font-size:13px}
#boot .sp{width:28px;height:28px;border:3px solid #dbeafe;border-top-color:var(--accent);border-radius:50%;animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
#layout{display:flex;height:100%;width:100%}
#side{width:218px;flex:0 0 218px;background:#0f172a;color:#cbd5e1;display:flex;flex-direction:column;min-height:0}
#side .brand{display:flex;align-items:center;gap:10px;padding:16px 16px 14px;border-bottom:1px solid #1e293b}
#side .mark{width:30px;height:30px;border-radius:9px;background:linear-gradient(135deg,#3b82f6,#1d4ed8);color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:14px}
#side .bname{font-size:14px;font-weight:700;color:#f8fafc;line-height:1.2}
#side .bsub{font-size:10px;color:#94a3b8;margin-top:2px}
#side .nav{flex:1;overflow:auto;padding:12px 10px}
#side .nav-label{font-size:10px;color:#64748b;letter-spacing:.08em;padding:8px 10px 6px}
#side .nav-btn{width:100%;display:flex;align-items:center;gap:10px;border:0;background:transparent;color:#cbd5e1;padding:10px 12px;border-radius:8px;font-size:13px;cursor:pointer;text-align:left;margin-bottom:3px}
#side .nav-btn:hover{background:#1e293b;color:#fff}
#side .nav-btn.active{background:#1d4ed8;color:#fff;font-weight:600}
#side .nav-btn .ico{width:18px;text-align:center;font-size:14px;opacity:.9}
#side .foot{padding:12px 16px;border-top:1px solid #1e293b;font-size:11px;color:#64748b;line-height:1.6}
#main{flex:1;min-width:0;display:flex;flex-direction:column;min-height:0}
#top{height:54px;flex:0 0 54px;background:var(--panel);border-bottom:1px solid var(--line);display:flex;align-items:center;gap:12px;padding:0 18px}
#top .crumb{font-size:15px;font-weight:700;color:#0f172a;white-space:nowrap}
#top .crumb small{font-weight:400;color:var(--muted);font-size:12px;margin-left:8px}
#top .spacer{flex:1}
#top .proj-chip{display:flex;align-items:center;gap:6px;background:#f1f5f9;border:1px solid var(--line);border-radius:8px;padding:5px 10px;font-size:12px;color:#334155;max-width:340px}
#top .proj-chip b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
#top .btn{border:1px solid var(--line);background:#fff;border-radius:7px;padding:5px 10px;font-size:12px;color:#334155;cursor:pointer;white-space:nowrap}
#top .btn:hover{background:#f8fafc;border-color:#cbd5e1}
#top .btn.primary{background:var(--accent);border-color:var(--accent);color:#fff}
#top .status{font-size:11px;color:var(--muted);white-space:nowrap}
#content{flex:1;min-height:0;overflow:auto;background:var(--bg)}
#content>div{min-height:100%}
#top .btn.on{background:var(--accent-soft);border-color:#93c5fd;color:#1d4ed8}
#rside{display:none;flex-direction:column;flex:0 0 auto;width:var(--rsw,min(48vw,860px));min-width:380px;max-width:82vw;background:#fff;border-left:1px solid #dbe1ea;box-shadow:-10px 0 28px rgba(15,23,42,.07);min-height:0;position:relative;z-index:15}
#layout.rside-open #rside{display:flex}
#rside .rres{position:absolute;left:-4px;top:0;bottom:0;width:8px;cursor:col-resize;z-index:5}
#rside .rres:hover,#rside .rres.drag{background:rgba(37,99,235,.28)}
#rside .rtabbar{flex:0 0 38px;display:flex;align-items:flex-end;gap:3px;padding:5px 7px 0;background:#e8edf5;border-bottom:1px solid #d5dde8;overflow-x:auto;overflow-y:hidden;scrollbar-width:thin}
#rside .rtab{display:flex;align-items:center;gap:5px;height:32px;max-width:230px;min-width:96px;flex:0 0 auto;padding:0 3px 0 7px;border:1px solid #c9d3e0;border-bottom:0;border-radius:8px 8px 0 0;background:#f4f7fb;color:#5b6b82;font-size:11.5px;cursor:pointer;user-select:none}
#rside .rtab:hover{background:#fbfdff;color:#1e293b}
#rside .rtab.active{background:#fff;color:#0f172a;font-weight:700;border-color:#93b4e8;box-shadow:inset 0 2px 0 #2563eb}
#rside .rtab .tico{flex:0 0 auto;font-size:9px;font-weight:700;padding:1px 4px;border-radius:4px;background:#dbeafe;color:#1d4ed8;max-width:46px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#rside .rtab .tnm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#rside .rtab .tx{flex:0 0 auto;border:0;background:transparent;color:#94a3b8;font-size:14px;line-height:1;width:18px;height:20px;padding:0;border-radius:4px;cursor:pointer;font-family:inherit}
#rside .rtab .tx:hover{background:#fee2e2;color:#b91c1c}
#rside .rhd{height:42px;flex:0 0 42px;display:flex;align-items:center;gap:7px;padding:0 9px 0 12px;border-bottom:1px solid var(--line);background:#f8fafc}
#rside .rbadge{font-size:10px;font-weight:700;padding:2px 6px;border-radius:5px;background:#dbeafe;color:#1d4ed8;white-space:nowrap;max-width:70px;overflow:hidden;text-overflow:ellipsis}
#rside .rttl{font-size:12.5px;font-weight:700;color:#0f172a;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1;min-width:0}
#rside .rmeta{font-size:10px;color:#64748b;white-space:nowrap;max-width:170px;overflow:hidden;text-overflow:ellipsis}
#rside .rbtn{border:1px solid #cbd5e1;background:#fff;color:#334155;border-radius:6px;padding:3px 8px;font-size:11px;cursor:pointer;white-space:nowrap;text-decoration:none;line-height:1.5;font-family:inherit}
#rside .rbtn:hover{border-color:#2563eb;color:#1d4ed8}
#rside .rbtn.icon{padding:2px 6px;font-weight:700}
#rside .rzoominfo{font-size:10px;color:#64748b;min-width:34px;text-align:center}
#rside .rbd{flex:1;min-height:0;display:flex;flex-direction:column;overflow:hidden;background:#525659;position:relative}
#rside .rpane{flex:1;min-height:0;display:none;flex-direction:column;overflow:hidden;position:relative;width:100%}
#rside .rpane.on{display:flex}
#rside .rpane>iframe{flex:1;width:100%;min-height:0;border:0;display:block;background:#525659}
#rside .rpane>iframe.rweb{background:#fff}
#rside .rimg{flex:1;min-height:0;overflow:auto;display:flex;align-items:center;justify-content:center;background:#0f172a;padding:12px}
#rside .rimg img{max-width:100%;max-height:100%;object-fit:contain;background:#fff;transition:transform .12s;transform-origin:center center;box-shadow:0 4px 18px rgba(0,0,0,.35)}
#rside .rtx{flex:1;min-height:0;overflow:auto;margin:0;padding:16px 18px;background:#fff;font:12.5px/1.75 Consolas,'Microsoft YaHei',monospace;white-space:pre-wrap;word-break:break-word;color:#1e293b}
#rside .rvideo{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;background:#000}
#rside .rvideo video{max-width:100%;max-height:100%;outline:none}
#rside .raudio{flex:1;display:flex;align-items:center;justify-content:center;background:#f1f5f9;padding:20px}
#rside .raudio audio{width:min(440px,100%)}
#rside .rload,#rside .rempty{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:26px;text-align:center;font-size:13px;line-height:1.8;color:#e2e8f0;background:#334155}
#rside .rload .sp{width:30px;height:30px;border:3px solid rgba(255,255,255,.25);border-top-color:#fff;border-radius:50%;animation:spin .8s linear infinite}
#rside .rload .sub{font-size:11px;color:#cbd5e1;max-width:380px}
#rside .rempty .ico{font-size:36px;line-height:1}
#rside .rempty b{font-size:14px;color:#fff}
#rside .rempty .sub{font-size:12px;color:#cbd5e1;max-width:400px;word-break:break-all}
#rside .rempty .act{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin-top:4px}
#rside .rempty .act a{padding:5px 12px;font-size:12px;background:#fff;color:#1e293b;border-radius:7px;text-decoration:none}
#rside .rft{flex:0 0 auto;padding:6px 12px;border-top:1px solid var(--line);background:#f8fafc;font-size:10.5px;color:#64748b;font-family:Consolas,monospace;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* 原生格式渲染：Word(docx-preview) / Excel(ExcelJS) / PPT(pptx-preview) */
#rside .rdocx-scroll{flex:1;min-height:0;overflow:auto;background:#525659;padding:14px 10px 20px}
#rside .rdocx-host{min-height:100%}
#rside .rdocx-host .docx-wrapper{background:transparent!important;padding:0!important;display:flex;flex-direction:column;align-items:center;gap:14px}
#rside .rdocx-host .docx-wrapper>section.docx{box-shadow:0 4px 18px rgba(0,0,0,.35);margin:0 auto!important;max-width:100%;overflow:hidden}
#rside .rxl-wrap{flex:1;min-height:0;display:flex;flex-direction:column;background:#fff}
#rside .rxl-tabs{flex:0 0 auto;display:flex;gap:2px;padding:5px 8px;background:#f1f5f9;border-bottom:1px solid #dbe1ea;overflow-x:auto}
#rside .rxl-tab{border:1px solid transparent;background:transparent;color:#475569;border-radius:5px 5px 0 0;padding:3px 10px;font-size:11.5px;cursor:pointer;white-space:nowrap}
#rside .rxl-tab.active{background:#fff;border-color:#cbd5e1;border-bottom-color:#fff;color:#0f172a;font-weight:700}
#rside .rxl-scroll{flex:1;min-height:0;overflow:auto;background:#fff;padding:0}
#rside table.xltable{border-collapse:collapse;table-layout:fixed;font-family:'Microsoft YaHei',Calibri,Arial,sans-serif;font-size:12px;background:#fff}
#rside table.xltable td{border:1px solid #e2e8f0;padding:2px 5px;vertical-align:middle;overflow:hidden;white-space:pre-wrap;word-break:break-word;line-height:1.35;color:#111827}
#rside table.xltable tr.xlhead td{position:sticky;top:0;z-index:1;background:#eef4ff}
#rside .rpptx-wrap{flex:1;min-height:0;overflow:auto;background:#2b3441;padding:12px;display:flex;flex-direction:column;align-items:center}
#rside .rpptx-host{width:100%;display:flex;flex-direction:column;align-items:center;gap:10px;color:#e2e8f0}
#rside .rpptx-host canvas,#rside .rpptx-host svg{max-width:100%}
#rside .rpptx-host .pptx-preview-wrapper{background:#3a4556!important;padding:10px!important;border-radius:8px;max-width:100%;overflow:auto}
#rside .rpptx-host .pptx-preview-slide-wrapper{box-shadow:0 6px 22px rgba(0,0,0,.4);margin:0 auto}
#rside .rweb-note{flex:0 0 auto;display:flex;align-items:center;gap:8px;padding:5px 10px;background:#eff6ff;border-bottom:1px solid #bfdbfe;font-size:11px;color:#1e40af}
#rside .rweb-note .sp{flex:1}
#rside .rweb-note a{color:#1d4ed8;text-decoration:none;font-weight:700}
#rside .rweb-native-holder{flex:1;min-height:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:26px;text-align:center;background:#fff;color:#334155;font-size:13px}
#rside .rweb-native-holder .ico{font-size:42px;line-height:1}
#rside .rweb-native-holder b{font-size:15px;color:#0f172a}
#rside .rweb-native-holder .sub{font-size:12px;color:#64748b;max-width:420px;line-height:1.8}
.toast{position:fixed;right:18px;bottom:18px;z-index:9998;background:#0f172a;color:#fff;padding:10px 14px;border-radius:9px;font-size:12px;box-shadow:0 10px 30px rgba(15,23,42,.25);opacity:0;transform:translateY(8px);transition:.2s;pointer-events:none}
.toast.show{opacity:1;transform:none}
.toast.err{background:#b91c1c}
#ov{padding:24px 28px;max-width:1360px;margin:0 auto}
#ov .hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:#fff;border-radius:14px;padding:26px 28px;display:flex;justify-content:space-between;align-items:center;gap:20px;box-shadow:0 8px 24px rgba(37,99,235,.18)}
#ov .hero h2{margin:0 0 8px;font-size:22px;letter-spacing:.02em}
#ov .hero p{margin:0;opacity:.9;font-size:13px;line-height:1.6}
#ov .hero .tag{display:inline-block;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.3);border-radius:99px;padding:4px 12px;font-size:11px;margin-bottom:12px}
#ov .kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:18px 0}
#ov .kpi{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px 18px}
#ov .kpi .lab{font-size:12px;color:var(--muted)}
#ov .kpi .val{font-size:26px;font-weight:700;margin-top:6px;color:#0f172a}
#ov .kpi .sub{font-size:11px;color:var(--muted);margin-top:4px}
#ov .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
#ov .card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px 20px}
#ov .card h3{margin:0 0 6px;font-size:15px}
#ov .card .desc{font-size:12px;color:var(--muted);line-height:1.6;margin-bottom:14px}
#ov .mods{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
#ov .mod{border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:#f8fafc;cursor:pointer;transition:.15s;text-align:left}
#ov .mod:hover{border-color:#93c5fd;background:var(--accent-soft);transform:translateY(-1px)}
#ov .mod .t{font-weight:700;font-size:13px;color:#0f172a}
#ov .mod .d{font-size:11px;color:var(--muted);margin-top:4px;line-height:1.5}
#ov .list{display:flex;flex-direction:column;gap:8px;font-size:12px}
#ov .row{display:flex;align-items:center;justify-content:space-between;padding:9px 12px;border:1px solid var(--line);border-radius:8px;background:#f8fafc}
#ov .row b{font-weight:600}
#ov .row .pill{font-size:10px;padding:2px 8px;border-radius:99px;background:#e0f2fe;color:#0369a1}
#ov .row .pill.ok{background:#dcfce7;color:#15803d}
#ov .row .pill.warn{background:#fef3c7;color:#b45309}
#ov .row .pill.bad{background:#fee2e2;color:#b91c1c}
@media(max-width:980px){#ov .kpis{grid-template-columns:repeat(2,1fr)}#ov .grid{grid-template-columns:1fr}#side{width:180px;flex-basis:180px}}
@media print{#side,#top,#boot,.toast{display:none!important}#layout,#main,#content{display:block!important;height:auto!important;overflow:visible!important}body{overflow:visible!important;background:#fff}}
</style>
</head>
<body>
<div id="boot"><div class="sp"></div><div>正在加载工程管理工作台…</div></div>
<div id="layout">
  <aside id="side">
    <div class="brand"><span class="mark">工</span><div><div class="bname">工程管理工作台</div><div class="bsub">网页桌面端 · 本机离线</div></div></div>
    <div class="nav" id="nav"></div>
    <div class="foot">本地数据引擎 · 无需安装<br>模板库与规则库在线同步</div>
  </aside>
  <div id="main">
    <header id="top">
      <div class="crumb" id="crumb">总览工作台</div>
      <div class="spacer"></div>
      <div class="proj-chip" id="projChip" title="当前工程上下文"><span>📁</span><b id="projName">未打开工程</b></div>
      <button class="btn" id="btnNewProj">新建工程</button>
      <button class="btn" id="btnOpenProj">打开工程</button>
      <button class="btn" id="btnPreview" title="右侧预览栏：预览 Word / Excel / PPT / PDF / 图片 / 音视频等原文件（Alt+P）">◫ 预览栏</button>
      <button class="btn primary" id="btnPrint">打印 / PDF</button>
      <span class="status" id="status">就绪</span>
    </header>
    <div id="content"></div>
  </div>
  <aside id="rside" aria-label="右侧预览栏">
    <div class="rres" id="rsideRes" title="拖动调整预览栏宽度"></div>
    <div class="rtabbar" id="rsideTabs" role="tablist"></div>
    <div class="rhd">
      <span class="rbadge" id="rsideType">预览</span>
      <span class="rttl" id="rsideTitle">文件预览</span>
      <span class="rmeta" id="rsideMeta"></span>
      <span style="display:none;align-items:center;gap:2px" id="rsideZoom">
        <button class="rbtn icon" id="rsideZoomOut" title="缩小">−</button>
        <span class="rzoominfo" id="rsideZoomInfo">100%</span>
        <button class="rbtn icon" id="rsideZoomIn" title="放大">＋</button>
      </span>
      <a class="rbtn" id="rsideNew" target="_blank" rel="noopener" title="在新窗口打开原文件">↗ 新窗口</a>
      <button class="rbtn" id="rsideEdit" style="display:none" title="在方案预览交互编辑器中打开，可直接改标题/正文/表格并另存新版本">✎ 交互编辑</button>
      <a class="rbtn" id="rsideDl" download title="下载原文件">⬇ 下载</a>
      <button class="rbtn" id="rsideClose" title="关闭预览栏">✕</button>
    </div>
    <div class="rbd" id="rsideBody">
      <div class="rempty"><div class="ico">◫</div><b>右侧预览栏</b><div class="sub">在知识库、台账附件或成果文件中点击文件，即可在此按源文件格式预览，不离开当前页面。</div></div>
    </div>
    <div class="rft" id="rsideFoot">支持 Word · Excel · PPT · PDF · 图片 · 音视频 · 文本</div>
  </aside>
</div>
<div class="toast" id="toast"></div>
<script id="bundle-js-tokens" type="text/plain">__JS_TOKENS__</script>
<script id="bundle-loose-envify" type="text/plain">__LOOSE_ENVIFY__</script>
<script id="bundle-scheduler" type="text/plain">__SCHEDULER__</script>
<script id="bundle-react" type="text/plain">__REACT__</script>
<script id="bundle-react-dom" type="text/plain">__REACT_DOM__</script>
<script id="bundle-core" type="text/plain">__CORE__</script>
<script id="bundle-plan-compile" type="text/plain">__PLAN_COMPILE__</script>
<script id="bundle-plan-ledger" type="text/plain">__PLAN_LEDGER__</script>
<script id="bundle-knowledge" type="text/plain">__KNOWLEDGE__</script>
<script id="bundle-plan-audit" type="text/plain">__PLAN_AUDIT__</script>
<script id="bundle-project-plan" type="text/plain">__PROJECT_PLAN__</script>
<script id="bundle-project-docs" type="text/plain">__PROJECT_DOCS__</script>
<script>
(function(){
  var START='__START__';
  var APPS=__APPS__;
  var modules={};
  function req(id){ if(modules[id]) return modules[id].exports; throw new Error('模块未注册: '+id); }
  function runCjs(id,moduleId){ var src=document.getElementById(id).textContent; var module={exports:{}}; (new Function('module','exports','require',src))(module,module.exports,req); modules[moduleId]={exports:module.exports}; }
  window.__ModuleLoader__={load:function(def){modules[def.id]=def.factory;}};
  var mountedRoot=null;
  function invokeModule(src){ try{ ReactDOM.unmountComponentAtNode(document.getElementById('content')); }catch(e){} var captured=null; var prev=window.__ModuleLoader__; window.__ModuleLoader__={load:function(def){captured=def;}}; var fn=new Function('window','location','document','__ModuleLoader__','React','ReactDOM','h','useState','useEffect','useCallback','useRef','useMemo',src); try{ fn.call(window,window,location,document,window.__ModuleLoader__,React,ReactDOM,h,useState,useEffect,useCallback,useRef,useMemo); }finally{ window.__ModuleLoader__=prev; } if(!captured) throw new Error('模块未注册'); var m={exports:{}}; var ret=captured.factory(req); var exp=(typeof ret==='function'||(ret&&typeof ret==='object'&&!Array.isArray(ret)))?ret:m.exports; modules[captured.id]={exports:exp}; return exp; }
  function mountPlugin(id,slug){ return invokeModule(document.getElementById(id).textContent); }
  runCjs('bundle-js-tokens','js-tokens'); runCjs('bundle-loose-envify','loose-envify'); runCjs('bundle-scheduler','scheduler');
  runCjs('bundle-react','react'); runCjs('bundle-react-dom','react-dom');
  invokeModule(document.getElementById('bundle-core').textContent);
  var React=req('react'), ReactDOM=req('react-dom'), h=React.createElement;
  var useState=React.useState, useEffect=React.useEffect, useCallback=React.useCallback, useRef=React.useRef, useMemo=React.useMemo;
  window.React=React; window.ReactDOM=ReactDOM;
  var $toast=document.getElementById('toast'), tt=null;
  function toast(msg,err){ $toast.textContent=msg; $toast.className='toast show'+(err?' err':''); clearTimeout(tt); tt=setTimeout(function(){$toast.className='toast';},3200); }
  window.__appToast=toast;
  var state={slug:START,project:null,health:null,packs:null,coverage:null,activeSeq:0};
  try{ state.project=JSON.parse(localStorage.getItem('eng.desk.project')||'null'); }catch(e){}
  function saveProject(p){ state.project=p; try{ localStorage.setItem('eng.desk.project',JSON.stringify(p)); }catch(e){} renderTop(); }
  window.__engGetProject=function(){return state.project;};
  window.__engSetProject=function(p){saveProject(p);};
  function api(path,body){ return fetch(path,body===undefined?{headers:{accept:'application/json'}}:{method:'POST',headers:{'content-type':'application/json',accept:'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json();}); }
  window.__engApi=api;
  window.__engDownload=function(url,filename){ if(!url)return; var a=document.createElement('a'); a.href=url; a.download=filename||''; document.body.appendChild(a); a.click(); a.remove(); toast('已开始下载：'+(filename||'文件')); };
  function status(s){ document.getElementById('status').textContent=s; }
  window.__engStatus=status;
  // ===== 右侧预览栏：多标签页 + 源文件原生格式渲染（Word/Excel/PPT/PDF/图片/音视频/文本/网页） =====
  var RPV={open:false,tabs:[],activeId:'',seq:0,libs:{}};
  var $layout=document.getElementById('layout'), $rside=document.getElementById('rside'), $rbody=document.getElementById('rsideBody'), $rtabs=document.getElementById('rsideTabs');
  var $rtype=document.getElementById('rsideType'), $rtitle=document.getElementById('rsideTitle'), $rmeta=document.getElementById('rsideMeta');
  var $rfoot=document.getElementById('rsideFoot'), $rnew=document.getElementById('rsideNew'), $rdl=document.getElementById('rsideDl'), $rzoom=document.getElementById('rsideZoom'), $rzi=document.getElementById('rsideZoomInfo'), $redit=document.getElementById('rsideEdit');
  RPV.emptyEl=$rbody.querySelector('.rempty');
  var EXT_KIND={doc:'Word',docx:'Word',xls:'Excel',xlsx:'Excel',xlsm:'Excel',csv:'表格',ppt:'PPT',pptx:'PPT',pdf:'PDF',jpg:'图片',jpeg:'图片',png:'图片',gif:'图片',bmp:'图片',webp:'图片',svg:'图片',mp4:'视频',webm:'视频',ogg:'视频',mov:'视频',mp3:'音频',wav:'音频',m4a:'音频',aac:'音频',flac:'音频',txt:'文本',md:'Markdown',json:'JSON',log:'日志',xml:'XML',ini:'配置',yml:'YAML',yaml:'YAML',html:'网页',htm:'网页',dwg:'图纸',dxf:'图纸',zip:'压缩包',rar:'压缩包','7z':'压缩包'};
  function extOf(name,ext){ var e=String(ext||'').replace(/^\./,'').toLowerCase(); if(!e){ var m=String(name||'').match(/\.([A-Za-z0-9]+)$/); e=m?m[1].toLowerCase():''; } return e; }
  function baseName(p){ return String(p||'').replace(/[\\\/]+$/,'').split(/[\\\/]/).pop()||'文件'; }
  function isAbsPath(p){ p=String(p||''); return /^[A-Za-z]:[\\/]/.test(p)||p.indexOf('\\\\')===0||p.charAt(0)==='/'; }
  function mkBaseUrl(path){ if(isAbsPath(path)) return '/api/office/file?path='+encodeURIComponent(path); return '/api/download?path='+encodeURIComponent(String(path||'').replace(/\\/g,'/')); }
  function withInline(u){ u=String(u||''); if(!u) return ''; if(/[?&]inline=1(?:&|$)/.test(u)) return u; if(/^https?:/i.test(u)) return u; return u+(u.indexOf('?')>=0?'&':'?')+'inline=1'; }
  function stripInline(u){ return String(u||'').replace(/([?&])inline=1(?=&|$)/g,'$1').replace(/[?&]$/,''); }
  function mkEl(tag,cls,txt){ var n=document.createElement(tag); if(cls) n.className=cls; if(txt!=null) n.textContent=txt; return n; }
  function rActive(){ for(var i=0;i<RPV.tabs.length;i++){ if(RPV.tabs[i].id===RPV.activeId) return RPV.tabs[i]; } return null; }
  function rSideOpen(){ $layout.classList.add('rside-open'); RPV.open=true; var b=document.getElementById('btnPreview'); if(b) b.classList.add('on'); rSyncNativeDock(); }
  function rSideClose(){ $layout.classList.remove('rside-open'); RPV.open=false; var b=document.getElementById('btnPreview'); if(b) b.classList.remove('on'); rSyncNativeDock(); }
  function rClearHead(){ $rtype.textContent='预览'; $rtitle.textContent='文件预览'; $rtitle.title=''; $rmeta.textContent=''; $rnew.style.display='none'; $rdl.style.display='none'; $rzoom.style.display='none'; if($redit) $redit.style.display='none'; $rfoot.textContent='支持 Word · Excel · PPT · PDF · 图片 · 音视频 · 文本 · 腾讯文档'; }
  function rSetHead(tab){
    $rtype.textContent=tab.kind||'预览';
    $rtitle.textContent=tab.name||'文件预览'; $rtitle.title=tab.name||'';
    $rmeta.textContent=tab.meta||'';
    $rnew.style.display=tab.inlineUrl?'':'none'; if(tab.inlineUrl) $rnew.href=tab.inlineUrl;
    $rdl.style.display=tab.dlUrl?'':'none'; if(tab.dlUrl) $rdl.href=tab.dlUrl;
    $rzoom.style.display=tab.zoomable?'flex':'none';
    if($redit){
      var canEdit=tab && tab.type==='file' && (String(tab.ext||'').toLowerCase()==='docx' || /\.docx$/i.test(String(tab.path||tab.name||''))) && tab.editable!==false;
      $redit.style.display=canEdit?'':'none';
      $redit.title=canEdit?'在方案预览交互编辑器中打开：直接改标题/正文/表格、增删段落和表格行，保存生成新版本':'';
    }
    if($rzi) $rzi.textContent=Math.round((tab.zoom||1)*100)+'%';
    $rfoot.textContent=tab.type==='web' ? (tab.inlineUrl||tab.name||'') : ((tab.path||tab.name)+(tab.path?('　·　'+(tab.kind||'文件')+'　·　'+(tab.nativeLabel||'原文件预览')):''));
  }
  function rTabMeta(tab,meta){ tab.meta=meta||''; if(RPV.activeId===tab.id) $rmeta.textContent=tab.meta; }
  function rRenderTabs(){
    $rtabs.innerHTML='';
    if(!RPV.tabs.length){ $rtabs.style.display='none'; return; }
    $rtabs.style.display='flex';
    RPV.tabs.forEach(function(t){
      var b=mkEl('div','rtab'+(t.id===RPV.activeId?' active':''));
      b.setAttribute('role','tab'); b.title=t.name||''; b.setAttribute('data-tab-id',t.id);
      b.appendChild(mkEl('span','tico',t.kind||'文件'));
      b.appendChild(mkEl('span','tnm',t.name||'未命名'));
      var x=mkEl('button','tx','×'); x.type='button'; x.title='关闭此标签页';
      x.onclick=function(ev){ ev.stopPropagation(); rCloseTab(t.id); };
      b.appendChild(x);
      b.onclick=function(){ rActivate(t.id); };
      $rtabs.appendChild(b);
    });
    try{ var act=$rtabs.querySelector('.rtab.active'); if(act&&act.scrollIntoView) act.scrollIntoView({block:'nearest',inline:'nearest'}); }catch(_e){}
  }
  function rShowEmpty(){
    RPV.tabs.forEach(function(t){ if(t.el) t.el.classList.remove('on'); });
    if(RPV.emptyEl) RPV.emptyEl.style.display='';
    rClearHead();
  }
  function rActivate(id){
    var t=null; for(var i=0;i<RPV.tabs.length;i++){ if(RPV.tabs[i].id===id) t=RPV.tabs[i]; }
    if(!t) return;
    RPV.activeId=id; rSideOpen();
    if(RPV.emptyEl) RPV.emptyEl.style.display='none';
    RPV.tabs.forEach(function(x){ if(x.el) x.el.classList.toggle('on',x.id===id); });
    rRenderTabs(); rSetHead(t);
    if(!t.loaded){ t.loaded=true; rRenderTab(t); }
    rSyncNativeDock();
    if(t.type==='native-dock'){ var nr=rNativeRect(); if(nr){ try{ window.engNativeDock.setBounds(nr); }catch(_e){} } }
  }
  function rCloseTab(id){
    var idx=-1; for(var i=0;i<RPV.tabs.length;i++){ if(RPV.tabs[i].id===id) idx=i; }
    if(idx<0) return;
    var t=RPV.tabs[idx]; t.closed=true;
    if(t.type==='native-dock'){ if(!t._nativeClosed){ t._nativeClosed=true; try{ if(window.engNativeDock) window.engNativeDock.close(); }catch(_e){} } rStopNativeTimer(); }
    if(t.objUrls) t.objUrls.forEach(function(u){ try{ URL.revokeObjectURL(u); }catch(_e){} });
    if(t.el&&t.el.parentNode) t.el.parentNode.removeChild(t.el);
    RPV.tabs.splice(idx,1);
    if(RPV.activeId===id){
      RPV.activeId='';
      if(RPV.tabs.length){ rActivate(RPV.tabs[Math.min(idx,RPV.tabs.length-1)].id); }
      else { rRenderTabs(); rShowEmpty(); }
    } else rRenderTabs();
    rSyncNativeDock();
  }
  function rPaneLoading(tab,title,sub){
    tab.el.innerHTML='';
    var d=mkEl('div','rload');
    d.appendChild(mkEl('div','sp'));
    d.appendChild(mkEl('div',null,title||'正在直接渲染源文件…'));
    var s=mkEl('div','sub',sub||''); d.appendChild(s); tab.el.appendChild(d);
  }
  function rTabError(tab,title,msg){
    if(tab.closed||!tab.el) return;
    rTabMeta(tab,'渲染失败');
    tab.el.innerHTML='';
    var d=mkEl('div','rempty');
    d.appendChild(mkEl('div','ico','📄'));
    d.appendChild(mkEl('b',null,title||'无法直接渲染该文件'));
    d.appendChild(mkEl('div','sub',msg||''));
    var act=mkEl('div','act');
    if(tab.inlineUrl){ var a1=mkEl('a',null,'新窗口打开原文件'); a1.href=tab.inlineUrl; a1.target='_blank'; a1.rel='noopener'; act.appendChild(a1); }
    if(tab.dlUrl){ var a2=mkEl('a',null,'下载原文件'); a2.href=tab.dlUrl; a2.download=''; act.appendChild(a2); }
    d.appendChild(act); tab.el.appendChild(d);
  }
  function rSetZoom(z){ var t=rActive(); if(!t||!t.imgEl) return; t.zoom=Math.max(0.25,Math.min(4,z)); t.imgEl.style.transform='scale('+t.zoom+')'; $rzi.textContent=Math.round(t.zoom*100)+'%'; }

  // ---- 浏览器端渲染库按需加载（本地 vendor，不联网） ----
  var LIB_URLS={jszip:'/vendor/office-preview/jszip.min.js',docx:'/vendor/office-preview/docx-preview.min.js',exceljs:'/vendor/office-preview/exceljs.min.js',xlsx:'/vendor/office-preview/xlsx.full.min.js',pptx:'/vendor/office-preview/pptx-preview.umd.js'};
  function loadScript(src){ return new Promise(function(resolve,reject){ var s=document.createElement('script'); s.src=src; s.async=true; s.onload=function(){ resolve(); }; s.onerror=function(){ reject(new Error('本地渲染库加载失败：'+src)); }; document.head.appendChild(s); }); }
  function libReady(name){ if(name==='jszip') return window.JSZip; if(name==='docx') return window.docx; if(name==='exceljs') return window.ExcelJS; if(name==='xlsx') return window.XLSX; if(name==='pptx') return window.pptxPreview; return null; }
  function ensureLib(name){
    if(libReady(name)) return Promise.resolve(libReady(name));
    if(RPV.libs[name]) return RPV.libs[name];
    var chain=Promise.resolve();
    if(name==='docx') chain=ensureLib('jszip');
    var p=chain.then(function(){
      if(libReady(name)) return libReady(name);
      return loadScript(LIB_URLS[name]).then(function(){ var lib=libReady(name); if(!lib) throw new Error('渲染库未注册：'+name); return lib; });
    });
    RPV.libs[name]=p;
    p.catch(function(){ delete RPV.libs[name]; });
    return p;
  }
  function fetchBuf(url,maxMb){
    return fetch(url,{credentials:'same-origin'}).then(function(r){ if(!r.ok) throw new Error('读取文件失败（HTTP '+r.status+'）'); return r.arrayBuffer(); }).then(function(buf){
      if(maxMb&&buf.byteLength>maxMb*1024*1024) throw new Error('文件较大（'+Math.round(buf.byteLength/1048576)+' MB），超出右侧直接渲染上限 '+maxMb+' MB，请下载或在新窗口用本机程序打开');
      return buf;
    });
  }

  // ---- 原生格式渲染：DOCX ----
  function rRenderDocx(tab){
    rTabMeta(tab,'原格式渲染中…'); if(RPV.activeId===tab.id) rSetHead(tab);
    rPaneLoading(tab,'正在直接解析 Word 文档（.docx）…','浏览器端原格式渲染，不转换为 PDF');
    Promise.all([ensureLib('docx'),fetchBuf(tab.inlineUrl,90)]).then(function(arr){
      if(tab.closed) return;
      var docx=arr[0], buf=arr[1];
      tab.el.innerHTML='';
      var scroll=mkEl('div','rdocx-scroll'), host=mkEl('div','rdocx-host'), styles=mkEl('div','rdocx-styles');
      styles.style.display='none'; scroll.appendChild(host); tab.el.appendChild(scroll); tab.el.appendChild(styles);
      return docx.renderAsync(buf,host,styles,{className:'docx',inWrapper:true,ignoreWidth:false,ignoreHeight:false,breakPages:true,renderHeaders:true,renderFooters:true,renderFootnotes:true,renderEndnotes:false,useBase64URL:true,ignoreFonts:false,renderComments:false,renderChanges:false}).then(function(){
        if(tab.closed) return;
        var secs=host.querySelectorAll('section.docx').length;
        rTabMeta(tab,secs?('原格式 · '+secs+' 页'):'原格式渲染');
        if(RPV.activeId===tab.id) rSetHead(tab);
      });
    }).catch(function(ex){ rTabError(tab,'Word 文档渲染失败',String(ex&&ex.message||ex||'未知错误')); });
  }

  // ---- 原生格式渲染：XLSX / XLSM（ExcelJS，保留合并、列宽、底色、字体、边框） ----
  function colNameToNum(s){ var n=0; for(var i=0;i<s.length;i++) n=n*26+(s.charCodeAt(i)-64); return n; }
  function parseRef(ref){ var m=String(ref||'').replace(/\$/g,'').match(/^([A-Z]+)(\d+):([A-Z]+)(\d+)$/i); if(!m) return null; return {r1:+m[2],c1:colNameToNum(m[1].toUpperCase()),r2:+m[4],c2:colNameToNum(m[3].toUpperCase())}; }
  function cssColor(c){ if(!c) return ''; if(typeof c==='string') return c.charAt(0)==='#'?c:''; var v=c.argb||c.rgb; if(v&&typeof v==='string'){ if(v.length===8) return '#'+v.slice(2); if(v.length===6) return '#'+v; } return ''; }
  function borderCss(b){ if(!b||!b.style) return ''; var w=(b.style==='medium'||b.style==='thick'||b.style==='double')?'2px':'1px'; var st=(b.style==='dashed'||b.style==='dotted'||b.style==='dashDot')?'dashed':'solid'; var col=cssColor(b.color)||'#94a3b8'; return w+' '+st+' '+col; }
  function styleExcelCell(td,cell){
    var s=cell.style||{};
    if(s.font){ if(s.font.name) td.style.fontFamily="'"+String(s.font.name).replace(/'/g,'')+"','Microsoft YaHei',sans-serif"; if(s.font.size) td.style.fontSize=s.font.size+'pt'; if(s.font.bold) td.style.fontWeight='700'; if(s.font.italic) td.style.fontStyle='italic'; if(s.font.underline) td.style.textDecoration='underline'; var fc=cssColor(s.font.color); if(fc) td.style.color=fc; }
    if(s.fill&&s.fill.type==='pattern'&&s.fill.pattern==='solid'){ var bg=cssColor(s.fill.fgColor); if(bg) td.style.backgroundColor=bg; }
    if(s.alignment){ var h=s.alignment.horizontal; if(h){ td.style.textAlign=(h==='centerContinuous'?'center':h==='distributed'?'justify':h); } if(s.alignment.vertical){ td.style.verticalAlign=({top:'top',middle:'middle',bottom:'bottom',distributed:'middle',justify:'middle'})[s.alignment.vertical]||'middle'; } }
    if(s.border){ var t=borderCss(s.border.top),r=borderCss(s.border.right),bo=borderCss(s.border.bottom),l=borderCss(s.border.left); if(t) td.style.borderTop=t; if(r) td.style.borderRight=r; if(bo) td.style.borderBottom=bo; if(l) td.style.borderLeft=l; }
  }
  function sheetCellText(cell){
    if(cell==null) return '';
    var v=cell.value;
    if(v==null) return '';
    if(typeof v==='object'){
      if(v.richText&&v.richText.length) return v.richText.map(function(x){return x.text||'';}).join('');
      if(v.formula!==undefined||v.sharedFormula!==undefined){ if(v.result!=null) return String(v.result); return '='+String(v.formula||v.sharedFormula||''); }
      if(v.text!=null) return String(v.text);
      if(v.result!=null) return String(v.result);
      if(v.error) return String(v.error);
      if(v instanceof Date) return v.toLocaleString();
    }
    if(typeof cell.text==='string'&&cell.text!==''&&cell.text!=='[object Object]') return cell.text;
    return String(v);
  }
  function rBuildExcelJs(tab,wb){
    tab.el.innerHTML='';
    var sheets=(wb.worksheets||[]).filter(function(s){return s&&s.name;}); if(!sheets.length){ rTabError(tab,'工作簿为空','该 Excel 文件中没有可显示的工作表'); return; }
    var wrap=mkEl('div','rxl-wrap'), tabsBar=mkEl('div','rxl-tabs'), scroll=mkEl('div','rxl-scroll');
    if(sheets.length>1) wrap.appendChild(tabsBar); wrap.appendChild(scroll); tab.el.appendChild(wrap);
    var cur=0;
    function renderSheet(idx){
      cur=idx; scroll.innerHTML=''; scroll.scrollTop=0; scroll.scrollLeft=0;
      var ws=sheets[idx], rows=Math.min(ws.rowCount||ws.actualRowCount||1,3000), cols=Math.min(ws.columnCount||ws.actualColumnCount||1,100);
      var table=mkEl('table','xltable'); var cg=document.createElement('colgroup');
      for(var c=1;c<=cols;c++){ var col=document.createElement('col'); var w=8.43; try{ var cc=ws.getColumn(c); if(cc&&cc.width) w=cc.width; }catch(_e){} col.style.width=Math.max(26,Math.min(360,Math.round(w*7+5)))+'px'; cg.appendChild(col); }
      table.appendChild(cg);
      var merges=(ws.model&&ws.model.merges)||[]; var spans={},cover={};
      merges.forEach(function(ref){ var p=parseRef(ref); if(!p) return; if(p.c2>cols||p.r2>rows) return; spans[p.r1+','+p.c1]={rs:p.r2-p.r1+1,cs:p.c2-p.c1+1}; for(var rr=p.r1;rr<=p.r2;rr++) for(var cc2=p.c1;cc2<=p.c2;cc2++){ if(rr!==p.r1||cc2!==p.c1) cover[rr+','+cc2]=1; } });
      var views=ws.views||[]; var frz=0; if(views[0]&&views[0].state==='frozen'&&views[0].ySplit) frz=Math.min(views[0].ySplit,rows);
      var tbody=document.createElement('tbody');
      for(var r=1;r<=rows;r++){
        var tr=document.createElement('tr'); if(r<=frz) tr.className='xlhead';
        try{ var row=ws.getRow(r); if(row&&row.height) tr.style.height=Math.round(row.height*1.333)+'px'; }catch(_e){}
        for(var c2=1;c2<=cols;c2++){
          var key=r+','+c2; if(cover[key]) continue;
          var td=document.createElement('td'); var sp=spans[key]; if(sp){ if(sp.rs>1) td.rowSpan=sp.rs; if(sp.cs>1) td.colSpan=sp.cs; }
          var cell=ws.getCell(r,c2); try{ styleExcelCell(td,cell); }catch(_e){}
          td.textContent=sheetCellText(cell); tr.appendChild(td);
        }
        tbody.appendChild(tr);
      }
      table.appendChild(tbody); scroll.appendChild(table);
    }
    if(sheets.length>1){
      sheets.forEach(function(sh,i){ var b=mkEl('button','rxl-tab'+(i===0?' active':''),sh.name); b.type='button'; b.onclick=function(){ Array.prototype.forEach.call(tabsBar.children,function(x,j){ x.classList.toggle('active',j===i); }); renderSheet(i); }; tabsBar.appendChild(b); });
    }
    renderSheet(0);
    rTabMeta(tab,'原格式 · '+(sheets.length>1?(sheets.length+' 个工作表'):(sheets[0].name||'工作表')));
    if(RPV.activeId===tab.id) rSetHead(tab);
  }
  function rRenderXlsx(tab){
    rTabMeta(tab,'原格式渲染中…'); if(RPV.activeId===tab.id) rSetHead(tab);
    rPaneLoading(tab,'正在直接解析 Excel 工作簿…','浏览器端原格式渲染，不转换为 PDF');
    Promise.all([ensureLib('exceljs'),fetchBuf(tab.inlineUrl,70)]).then(function(arr){
      if(tab.closed) return;
      var ExcelJS=arr[0], buf=arr[1]; var wb=new ExcelJS.Workbook();
      return wb.xlsx.load(buf).then(function(){ if(tab.closed) return; rBuildExcelJs(tab,wb); });
    }).catch(function(ex){ rTabError(tab,'Excel 工作簿渲染失败',String(ex&&ex.message||ex||'未知错误')); });
  }

  // ---- 原生格式渲染：XLS（旧版 BIFF）/ CSV（SheetJS） ----
  function rBuildSheetJs(tab,XLSX,wb){
    tab.el.innerHTML='';
    var names=wb.SheetNames||[]; if(!names.length){ rTabError(tab,'工作簿为空','该表格文件中没有可显示的工作表'); return; }
    var wrap=mkEl('div','rxl-wrap'), tabsBar=mkEl('div','rxl-tabs'), scroll=mkEl('div','rxl-scroll');
    if(names.length>1) wrap.appendChild(tabsBar); wrap.appendChild(scroll); tab.el.appendChild(wrap);
    function renderSheet(idx){
      scroll.innerHTML=''; scroll.scrollTop=0; scroll.scrollLeft=0;
      var ws=wb.Sheets[names[idx]]; var ref=ws&&ws['!ref']; if(!ref){ scroll.appendChild(mkEl('div','rempty','该工作表为空')); return; }
      var rg=XLSX.utils.decode_range(ref); var r0=rg.s.r,c0=rg.s.c,r1=Math.min(rg.e.r,rg.s.r+2999),c1=Math.min(rg.e.c,rg.s.c+99);
      var table=mkEl('table','xltable'); var cg=document.createElement('colgroup');
      var cols=ws['!cols']||[];
      for(var c=c0;c<=c1;c++){ var col=document.createElement('col'); var cw=cols[c]&&cols[c].wpx?cols[c].wpx:(cols[c]&&cols[c].wch?cols[c].wch*7+5:86); col.style.width=Math.max(26,Math.min(360,Math.round(cw)))+'px'; cg.appendChild(col); }
      table.appendChild(cg);
      var spans={},cover={};
      (ws['!merges']||[]).forEach(function(m){ var a=Math.max(m.s.r,r0),b=Math.max(m.s.c,c0),d=Math.min(m.e.r,r1),e=Math.min(m.e.c,c1); if(a>r1||b>c1||d<a||e<b) return; spans[a+','+b]={rs:d-a+1,cs:e-b+1}; for(var rr=a;rr<=d;rr++) for(var cc=b;cc<=e;cc++){ if(rr!==a||cc!==b) cover[rr+','+cc]=1; } });
      var tbody=document.createElement('tbody');
      for(var r=r0;r<=r1;r++){
        var tr=document.createElement('tr');
        for(var c2=c0;c2<=c1;c2++){
          var key=r+','+c2; if(cover[key]) continue;
          var td=document.createElement('td'); var sp=spans[key]; if(sp){ if(sp.rs>1) td.rowSpan=sp.rs; if(sp.cs>1) td.colSpan=sp.cs; }
          var cell=ws[XLSX.utils.encode_cell({r:r,c:c2})];
          td.textContent=cell?XLSX.utils.format_cell(cell):'';
          if(cell&&cell.s){ try{ if(cell.s.font){ if(cell.s.font.bold) td.style.fontWeight='700'; if(cell.s.font.italic) td.style.fontStyle='italic'; if(cell.s.font.color&&cell.s.font.color.rgb) td.style.color='#'+String(cell.s.font.color.rgb).slice(-6); } if(cell.s.fill&&cell.s.fill.fgColor&&cell.s.fill.fgColor.rgb) td.style.backgroundColor='#'+String(cell.s.fill.fgColor.rgb).slice(-6); }catch(_e){} }
          tr.appendChild(td);
        }
        tbody.appendChild(tr);
      }
      table.appendChild(tbody); scroll.appendChild(table);
    }
    if(names.length>1){ names.forEach(function(nm,i){ var b=mkEl('button','rxl-tab'+(i===0?' active':''),nm); b.type='button'; b.onclick=function(){ Array.prototype.forEach.call(tabsBar.children,function(x,j){x.classList.toggle('active',j===i);}); renderSheet(i); }; tabsBar.appendChild(b); }); }
    renderSheet(0);
    rTabMeta(tab,'原格式 · '+(names.length>1?(names.length+' 个工作表'):(names[0]||'工作表')));
    if(RPV.activeId===tab.id) rSetHead(tab);
  }
  function rRenderSheetJs(tab,isCsv){
    rTabMeta(tab,'原格式解析中…'); if(RPV.activeId===tab.id) rSetHead(tab);
    rPaneLoading(tab,isCsv?'正在直接解析 CSV 表格…':'正在直接解析旧版 Excel（.xls）…','浏览器端原格式渲染，不转换为 PDF');
    Promise.all([ensureLib('xlsx'),fetchBuf(tab.inlineUrl,60)]).then(function(arr){
      if(tab.closed) return;
      var XLSX=arr[0], buf=arr[1];
      var wb=isCsv?XLSX.read(new TextDecoder('utf-8').decode(buf),{type:'string',cellText:true,cellDates:true,cellStyles:true}):XLSX.read(new Uint8Array(buf),{type:'array',cellDates:true,cellStyles:true});
      if(tab.closed) return; rBuildSheetJs(tab,XLSX,wb);
    }).catch(function(ex){ rTabError(tab,'表格渲染失败',String(ex&&ex.message||ex||'未知错误')); });
  }

  // ---- 原生格式渲染：PPTX（pptx-preview） ----
  function rRenderPptx(tab){
    rTabMeta(tab,'原格式渲染中…'); if(RPV.activeId===tab.id) rSetHead(tab);
    rPaneLoading(tab,'正在直接解析 PPT 演示文稿（.pptx）…','浏览器端原格式渲染，不转换为 PDF');
    Promise.all([ensureLib('pptx'),fetchBuf(tab.inlineUrl,100)]).then(function(arr){
      if(tab.closed) return;
      var lib=arr[0], buf=arr[1];
      tab.el.innerHTML='';
      var wrap=mkEl('div','rpptx-wrap'), host=mkEl('div','rpptx-host'); wrap.appendChild(host); tab.el.appendChild(wrap);
      var cw=(tab.el.clientWidth||Math.min(680,(window.innerWidth||1280)*0.45))-26;
      var width=Math.max(460,Math.min(960,Math.round(cw))), height=Math.round(width*9/16);
      var viewer=lib.init(host,{width:width,height:height,mode:'list'});
      tab.pptxViewer=viewer;
      return Promise.resolve(viewer.preview(buf)).then(function(){
        if(tab.closed) return;
        var n=viewer.slideCount||host.querySelectorAll('.pptx-preview-slide-wrapper').length||0;
        rTabMeta(tab,n?('原格式 · '+n+' 页'):'原格式渲染');
        if(RPV.activeId===tab.id) rSetHead(tab);
      });
    }).catch(function(ex){ rTabError(tab,'PPT 演示文稿渲染失败',String(ex&&ex.message||ex||'未知错误')); });
  }

  // ---- 旧版二进制 Office（.doc/.ppt）兼容转换（仅浏览器无法解析的旧格式） ----
  function rRenderLegacyOffice(tab){
    if(RPV.cacheOffice&&RPV.cacheOffice[tab.key]){ var c=RPV.cacheOffice[tab.key]; rRenderPdf(tab,c.url,c.pages,'旧版格式兼容渲染'); return; }
    rTabMeta(tab,'兼容渲染中…'); if(RPV.activeId===tab.id) rSetHead(tab);
    rPaneLoading(tab,'旧版 Office 二进制格式兼容渲染中…','.doc/.ppt 浏览器无法直接解析，自动兼容转换后内嵌显示；.docx/.xlsx/.pptx 均直接原格式渲染');
    api('/api/office/op',{op:'preview_pdf',path:tab.path}).then(function(r){
      if(tab.closed) return;
      if(r&&r.ok&&r.url){ RPV.cacheOffice=RPV.cacheOffice||{}; RPV.cacheOffice[tab.key]={url:r.url,pages:r.pages||0}; rRenderPdf(tab,r.url,r.pages||0,'旧版格式兼容渲染'); }
      else rTabError(tab,'旧版格式兼容渲染失败',(r&&r.error)||'无法转换该旧版文件');
    }).catch(function(ex){ rTabError(tab,'旧版格式渲染失败',String(ex&&ex.message||ex||'网络异常')); });
  }
  function rRenderPdf(tab,url,pages,label){
    tab.el.innerHTML='';
    var fr=document.createElement('iframe'); fr.src=withInline(url); fr.title=tab.name||'PDF 预览'; tab.el.appendChild(fr);
    var secs=0; try{ secs=parseInt(String(tab.meta||'').replace(/[^0-9]/g,''),10)||0; }catch(_e){}
    rTabMeta(tab,label||('PDF 原版'+(pages?(' · '+pages+' 页'):'')));
    if(RPV.activeId===tab.id) rSetHead(tab);
  }
  function rRenderImage(tab){
    tab.zoomable=true; tab.zoom=1; rTabMeta(tab,'原图预览'); if(RPV.activeId===tab.id) rSetHead(tab);
    tab.el.innerHTML='';
    var wrap=mkEl('div','rimg'); var img=new Image(); img.alt=tab.name||''; img.src=tab.inlineUrl; img.style.transform='scale(1)';
    img.onerror=function(){ rTabError(tab,'图片加载失败','无法以内嵌方式显示该图片，可下载或在新窗口打开。'); };
    tab.imgEl=img; wrap.appendChild(img); tab.el.appendChild(wrap);
  }
  function rRenderText(tab,text){
    tab.el.innerHTML=''; var pre=mkEl('pre','rtx',text==null?'':String(text)); tab.el.appendChild(pre);
    rTabMeta(tab,'纯文本预览'); if(RPV.activeId===tab.id) rSetHead(tab);
  }

  function rRenderTab(tab){
    var ext=tab.ext;
    if(tab.type==='native-dock'){
      tab.el.innerHTML='';
      var box=mkEl('div','rweb-note');
      box.appendChild(mkEl('span',null,'原生内嵌网页 · 直接在本右侧面板内登录和编辑（Electron 原生视图，非 iframe）'));
      var rsp=mkEl('span','sp'); box.appendChild(rsp);
      var rre=mkEl('a',null,'↻ 刷新'); rre.href='javascript:void(0)';
      rre.onclick=function(ev){ ev.preventDefault(); try{ var rr=rNativeRect(); if(rr) window.engNativeDock.open(tab.inlineUrl,rr); }catch(_e){} };
      box.appendChild(rre);
      tab.el.appendChild(box);
      var holder=mkEl('div','rweb-native-holder');
      holder.appendChild(mkEl('div','ico','🌐'));
      holder.appendChild(mkEl('b',null,'腾讯文档已内嵌到右侧面板'));
      holder.appendChild(mkEl('div','sub','可直接在面板内扫码登录、在线编辑，关闭标签页或点击应用其他区域自动关闭'));
      tab.el.appendChild(holder);
      rTabMeta(tab,'原生内嵌 · 可直接登录编辑'); if(RPV.activeId===tab.id) rSetHead(tab);
      rSyncNativeDock();
      return;
    }
    if(tab.type==='web'){
      tab.el.innerHTML='';
      var note=mkEl('div','rweb-note');
      note.appendChild(mkEl('span',null,'在线网页标签页 · 可直接在右侧编辑/查看；如显示未登录，请在下方或新窗口完成登录后刷新'));
      var sp=mkEl('span','sp'); note.appendChild(sp);
      var re=mkEl('a',null,'↻ 刷新'); re.href='javascript:void(0)'; re.onclick=function(ev){ ev.preventDefault(); var fr=tab.el.querySelector('iframe'); if(fr){ fr.src=fr.src; } };
      note.appendChild(re);
      var op=mkEl('a',null,'↗ 新窗口打开'); op.href=tab.inlineUrl; op.target='_blank'; op.rel='noopener'; note.appendChild(op);
      tab.el.appendChild(note);
      var fr=document.createElement('iframe'); fr.className='rweb'; fr.src=tab.inlineUrl; fr.title=tab.name||'在线文档'; fr.setAttribute('allow','clipboard-read; clipboard-write; fullscreen; autoplay'); fr.setAttribute('allowfullscreen','true'); fr.setAttribute('referrerpolicy','no-referrer-when-downgrade');
      tab.el.appendChild(fr);
      rTabMeta(tab,'在线文档'); if(RPV.activeId===tab.id) rSetHead(tab);
      return;
    }
    if(ext==='pdf'){ tab.el.innerHTML=''; var fr2=document.createElement('iframe'); fr2.src=tab.inlineUrl; fr2.title=tab.name||'PDF 预览'; tab.el.appendChild(fr2); rTabMeta(tab,'PDF 原版'); if(RPV.activeId===tab.id) rSetHead(tab); return; }
    if(['jpg','jpeg','png','gif','bmp','webp','svg'].indexOf(ext)>=0){ rRenderImage(tab); return; }
    if(['mp4','webm','ogg','mov'].indexOf(ext)>=0){
      tab.el.innerHTML=''; var vw=mkEl('div','rvideo'); var vd=document.createElement('video'); vd.controls=true; vd.preload='metadata'; vd.src=tab.inlineUrl; vw.appendChild(vd); tab.el.appendChild(vw); rTabMeta(tab,'视频原文件'); if(RPV.activeId===tab.id) rSetHead(tab); return;
    }
    if(['mp3','wav','m4a','aac','flac'].indexOf(ext)>=0){
      tab.el.innerHTML=''; var aw=mkEl('div','raudio'); var ad=document.createElement('audio'); ad.controls=true; ad.preload='metadata'; ad.src=tab.inlineUrl; aw.appendChild(ad); tab.el.appendChild(aw); rTabMeta(tab,'音频原文件'); if(RPV.activeId===tab.id) rSetHead(tab); return;
    }
    if(ext==='html'||ext==='htm'){
      tab.el.innerHTML=''; var hf=document.createElement('iframe'); hf.src=tab.inlineUrl; hf.title=tab.name||'网页'; tab.el.appendChild(hf); rTabMeta(tab,'原网页'); if(RPV.activeId===tab.id) rSetHead(tab); return;
    }
    if(ext==='docx'){ rRenderDocx(tab); return; }
    if(ext==='xlsx'||ext==='xlsm'){ rRenderXlsx(tab); return; }
    if(ext==='xls'||ext==='csv'){ rRenderSheetJs(tab,ext==='csv'); return; }
    if(ext==='pptx'){ rRenderPptx(tab); return; }
    if(ext==='doc'||ext==='ppt'){ rRenderLegacyOffice(tab); return; }
    if(['txt','md','json','log','xml','ini','yml','yaml'].indexOf(ext)>=0){
      rTabMeta(tab,'读取中…'); if(RPV.activeId===tab.id) rSetHead(tab); rPaneLoading(tab,'正在读取文本内容','纯文本原样显示');
      api('/api/office/op',{op:'read',path:tab.path}).then(function(r){
        if(tab.closed) return;
        if(r&&r.ok){
          var tx=''; if(r.text!=null) tx=r.text; else if(r.kind==='sheet'&&r.sheets&&r.sheets[0]){ var cells=r.sheets[0].cells||{}, rows=[]; Object.keys(cells).sort(function(a,b){ var pa=a.split(','),pb=b.split(','); return (+pa[0]-+pb[0])||(+pa[1]-+pb[1]); }).forEach(function(k){ var p=k.split(','),v=cells[k]; rows.push(p[0]+','+p[1]+'\t'+(v&&typeof v==='object'?(v.v!=null?v.v:(v.f||'')):(v!=null?v:''))); }); tx=rows.join('\n'); } else tx=JSON.stringify(r,null,2).slice(0,200000);
          rRenderText(tab,tx);
        } else rTabError(tab,'读取文本失败',(r&&r.error)||'无法读取该文本文件');
      }).catch(function(ex){ rTabError(tab,'读取文本失败',String(ex&&ex.message||ex||'网络异常')); });
      return;
    }
    rTabError(tab,'该格式暂不支持直接预览',tab.name+'（'+(tab.kind||'文件')+'）可下载或在新窗口用本机程序打开。');
  }

  // ---- 右侧面板内嵌原生网页（Electron WebContentsView，由主进程按 #rsideBody 实时矩形定位） ----
  var rNativeTimer=null, rNativeListeners=false;
  function rNativeDockTab(){ for(var i=0;i<RPV.tabs.length;i++){ if(RPV.tabs[i].type==='native-dock') return RPV.tabs[i]; } return null; }
  function rNativeRect(){
    if(!$rbody) return null;
    var r=$rbody.getBoundingClientRect();
    if(!r || r.width<10 || r.height<10) return null;
    return { x:Math.round(r.left), y:Math.round(r.top), width:Math.round(r.width), height:Math.round(r.height), visible:true };
  }
  function rStopNativeTimer(){ if(rNativeTimer){ clearInterval(rNativeTimer); rNativeTimer=null; } }
  function rSyncNativeDock(){
    if(!window.engNativeDock||!window.engNativeDock.available) return;
    var t=rNativeDockTab();
    var show=!!(t && RPV.open && t.id===RPV.activeId && $layout.classList.contains('rside-open'));
    if(show){
      var rect=rNativeRect();
      if(rect){ try{ window.engNativeDock.setBounds(rect); }catch(_e){} }
    } else {
      try{ window.engNativeDock.setBounds({visible:false}); }catch(_e){}
    }
  }
  function rEnsureNativeTimer(){
    if(!rNativeListeners){
      rNativeListeners=true;
      window.addEventListener('resize',function(){ rSyncNativeDock(); });
      document.addEventListener('eng-native-dock-closed',function(){
        var nt=rNativeDockTab();
        if(nt){ nt._nativeClosed=true; rCloseTab(nt.id); }
      });
    }
    if(!rNativeTimer){ rNativeTimer=setInterval(rSyncNativeDock,250); }
  }
  function rOpenNativeDockTab(url,name,kind){
    if(!window.engNativeDock||!window.engNativeDock.available) return false;
    window.__engPreviewOpenedAt=Date.now();
    rEnsureNativeTimer();
    var existing=rNativeDockTab();
    if(existing){
      existing.inlineUrl=url; existing.path=url; existing.base=url; existing.key='native-dock:'+url;
      if(name) existing.name=name;
      if(existing.id===RPV.activeId){ rRenderTab(existing); rSetHead(existing); } else rActivate(existing.id);
      var er=rNativeRect(); try{ window.engNativeDock.open(url,er); }catch(_e){}
      rSyncNativeDock();
      return true;
    }
    var id='rt'+(++RPV.seq);
    var pane=document.createElement('div'); pane.className='rpane'; pane.setAttribute('data-tab-id',id);
    $rbody.appendChild(pane);
    var tab={id:id,key:'native-dock:'+url,type:'native-dock',path:url,name:name||'在线文档',kind:kind||'腾讯文档',ext:'web',base:url,inlineUrl:url,dlUrl:'',meta:'原生内嵌 · 可直接登录编辑',zoomable:false,zoom:1,el:pane,loaded:false,closed:false,rendered:false};
    RPV.tabs.push(tab);
    if(RPV.emptyEl) RPV.emptyEl.style.display='none';
    rActivate(tab.id);
    var rect=rNativeRect();
    try{ window.engNativeDock.open(url,rect); }catch(_e){}
    rSyncNativeDock();
    return true;
  }

  function rOpen(opts){
    if(!opts) return;
    window.__engPreviewOpenedAt=Date.now();
    if(typeof opts==='string') opts={path:opts};
    var explicitUrl=opts.url?String(opts.url):'';
    var isWeb=!!opts.web || opts.type==='web';
    var path='',name='',ext='',kind='',base='',inlineUrl='',dlUrl='',key='';
    if(isWeb){
      var webUrl=explicitUrl||String(opts.path||''); if(!webUrl) return;
      key=opts.key||('web:'+webUrl); path=webUrl; name=opts.name||'在线文档'; kind=opts.kind||'网页'; ext='web'; base=webUrl; inlineUrl=webUrl; dlUrl='';
    } else {
      path=String(opts.path||'').trim();
      if(!path&&explicitUrl){ try{ path=new URL(explicitUrl,location.href).searchParams.get('path')||''; }catch(_e){} }
      name=opts.name||baseName(path)||'文件'; ext=extOf(name,opts.ext); kind=EXT_KIND[ext]||'文件';
      base=explicitUrl||(path?mkBaseUrl(path):'');
      inlineUrl=withInline(base); dlUrl=opts.dlUrl||(path?mkBaseUrl(path):stripInline(base));
      key=opts.key||('file:'+stripInline(base||path||name));
    }
    var existing=null; for(var i=0;i<RPV.tabs.length;i++){ if(RPV.tabs[i].key===key) existing=RPV.tabs[i]; }
    if(existing){ if(opts.editable===false) existing.editable=false; rActivate(existing.id); return; }
    var id='rt'+(++RPV.seq);
    var pane=document.createElement('div'); pane.className='rpane'; pane.setAttribute('data-tab-id',id);
    $rbody.appendChild(pane);
    var tab={id:id,key:key,type:isWeb?'web':'file',path:path,name:name,kind:kind,ext:ext,base:base,inlineUrl:inlineUrl,dlUrl:dlUrl,editable:opts.editable!==false,meta:'',zoomable:false,zoom:1,el:pane,loaded:false,closed:false,rendered:false};
    tab.nativeLabel=(ext==='docx'||ext==='xlsx'||ext==='xlsm'||ext==='pptx')?'原格式直渲染':(ext==='xls'||ext==='csv'?'原格式直渲染':(ext==='doc'||ext==='ppt'?'旧版兼容渲染':'原文件预览'));
    RPV.tabs.push(tab);
    if(RPV.emptyEl) RPV.emptyEl.style.display='none';
    rActivate(tab.id);
  }
  function rOpenWebTab(opts){ if(!opts) return; if(typeof opts==='string') opts={url:opts}; opts.web=true; rOpen(opts); }
  window.__engOpenPreview=rOpen;
  window.__engOpenWebTab=rOpenWebTab;
  window.__engClosePreview=rSideClose;
  document.getElementById('rsideClose').onclick=function(){ if(window.__engCloseAllPreview) window.__engCloseAllPreview(); else rSideClose(); };
  if($redit) $redit.onclick=function(){
    var t=rActive(); if(!t) return;
    var p=t.path||''; if(!p){ toast('该标签页没有可编辑的本地 Word 路径',true); return; }
    try{
      if(typeof window.__EWB_OPEN_PLAN_EDITOR__==='function' && window.__EWB_OPEN_PLAN_EDITOR__({path:p,name:t.name||''})){
        toast('已载入「方案预览 · 交互编制」，可直接修改并保存新版本'); return;
      }
    }catch(_e){}
    location.href=location.pathname+'?edit=1&path='+encodeURIComponent(p)+(t.name?('&name='+encodeURIComponent(t.name)):'')+'#plan-compile';
  };
  document.getElementById('rsideZoomIn').onclick=function(){ var t=rActive(); if(t) rSetZoom((t.zoom||1)+0.25); };
  document.getElementById('rsideZoomOut').onclick=function(){ var t=rActive(); if(t) rSetZoom((t.zoom||1)-0.25); };
  document.getElementById('btnPreview').onclick=function(){ if(RPV.open){ rSideClose(); return; } rSideOpen(); if(RPV.tabs.length&&RPV.activeId) rActivate(RPV.activeId); else rShowEmpty(); };
  (function(){
    var res=document.getElementById('rsideRes'), drag=false, sx=0, sw=0;
    try{ var savedW=parseFloat(localStorage.getItem('eng.rside.w')||'0'); if(savedW>=380) $rside.style.width=Math.min(savedW,Math.round(window.innerWidth*0.82))+'px'; }catch(_e){}
    res.addEventListener('mousedown',function(e){ drag=true; sx=e.clientX; sw=$rside.getBoundingClientRect().width; res.classList.add('drag'); e.preventDefault(); });
    window.addEventListener('mousemove',function(e){ if(!drag) return; var w=sw-(e.clientX-sx); w=Math.max(380,Math.min(window.innerWidth*0.82,w)); $rside.style.width=Math.round(w)+'px'; try{ localStorage.setItem('eng.rside.w',String(Math.round(w))); }catch(_e){} });
    window.addEventListener('mouseup',function(){ if(drag){ drag=false; res.classList.remove('drag'); } });
  })();
  // 全局接管应用内文件链接与右侧网页标签链接：点击直接在右侧标签页打开
  document.addEventListener('click',function(e){
    if(e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey) return;
    var a=e.target&&e.target.closest?e.target.closest('a[href]'):null;
    if(!a||a.closest('#rside')||a.hasAttribute('download')) return;
    var href=a.getAttribute('href')||'';
    if(a.hasAttribute('data-rside-web')){
      if(!/^https?:\/\//i.test(href)) return;
      e.preventDefault(); e.stopPropagation();
      rOpenWebTab({url:href,name:a.getAttribute('data-rside-title')||a.textContent||'在线文档',kind:a.getAttribute('data-rside-kind')||'网页'});
      return;
    }
    if(href.indexOf('/api/office/file?')!==0&&href.indexOf('/api/download?')!==0) return;
    var u; try{ u=new URL(href,location.href); }catch(_e){ return; }
    var p=u.searchParams.get('path')||''; if(!p) return;
    e.preventDefault(); e.stopPropagation();
    rOpen({path:p,name:baseName(p),url:href});
  },true);
  // 右侧栏独立网页：以浏览器顶层弹窗停靠在应用右侧，共享登录态（可微信扫码登录腾讯文档），点击应用内其他位置自动关闭
  window.__engDockWin=null;
  window.__engOpenDockWeb=function(url,name){
    // Electron 桌面端：由主进程用原生 WebContentsView 停靠窗口右侧（顶层网页，非 iframe，可正常扫码登录）
    if(window.engNativeDock&&window.engNativeDock.available){
      window.__engDockWin=null;
      return rOpenNativeDockTab(url,name||'在线文档','腾讯文档');
    }
    try{
      if(window.__engDockWin&&!window.__engDockWin.closed){
        window.__engDockWin.location.href=url;
        window.__engDockWin.focus();
        window.__engDockOpenedAt=Date.now();
        return true;
      }
    }catch(e){ window.__engDockWin=null; }
    var sw=window.outerWidth||window.innerWidth||1280;
    var sh=window.outerHeight||window.innerHeight||900;
    var w=Math.max(620,Math.round(sw*0.48));
    var h=Math.max(600,sh-90);
    var left=Math.round((window.screenX||0)+sw-w);
    var top=Math.round((window.screenY||0)+70);
    var feat='popup=yes,width='+w+',height='+h+',left='+left+',top='+top+',resizable=yes,scrollbars=yes';
    var win=window.open(url,'eng_docked_web',feat);
    if(!win){ win=window.open(url,'_blank'); }
    if(!win) return false;
    window.__engDockWin=win;
    window.__engDockOpenedAt=Date.now();
    try{ win.focus(); }catch(e){}
    return true;
  };
  window.__engCloseDockWeb=function(){
    if(window.engNativeDock&&window.engNativeDock.available){
      var nt=rNativeDockTab();
      if(nt){ rCloseTab(nt.id); return; }
      try{ window.engNativeDock.close(); }catch(_e){}
      return;
    }
    var w=window.__engDockWin;
    window.__engDockWin=null;
    if(w){ try{ if(!w.closed) w.close(); }catch(e){} }
  };
  window.addEventListener('focus',function(){ if(window.__engDockWin&&Date.now()-(window.__engDockOpenedAt||0)>350) window.__engCloseDockWeb(); });
  document.addEventListener('pointerdown',function(){ if(window.__engDockWin) window.__engCloseDockWeb(); },true);
  window.addEventListener('beforeunload',function(){ if(window.__engDockWin) window.__engCloseDockWeb(); });
  // 关闭右侧预览栏并销毁全部预览标签页（释放 iframe/对象 URL，无需逐个手动关闭）
  function rCloseAllPreview(){
    while(RPV.tabs.length){ rCloseTab(RPV.tabs[RPV.tabs.length-1].id); }
    rStopNativeTimer();
    if(window.engNativeDock&&window.engNativeDock.available){ try{ window.engNativeDock.close(); window.engNativeDock.setBounds({visible:false}); }catch(_e){} }
    rSideClose();
  }
  window.__engCloseAllPreview=rCloseAllPreview;
  // 点击右侧预览栏以外的区域时，自动关闭全部预览页面并收起侧边栏
  document.addEventListener('click',function(e){
    if(!RPV.open&&!RPV.tabs.length) return;
    // 刚由本次点击打开的预览/内嵌网页，不要被同一次 click 的“点击外部关闭”逻辑立刻关掉
    if(Date.now()-(window.__engPreviewOpenedAt||0)<400) return;
    var t=e.target;
    if(!t||!t.closest) return;
    if(t.closest('#rside')||t.closest('#btnPreview')||t.closest('[data-rside-keep]')) return;
    rCloseAllPreview();
  });

  var navSeq=0;
  function go(slug){
    if(!APPS.some(function(a){return a[0]===slug;})) slug='overview';
    state.slug=slug; var seq=++navSeq; state.activeSeq=seq;
    try{ history.replaceState(null,'','#'+slug); }catch(e){}
    renderNav(); renderTop();
    return renderContent(seq);
  }
  document.addEventListener('click',function(e){
    var t=e.target&&e.target.closest?e.target.closest('[data-go],[data-eng-go],#nav .nav-btn'):null;
    if(t&&t.dataset&&t.closest('#side')){
      if(t.id==='btnNewProj'||t.id==='btnOpenProj'||t.id==='btnPrint') return;
      var s=t.dataset.go||t.dataset.engGo||t.dataset.slug;
      if(s&&APPS.some(function(a){return a[0]===s;})){ e.preventDefault(); window.__engGo(s); }
    }
  },true);
  window.__engGo=go;
  window.__engMount=mountPlugin;
  window.__engRender=renderContent;
  function renderNav(){
    var nav=document.getElementById('nav'); nav.innerHTML='';
    var lbl=document.createElement('div'); lbl.className='nav-label'; lbl.textContent='业务模块'; nav.appendChild(lbl);
    var icos={overview:'▦','plan-compile':'✎','plan-ledger':'▥','office':'▤','knowledge':'◈','plan-audit':'✓','project-plan':'▤','project-docs':'▣'};
    APPS.forEach(function(a){
      var b=document.createElement('button'); b.className='nav-btn'+(a[0]===state.slug?' active':''); b.dataset.slug=a[0];
      b.innerHTML='<span class="ico">'+(icos[a[0]]||'•')+'</span><span>'+a[1]+'</span>';
      b.dataset.slug=a[0]; nav.appendChild(b);
    });
  }
  function renderTop(){
    var app=APPS.filter(function(a){return a[0]===state.slug;})[0]||APPS[0];
    document.getElementById('crumb').innerHTML=app[1]+'<small>本地工程数据 / '+app[0]+'</small>';
    document.getElementById('projName').textContent=state.project?(state.project.projectName||state.project.name||'已打开工程'):'未打开工程';
  }
  function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  function renderOverview(el){
    var s=state,p=s.project,h=s.health||{},cov=s.coverage||[];
    var built=cov.reduce(function(a,c){return a+(Number(c.builtCount)||0);},0);
    var official=cov.reduce(function(a,c){return a+(Number(c.officialCount)||0);},0);
    var html='<div id="ov">'
      +'<div class="hero"><div><span class="tag">WEB DESKTOP · 本机独立运行</span><h2>工程管理工作台</h2>'
      +'<p>方案编制 · 方案审核 · 进度计划 · 工程资料，一套工程上下文贯通四大业务；全部引擎在本机运行，不依赖插件宿主。</p></div>'
      +'<div style="text-align:right;font-size:12px;opacity:.9"><div>'+(h.mode||'desktop')+' / 127.0.0.1</div><div style="margin-top:6px">'+(p?'当前工程：'+esc(p.projectName||p.name):'尚未打开工程')+'</div></div></div>'
      +'<div class="kpis">'
      +'<div class="kpi"><div class="lab">官方表式模板库</div><div class="val">'+(official||'—')+'</div><div class="sub">'+(cov.length||0)+' 个地区/版本包 · 覆盖 100%</div></div>'
      +'<div class="kpi"><div class="lab">可用业务模块</div><div class="val">4</div><div class="sub">编制 / 审核 / 计划 / 资料</div></div>'
      +'<div class="kpi"><div class="lab">当前工程资料</div><div class="val">'+(p&&p.forms?p.forms.length:0)+'</div><div class="sub">'+(p?(p.region||'')+' '+(p.version||''):'打开或新建工程后自动带出')+'</div></div>'
      +'<div class="kpi"><div class="lab">本地引擎状态</div><div class="val" style="color:'+(h.ok?'#0f9d58':'#dc2626')+'">'+(h.ok?'正常':'异常')+'</div><div class="sub">方案 / CPM / 资料出稿引擎</div></div>'
      +'</div>'
      +'<div class="grid">'
      +'<div class="card"><h3>业务模块</h3><div class="desc">点击直接进入对应工作台，工程信息在顶部统一同步。</div><div class="mods">'
      +APPS.slice(1).map(function(a){return '<button class="mod" data-go="'+a[0]+'"><div class="t">'+a[1]+'</div><div class="d">'+({ 'plan-compile':'模板即契约、章节规则、证据取证与 Agent 流水线','plan-ledger':'按项目罗列方案台账，状态跟踪与一键编制','knowledge':'工作文件库 14000+ 文件逐项登记，原版预览、全文检索与 Open WebUI 企业知识库','plan-audit':'危大/一般分类、方案体检与问题清单','project-plan':'CPM 关键线路、浮时与报审闸门','project-docs':'广东/广西官方表式、台账与打印导出'}[a[0]]||'')+'</div></button>';}).join('')
      +'</div></div>'
      +'<div class="card"><h3>模板包与能力</h3><div class="desc">官方公开标准文本重建，按地区与版本选用。</div><div class="list">'
      +(cov.length?cov.map(function(c){return '<div class="row"><b>'+esc(c.packId)+' · '+esc(c.region)+'</b><span>'+esc(c.standard||'')+'</span><span class="pill ok">'+esc(c.coverage)+' ('+c.builtCount+')</span></div>';}).join(''):'<div class="row">正在读取模板包…</div>')
      +'</div></div></div></div>';
    el.innerHTML=html;
    el.querySelectorAll('[data-go]').forEach(function(b){b.onclick=function(){go(b.dataset.go);};});
  }
  function renderContent(seq){
    var mySeq=(seq===undefined?state.activeSeq:seq);
    var el=document.getElementById('content');
    try{ ReactDOM.unmountComponentAtNode(el); }catch(e){}
    el.innerHTML='';
    var a=APPS.filter(function(x){return x[0]===state.slug;})[0]||APPS[0];
    try{
      if(!a[2]){ renderOverview(el); if(mySeq===navSeq) status('总览就绪'); return 'overview'; }
      var comp=mountPlugin(a[2],a[0]);
      if(mySeq!==navSeq||state.slug!==a[0]) return 'stale';
      ReactDOM.render(h(comp),el);
      if(mySeq===navSeq) setTimeout(function(){ if(mySeq===navSeq&&state.slug===a[0]) status(a[1]+' · 已就绪'); },0);
      return 'ok';
    }catch(e){ el.innerHTML='<div style="padding:24px;margin:16px;background:#fef2f2;border:1px solid #fecaca;border-radius:10px;color:#b91c1c;font-size:13px"><b>'+a[1]+' 加载失败</b><pre style="white-space:pre-wrap;font-size:12px">'+esc(e&&e.stack||e)+'</pre></div>'; if(mySeq===navSeq) status(a[1]+' · 出错'); window.__engLastError=e; return 'err'; }
  }
  function openProjectDialog(mode){
    var p=state.project||{};
    if(mode==='new'){
      var name=prompt('新建工程名称：',p.projectName||'新建工程'); if(!name) return;
      var ver=prompt('模板版本（GD-2024 / GD-2016 / GX-2018）：','GD-2024'); if(!ver) return;
      var region=ver.indexOf('GD')===0?'广东':'广西';
      api('/api/docs/op',{op:'newProject',args:{projectFields:Object.assign({},p.projectFields||{},{projectName:name,version:ver,region:region})}}).then(function(r){
        if(!r||r.ok===false) return toast('新建失败：'+((r&&r.error)||'未知'),true);
        var proj=r.data; proj.projectName=proj.projectFields&&proj.projectFields.projectName||name;
        saveProject(proj); try{ localStorage.setItem('ewb_docpack_project_id',proj.id); }catch(e){}
        toast('已新建工程：'+proj.projectName); renderContent();
      }).catch(function(e){toast('新建失败：'+e.message,true);});
    }else{
      api('/api/projects').then(function(r){
        var list=(r&&r.data)||[];
        var msg=list.length?('选择工程编号打开（输入序号 1-'+list.length+'）：\n'+list.map(function(x,i){return (i+1)+'. '+x.name+' ['+(x.version||'')+']';}).join('\n')):'暂无已保存工程。可先「新建工程」。';
        var ans=prompt(msg,'1'); if(!ans) return;
        var idx=parseInt(ans,10)-1; var pick=list[idx]; if(!pick) return toast('无效选择',true);
        api('/api/docs/op',{op:'loadProject',args:{projectId:pick.id}}).then(function(r){
          if(!r||r.ok===false) return toast('打开失败：'+((r&&r.error)||'未知'),true);
          var proj=r.data; proj.projectName=proj.projectFields&&proj.projectFields.projectName||pick.name;
          saveProject(proj); try{ localStorage.setItem('ewb_docpack_project_id',proj.id); }catch(e){}
          toast('已打开工程：'+proj.projectName); renderContent();
        }).catch(function(e){toast('打开失败：'+e.message,true);});
      }).catch(function(e){toast('读取工程列表失败：'+e.message,true);});
    }
  }
  document.getElementById('btnNewProj').onclick=function(){openProjectDialog('new');};
  document.getElementById('btnOpenProj').onclick=function(){openProjectDialog('open');};
  document.getElementById('btnPrint').onclick=function(){window.print();};
  document.getElementById('projChip').onclick=function(){openProjectDialog('open');};
  document.addEventListener('keydown',function(e){
    if(e.altKey&&!e.ctrlKey&&!e.metaKey){var k=String(e.key||'');var map={'1':'overview','2':'plan-compile','3':'plan-ledger','4':'knowledge','5':'plan-audit','6':'project-plan','7':'project-docs'};if(map[k]){e.preventDefault();go(map[k]);}else if(k==='p'||k==='P'){e.preventDefault();document.getElementById('btnPreview').click();}}
  });
  window.addEventListener('message',function(e){
    if(!e.data||typeof e.data!=='object')return;
    if(e.data.type==='eng-download'&&e.data.url){
      var a=document.createElement('a'); a.href=e.data.url; a.download=e.data.filename||''; document.body.appendChild(a); a.click(); a.remove();
      toast('已开始下载：'+(e.data.filename||e.data.url));
    }
  });

  Promise.all([api('/api/health'),api('/api/docs/coverage')]).then(function(res){
    state.health=res[0]||{}; state.coverage=(res[1]&&res[1].data)||[];
    if(state.slug==='overview'){ state.activeSeq=++navSeq; renderContent(state.activeSeq); }
  }).catch(function(e){ try{ console.warn('overview boot data failed', e); }catch(_e){} });
  var hash=(location.hash||'').replace('#','');
  START=APPS.some(function(a){return a[0]===hash;})?hash:'overview';
  state.slug=START;
  state.activeSeq=++navSeq; renderNav(); renderTop(); renderContent(state.activeSeq);
  document.getElementById('boot').remove();
})();
</script>
</body>
</html>
'''

repl = {
    '__JS_TOKENS__': rd('js-tokens.js'), '__LOOSE_ENVIFY__': rd('loose-envify.js'), '__SCHEDULER__': rd('scheduler.js'),
    '__REACT__': assets['react'], '__REACT_DOM__': assets['react-dom'],
    '__CORE__': assets['core'],
    '__PLAN_COMPILE__': assets['plan-compile'], '__PLAN_LEDGER__': assets['plan-ledger'], '__PLAN_AUDIT__': assets['plan-audit'],
    '__PROJECT_PLAN__': assets['project-plan'], '__PROJECT_DOCS__': assets['project-docs'],
    '__KNOWLEDGE__': assets['knowledge'],
    '__APPS__': json.dumps([list(x) for x in APPS], ensure_ascii=False),
    '__START__': 'overview',
}
for k in ['__REACT__', '__REACT_DOM__', '__CORE__', '__PLAN_COMPILE__', '__PLAN_LEDGER__', '__PLAN_AUDIT__', '__PROJECT_PLAN__', '__PROJECT_DOCS__', '__KNOWLEDGE__']:
    assert '</script>' not in repl[k], k
html = TEMPLATE
for k, v in repl.items():
    html = html.replace(k, v)

out = os.path.join(DESK, 'index.html')
io.open(out, 'w', encoding='utf-8', newline='\n').write(html)
shutil.copyfile(out, os.path.join(WEB, 'index.html'))
for name in ['react.js', 'react-dom.js', 'desktop-core.js', 'plan-compile.js', 'plan-ledger.js', 'knowledge.js', 'plan-audit.js', 'project-plan.js', 'project-docs.js', 'scheduler.js', 'js-tokens.js', 'loose-envify.js', 'icon.ico']:
    src = os.path.join(DESK, name)
    if os.path.exists(src):
        shutil.copyfile(src, os.path.join(WEB, name))
for slug, title, _ in APPS[1:]:
    page = html.replace("var START='overview';", "var START='" + slug + "';")
    p = os.path.join(DESK, slug + '.html')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(page)
    shutil.copyfile(p, os.path.join(WEB, slug + '.html'))
for old in ['office.html', 'web/office.html']:
    op = os.path.join(DESK, old)
    if os.path.exists(op):
        os.remove(op)
print('WROTE index.html', len(html), 'chars; web dir synced')
