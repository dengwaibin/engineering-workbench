# -*- coding: utf-8 -*-
"""生成《模板章节规则装配表》template_chapter_rules.json。

体系：
  1) sharedChapterRules：可复用的共用章节规则（按章节类型沉淀，40+33 个模板/类别共用）
  2) templates：每个模板（S01~S14、FA01~FA26）与每个 C/D 类别各一套规则集
     规则集 = 按模板真实顺序装配的章节规则；每章 = 共用章节规则 + 该模板专属说明/小节/图表

数据来源：
  - 模板 DOCX：Word 大纲级别(outlineLvl) + 标题编号 + 说明/标注/表名/图名样式实时解析
  - template_index.json / cd_category_compile_rule.json / chapter_compile_rule.json
"""
import io, json, os, re, datetime
import docx
from docx.oxml.ns import qn

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'template_chapter_rules.json')


def load(name):
    with io.open(os.path.join(BASE, name), encoding='utf-8') as f:
        return json.load(f)


CN_NUM = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10,
          '十一': 11, '十二': 12, '十三': 13, '十四': 14, '十五': 15, '十六': 16, '十七': 17, '十八': 18,
          '十九': 19, '二十': 20}


def cn_to_int(s):
    s = s.strip()
    if s.isdigit():
        return int(s)
    if s in CN_NUM:
        return CN_NUM[s]
    if s.startswith('二十'):
        return 20 + CN_NUM.get(s[2:], 0)
    if s.startswith('十'):
        return 10 + CN_NUM.get(s[1:], 0)
    return None


# ============================ 共用章节规则库 ============================
COMMON_HONESTY = '图纸/合同/地勘有值写实测值并注出处；未定参数写“待项目提供”，不编造；模板说明逐条响应。'

