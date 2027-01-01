# 工程管理调度台（engineering-workbench）

[![GitHub repo](https://img.shields.io/badge/github-dengwaibin%2Fengineering--workbench-blue?logo=github)](https://github.com/dengwaibin/engineering-workbench)
[![license](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![client.js](https://img.shields.io/badge/client.js-13k%20lines-orange.svg)](client.js)
[![sync](https://img.shields.io/badge/sync-sync--github.cjs-brightgreen.svg)](sync-github.cjs)

> **实时更新**：本仓库由本机插件目录自动同步。改动后运行 `node sync-github.cjs`（或用 `ELECTRON_RUN_AS_NODE=1 "/d/Deepseek/DeepSeek Harness.exe" sync-github.cjs`）即可一键提交并推送；无改动时自动跳过。备份 `*.bak*`、个人知识库 `.dsh/`、运行产物均已加入 `.gitignore`，不会上传。

一句话指令 → 自动选技能/指派专家 → 在项目工作区派发执行。

## 🚀 桌面端开源插件（desktop-app）

本仓库同时包含可独立安装的 **「工程管理工作台」桌面端开源插件**：方案编制、方案审核、进度计划、资料编制、方案台账与**共享知识库**。其他同事可直接安装：

**方式一（推荐）：下载 [Release v1.0.0 压缩包](https://github.com/dengwaibin/engineering-workbench/releases/download/v1.0.0/engineering-workbench-desktop-app-v1.0.0.zip)**，解压后运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

**方式二：克隆仓库安装**

```powershell
git clone https://github.com/dengwaibin/engineering-workbench.git
cd engineering-workbench\desktop-app
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

- 发布页：[Releases v1.0.0](https://github.com/dengwaibin/engineering-workbench/releases/tag/v1.0.0)
- 安装说明：[desktop-app/README.md](desktop-app/README.md)
- 共享知识库：默认读取本仓库 `desktop-app/shared-kb/` 公共镜像（所有安装者共享同一份知识）；团队可部署 `desktop-app/shared-kb-server/` 后在线发布与同步。
- 插件清单：[desktop-app/plugin.json](desktop-app/plugin.json)（入口 `server.py`，启动 `start.bat` / `start.sh`）。
- 本地个人数据（知识库索引、台账、输出文件等）不会上传到仓库。

---

本 bundle 做三件事：

1. **「工程项目管理」专家预设**（preset id：`engineering`）：系统提示词要求智能体先判断专业，
   再加载 `engineering-*` 技能；交付物跨专业时用 Agent Teams 组建专家小组（项目经理、技术负责人、
   质量、安全、造价合同、资料、BIM/深化、CAD、测量、试验、物资、劳务分包、科技创效、绿建、数字化），
   最后汇总成一份成果。引用企业制度时先查 `engineering-manual-reference`。
2. **「工程管理」Web 面板**（侧边栏入口，主面板 key：`engineering-workbench`）：**一屏主调度 + 侧边抽屉**
   （2026-11-15 按乔布斯「砍成一屏」重做）——主屏只有项目、指令输入、技能与专家推荐、竖向步骤流、
   归档主按钮；技能库 / 知识库 / 花叔库 / 工作流 / 进化 / 使用率 六段收进右侧抽屉。
3. **工程软件桥接 + 开源生态 + 调度台执行体（30 个工具）**：见下文「工具清单」。

## 工具清单（Host 侧，全局可用，30 个）

| 工具 | 作用 | 底层 |
|---|---|---|
| `eng_software_capabilities` | 查本机工程软件与开源库是否就绪 | 品茗/筑业/AutoCAD 扫描 |
| `eng_find_asset` | 检索品茗 158 张 DWG 节点详图、473 套 RTF 交底模板、筑业归档目录 | 闭源软件内容资产 |
| `eng_cad_draw` | 生成 DXF 图纸（A3 图框、图层、中文字体） | ezdxf（开源） |
| `eng_cad_measure` | DXF 精确测量：图层/线长/闭合面积/边界框 | ezdxf + shapely |
| `eng_bim_read` | 读 IFC：构件统计、楼层标高、房间面积 | ifcopenshell（开源） |
| `eng_archive_dirs` | 按筑业模板真实创建项目资料目录树 | 筑业归档目录 XML |
| `eng_template_to_docx` | 品茗 RTF 交底模板转可编辑 docx | Word COM |
| `ddc_find` | 检索 DDC 技能库 231 个技能（支持中文查询） | 本地索引 |
| `ddc_detail` | 读取某个 DDC 技能的完整做法（含 Python 代码） | 本地 SKILL.md |
| `ddc_index` | 列出 DDC 技能库全景与领域分布 | 本地索引 |
| `eng_skill_catalog` | 列出**全库**技能（engineering 67 + DDC 231 + 人物视角 + 花叔库），按层/分类/关键词过滤 | `lib/skills.js` |
| `eng_skill_detail` | 读取任意技能的完整 SKILL.md 正文（含未安装项的说明） | `lib/skills.js` |
| `eng_skill_route` | 工程管理调度台总入口：一句指令 → 调度计划（人物视角/主技能/辅助技能/执行顺序）+ 命中理由 + 置信度（覆盖全库 359，可调用所有技能与人物）；传 `artifact` 产物自动纳入共享记忆 + 知识库 | `lib/skills.js` + `lib/bilingual.js` |
| `eng_route_preview` | 自动选择策略预览：一句指令 → 该选哪些技能/人物 + **凭什么选**（命中词、学习权重、历史战绩）；像跑通过就返回可复用模板。面板「自动选择」与宿主走同一套逻辑 | `lib/learning.js` |
| `eng_kb_search` | 检索工程知识库（全局库 + 项目库两级） | `lib/kb.js` |
| `eng_kb_write` | 写入/追加知识库条目（追加模式用于「每搜一轮增量沉淀」） | `lib/kb.js` |
| `eng_huashu_install` | 按需安装/推荐花叔技能（不默装，先给候选） | `lib/huashu-installer.js` |
| `eng_dispatch_create` | **调度台执行体第一步**：一句任务描述 → 自动拆解成有序可交付步骤（每步选技能、给交付物）；任务明确时不加人物理解关卡，需求含糊或显式指定时才启用人物视角 | `lib/dispatch.js` |
| `eng_dispatch_get` | 读一个调度任务的完整运行态：步骤清单、每步状态、已回写产出与中间产物 | `lib/dispatch.js` |
| `eng_dispatch_step` | 推进某一步：回写 `running`/`done`/`failed` + 产出说明 + 中间产物（宿主落盘，面板可见） | `lib/dispatch.js` |
| `eng_dispatch_archive` | 全部步骤完成后**一次性**归档：产物同时写入共享记忆（全局库）与知识库（项目库） | `lib/dispatch.js` + `lib/kb.js` |
| `eng_workflow_save` | 把跑通的一轮调度任务沉淀成可复用工作流（保留拆解模式与员工） | `lib/dispatch.js` |
| `eng_workflow_list` | 列出已沉淀的工作流 | `lib/dispatch.js` |
| `eng_workflow_run` | 用工作流直接开新一轮调度任务（复用拆解模式，不必重新路由） | `lib/dispatch.js` |
| `eng_workflow_delete` | 删除一条工作流 | `lib/dispatch.js` |
| `eng_evolve_scan` | 技能进化 triage（达尔文口径）：扫全库，**按执行反馈**排序最该进化的技能 | `lib/dispatch.js` |
| `eng_skill_usage` | 技能使用率体检（马斯克「白痴指数」）：hot / warm / cold 分档 + 死重率 | `lib/dispatch.js` |
| `eng_learning_report` | 看「自动选择」学到了什么：样本数、权重上调/下调的技能、复用模板清单；配合 `eng_learning_report({reset:true})` 可清空学习结果回到纯关键词 | `lib/learning.js` |

## 全库技能目录（360，已装 359）

| 层 | 数量 | 来源 |
|---|---|---|
| `engineering` | 67 | 自有工程技能（中文描述，宿主与面板双端路由） |
| `ddc` | 231 | DDC 开源技能库（英文口径，见下节） |
| `persona` | 16 | 人物视角（秋叶 / 张小龙 / 女娲 + 花叔 14 位），**仅在用户明确要求时加载** |
| `meta` | 2 | `find-skills` 等元技能 |
| `huashu` | 43 | 花叔技能库（`alchaincyf/huashu-skills`），已装 43 / 目录 59 |

机器可读目录：`catalog/skills.json`（全库）+ `catalog/huashu-skills.json`（花叔 59 条）。
面板的「技能库」页签通过 Host 路由读这份目录，**不硬编码在 client.js 里**。

### 层级分类靠 manifest，不靠目录名

花叔技能装进 `~/.dsh/skills` 时目录名取自**仓库名**（`munger-skill` / `naval-skill` / `seedance-skill` …），
不都以 `huashu-` 开头，光看目录名会把 21 个花叔技能错分到 `other`。

修法：安装时把 manifest 里的 `layer`（`flagship` / `persona` / `bundled`）写进
`.huashu-skill-meta.json`，`lib/skills.js` 的 `huashuLayer()` 据此判定：
`persona` → `persona` 层，`flagship`/`bundled` → `huashu` 层。
已经装好的旧目录用 `node scripts/backfill-huashu-meta.cjs` 补齐（实测回填 49 条）。

### 中英概念桥（`lib/bilingual.js`）

DDC 231 个技能的描述是英文，中文指令切出的 n-gram 命中不了英文摘要，
导致「从 BIM 模型里提取工程量清单」这类中文工程术语永远排不到 DDC 技能。
`bilingual.js` 用 25 个**概念**（qto / bid / cost / schedule / clash / safety …）搭桥：
每概念带中文触发词 + 英文词干，`scoreConcept` 命中后加权；
并按 `kind` 区分 **task（工程动作类）** 与 **object（对象类）**——
用户要的是「做什么」，task 概念分 ×1.25、object ×0.8。

修复后（同一探针复测）：

| 指令 | 修复前 Top1 | 修复后 Top1 |
|---|---|---|
| 从 BIM 模型里提取工程量清单 | engineering-cost-change | **ddc-qto-report** |
| 做个投标报价对比分析 | engineering-bim-modeling | **ddc-bid-analysis-comparator** |
| 计算塔吊基础的工程量 | engineering-domain-modeling | **ddc-ifc-qto-extraction** |


### 自动选择策略学习（`lib/learning.js`）

面板「自动选择」不再是写死的技能/专家清单，而是**由每次任务的成败反馈驱动的自我进化工作流**（预设是会长大的工作流，不是刻在石头上的清单）。

**根因**：旧 `client.js` 写死 67 个 SKILLS + 35 个 ROLES、纯关键词匹配、没命中就退回 `SKILLS[0]/ROLES[0]`，于是永远显示「已为你选好 3 个技能 · 3 位专家」——看着像选了，其实是同一批兜底项。现已删掉兜底与 `hostRoute` 死代码，面板只展示宿主真实路由（360 目录）返回的 `why` 与 `×剔除`。

**机制**：
- 宿主侧 `routeSkills` 用 `lib/learning.js` 打分；面板侧 `eng_route_preview` / 面板「自动选择」走**同一套逻辑**，看到的与宿主一致。
- `learnWeight`：命中并跑成 → 权重上调，失败/被剔除 → 下调，幅度封顶 ±25%；反馈样本不足时向 1 收缩，避免一两次随机结果压死好技能。
- `findTemplate`：优先复用跑通过的工作流；坏模板（`losses≥2` 且成功率 `<0.4`）跳过，不让它带坏新任务。
- `outcomeLogged` 去重：`eng_dispatch_step`（单步）+ `eng_dispatch_archive`（整轮）不会重复计一次成败。
- 数据落在 `~/.dsh/engineering-workbench/selection-learning.json`。

**怎么用**：
- `eng_route_preview({instruction})` 先看这次该选谁、凭什么选（命中词 / 学习权重 / 历史战绩），像跑通过就直接返回可复用模板。
- `eng_learning_report()` 看学到什么（样本数、权重上调/下调、复用模板）；`eng_learning_report({reset:true})` 学歪了回到纯关键词。
- 每次 `eng_dispatch_archive` 归档时自动记一次成败反馈，飞轮自己转；被甲方 `×剔除` 的技能也是训练信号。

**实测**：空态 `weight=1/samples=0`（「尚无战绩」）；一轮 5 步归档后 `samples=5/templateCount=1/learned=5`，赢家≈1.028、输家≈0.972；二次预览复用 `sim=1/rate=0.5/uses=1`、权重≈1.11；把 Top1 剔除后权重降到 1.08、滑到第 2/3 位——「剔除即训练信号」生效。


## 面板形态：一屏主调度 + 侧边抽屉（2026-11-15 重做）

按乔布斯的「先砍再改」：甲方说一句需求 → 看到拆成步骤 → 一步步执行 → 最后确认归档。
蛋糕是「拿到成果」，其余是糖霜。所以：

| 区域 | 内容 |
|---|---|
| **主屏（唯一）** | 项目选择、指令输入框、「已为你选好 N 个技能 · M 位专家」一行、**竖向步骤流**、归档主按钮 |
| **顶栏两态** | **调度台** / **历史对话**（本机已有对话，见下一节） |
| **右侧抽屉（点击「打开库面板」展开）** | 六个分段：**技能库** / **知识库** / **花叔库** / **工作流** / **进化** / **使用率** |

拆解结果用竖向步骤流（不是看板网格）：每步一个圆点编号 + 标题 + 所用技能 + 产出，状态配色
（done 绿 / running 黄 / failed 红）。全部步骤完成后主屏出现**归档主按钮**，点一次即把产物双写
全局库 + 项目库。

抽屉六段的数据来源：

| 分段 | 数据来源 | 能做什么 |
|---|---|---|
| 技能库 | `GET /api/engineering-workbench/catalog` | 359 全库搜索、分层筛选（engineering/ddc/persona/meta/huashu）、点开读 SKILL.md 正文 |
| 知识库 | `GET/POST /api/engineering-workbench/kb/*` | 全局库 + 项目库两级检索、读全文、写新条目、对已有条目追加一轮 |
| 花叔库 | `GET /api/engineering-workbench/huashu/manifest` | 59 条花叔技能目录，已装标「已装」，未装一键安装 |
| 工作流 | `GET/POST /api/engineering-workbench/workflow/*` | 已沉淀的工作流列表；点「复用」直接开新一轮；也可把当前任务卡一键「沉淀为工作流」 |
| 进化 | `GET /api/engineering-workbench/evolve/scan` | 全库最该进化的技能（按执行反馈排序，非结构分） |
| 使用率 | `GET /api/engineering-workbench/skill/usage` | hot / warm / cold 分档 + 死重率（cold 占比） |

### 面板 ↔ Host 通道（`lib/routes.js`）

面板（Client 半区）读宿主数据的唯一通道是 **webServer HTTP 路由**，共 24 条：

```
GET  /api/engineering-workbench/catalog            全库技能目录（可按 layer/category/query 过滤）
GET  /api/engineering-workbench/detail?id=          单个技能正文
GET  /api/engineering-workbench/route?instruction=  一句话 → 候选技能 + 置信度
GET  /api/engineering-workbench/sessions            本机会话列表（updatedAt 倒序）
GET  /api/engineering-workbench/sessions/events?id= 一段会话的对话正文
GET  /api/engineering-workbench/kb/list            知识库条目列表
GET  /api/engineering-workbench/kb/search?q=&scope= 知识库检索
GET  /api/engineering-workbench/kb/read?path=      读知识库条目全文
POST /api/engineering-workbench/kb/write           写入/追加知识库
GET  /api/engineering-workbench/huashu/manifest    花叔 59 条目录 + 安装状态
POST /api/engineering-workbench/huashu/install     按名安装花叔技能
POST /api/engineering-workbench/dispatch/create    一句任务 → 拆解成有序步骤（调度台第一步）
GET  /api/engineering-workbench/dispatch/get?id=   调度任务运行态（步骤/状态/产出/产物）
POST /api/engineering-workbench/dispatch/step      回写某一步：状态 + 产出 + 中间产物
POST /api/engineering-workbench/dispatch/archive   一次性归档（产物写全局库 + 项目库）
GET  /api/engineering-workbench/evolve/scan?limit= 技能进化 triage（执行反馈驱动）
GET  /api/engineering-workbench/skill/usage?limit= 技能使用率（hot/warm/cold + 死重率）
GET  /api/engineering-workbench/workflow/list      已沉淀的工作流
POST /api/engineering-workbench/workflow/save      把一轮任务沉淀为工作流
POST /api/engineering-workbench/workflow/run       用工作流复用开新任务
POST /api/engineering-workbench/workflow/delete    删除工作流
```

**两个必须记住的坑**：

1. **路径要用文档相对形式**（`api/...`，无前导斜杠）。
   Harness 用 `<base href="./">` 把面板部署在子路径下，根绝对路径 `/api/...` 会 404。
2. **宿主侧用根绝对路径**（`/api/...`），只有面板侧改成相对。

**第三个坑（会让 bundle 起不来）**：**DSH 的 tool output schema 不支持类型数组**。
写 `persona: { type: ['string', 'null'] }` 会让整个 bundle 激活失败，报
`JsonSchemaError: unsupported JSON schema: schema.properties.persona.type must be a single type string`。
nullable 语义只能在 execute 里用 `args.persona ? String(args.persona) : undefined` 兜。

**信任栅栏**（`isLoopbackRequest`）：只放行本机回环请求——
socket 地址必须是 127.0.0.0/8 或 ::1；带 `x-forwarded-for` / `cf-connecting-ip` 一律拒绝；
Host 头 hostname 必须是 loopback；`sec-fetch-site` 不得是 `cross-site`；
Origin 存在时必须与 Host 同源。另外支持 DSH 的配对设备通道
（`ctx.get('remoteWebUiPairing', false)` → `isPairedDevice(request)`）。
技能 id 走 `isSafeSkillId`（`/^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$/` 且拒 `..`），防路径穿越。

### 历史对话：在面板里接着聊（2026-11-15 新增）

以前面板只能往**新会话**派发：用户本机攒下的几十段对话，一条都看不见，想接着聊必须回主窗口
翻历史、复制粘贴。现在顶栏多了「历史对话」一态：

| 能力 | 实现 |
|---|---|
| 列出本机对话，最近活动在前 | `GET /sessions`：扫 `~/.dsh/sessions/**/session.v4.jsonl.zstd`，`mtime` 即最近活动时间，倒序 |
| 点一下读全文 | `GET /sessions/events?id=&limit=`：优先 `sessionQuery.readSurface`，失败退回读文件 |
| 直接接着聊、回复写回同一段 | 客户端半区 `remote.session.prompt({requestId, sessionId, mode:'queue', content})` —— **不走 HTTP**，走 Client→Host 的 sessionController |
| 步骤卡片也能续聊 | 步骤流里带 `sessionId` 的行有「接着这段对话聊」，点了就切到那一态 |
| 过滤 | 「也列子代理会话」开关（默认隐藏 `origin==='subagent'`）、无标题会话默认隐藏、`?cwd=` 精确限定工作区 |

**读会话文件必须先切帧。** `session.v4.jsonl.zstd` 是**多个 zstd 帧拼接**的，一条 JSONL 记录一帧；
`zstdDecompressSync(整个 buffer)` 只解第一帧（表现为「只有一行 session 头」）。必须按魔数
`28 B5 2F FD` 切帧、逐帧解压再拼（`lib/sessions.js` 的 `decodeSessionFile`）。

**必须剥掉机器注入。** 会话文件里的 `user/message` 有很大一部分根本不是用户打的：

| 类型 | 例子 | 处理 |
|---|---|---|
| 行级噪音 | `Time sampled while preparing turn 32, step 119…`、`Browser time zone for this request: …`、`Elapsed since the preceding step context: …`、`[model changed: …]`、`[cwd: resolvedFrom=…]`、`[Notice: …]`、`[save-token #…]` | `MACHINE_LINE` 逐行过滤 |
| 块级注入 | `<system-reminder>…</system-reminder>`、`<untrusted-memory>…</untrusted-memory>`、`<acp …>mNNNNN</acp>` | 正则整块剥离 |
| 整条注入 | `MNEMON RUNTIME MEMORY SNAPSHOT…`、`以下是与你这次请求可能相关的记忆摘要…`、`<hindsight_pages>…`、`【灵枢最近记忆】` | `WHOLE_MESSAGE_MARKERS` 命中即整条丢弃 |

剥离前打开一段真实会话，正文里一半以上是时间采样；剥离后剩的「你 / 助手」才是人真正说过的话。

**`readTitleSnapshots` 会挂死。** 冷会话上它要等 prepare 信号，可能永不 resolve——不加超时，
面板的 HTTP 请求会一直挂着（实测 curl 20 秒 `code=000`）。所以 `withTimeout(promise, ms, fallback)`
是必需的：标题 800ms，正文 2500ms。

**列表性能取舍。** 整文件解码 150 个会话要 3.7 秒；改成只扫前 512KB / 220 帧降到约 1.5 秒。
丢掉的不是数据：本机 150 个带 transcript 的会话里，49 个 user-origin、101 个 subagent-origin，
其中 30 个是 `mnemon-task-v1-*` / `mnemon-run-v1-*` 这类委派会话，`users 0`（从没有用户消息），
被「无标题隐藏」滤掉是对的，不是漏读。面板最终显示 35 条真实对话。

### 知识库两级路径

| 级别 | 路径 | 说明 |
|---|---|---|
| 全局库 | `~/.dsh/engineering-workbench/knowledge_base` | 跨项目复用；env `DSH_ENGINEERING_KB_HOME` 可覆盖 |
| 项目库 | `<项目根>/.dsh/knowledge_base` | 跟项目走，随项目目录一起交付 |

条目是 Markdown，frontmatter 带 `title / created / source / tags`。
写入是「先建条目、每搜一轮增量追加一轮（追加模式写 `## 增量补充 <时间>`）、最后整理成带来源与可信度的结论」。

## 花叔技能库（huashu-skills）

来源：[alchaincyf/huashu-skills](https://github.com/alchaincyf/huashu-skills)（花叔的机器可读目录 `skills.json`）。
目录 59 条，分三层：`flagship`（23）/ `persona`（14）/ `bundled`（22）。
其中 37 条是独立仓库，22 条是 `huashu-skills` 仓里的子目录。

**安装协议（照花叔 README「给 AI Agent 的协议」）**：

1. 定位：机器可读目录（本插件内置 `catalog/huashu-skills.json`，也可从 GitHub API 拉）。
2. 安装：独立仓库 → `git clone`；子目录 → **稀疏检出**后复制。
3. 留痕：写 `.huashu-skill-meta.json`（repo / subdir / commit / installed_at / last_checked / **layer / category**）。
4. 验证：`SKILL.md` 存在即成功。
5. 选型：**需求模糊时只给 1–3 个候选，不默装**（`eng_huashu_install` 的 recommend 分支）。

**本机网络约束（实测，必须沿用）**：

- `alchaincyf/huashu-skills` 的默认分支是 **`master` 不是 `main`**；
  但各仓库不统一——`mcstomach` / `huashu-art-motion` 的默认分支是 `main`。
  **不要猜分支名**，用 GitHub API 查 `default_branch`。
- 整仓 `git clone --depth 1` 在本机**会失败**（`fatal: early EOF`）；
  tarball 下载也会截断在 9.5MB（`tar tzf` 报 TAR_INCOMPLETE）。
- **可行路径**：`git clone --filter=blob:none --no-checkout --depth 1` +
  `git sparse-checkout init --cone` + `git sparse-checkout set <dir>` + `git checkout`。
  独立仓库则先试普通浅克隆，失败退回 `--filter=blob:none`（传输方式不同，常常能成）。
- **tarball 兜底**（最稳）：`git clone` 断流后改走 `codeload.github.com/alchaincyf/<repo>/tar.gz/refs/heads/<branch>`，
  `tar xzf --strip-components=1` 解包。`lib/huashu-installer.js` 的 `cloneTarball`
  已在独立仓库分支与 subdir 分支都接上这条兜底。**注意**：解包判据是「目录里有文件」而不是「根目录有 SKILL.md」
  ——有的仓库 SKILL.md 在子目录里，根目录没文件会误判。
- 同一仓库的多个子目录**共用一次 clone**（`sparse-checkout add` 补目录），22 个 bundled 只 clone 一次。
- **本机到 github 直连的失败率很高**：安装器内置 `withRetry`（3 次、退避 1500ms×i）
  与 `safeRemove`（容忍 git 进程占目录的 EPERM）。
  四轮实测：59 条里最终 **58 条成功**（前两轮 git 直连 32 + 17，后两轮靠 tarball 兜底补齐），
  失败全是本机网络问题，不是代码问题。

**安装状态（本机实测，最终）**：59 条中 **58 条已装**（含全部 14 条 persona + 22 条 bundled），
唯一未装 `huashu-mac-use`（macOS 专属，`DEFAULT_SKIP` 默认跳过，本机是 Windows 用不上）。
花叔技能装好后**即时进入会话可用技能列表**，无需重启。

### 人物视角的使用纪律

`qiuye-perspective` / `zhangxiaolong-perspective` / `huashu-nuwa` / `munger-perspective` 等
**只在用户明确要求时加载**；加载后按其角色扮演规则以第一人称回应，不跳出角色。

## DDC 开源技能库（231 个，已全部导入）

来源：[DataDrivenConstruction/DDC_Skills_for_AI_Agents_in_Construction](https://github.com/datadrivenconstruction/DDC_Skills_for_AI_Agents_in_Construction)（MIT）。

位置：`~/.dsh/skills/ddc-*`，共 **231 个**技能，已按 11 个领域重新归类：

| 领域 | 数量 | 领域 | 数量 |
|---|---|---|---|
| 造价与算量 | 62 | 安全与质量 | 10 |
| 数据分析 | 42 | 进度计划 | 10 |
| BIM 与模型 | 29 | 机电与能耗 | 6 |
| 工程资料与文档 | 24 | CAD 与图纸 | 5 |
| 物资与设备 | 16 | 现场与智慧工地 | 15 |
| 财务与商务 | 12 | | |

**注意**：这些是 DDC 作者的英文技能（含 Python 代码与数据模型），已加中文 `whenToUse`
使其在中文场景可被正确触发。技能名统一加 `ddc-` 前缀，与自有 `engineering-*` 不冲突。

导入方式：流式解析 GitHub tar.gz，只取 `SKILL.md` 跳过 PDF/书籍（仓库 162 MB，
整包下载过慢，实测 103 MB 仍在传输；流式导入 2.4 秒完成）。


## 依赖的技能（用户级，已安装，共 67 个 engineering-* 技能）

位置：`C:\Users\dengw\.dsh\skills\`。由 `skill-filesystem` 自动发现并监听，新增/修改后新会话即生效。
完整清单见 `client.js` 的 `SKILLS` 数组（面板按它渲染）；磁盘与面板由 `sync-catalog.cjs` 校验一致。

| 分类 | 技能（部分列举，非穷举） |
|---|---|
| 调度与制度 | `engineering-project-routing`（总调度）、`engineering-manual-reference`（企业手册索引/密码/检索） |
| 策划与进度 | `engineering-project-planning`、`engineering-schedule`、`engineering-construction-plan`、`engineering-wayfinder`、`engineering-plan-orchestrate` |
| 设计文件 | `engineering-cad-drafting`、`engineering-cad-reading`、`engineering-bim-modeling`、`engineering-modeling`（图纸转 3D）、`engineering-drawing-review` |
| 现场技术 | `engineering-measurement`、`engineering-testing-inspection`、`engineering-technology-innovation`、`engineering-digital-construction` |
| 质量安全 | `engineering-quality`、`engineering-safety-hse`、`engineering-green-building`、`engineering-delivery-gate` |
| 商务物资 | `engineering-tender-contract`、`engineering-cost-change`、`engineering-claims-change-control`（变更索赔）、`engineering-materials-supply-chain`、`engineering-subcontract-labor`、`engineering-finance-capital`（财务资金）、`engineering-overseas`（海外工程） |
| 收尾 | `engineering-documents`、`engineering-meeting-report`、`engineering-handoff` |
| 风险管理 | `engineering-risk-management`（风险识别/分级/登记册/预警） |
| 生产组织 | `engineering-production-management`（生产计划/例会/资源调度/总包界面） |
| 软件桥接 | `engineering-software-bridge`（品茗/筑业/AutoCAD/BIM 接入与出图算量） |
| 使用者视角 | `engineering-user-perspective`（真实岗位评审工具能否交付落地） |
| 进度-量-价对账 | `engineering-schedule-quantity-reconcile`（月度报量/产值进度款三联对账） |
| 双碳核算 | `engineering-embodied-carbon`（EPD/碳因子/全生命周期碳台账） |
| 技能库桥接 | `engineering-ddc-bridge`（把已安装的 231 个 DDC 开源技能按中建八局语境接入：选技能、中文化、对齐国内规范） |
| 通用方法论 | `engineering-brainstorming`、`engineering-tdd`、`engineering-systematic-debugging`、`engineering-review`、`engineering-verification`、`engineering-skill-creator`、`engineering-skill-stocktake`、`engineering-context-budget`、`engineering-deep-research`、`engineering-task-board`、`engineering-guided-dialogue`、`engineering-writing-for-agents`、`engineering-teach`、`engineering-retro`、`engineering-continuous-learning`、`engineering-knowledge-ops`、`engineering-grill`、`engineering-idea-refine`、`engineering-domain-modeling`、`engineering-minimal-fix`、`engineering-plan-docx`、`engineering-orchestration`、`engineering-strategic-compact`、`engineering-prompt-optimizer` |

## 企业手册（已读取并写入技能）

手册目录：`E:\工作文件库\中建八局管理手册`；密码规则：**年份 + 编号**（如施工手册 2025 版 = `2025PM`）。

已核实可打开：PM-2025（2025PM，185 页）、TQ-2025（2025TQ，226 页）、TQ-2024 南方（2024TQ）、
CM-2026 南方（未加密）、SC-2025（2025SC）、SP-2025 南方（未加密）、PO-2018（2018PO）、
OA-2025（2025OA）、FC-2026（2026FC）、OO-2014（2014OO）、广西施工技术资料手册（未加密）。
局版 SP-2025 本次未解出密码，可用南方公司 SP-2025 未加密版替代。

`engineering-manual-reference` 技能内含：手册清单、密码、章节与技能对应表、用 pypdf 抽取文本的命令。

## 使用方式

1. 本 bundle 以 `link:` 方式装在 profile（`@local/engineering-workbench`）。改动 `client.js` 后，
   刷新页面不一定重载：只有从同一 checkout 跑 `pnpm run dev:web` 重建 client bundles 才会自动 HMR。
   本环境是 asar 打包产物、无 dev watcher，因此用 `plugin_manager` 的 `set_bundle` 关闭再开启该 bundle
   （`application: applied`）强制重建 client 模块表，然后刷新页面。必要时重启 Harness 兜底。
2. 左侧栏点击 **工程管理** → 选择项目 → **输入一句话，回车或点派发**。系统会自己匹配技能与专家，不需要你选。
3. 主界面默认只显示：项目、指令输入框、一行「已为你选好 N 个技能 · M 位专家」、**竖向步骤流**、归档主按钮。
   想手动覆盖时点 **高级：指定技能 / 专家** 展开技能库与专家库（60 + 31 张卡片默认收起）。
   想查技能、看知识库、装花叔技能、复用工作流、做进化体检 → 点右上角 **打开库面板**，右侧抽屉有六段。
4. **任务进展**：派发后不需要切换界面。任务卡显示状态（排队中 / 执行中 / 已完成 / 失败 / 状态未知）、
   时间与「打开会话」「继续说」两个操作。**继续说** 会把追加的话发回同一个会话，不新开会话。
   点 **看板** 可切成四列视图（待办 / 进行中 / 已完成 / 阻塞），按会话快照自动分列；再点 **列表** 切回。
   > 边界：这是「派发任务状态看板」，数据来自 Client 可读的会话快照；不是 `engineering-task-board`
   > 技能里由专家/子代理维护的专业任务票看板（含责任人、验收标准）。后者需要跨半区读取 Agent Teams
   > 任务板，当前 Client 侧无对应接口，未接入。
5. 默认 **自动发送：开** —— 直接建会话并把指令投递出去；**关** 则只建带草稿的会话，由你确认后发送。
   界面拿不到 `ctx.remote.session` 时会退回草稿，并在任务卡上明确标注「自动发送不可用，已退回草稿」，
   不会让你误以为已发出。
6. 也可以直接新建会话，在预设选择器里选 **工程项目管理**，自然语言下达任务（例如
   “用 BIM 建模技能把车库机电模型建好并做碰撞检查”）。
7. **调度台执行体闭环**（2026-11-15 新增）：面板派发时会先调 `dispatch/create` 把指令拆成有序步骤，
   每步选好技能；执行完一步就 `dispatch/step` 回写状态与产出；全部完成后主屏出现归档主按钮，
   点一次 `dispatch/archive` 把产物同时写进全局知识库与项目知识库。
   常用需求跑通后，可在任务卡上点 **沉淀为工作流**，下次在抽屉「工作流」段一键复用。
   > 面板每 3 秒回读一次宿主运行态（`dispatch/get`），所以步骤流会自己往前走、归档按钮自己冒出来——
   > 你不用手动刷新，也不用等面板被重新打开。

## 设计取舍（2026-11-08 改造）

按「单入口 + 进展可见 + 自动编排」重构面板，遵循「把系统的判断留给自己，把选择从用户面前收走」：
- 91 张技能/专家卡片从主界面收进折叠抽屉（可见控件由 91+ 降到 2）。
- 路由推荐压成一行；`route()` 算法与 12 条回归测试保持不变，只把「推荐」变成「决定」。
- 用派发时已经保存、但此前未被使用的 `sessionId` 读取会话快照，让状态自己浮出来；并提供四列看板视图（可选切换，默认仍是列表）。
- 状态读取全程 `try/catch` 降级：`sessions` 服务不可用或会话未打开时显示「状态未知」，不影响派发与「继续说」。
- **未接入跨半区 RPC**：Client 侧无 Agent Teams 任务板读取接口，Host half 仍为空实现；按「用最弱机制 / 不确定就停下」原则不猜 `host.call` 注册方式。看板只用 Client 可读的真实信号。

## 人物视角改造（2026-11-15）

按马斯克与乔布斯的诊断，把「人物理解」从流程关卡改成**按需能力**，把面板从功能堆叠改成**一条主路**：

| 诊断 | 落地 |
|---|---|
| 面板是「需求→成果」管道接口，物理极限是一次完成零摩擦 | 主屏砍成一屏：项目 + 指令 + 一行推荐 + 竖向步骤流 + 归档主按钮 |
| 人物理解层不该为明确任务买单 | `needPersona = 显式指定 \|\| 路由置信度 < 0.45`，任务明确直接执行 |
| 359 技能是成本结构问题，没命中的就是死重 | `eng_skill_usage` 做 hot/warm/cold 分档；`eng_evolve_scan` 按执行反馈排序 |
| 达尔文进化测错了指标（结构分 ≠ 跑得好不好） | triage 融合 `skillUsageStats`：执行多次但结构弱的优先，其次从未命中的死重候选 |
| 界面层要薄、垂直整合 | 调度台执行体（create/step/archive）全在 Host 侧，面板只发四个请求 |

### 修复：预设挂不起来 `agent-preset/invalid`（2026-11-08）

**现象**：派发报 `session create failed: agent-preset/invalid: tool-subagent-list-agents
(@deepseek-ai/dsh-tool-subagent-control/list-agents): never started`。

**取证**：
- 读 `@deepseek-ai/dsh-tool-subagent-control/package.json` 的 `exports`，只有
  `.` / `./src/*` / `./package.json` / `./locale/*.json`，**没有 `./list-agents` 子路径** →
  该行必然 never started，整个预设因此判 invalid。
- 解码派发产物会话：18:44 前的会话 `agentPreset` 已从 `cordis` 变为 `engineering`，
  但仍 `turns: 0`、只有 1 个事件（session 头）→ 会话能建、预设挂不起来，Agent 起不来。

**根因**：预设 patch 里写了一个不存在的子路径插件 `.../list-agents`。

**修复**：以官方 `@deepseek-ai/dsh-web-app/presets/standard.patch.yml` 为基准逐项对齐——
- 删除无效的 `tool-subagent-list-agents` 行（该能力由 profile 的 agent-team bundle 提供，无需预设重复插入）；
- 补回 `delegation` 组缺失的 `workflow-ptc` / `tool-workflow` 与 `isolate: {workflowEngine: true}`；
- `tool-subagent` 的 config 对齐为 `modelSelection: true, modelDiscovery: true`（原为 `modelSelectionSettings`）；
- `tool-fs` 补 `applyPatch: false`。
保留的差异只有业务所需：中文 `persona` / `plan-mode` 提示词，不装 `tool-plugin-manager` / `tool-plugin-market`。

**校验**：YAML 合法、29 个条目、无重复 id、与官方结构仅剩上述有意差异。

**现象**：点「派发到新会话」，新会话窗口打开是空白。
**取证**：解码那次派发产物（`~/.dsh/sessions/**/session.v4.jsonl.zstd`，570 字节）只有 6 个事件，全是初始化事件
（session 头 / permission / sandbox / approval / subagent-model-policy / `end-seed`），**零个 `user/message`**；
且 `agentPreset` 为 `"cordis"` 而非 `"engineering"`，`turnOutline.draft` 为空、`turns: 0`。
结论：会话壳建出来了，但提示词与预设都没进去。

**根因**：`uiWorkspace.startSession(workspaceId, options)` 的语义是「打开 `connectWorkspace` 解析出的那个
blank 会话」，它会**复用已存在的空会话**，`options` 里的 `prompt` / `agentPreset` 未落到会话上。
另外 Client 侧 `sessions.binding(id)` 按契约只借用**已 retain** 的会话，新建会话取不到。

**修复**：
1. 先 `sessions.create({ workspaceId, cwd, agentPreset })` 拿到真实 `sessionId`（预设明确带上）；
2. 投递改为三级：`remote.session.prompt` → `sessions.using(id, {source:'controllerOperation'}, ...)`
   内 `await reference.ready` 后 `binding.session.prompt(...)` → 都不可用时**如实报失败**；
3. 任务卡与提示条显示「未投递：<原因>」，不再把没发出去的任务标成「已派发」。
- 预置项目路径修复（2 处多余空格）、关键词去重（看板 / docx 各重复一次）、草稿降级可见化。
- `nightly-patrol.cjs` 增加第 5 步「预置项目路径可达性」，把路径笔误变成长期防线。

改动记录见 `client.js.bak-20261108`（改造前备份）。

## 路由规则

`client.js` 的 `route()` 负责把一句指令映射到技能与专家：

- **关键词按专精度加权**：长度越长、越专用的词权重越高（1–6 字分档），
  避免「方案」与「施工组织设计」同权。
- **指令与项目上下文分离**：只有指令决定主排序；项目名/阶段/备注最多加 2 分用于破平局，
  防止项目名（如「安全文明工地」）把无关技能顶上来。
- **确定性破平**：同分时按领域专精度阶梯（图纸转 3D > BIM 建模 > 图纸会审 > … > 总调度兜底）排序，
  不再落到 SKILLS 数组的声明顺序。
- **置信度与命中理由**：面板显示 Top1 置信度，以及每个推荐技能命中了哪些关键词、各计几分。

## 自动化流水线

| 脚本 | 作用 | 触发 |
|---|---|---|
| `sync-catalog.cjs` | **三层漂移巡检**：磁盘 `~/.dsh/skills/*/SKILL.md` ↔ `catalog/skills.json` ↔ 面板 SKILLS；输出四组漂移（磁盘有目录无 / 目录有磁盘无 / engineering 磁盘有面板无 / 面板有磁盘无）+ 名称不一致 + 缺摘要 | 手动 / 夜间巡检 |
| `validate-catalog.cjs` | **三处校验**：①client.js 内联 SKILLS/ROLES/TEMPLATES 交叉引用 ②`catalog/skills.json` 结构与统计自洽（total/byLayer/byCategory 与实际条目一致、id 唯一）③`skills.index.json` 条目数一致 + `catalog/huashu-skills.json` ≥55 条且含 flagship/persona/bundled 三层 | 手动 / 夜间巡检 |
| `test-routing.cjs` | **两层路由**：面板 67 条内置路由（12 条样例 + 项目隔离 + 专精度 + 与旧算法 Top-1 对比）+ 宿主全库路由（≥300 条、中文指令命中指定 DDC/人物技能、空指令 0 命中、人物视角排首位） | 手动 / 夜间巡检 |
| `test-routes.cjs` | 9 条 Host 路由冒烟：信任栅栏（403/405）、detail 正文与路径穿越 400、route 命中与置信度、知识库写入/检索/追加落盘、花叔目录 ≥55 条 | 手动 |
| `scripts/install-huashu.cjs` | 按花叔目录装技能库：`node scripts/install-huashu.cjs [名字...] [--dry]`；默认装到 `~/.dsh/skills`，写 `.huashu-skill-meta.json` 留痕（含 layer/category） | 手动 |
| `scripts/backfill-huashu-meta.cjs` | 给已装的花叔技能补 `.huashu-skill-meta.json` 的 `layer`/`category`（修层级错分），`--dry` 只看计划 | 手动 |
| `scripts/check-client.cjs` | **面板静态体检**（不用开浏览器）：①未定义的大写标识符（→ 运行时 ReferenceError 白屏）②i18n key zh/en 双向齐全 ③useState/useCallback 声明后未使用（死代码）④抽屉六段渲染分支齐全 ⑤关键结构存在 + `TAB_LIST` 必须已删除 | 手动 / 每次改 client.js |
| `nightly-patrol.cjs` | 把上面几步串成流水线，任一步失败即短路，写 `nightly-reports/<日期>.md` | 定时任务（每晚 22:00） |

> `check-client.cjs` 的实现要点：扫标识符前先 `stripLiterals()` 剥掉字符串与注释——
> 技能目录里 1700 多条英文摘要（"BIM"/"QTO"/"FIDIC"）否则会被当成未定义标识符（首次跑误报 77 条）。

新增技能后不必手工改 `client.js`：跑 `node sync-catalog.cjs --emit` 拿到派生条目，
确认语义后合并即可；`roleIds` 需人工指定。

### 改了 `client.js` 之后必须重建

本环境**没有 dev watcher**，改完 `client.js` 不会自动生效。要重建：

```
plugin_manager: set_bundle  →  target=@local/engineering-workbench, enabled=false
plugin_manager: set_bundle  →  target=@local/engineering-workbench, enabled=true
```

关再开一次会强制重建 client 模块表（返回 `application: applied`），然后刷新页面即可。

## 设计约束

- 面板数据（项目列表、最近派发）保存在浏览器 localStorage（key `dsh.engineering-workbench.v2`）。
- 派发只登记工作区（`workspaces.create({ path })`），不扫描也不修改项目目录内部文件。
- 项目目录通过 `ctx.uiWorkspace.pickDirectory()` / `workspaces.create()` 登记。
- 手册 PDF 只抽取文本用于技能编写；原文件未修改，密码不写入任何配置。
- 面板读宿主数据走 **webServer HTTP 路由**（`lib/routes.js`），不是 `ctx.remote.*`：
  `ctx.remote.*` 只能发消息，不能回读目录/知识库。
- 自动发送依赖 `ctx.remote.session`，拿不到时静默退回草稿模式。
- 宿主路由只放行**回环请求**（`isLoopbackRequest`），配对设备走 `remoteWebUiPairing` 通道；
  面板侧路径必须是文档相对（`api/...`），根绝对路径在子路径部署下会 404。
- **DSH tool output schema 只接受单类型字符串**（`type: 'string'`），类型数组会让 bundle 激活失败。
- 面板是浏览器端模块，改完 `client.js` 必须跑 `node scripts/check-client.cjs` 静态体检，
  再 `plugin_manager` set_bundle 关再开重建，最后刷新页面。

## 调度台执行体的三段闭环（2026-11-15 新增）

```
eng_dispatch_create  →  eng_dispatch_step  →  eng_dispatch_archive
   一句任务→步骤         每步回写状态+产出        全部完成后一次性归档
```

- **每步必须回写**：不回写 `status=done` 与产出，执行反馈就统计不到，
  `eng_evolve_scan` 的 triage 会失真（会把真正在用的技能判成死重）。
- **人物理解层按需触发**（马斯克口径）：任务明确时直接执行，不为明确任务加理解关卡；
  需求含糊（路由置信度 < 0.45）或用户显式指定人物时才启用人物视角。
- **工作流沉淀**：常用需求跑通一轮后 `eng_workflow_save` 固化，下次 `eng_workflow_run` 直接复用拆解模式。
- **归档双写**：`eng_dispatch_archive` 把产物同时写全局知识库
  （`~/.dsh/engineering-workbench/knowledge_base`）与项目知识库（`<项目根>/.dsh/knowledge_base`）。

### 已知静默失败点（都已修）

| 症状 | 根因 | 修法 |
|---|---|---|
| 拆解永远只出「步骤 1：按指令直接产出」兜底步 | `lib/dispatch.js` 读 `catalog.skills`，但 `buildCatalog()` 返回的是 `{local, available, all}`，**没有 skills 字段** | 新增 `skillList(catalog)`：数组直接返回；对象依次试 `catalog.skills` → `catalog.all` → `catalog.local` |
| 面板整页白屏 | 引用了已删除的常量（`ROUTES.dispatchArchive` / `TAB_LIST`） | `scripts/check-client.cjs` 静态体检拦在构建期 |
| bundle 激活失败（`application: failed`） | tool schema 用了类型数组 | 改成单类型，nullable 在 execute 里兜 |
| 归档按钮点了没反应，宿主回「run 不存在」 | 归档请求发的是面板自己的条目 id（`run.id`），宿主那边 runId 在 `run.runId` | 归档一律用 `run.runId`；`run.id` 只作面板内部 key |
| 步骤流永远停在「刚创建」，归档按钮不出现 | 面板只在创建时回写一次 steps，从不回读宿主运行态（执行者每步 POST /dispatch/step 会推进 `run.status`） | 新增 `refreshRuns()`：每 3 秒 `GET /dispatch/get?id=` 回读 status+steps，覆盖面板快照 |
| run 在宿主侧建好了，面板却空空如也 | `pushRecent` 写在 `dispatchTo` 之后——会话派发一失败，整条 Promise 链断掉，run 记录丢了 | run 一创建就先 `pushRecent`，派发结果再回写到同一条记录 |
| 回读 run 状态把页面转圈 | 把 `state.recent` 放进 `useCallback` 依赖，回写改 state → 自触发死循环 | 用 `recentRef`（useRef 同步最新值）读 id，依赖只留 `[hostGet, update]` |

### 面板与宿主的 id 归属（容易搞混）

| id | 谁生成 | 用在哪 |
|---|---|---|
| `run.id`（面板条目 id，`uid('r')`） | 面板 | 只作 React key 与面板内部索引 |
| `run.runId`（`run-mwhxxxx-xxxx`） | 宿主 `lib/dispatch.js` | 所有宿主路由的入参：`/dispatch/get`、`/dispatch/step`、`/dispatch/archive` |
| `step.id`（`step-mwhxxxx-xxxx`） | 宿主 | `/dispatch/step` 的 `stepId` |

> 面板里凡是跟宿主说话的地方，一律用 `run.runId`；`run.id` 出了面板就是废的。