SHARED_RULES = {
    'basis': {
        'name': '编制依据',
        'requirement': '按模板列全编制依据：国家行政文件、行业规范/标准图集、设计文件、施工合同、招投标文件、企业管理制度及企业技术标准；规范写全“名称+编号+现行年号”，合同写全称与编号，图纸写版次/出图日期；与正文引用标准一致，无内容项写“不涉及”。',
        'basis': '模板本章及局模板说明；现行国家、行业、地方标准与企业标准。',
        'selfcheck': '依据覆盖全专业、全周期；规范名称与编号一一对应且为现行有效版；合同、图纸、地勘、招投标文件版本清晰；正文引用均能回溯到本章。',
        'redline': '严禁引用过期作废规范；严禁规范名称与编号不对应；不得遗漏合同、设计文件、地勘报告及地方文件。',
        'tables': '编制依据一览表（按模板表号与列头）',
        'steps': '收集合同/图纸/地勘/规范/企业文件 → 逐项核对现行版本与编号 → 按模板分类表列填实并标注“不涉及”项。',
    },
    'overview': {
        'name': '工程概况',
        'requirement': '按模板小节顺序写清工程建设概况、本专业工程概况和特点、设计概况、周边环境与施工条件、参建各方责任主体单位；量化规模、深度/高度/面积/工程量等关键参数，数据与图纸、合同、地勘一致；文字总述→部位分述→细部参数，配概况表与必要平立剖面图。',
        'basis': '模板本章小节结构；经审查合格的施工图、地勘报告、施工合同及现场踏勘。',
        'selfcheck': '模板要求的概况小节齐全；关键参数逐项量化、能标出图纸/地勘出处；参建单位名称与合同一致；概况表字段填实；与后续施工方法章参数一致。',
        'redline': '不得照搬施工组织设计总体概况而不写本方案范围；危大/超一定规模参数必须逐项量化并给出判定结论；不得编造未提供的数据。',
        'tables': '工程概况一览表、设计概况表、周边环境/施工条件表（按模板表号）',
        'steps': '读模板小节清单 → 从图纸/合同/地勘抽取参数 → 按“总述-分述-细部”成文并配表配图 → 标注未定项与图纸出处。',
    },
    'deployment': {
        'name': '施工部署/施工安排',
        'requirement': '写清项目管理组织及职责分工、项目管理目标（量化可考核）、施工区段/流水段划分、总体施工顺序与工艺流程、各项资源供应方式、施工重点难点分析及应对措施、新技术应用（如模板要求）；目标与资源数据同施工进度计划和资源配置计划保持一致。',
        'basis': '模板本章小节；项目管理策划、施工总进度计划、施工组织设计及公司管理制度。',
        'selfcheck': '模板要求的“组织-目标-流水段-流程-资源-重难点-新技术”各项齐全；目标值可量化考核；组织结构与人员配备章节同源；区段划分与进度计划/平面布置一致。',
        'redline': '目标不得写空泛口号；人员/机械台数不得出现两套数据；重难点不得抄通用规范条文；区段划分不得与进度计划矛盾。',
        'tables': '项目管理目标表、资源供应安排表、施工流水段划分图/总体施工流程图、重难点分析及应对措施表、新技术应用表（按模板）',
        'steps': '明确项目管理组织与目标 → 划分流水段并定施工总流程 → 配置资源供应方式 → 列重难点与对策 → 按模板补充新技术/维护拆改等专节。',
    },
    'schedule': {
        'name': '施工进度计划',
        'requirement': '说明开工日期、完工日期、总工期及唯一进度基准；按模板给出施工进度计划表/横道图/网络图，列主要工序、流水段、持续时间与开始完成时间；工序顺序与施工部署章总体流程一致；工期节点与资源进场时间一致。',
        'basis': '模板本章；施工总进度计划、合同工期、项目进度基准文件。',
        'selfcheck': '开竣工日期与总工期有唯一基准；进度表/横道图工序与施工流程同序；关键节点、里程碑列全；开工/完工/节点日期在各章一致。',
        'redline': '不得自造开竣工日期；不得出现两套进度；工序顺序不得与施工部署/工艺章矛盾；不得把总体进度计划直接当本方案进度计划。',
        'tables': '施工进度计划表、施工进度横道图/网络图、主要工期节点表（按模板表号）',
        'steps': '确认进度基准 → 列工序与流水段 → 编计划表/横道图 → 校核关键节点及资源进场时间 → 与前后章对齐。',
    },
    'construction_plan': {
        'name': '施工计划（不含进度/资源细分时按模板展开）',
        'requirement': '按模板本章小节逐项编制：施工流水段划分及总体施工流程（总体安排、流水段、总流程）、施工进度计划、施工准备计划（技术准备/现场准备）、材料与设备计划、劳动力计划、工程施工重点难点及应对措施、新技术应用要求等；各计划表数据相互一致并与施工方法章衔接。',
        'basis': '模板本章小节；施工进度计划、资源配置策划、施工图及现场条件。',
        'selfcheck': '模板本章小节齐全无漏项；各表名称、列头、单位、数量与进度基准一致；技术准备/现场准备/材料设备/劳动力与施工方法需求匹配；重点难点有针对性。',
        'redline': '不得漏掉模板要求的计划小节；不得用空表或“按实调整”代替数据；未定数量写“待项目提供”；各表数量不得互相矛盾。',
        'tables': '施工进度计划表、施工准备计划表、材料/设备/周转材料/机具/计量设备配置表、劳动力配置计划表、重难点分析及应对措施表、新技术应用表（按模板）',
        'steps': '按模板小节拆解施工计划 → 先定流水段与进度 → 再编准备计划与资源计划 → 补重难点与新技术 → 逐表校核数量与时间。',
    },
    'preparation': {
        'name': '施工准备与资源配置计划',
        'requirement': '按模板写清施工准备（技术准备、现场准备、试验/测量准备等）与资源配置计划（劳动力、原材料、周转材料、施工机具、计量设备、试验检测设备等）；列清规格、型号、数量、进场时间、用途/持有人，关键岗位与特种作业人员注明持证上岗；资源投入与施工进度、施工方法一致。',
        'basis': '模板本章；施工图、施工进度计划、施工组织设计资源配置及公司管理制度。',
        'selfcheck': '技术/现场准备逐项可执行；各资源配置表字段齐全、数量与进度匹配；检测/计量设备注精度与检定状态；劳动力与特种作业持证要求明确。',
        'redline': '不得漏项或以“按需配置”代替数量；不得编造人员姓名/证号/设备数量；资源配置不得与施工进度、计算书参数矛盾。',
        'tables': '施工准备计划表、劳动力计划表、材料/周转材料计划表、施工机械设备配置表、计量/试验检测设备表（按模板）',
        'steps': '梳理施工准备事项 → 测算资源需求 → 按模板表格填规格数量进场时间 → 核对进度计划与施工方法章。',
    },
    'method': {
        'name': '施工方法及工艺要求',
        'requirement': '按模板小节写清技术参数、施工工艺流程、施工方法及操作要求、检查要求；专业分项/部位逐项展开，参数来自图纸/设计文件并注出处；工艺流程与施工部署总流程一致，重要工序配工艺流程图/工况图；操作要求可交底执行，写明检查项目、频次与合格标准。',
        'basis': '模板本章小节；经审查合格的施工图、设计说明、专项方案及现行施工规范。',
        'selfcheck': '模板要求的“参数-流程-方法-操作-检查”齐全；技术参数有图纸出处且与计算书一致；工艺流程与施工计划同序；分项/部位全覆盖；检查要求可量化执行。',
        'redline': '不得空泛抄规范代替项目做法；不得缺技术参数或参数无出处；不得出现与施工计划/计算书不一致的第二套工艺参数；严禁使用禁止或淘汰工艺。',
        'tables': '技术参数表、施工工艺流程图、施工方法/操作要求表、检查要求表（按模板）',
        'steps': '按模板分项拆工艺 → 抽图纸技术参数 → 编施工工艺流程图 → 写施工方法与操作要点 → 列检查项目与合格标准 → 与计算书/验收章对参。',
    },
    'guarantee': {
        'name': '施工保证措施与各项管理计划',
        'requirement': '按模板章节/小节编制组织保证措施、技术保证措施、安全/质量/进度/文明施工/环保/绿色/季节性/成品保护/监测监控等各项管理计划；每项写目标、组织机构与职责、管理制度、具体保证措施和检查频次；措施与本方案风险、施工方法、验收要求一致。',
        'basis': '模板本章小节；公司质量/安全/环境管理制度、本项目风险辨识及施工组织设计。',
        'selfcheck': '模板列出的各项保证措施/管理计划齐全；每项有目标、组织职责、制度与可执行措施；风险清单与应急预案对应；措施与验收/监测要求闭合。',
        'redline': '不得只写口号不写措施；不得漏项；同一风险不得只在保证措施提而不在应急章响应；监测监控措施不得缺预警值/停工条件。',
        'tables': '保证措施清单、监测监控措施表、检查频次与责任人表（按模板）',
        'steps': '按模板逐项列保证措施 → 对每项补组织/制度/技术措施 → 与风险及应急章对应 → 明确检查频次与责任人。',
    },
    'personnel': {
        'name': '施工管理及作业人员配备和分工',
        'requirement': '按模板列清项目施工管理人员、专职安全生产管理人员、特种作业人员、其他作业人员配备与分工；写明姓名、岗位/工种、资格证/安全考核证及有效期、职责分工；人员数量与劳动力计划一致，专职安全员与特种作业人员满足规定。',
        'basis': '模板本章；项目组织机构、劳动力配置计划、人员资格证书及安全管理规定。',
        'selfcheck': '四类人员配备齐全；管理人员与项目管理组织同源；专职安全员持证并满足人数要求；特种作业人员证件/工种/有效期与岗位一致；人员数量与劳动力计划一致。',
        'redline': '不得编造姓名、证书编号或有效期；证件缺失/过期不得写“已具备”；专职安全员不得以其他管理人员充数；人员数量不得与劳动力计划矛盾。',
        'tables': '施工管理人员配备及分工表、专职安全管理人员配备表、特种作业人员配备表、其他作业人员配备表（按模板）',
        'steps': '按模板四类人员建表 → 对接项目组织与劳动力计划 → 逐人核验证件并标注有效期 → 列职责分工 → 缺证/缺人列信息缺口。',
    },
    'acceptance': {
        'name': '验收要求',
        'requirement': '按模板写清验收标准、验收程序、验收内容及验收人员；验收标准列全标准名称/编号/条款号并核现行版，验收内容分解到施工条件验收、工序/隐蔽验收、检验批/分项验收及成品验收，给出量化指标与检验方法；验收人员明确参建各方及签字要求。',
        'basis': '模板本章；施工图、设计文件、现行施工质量验收规范及危大工程验收规定。',
        'selfcheck': '模板验收小节齐全；验收标准带标准号/条款号且现行有效；验收程序闭合（自检→专检→监理/建设验收）；验收内容量化可检；验收人员与参建单位对应。',
        'redline': '不得用“符合规范”代替具体验收标准；不得缺验收程序或验收人员；未验收/验收不合格不得进入下道工序；不得编造检测数据。',
        'tables': '施工质量验收标准表、验收程序及人员表、验收内容/检验批划分表（按模板）',
        'steps': '列验收标准及条款 → 明确验收程序与组织 → 按工序列验收内容与量化指标 → 列验收人员并留签字栏 → 与施工方法/监测章闭合。',
    },
    'emergency': {
        'name': '应急处置措施/应急预案',
        'requirement': '按模板编制应急组织与职责、事故风险分析、应急事件及处置措施、应急响应/救援程序、应急物资准备、演练与响应结束；风险分析对应本工程具体部位和危险源，应急物资明确种类/数量/存放地点/保管人，应急联系方式与救援医院信息真实可查。',
        'basis': '模板本章；项目风险辨识与分级、施工组织设计应急预案、属地应急资源及公司应急管理制度。',
        'selfcheck': '模板应急小节齐全；应急组织与职责清晰；事故风险与本工程实际对应；处置流程闭合（报警→响应→救援→警戒→医疗→终止）；应急物资与联系方式完整；与施工保证措施风险清单一致。',
        'redline': '不得套用与本工程无关的通用风险；不得编造急救电话/医院/人员信息；不得漏应急物资或演练要求；风险清单不得与保证措施章矛盾。',
        'tables': '应急组织机构及职责表、应急物资准备表、应急联系方式及救援线路表（按模板）',
        'steps': '列本工程风险与事故类型 → 建应急组织机构与职责 → 编分类型处置措施与响应流程 → 落实应急物资及外部救援信息 → 编演练与恢复要求。',
    },
    'calc': {
        'name': '计算书及相关图纸',
        'requirement': '按模板编制计算书（计算内容、计算依据、参数取值、荷载工况、计算模型、控制指标、计算过程、结论）及相关施工图纸清单（平面布置图、剖面图、节点详图、工况图等）；计算参数与施工方法章技术参数一致并注图纸出处，验算结论明确对象、限值、富余系数及判定结果。',
        'basis': '模板本章；施工图、岩土/结构设计文件、现行设计及施工验算规范与计算软件。',
        'selfcheck': '模板要求的计算书与图纸目录齐全；计算依据为现行规范并带条号；参数/工况/模型与施工方法一致；每项验算有控制指标、过程和明确结论；图纸清单、图号、图名齐全。',
        'redline': '危大/超危大方案不得缺计算书；不得用“待复核”无硬闸替代；不得编造计算参数或结论；计算不通过不得出“满足要求”。',
        'tables': '施工设计计算书、相关施工图纸清单及附图（按模板）',
        'steps': '列计算依据与工况 → 取图纸/地质参数并对齐技术参数 → 建计算模型逐项验算 → 给出结论与限值 → 编制相关图纸目录并附必要构造图。',
    },
    'design': {
        'name': '深化设计',
        'requirement': '按模板编制深化设计内容：深化设计组织与职责、进度计划、深化设计流程、节点大样/构造做法、构件分段与复杂节点设计、深化设计图纸管理；深化成果需满足现场施工与验收要求，与施工方法章采用的做法一致。',
        'basis': '模板本章；经审查合格的施工图、设计交底、设计变更及专业深化设计规范。',
        'selfcheck': '模板要求的深化设计小节齐全；深化设计流程与职责清晰；节点大样覆盖模板列出的构造部位；深化图经设计确认；深化做法与施工方法章一致。',
        'redline': '不得擅自变更设计；深化图未经设计确认不得用于施工；不得漏模板列出的节点大样类型；不得出现前后两套构造做法。',
        'tables': '深化设计计划表、深化设计图纸清单/节点大样（按模板）',
        'steps': '明确深化组织与流程 → 梳理需深化部位 → 出节点大样与深化图 → 走设计确认 → 与施工方法章做法对齐。',
    },
    'layout': {
        'name': '施工平面布置',
        'requirement': '按模板说明施工平面布置原则、临时道路/堆场/加工区/临水临电/排水/围挡等布置，明确与周边环境、既有建（构）筑物及地下管线的关系，并附施工平面布置图；平面布置满足进度与工艺要求，分阶段布置时应说明转换关系。',
        'basis': '模板本章；总平面图、现场踏勘、施工总平面布置图及临水临电方案。',
        'selfcheck': '平面布置内容齐全并附平面布置图；临设布置与施工流程、进度匹配；消防、排水、道路、安全距离满足要求；周边管线/道路保护措施明确。',
        'redline': '不得只写原则不附平面图；平面布置不得与施工流程/场地条件冲突；不得遗漏周边管线及消防/排水要求。',
        'tables': '施工平面布置图、临时设施一览表（按模板）',
        'steps': '读总平面与现场条件 → 确定临时道路/堆场/临设 → 绘制平面布置图 → 校核安全距离与消防排水 → 说明分阶段转换。',
    },
    'risk': {
        'name': '风险辨识与分级',
        'requirement': '按模板开展风险辨识与分级：列风险因素/危险源、发生部位、可能事故类型、风险等级及相应管控措施；明确危大工程分级预警与响应要求，风险等级判定有依据，与施工保证措施、应急预案风险清单一致。',
        'basis': '模板本章；住建部令第37号、建办质〔2018〕31号、项目安全风险分级管控制度。',
        'selfcheck': '风险清单覆盖本方案全部作业活动与部位；风险等级有判据；每项风险有对应管控措施和责任人；与应急预案风险清单一致。',
        'redline': '不得漏重大/较大风险；不得只列风险不给分级与管控措施；不得把危大工程降级处理；风险等级不得前后矛盾。',
        'tables': '风险辨识与分级表、危大工程分级预警响应表（按模板）',
        'steps': '按工序/部位分解作业活动 → 识别危险源与事故类型 → 按制度定级 → 逐项给管控措施 → 与保证措施/应急预案对齐。',
    },
    'progress_mgmt': {
        'name': '进度管理计划',
        'requirement': '按模板编制进度管理目标与控制点、进度管理组织机构及职责分工、进度管理措施；明确进度检查、纠偏和考核机制，管理措施与施工进度计划、工料机配置一致。',
        'basis': '模板本章；施工总进度计划、合同工期及项目进度管理制度。',
        'selfcheck': '进度控制点/里程碑清晰；组织职责到位；措施覆盖组织、技术、经济、合同等措施；与进度计划同一基准。',
        'redline': '不得与施工进度计划出现两套节点；不得只写“加强管理”无具体措施；不得漏进度控制点。',
        'tables': '进度控制点计划表、进度管理职责分工表（按模板）',
        'steps': '列控制点与里程碑 → 明组织职责 → 编预控/过程检查/纠偏措施 → 与进度计划对节点。',
    },
    'quality': {
        'name': '质量管理计划',
        'requirement': '按模板编制质量目标及分解、质量管理组织机构与职责分工、关键过程和特殊过程控制、质量控制点、质量管理制度、质量保证措施（及成品保护措施如模板要求）；质量目标量化，控制点覆盖本方案关键工序。',
        'basis': '模板本章；公司质量管理体系、施工图及现行质量验收规范。',
        'selfcheck': '模板要求小节齐全；质量目标可量化；组织机构与人员章一致；关键/特殊过程识别与施工方法一致；控制点有标准、检验方法和责任人。',
        'redline': '不得只写口号不写控制指标；不得漏关键过程/特殊过程；不得与验收标准矛盾；不得编造检测数据。',
        'tables': '质量目标分解表、质量管理职责分工表、质量控制点表（按模板）',
        'steps': '定质量目标并分解 → 建质量组织与职责 → 识别关键/特殊过程 → 设质量控制点与检验方法 → 列质量保证措施。',
    },
    'safety': {
        'name': '安全文明与职业健康管理计划',
        'requirement': '按模板编制安全文明与职业健康管理目标、组织机构及职责分工、重大危险源/危险源辨识、资源配置、安全生产管理制度、安全文明与职业健康保证措施（含消防、临电、机械、高坠等专项措施）；措施针对本工程危险源并明确检查频次与责任人。',
        'basis': '模板本章；公司职业健康安全与环境管理体系、项目危险源清单及安全管理制度。',
        'selfcheck': '模板要求小节齐全；危险源与施工方法/应急预案风险一致；安全措施覆盖各主要作业；目标量化、职责到人、制度与检查频次齐全。',
        'redline': '不得漏重大危险源；不得以通用口号替代针对性措施；不得漏消防/临电/机械设备等专项措施；不得与应急风险清单矛盾。',
        'tables': '安全文明与职业健康管理目标表、危险源辨识清单、安全职责分工表（按模板）',
        'steps': '定安全文明与职业健康目标 → 建组织职责 → 辨识危险源 → 编制度与专项保证措施 → 明检查频次与责任人。',
    },
    'cost': {
        'name': '成本管理计划',
        'requirement': '按模板编制成本管理目标、成本管理组织机构与职责分工、成本管理制度、成本预测与计划、成本控制措施、成本核算与分析考核；目标可量化，措施覆盖人、材、机、周转料及管理费，与进度、资源配置和合同管理衔接。',
        'basis': '模板本章；施工合同、项目目标成本责任书、公司成本管理制度及施工图预算。',
        'selfcheck': '模板要求小节齐全；成本目标可量化并分解到责任部门/人；预控、过程控制、核算分析、考核闭环；与资源计划和合同管理衔接。',
        'redline': '不得漏成本目标或控制指标；不得编造成本数据；不得写“加强成本管理”无具体措施；不得泄露合同报价等敏感商务信息。',
        'tables': '成本管理目标分解表、成本控制措施及责任分工表（按模板）',
        'steps': '定成本目标并分解 → 建组织职责与制度 → 编预控与过程控制措施 → 定核算分析与考核机制。',
    },
    'green': {
        'name': '绿色施工管理计划',
        'requirement': '按模板编制绿色施工/资源利用管理目标、管理机构和职责分工、管理制度、资源节约与利用计划及保证措施、环境管理目标、重大环境因素辨识、环境保护资源配置计划、环境管理制度与施工环境保证措施。',
        'basis': '模板本章；公司绿色施工与环保管理制度、属地环保要求及施工组织设计。',
        'selfcheck': '模板要求的资源利用与环境管理小节齐全；目标可量化（五节一环保指标）；职责与制度到位；重大环境因素有辨识与对应措施；与文明施工措施一致。',
        'redline': '不得漏重大环境因素；不得只写口号无指标；不得与文明施工/环保措施矛盾；不得编造环保监测数据。',
        'tables': '资源利用目标及措施表、重大环境因素清单、环境保护资源配置表（按模板）',
        'steps': '定绿色施工与资源利用目标 → 建组织制度 → 识别重大环境因素 → 编资源节约与环保措施 → 明确检查与考核。',
    },
    'contract': {
        'name': '合同管理计划',
        'requirement': '按模板编制合同管理目标、合同管理组织机构与职责、合同评审与交底、总包/分包合同风险识别与应对、合同履约与变更索赔管理、合同归档等；合同风险分析结合本项目合同条款并给出应对措施。',
        'basis': '模板本章；施工总承包合同、分包合同、招投标文件及公司合同管理制度。',
        'selfcheck': '模板要求小节齐全；合同风险识别覆盖主要条款；职责与流程清晰；合同交底与归档要求明确。',
        'redline': '不得泄露合同报价等敏感商务信息；不得编造合同条款；不得漏合同风险应对措施。',
        'tables': '合同风险分析及应对措施表、合同管理职责分工表（按模板）',
        'steps': '读合同关键条款 → 识别履约风险 → 定管理组织与职责 → 编评审/交底/变更/归档流程 → 风险逐项配对策。',
    },
    'tech': {
        'name': '科技创新及新技术应用推广管理计划',
        'requirement': '按模板编制科技管理目标、科技管理体系、自主“四新技术”研发计划、新技术推广应用计划、智能装备推广应用计划；列明新技术名称、应用部位、应用要点、责任人、应用时间及预期成效，与本工程实际需求匹配。',
        'basis': '模板本章；建筑业10项新技术、公司科技管理制度及项目策划。',
        'selfcheck': '模板要求小节齐全；新技术应用部位明确、要点可执行、责任到人；与施工方法章采用工艺一致；无应用项写“不涉及”。',
        'redline': '不得为凑新技术列与本工程无关内容；不得漏应用部位/责任人；不得虚假宣称已应用未确定技术。',
        'tables': '新技术应用推广计划表、科技研发计划表（按模板）',
        'steps': '对照模板小节 → 结合工程难点选技术 → 明确应用部位/要点/责任人/时间 → 列推广与总结要求。',
    },
    'bim': {
        'name': 'BIM技术推广应用计划',
        'requirement': '按模板编制BIM应用目标、组织机构与职责、软硬件配置、BIM应用点（深化设计、施工模拟、管线综合、进度/质量/安全管理等）、实施计划与成果交付要求；BIM应用与施工方法、深化设计及进度计划衔接。',
        'basis': '模板本章；项目BIM策划、施工图及公司BIM实施标准。',
        'selfcheck': '模板要求小节齐全；BIM应用点与本工程重点难点对应；组织职责、软硬件、进度及成果要求明确；与深化设计成果衔接。',
        'redline': '不得只列软件不写应用点；不得脱离工程实际套用BIM成果；不得漏成果交付与审核要求。',
        'tables': 'BIM应用点计划表、BIM组织及软硬件配置表（按模板）',
        'steps': '定BIM目标 → 建组织与软硬件 → 选应用点 → 排实施计划 → 明成果交付与审核。',
    },
    'test': {
        'name': '试验、检测、监测管理计划',
        'requirement': '按模板编制试验检测监测管理目标、组织机构与职责、工程试验/检测计划、监测监控计划、检测设备配置、不合格品处置及资料管理；明确检测项目、频次、依据标准、代表批量、取样送检与监测预警要求。',
        'basis': '模板本章；现行检测/验收规范、设计文件及监测方案。',
        'selfcheck': '模板要求小节齐全；检测项目/频次/代表批量/依据标准齐全；监测项目、测点、频次、预警值明确；设备在检定有效期内；与验收章、保证措施章闭合。',
        'redline': '不得漏见证取样送检或监测项目；不得编造检测/监测数据；不得缺预警值和处置措施；检测依据不得过期。',
        'tables': '试验检测计划表、监测监控计划表、检测设备配置表（按模板）',
        'steps': '按工序列检测项目与依据 → 定频次/批量/取样要求 → 编监测方案与预警值 → 配置设备与人员 → 明不合格处置与资料闭合。',
    },
    'monitor': {
        'name': '监测监控措施',
        'requirement': '按模板编制监测监控目的、监测项目、测点布置、监测方法/设备、监测频次、预警值/报警值、数据处理与信息反馈、超预警处置及停工条件；监测数据真实、可追溯，监测成果及时反馈施工与监理。',
        'basis': '模板本章；设计文件、现行监测规范及经审批的监测方案。',
        'selfcheck': '监测项目覆盖模板及设计要求的全部对象；测点布置与基坑/周边环境对应；频次、预警值、报警值明确；有超限处置与停工条件；责任人和信息报送流程清晰。',
        'redline': '不得缺监测项目或预警值；不得编造监测数据；不得只列监测不写处置；超预警未停工的硬闸不得删除。',
        'tables': '监测项目及预警值表、测点布置图、监测频次表（按模板）',
        'steps': '定监测对象与项目 → 布测点 → 定方法/设备/频次 → 设预警值与报警流程 → 明超限处置及停工条件。',
    },
    'archive': {
        'name': '工程档案管理计划',
        'requirement': '按模板编制工程档案管理体系、管理职责、档案收集范围与分类、编制与移交流程、档案质量控制及归档时间要求；档案与工程进度同步形成，竣工资料完整可追溯。',
        'basis': '模板本章；工程档案管理规定、公司档案管理制度及合同要求。',
        'selfcheck': '模板要求小节齐全；档案分类、收集范围、责任人和时间节点明确；与过程验收资料同步；移交程序清晰。',
        'redline': '不得漏模板要求的档案门类；不得事后补造档案；不得编造签字/日期。',
        'tables': '工程档案分类及归档计划表（按模板）',
        'steps': '明档案管理组织与职责 → 列收集范围与分类 → 定形成/整理/移交节点 → 设质量检查与移交程序。',
    },
    'info': {
        'name': '信息化施工管理计划',
        'requirement': '按模板编制信息化施工管理目标、组织机构与职责、实施计划、管理制度及信息化/网络安全应急管理（如模板要求）；明确软硬件配置、数据管理、系统应用及信息安全保障措施。',
        'basis': '模板本章；公司信息化管理制度、项目信息化策划及网络安全要求。',
        'selfcheck': '模板要求小节齐全；信息化应用与项目管理需求匹配；组织职责、实施计划、制度齐全；网络安全应急措施明确。',
        'redline': '不得只列系统不写应用；不得漏数据安全与应急；不得编造系统配置。',
        'tables': '信息化实施计划表、信息设备配置表（按模板）',
        'steps': '定信息化目标 → 建组织职责 → 列软硬件与应用计划 → 编管理制度与网络安全应急措施。',
    },
    'general': {
        'name': '总承包管理计划',
        'requirement': '按模板编制总承包管理原则、管理组织与职责、对业主/设计/监理的配合措施、对专业分包及独立承包商的管理、总包服务与协调、考核与奖惩等；措施具体可执行，界面清晰。',
        'basis': '模板本章；施工总承包合同、分包合同及公司总承包管理制度。',
        'selfcheck': '模板要求小节齐全；与业主/设计/监理/分包配合措施具体；总包管理流程与职责明确；与进度/质量/安全章衔接。',
        'redline': '不得漏对分包管理或配合措施；不得与合同约定冲突；不得写空泛服务承诺。',
        'tables': '总承包管理职责分工表、分包管理计划表（按模板）',
        'steps': '定总包管理原则与组织 → 列各方配合措施 → 编分包管理流程 → 明协调考核机制。',
    },
    'finished': {
        'name': '成品保护计划',
        'requirement': '按模板编制成品保护管理目标、组织机构和职责分工、管理制度、成品和设备保护措施（含保护对象、成品伤害、保护方法、保护时间、保护要点）；措施覆盖本方案施工过程及已完工程/周边设施。',
        'basis': '模板本章；施工组织设计、施工顺序及成品保护管理制度。',
        'selfcheck': '模板要求小节齐全；成品保护对象与施工工序对应；保护方法/时间/要点/责任人明确；与施工方法、交叉作业安排衔接。',
        'redline': '不得只写“加强保护”无具体方法；不得漏已完工程与周边设施；不得与施工顺序矛盾。',
        'tables': '成品保护措施表、成品保护职责分工表（按模板）',
        'steps': '识别保护对象与伤害来源 → 定保护方法与时间 → 落责任人 → 纳交接与巡查。',
    },
    'fire': {
        'name': '消防管理计划',
        'requirement': '按模板编制消防管理目标、消防组织机构与职责、消防管理制度、消防设施与器材配置、动火作业管理、消防检查与应急响应；配置与施工平面布置及临时消防方案一致。',
        'basis': '模板本章；消防法律法规、施工组织设计及临时消防方案。',
        'selfcheck': '模板要求小节齐全；消防设施器材配置满足要求；动火审批、检查、应急响应流程清晰；责任到人。',
        'redline': '不得漏动火管理或消防器材配置；不得堵塞消防通道；不得编造消防验收资料。',
        'tables': '消防器材配置表、动火作业审批表（按模板）',
        'steps': '定消防目标与组织 → 配消防设施器材 → 编动火/检查制度 → 明应急响应流程。',
    },
    'seasonal': {
        'name': '季节性施工保证措施',
        'requirement': '按模板及项目工期覆盖雨季、夏季高温、冬季、台风等季节性施工保证措施；明确季节性风险、技术措施、物资准备、检查与应急要求；与进度计划及施工方法适应。',
        'basis': '模板本章；项目所在地气象条件、施工进度计划及季节性施工规范。',
        'selfcheck': '覆盖项目施工期间可能遇到的季节；每类季节有针对性技术与管理措施；物资准备与应急要求明确；与进度计划工期对应。',
        'redline': '不得照抄全部季节而无可执行措施；不得遗漏项目工期覆盖的季节；不得与施工方法/安全措施矛盾。',
        'tables': '季节性施工措施及物资准备表（按模板）',
        'steps': '按项目工期识别影响季节 → 编雨季/高温/冬季/台风措施 → 列物资与检查 → 与进度计划对应。',
    },
    'maintenance': {
        'name': '维护及拆改',
        'requirement': '按模板编制维护及拆改要求：明确维护内容与周期、巡查与保养制度、拆改条件与审批流程、拆改施工方法及安全措施、成品保护与恢复要求；涉及停水停电/停送电等须履行审批与检测。',
        'basis': '模板本章；设计文件、相关专项方案及公司维护管理制度。',
        'selfcheck': '模板要求内容齐全；维护周期、责任人和记录明确；拆改有审批与安全技术措施；与施工方法及应急措施衔接。',
        'redline': '不得擅自拆改；拆改不得缺审批与安全交底；不得漏停送电/停水检测要求。',
        'tables': '维护保养计划表、拆改审批表（按模板）',
        'steps': '列维护范围与周期 → 定巡查责任人 → 明拆改条件/审批/方法 → 落实安全与恢复要求。',
    },
    'other': {
        'name': '其他管理计划（按模板要求）',
        'requirement': '按模板本章小节逐项编制，写明目标、组织机构与职责、管理制度、实施计划及保证措施；内容与项目实际及其他章节数据一致，无内容小节写“不涉及”并说明理由。',
        'basis': '模板本章小节及项目相关管理制度。',
        'selfcheck': '模板本章小节逐项响应；目标/组织/制度/措施齐全；与相关章节数据一致；不涉及项有说明。',
        'redline': '不得删减模板章节或留空壳；不得编造未定数据；不得与其他章节矛盾。',
        'tables': '按模板本章表格逐项建立',
        'steps': '拆解模板小节 → 逐项落实目标、组织、制度与措施 → 与相关章节对参。',
    },
}

# 标题 -> 共用章节规则匹配（按顺序优先）
MATCHERS = [
    (r'编制依据', 'basis'),
    (r'^(工程概况|.*工程概况.*|.*概况$|工程.*布置情况|.*工程设计概况)$', 'overview'),
    (r'^(施工组织设计|总体施工部署|施工部署|施工安排)$', 'deployment'),
    (r'风险辨识', 'risk'),
    (r'深化设计', 'design'),
    (r'监测监控', 'monitor'),
    (r'试验、检测、监测|试验、检测|检测、监测', 'test'),
    (r'施工管理及作业人员|人员配备|作业人员配备', 'personnel'),
    (r'验收要求|工程验收|验收$', 'acceptance'),
    (r'应急处置|应急预案|应急管理计划', 'emergency'),
    (r'计算书|用水计算|用电计算|计算负荷|技术书|相关.*图纸|附图$', 'calc'),
    (r'施工准备与资源配置|施工准备$|总体施工准备|资源配置计划|各项资源安排|施工准备与主要资源配置', 'preparation'),
    (r'施工总进度计划|施工进度计划|进度计划$', 'schedule'),
    (r'^施工计划$', 'construction_plan'),
    (r'主要施工方案|主要施工方法|施工方法及工艺|施工工艺技术|施工工艺参数', 'method'),
    (r'施工保证措施|各项保证措施|保证措施|管理计划及保证措施|各项管理计划', 'guarantee'),
    (r'进度管理计划', 'progress_mgmt'),
    (r'质量管理计划|质量管理$', 'quality'),
    (r'成本管理计划|成本管理$', 'cost'),
    (r'安全文明与职业健康|职业健康安全|安全文明施工|安全管理计划', 'safety'),
    (r'绿色施工|环境管理计划', 'green'),
    (r'合同管理', 'contract'),
    (r'科技创新|新技术应用推广|新技术应用要求|新技术应用$', 'tech'),
    (r'BIM', 'bim'),
    (r'档案管理', 'archive'),
    (r'信息化|网络安全', 'info'),
    (r'总承包管理', 'general'),
    (r'成品保护|成品和设备保护', 'finished'),
    (r'消防管理', 'fire'),
    (r'季节性施工|季节施工', 'seasonal'),
    (r'维护及拆改', 'maintenance'),
    (r'施工平面布置|施工现场平面布置|施工总平面布置', 'layout'),
    (r'^附件', 'other'),
    (r'其他管理计划', 'other'),
]


def shared_for(title):
    t = re.sub(r'[（(].*?[）)]', '', str(title or '')).strip()
    for pat, key in MATCHERS:
        if re.search(pat, t, re.I):
            return key
    return 'other'


# ============================ DOCX 大纲解析 ============================
def outline_level(p):
    pPr = p._p.pPr
    if pPr is not None:
        o = pPr.find(qn('w:outlineLvl'))
        if o is not None:
            try:
                return int(o.get(qn('w:val')))
            except Exception:
                pass
    st = p.style
    seen = set()
    while st is not None and st.style_id not in seen:
        seen.add(st.style_id)
        sPr = st.element.pPr
        if sPr is not None:
            o = sPr.find(qn('w:outlineLvl'))
            if o is not None:
                try:
                    return int(o.get(qn('w:val')))
                except Exception:
                    pass
        st = st.base_style
    return 9


BAD_STYLE = re.compile(r'说明|标注|备注|批注|正文|表名|图名|图片|图片名称|图名表名|表图名|图表头|表格标题|表名格式|表名|图名|表名、图名|表名图名|图表名', re.I)
NOTE_STYLE = re.compile(r'说明|标注|备注|批注', re.I)
CAPTION_STYLE = re.compile(r'表名|图名|图表|表图名|图片名称|图片及图表名|表名格式|表名|图名|表名图名', re.I)


def clean_title(t):
    t = re.sub(r'\s+', ' ', str(t or '')).strip()
    t = re.sub(r'[。；;]+$', '', t)
    # 去掉模板内编辑建议型括注（如“建议提前到…”“建议合并”）
    t = re.sub(r'[（(][^（）()]*(?:建议|合并|移到|删除|改为)[^（）()]*[）)]', '', t).strip()
    return t


def parse_heading_text(text):
    """返回 (level|None, num|None, title, raw_no)。"""
    t = re.sub(r'\s+', ' ', str(text or '')).strip()
    m = re.match(r'^第\s*([一二三四五六七八九十百0-9]+)\s*章[\s、\.]*(.+)$', t)
    if m:
        return 1, None, clean_title(m.group(2)), '第' + m.group(1) + '章'
    # “3 1施工流水段划分 / 10 1质量管理目标”这类两段数字被空格拆开的标题
    m = re.match(r'^(\d{1,2})\s+(\d{1,2})\s*([\u4e00-\u9fa5（(].*)$', t)
    if m and len(t) <= 70:
        num = m.group(1) + '.' + m.group(2)
        return num.count('.') + 1, num, clean_title(m.group(3)), num
    # 常规编号：3 施工计划 / 3.1施工流水段 / 4.1.1项目简介
    m = re.match(r'^(\d{1,2}(?:\.\d{1,2}){0,4})\s*[、\.．]?\s*([\u4e00-\u9fa5（(].*)$', t)
    if m and len(t) <= 70:
        num = m.group(1)
        title = clean_title(m.group(2))
        if title:
            return num.count('.') + 1, num, title, num
    return None, None, clean_title(t), ''


def is_heading_candidate(p, lvl, text):
    sn = p.style.name or ''
    if sn.lower().startswith('toc'):
        return False
    if not text:
        return False
    if lvl <= 3 and not BAD_STYLE.search(sn) and len(text) <= 80:
        return True
    # 少数模板的标题样式未设 outlineLvl，用“x.y 标题”补齐（防误收说明/正文）
    if re.match(r'^\d{1,2}\.\d{1,2}(?:\.\d{1,2})?\s*[\u4e00-\u9fa5（(]', text) and len(text) <= 52 and not BAD_STYLE.search(sn) and not re.search(r'[。；;]', text):
        return True
    return False


def extract_template(ti_entry, code):
    d = docx.Document(ti_entry['file'])
    paras = d.paragraphs
    headings = []
    for i, p in enumerate(paras):
        t = re.sub(r'\s+', ' ', (p.text or '').strip())
        if not t:
            continue
        lvl = outline_level(p)
        if not is_heading_candidate(p, lvl, t):
            continue
        p_level, num, title, raw_no = parse_heading_text(t)
        if not title:
            continue
        if p_level is None:
            level = min(max(lvl + 1, 1), 4)
        else:
            level = p_level
            # FA21 等全部套用 Heading1 的模板，按文字编号深度判断层级；其他若大纲更深也取编号深度
        # 防止把明显正文数字句当标题：标题一般不含句号/分号
        if len(title) > 60 or re.search(r'[。；;]', title):
            continue
        headings.append({'idx': i, 'level': level, 'num': num, 'raw_no': raw_no, 'title': title, 'style': p.style.name or ''})

    # 过滤出“正文标题”：第一个一级标题之前的目录/说明不算
    first_top = next((k for k, h in enumerate(headings) if h['level'] == 1), None)
    if first_top is None:
        headings = []
    else:
        headings = headings[first_top:]

    # 逐章建立树 + 计算规范编号
    counters = [0, 0, 0, 0, 0]
    last_level = 0
    chapters = []
    current = None
    seen_top = {}
    for h in headings:
        level = h['level']
        if level == 1:
            raw_key = h['raw_no'] or h['num'] or ''
            variant_of = None
            # 同一原始章号出现第二次 = 模板内并列备选版本（如房建/路桥）
            if raw_key and raw_key in seen_top:
                variant_of = seen_top[raw_key]
                no = str(chapters[variant_of - 1]['no']) if variant_of else str(len(chapters) + 1)
            else:
                counters[1] += 1
                counters[2] = counters[3] = counters[4] = 0
                no = str(counters[1]) if not h['title'].startswith('附件') else '附件'
                if h['title'].startswith('附件'):
                    counters[1] -= 1
                else:
                    seen_top[raw_key] = counters[1]
            ch = {
                'seq': len(chapters) + 1,
                'no': no,
                'name': h['title'],
                'rawNo': h['raw_no'] or h['num'] or '',
                'variant': bool(variant_of),
                'variantOf': str(variant_of) if variant_of else '',
                'defaultOn': not bool(variant_of),
                'startIdx': h['idx'],
                'headingStyle': h['style'],
                'subsections': [],
            }
            chapters.append(ch)
            current = ch
            last_level = 1
        elif current is not None:
            if level > last_level + 1:
                level = last_level + 1
            counters[level] += 1
            for k in range(level + 1, 5):
                counters[k] = 0
            # 章号与第一章序号统一；若遇到“附件”章，子节按附件编号
            ch_base = current['no']
            if ch_base == '附件':
                sub_no = '附件.' + '.'.join(str(counters[k]) for k in range(2, level + 1))
            else:
                sub_no = '.'.join([ch_base] + [str(counters[k]) for k in range(2, level + 1)])
            current['subsections'].append({
                'no': sub_no, 'name': h['title'], 'level': level,
                'rawNo': h['raw_no'] or h['num'] or '', 'idx': h['idx'], 'style': h['style'],
            })
            last_level = level

    # 逐章抽取说明/表名/图名/样式
    for ci, ch in enumerate(chapters):
        start = ch['startIdx']
        end = chapters[ci + 1]['startIdx'] if ci + 1 < len(chapters) else len(paras)
        notes, tables, figures = [], [], []
        body_styles = {}
        heading_styles = {ch['headingStyle']}
        for sub in ch['subsections']:
            heading_styles.add(sub['style'])
        sub_idxs = set(s['idx'] for s in ch['subsections'])
        for i in range(start + 1, min(end, len(paras))):
            p = paras[i]
            t = re.sub(r'\s+', ' ', (p.text or '').strip())
            if not t:
                continue
            sn = p.style.name or ''
            if i in sub_idxs:
                continue
            # 说明/标注类
            is_note = bool(NOTE_STYLE.search(sn)) and not CAPTION_STYLE.search(sn)
            if not is_note and t.startswith(('说明：', '说明:', '注：', '注:')):
                is_note = True
            if not is_note and (sn == 'Normal' or not sn):
                if re.match(r'^\d+[、\.．]\s*', t) and re.search(r'应|须|不得|避免|填写|注明|明确|包括|覆盖|注意|补充|提供|核对|依据|要求|按', t) and 8 <= len(t) <= 220:
                    is_note = True
            if is_note:
                nt = re.sub(r'^说明[：:]\s*', '', t).strip()
                nt = re.sub(r'^注[：:]\s*', '', nt).strip()
                if nt and len(nt) >= 4 and nt not in notes:
                    notes.append(nt[:300])
                continue
            # 表名/图名
            is_cap = bool(CAPTION_STYLE.search(sn)) or bool(re.match(r'^[表图]\s*\d', t))
            if is_cap:
                key = re.sub(r'\s+', ' ', t).strip()
                if re.match(r'^图', key):
                    if key not in figures:
                        figures.append(key[:160])
                elif re.match(r'^表', key):
                    if key not in tables:
                        tables.append(key[:160])
                continue
            # 正文字体样式统计
            if sn and not BAD_STYLE.search(sn):
                body_styles[sn] = body_styles.get(sn, 0) + 1

        # 把“局正文/模板方案正文”里以 1、2、3 开头的技术要点（例如工艺参数摘录）保留为模板说明补充
        if len(notes) < 3:
            for i in range(start + 1, min(end, len(paras))):
                p = paras[i]
                t = re.sub(r'\s+', ' ', (p.text or '').strip())
                sn = p.style.name or ''
                if i in sub_idxs or not t:
                    continue
                if re.search(r'正文|局正文', sn) and re.match(r'^\d+[、\.．]', t) and len(t) <= 260 and t not in notes:
                    notes.append(t)
                    if len(notes) >= 12:
                        break

        ch['templateNotes'] = notes[:24]
        ch['templateTables'] = tables[:24]
        ch['templateFigures'] = figures[:20]
        ch['bodyStyles'] = [k for k, _ in sorted(body_styles.items(), key=lambda kv: -kv[1])[:3]]
        ch['headingStyles'] = sorted(heading_styles)
        ch['sectionCount'] = len(ch['subsections'])

    return chapters


def build_ab_template(entry, shared_rules):
    code = entry['code']
    chapters_raw = extract_template(entry, code)
    chapters = []
    for ch in chapters_raw:
        shared_key = shared_for(ch['name'])
        shared = shared_rules[shared_key]
        notes = ch.get('templateNotes', [])
        tables = ch.get('templateTables', [])
        figs = ch.get('templateFigures', [])
        lines = []
        if shared.get('requirement'):
            lines.append(shared['requirement'])
        if notes:
            lines.append('【模板专属说明】' + '；'.join(notes))
        req = '\n'.join(lines)
        self_lines = [shared.get('selfcheck', '')]
        if ch['subsections']:
            names = [f"{s['no']} {s['name']}" for s in ch['subsections'][:12]]
            self_lines.append('本章小节齐全（%d项）：%s%s' % (len(ch['subsections']), '；'.join(names), '…' if len(ch['subsections']) > 12 else ''))
        tbl_txt = '、'.join([t for t in tables[:10]] + ([shared.get('tables', '')] if shared.get('tables') else []))
        # 去重
        tbl_parts = []
        for x in ([t for t in tables[:10]] + ([shared.get('tables')] if shared.get('tables') else [])):
            if x and x not in tbl_parts:
                tbl_parts.append(x)
        tbl_txt = '、'.join(tbl_parts)
        style_hints = []
        if ch.get('headingStyles'):
            style_hints.append('标题样式：' + ' / '.join(ch['headingStyles'][:3]))
        if ch.get('bodyStyles'):
            style_hints.append('正文样式：' + ' / '.join(ch['bodyStyles']))
        fmt = '；'.join([x for x in [shared.get('tables') and '' , '；'.join(style_hints)] if x])
        chapters.append({
            'id': '%s::c%s' % (code, ch['seq']),
            'ruleId': 'tpl:%s:%s' % (code, ch['no'] if ch['no'] != '附件' else 'appendix'),
            'seq': ch['seq'],
            'no': ch['no'],
            'name': ch['name'],
            'rawNo': ch['rawNo'],
            'variant': ch['variant'],
            'variantOf': ch['variantOf'],
            'defaultOn': ch['defaultOn'],
            'sharedRuleId': 'shared:' + shared_key,
            'sharedRuleName': shared['name'],
            'ruleMode': 'shared+template',
            'sharedRequirement': shared.get('requirement', ''),
            'templateNotes': notes,
            'requirement': req,
            'basis': '模板《%s》第%s章；%s' % (entry['name'], ch['no'], shared.get('basis', '')),
            'format': fmt or shared.get('format', ''),
            'selfcheck': '；'.join([x for x in self_lines if x]),
            'redline': shared.get('redline', ''),
            'honesty': COMMON_HONESTY,
            'tables': tbl_txt,
            'skillSteps': shared.get('steps', ''),
            'sections': ch['subsections'],
            'sectionCount': ch['sectionCount'],
            'templateTables': tables,
            'templateFigures': figs,
            'headingStyles': ch.get('headingStyles', []),
            'bodyStyles': ch.get('bodyStyles', []),
            'chapterSource': '模板专属规则集 · %s 第%s章「%s」｜共用章节规则：%s%s' % (
                code, ch['no'], ch['name'], shared['name'],
                (' ＋ 模板专属说明%d条/小节%d个/表%d图%d' % (len(notes), ch['sectionCount'], len(tables), len(figs)))
            ),
            'source': 'template_chapter_rules.json → %s → %s / %s' % (code, code + '::c%s' % ch['seq'], 'shared:' + shared_key),
        })
    return {
        'code': code,
        'series': entry.get('grade', ''),
        'grade': entry.get('grade', ''),
        'kind': 'ab',
        'name': entry['name'],
        'displayName': re.sub(r'\.docx$', '', entry['name']),
        'path': entry['file'],
        'ruleSetLabel': '%s 专属章节规则集' % code,
        'chapterCount': len(chapters),
        'sharedRuleIds': sorted(set(c['sharedRuleId'] for c in chapters)),
        'chapters': chapters,
    }


def build_cd_template(cat, ch_rule, shared_rules):
    code = cat['code']
    raw_by_no = {}
    for key, c in ch_rule.get('chapters', {}).items():
        name = str(c.get('name') or '').split(' — ')[0]
        name = re.sub(r'^第[一二三四五六七八九十0-9]+章\s*', '', name).strip()
        no = str(c.get('chapter') or key.replace('ch', ''))
        raw_by_no[no] = (c, name)
    chapters = []
    for seq, n in enumerate(cat.get('chapters') or [], 1):
        n = str(n)
        raw_rule, cname = raw_by_no.get(n, (None, '第%s章' % n))
        if not cname:
            cname = '第%s章' % n
        shared_key = shared_for(cname)
        shared = shared_rules[shared_key]
        subs = []
        if raw_rule:
            for s in (raw_rule.get('sections') or []):
                if isinstance(s, dict):
                    subs.append({'no': str(s.get('no') or ''), 'name': str(s.get('name') or ''), 'level': 2})
        reqs = [shared.get('requirement', '')]
        if cat.get('compileRequirements'):
            reqs.append('【%s类别专属要求】%s' % (code, '；'.join(str(x) for x in cat['compileRequirements'])))
        reds = [shared.get('redline', '')]
        if cat.get('redlines'):
            reds.append('【类别红线】' + '；'.join(str(x) for x in cat['redlines']))
        checks = [shared.get('selfcheck', '')]
        if cat.get('selfcheck'):
            checks.append('【类别自检】' + '；'.join(str(x) for x in cat['selfcheck']))
        chapters.append({
            'id': '%s::c%s' % (code, n),
            'ruleId': 'cat:%s:%s' % (code, n),
            'seq': seq,
            'no': n,
            'name': cname,
            'rawNo': n,
            'variant': False,
            'variantOf': '',
            'defaultOn': True,
            'sharedRuleId': 'shared:' + shared_key,
            'sharedRuleName': shared['name'],
            'ruleMode': 'shared+category',
            'sharedRequirement': shared.get('requirement', ''),
            'templateNotes': [],
            'requirement': '\n'.join(reqs),
            'basis': '方案库分类规则 %s %s；%s' % (code, cat.get('name', ''), shared.get('basis', '')),
            'format': '',
            'selfcheck': '；'.join(x for x in checks if x),
            'redline': '；'.join(x for x in reds if x),
            'honesty': COMMON_HONESTY,
            'tables': shared.get('tables', ''),
            'skillSteps': shared.get('steps', ''),
            'sections': subs,
            'sectionCount': len(subs),
            'templateTables': [],
            'templateFigures': [],
            'headingStyles': [],
            'bodyStyles': [],
            'chapterSource': '类别专属规则集 · %s %s 第%s章「%s」｜共用章节规则：%s' % (code, cat.get('name', ''), n, cname, shared['name']),
            'source': 'template_chapter_rules.json → %s → %s / %s' % (code, code + '::c%s' % n, 'shared:' + shared_key),
        })
    return {
        'code': code,
        'series': cat.get('grade', ''),
        'grade': cat.get('grade', ''),
        'kind': 'category',
        'name': '%s %s' % (code, cat.get('name', '')),
        'displayName': '%s %s' % (code, cat.get('name', '')),
        'path': '',
        'ruleSetLabel': '%s 类别专属章节规则集' % code,
        'category': {k: cat.get(k) for k in ('name', 'business', 'sampleCount', 'basis', 'compileRequirements', 'redlines', 'selfcheck', 'keywords')},
        'chapterCount': len(chapters),
        'sharedRuleIds': sorted(set(c['sharedRuleId'] for c in chapters)),
        'chapters': chapters,
    }


def main():
    ti = load('template_index.json')
    ch_rule = load('chapter_compile_rule.json')
    cd_cat = load('cd_category_compile_rule.json')

    shared_rules = SHARED_RULES
    templates = {}
    for entry in ti.get('AB', []):
        tpl = build_ab_template(entry, shared_rules)
        templates[tpl['code']] = tpl
    for cat in cd_cat.get('categories', []):
        tpl = build_cd_template(cat, ch_rule, shared_rules)
        templates[tpl['code']] = tpl

    # 回填共用规则的复用统计与实际引用
    usage = {}
    for tpl in templates.values():
        for ch in tpl['chapters']:
            usage.setdefault(ch['sharedRuleId'], []).append('%s 第%s章' % (tpl['code'], ch['no']))
    shared_out = {}
    for key, r in shared_rules.items():
        refs = usage.get('shared:' + key, [])
        shared_out['shared:' + key] = dict(r, id='shared:' + key, reuseCount=len(refs), usedBy=refs[:80])

    doc = {
        'meta': {
            'name': '模板章节规则装配表（共用章节规则 + 每模板一套规则集）',
            'version': '1.0.0',
            'date': datetime.date.today().isoformat(),
            'principle': '每个模板/类别一套规则集；规则集按模板真实章节顺序装配；章节规则分为共用章节规则与模板专属说明/小节/图表，共用规则沉淀在 sharedChapterRules。',
            'sources': ['S01~S14 施工组织设计模板 DOCX 大纲与说明', 'FA01~FA26 施工方案模板 DOCX 大纲与说明', 'CD类分类编制规则.json（33类）', 'chapter_compile_rule.json（共用基础）'],
            'sharedRuleCount': len(shared_out),
            'templateCount': len(templates),
            'abTemplateCount': len(ti.get('AB', [])),
            'cdCategoryCount': len(cd_cat.get('categories', [])),
            'generatedAt': datetime.datetime.now().isoformat(timespec='seconds'),
        },
        'sharedChapterRules': shared_out,
        'templates': templates,
    }
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    print('WROTE', OUT, os.path.getsize(OUT), 'bytes; templates', len(templates), 'shared', len(shared_out))
    # 校验摘要
    for code in ['S01', 'S02', 'FA01', 'FA08', 'FA13', 'FA17', 'FA21', 'FA25', 'C-01']:
        t = templates.get(code)
        if t:
            print(code, t['chapterCount'], '章:', ' / '.join('%s %s' % (c['no'], c['name']) for c in t['chapters']))


if __name__ == '__main__':
    main()
