# -*- coding: utf-8 -*-
"""方案体检引擎：文字可判定闸门 + 真实 audit_plan.py 结构体检（若可用）。

输入 stdin JSON：{text, docx?, pdf?, level?, municipal?, cscecChapters?}
输出 JSON：{ok, passed, failed, releasable, checks:[...], report}
"""
import sys, os, re, json, subprocess, tempfile, datetime

sys.stdout.reconfigure(encoding='utf-8')

PLACEHOLDERS = ['待核实', '待复核', '待补充', '待项目提供', '待核现行版', '待定', 'TBD', 'XXX', 'XX', '××', '★', '⚠', '文件A', '文件B', '见附图', '详见图纸', '占位']
DESC_LEAKS = ['来源：', '来源:', '图片文件', '做法：', '做法:', '据《', '参考《', '摘抄', '引自', '见附件图片']
BUILDING_LEAKS = ['脚手架搭设', '连墙件', '扫地杆', '挡脚板', '模板支撑', '支模架', '剪力墙', '砌体工程', '抹灰', '吊顶', '幕墙', '精装修', '户型', '楼层', '标准层', '地下室', '塔吊', '施工电梯', '外脚手架', '屋面防水']
ORDER31 = ['工程概况', '编制依据', '施工计划', '施工工艺技术', '施工安全保证措施', '施工管理及作业人员配备和分工', '验收要求', '应急处置措施', '计算书及相关施工图纸']
ORDER31_ALIASES = {
    '工程概况': ['工程概况', '项目概况', '工程建设概况'],
    '编制依据': ['编制依据', '依据文件', '规范依据'],
    '施工计划': ['施工计划', '施工进度计划', '进度计划', '施工准备与资源配置计划', '资源配置计划'],
    '施工工艺技术': ['施工工艺技术', '施工方法及工艺要求', '施工方法', '工艺要求', '施工工艺'],
    '施工安全保证措施': ['施工安全保证措施', '安全保证措施', '安全管理措施', '安全措施', '安全生产保证措施'],
    '施工管理及作业人员配备和分工': ['施工管理及作业人员配备和分工', '作业人员配备', '人员配备和分工', '管理及作业人员', '劳动力计划', '项目管理机构'],
    '验收要求': ['验收要求', '质量验收', '验收标准', '检查验收'],
    '应急处置措施': ['应急处置措施', '应急预案', '应急救援预案', '应急措施', '应急管理'],
    '计算书及相关施工图纸': ['计算书及相关施工图纸', '计算书', '施工图纸', '相关图纸', '附图'],
}
CSCEC_CHAPTERS = ['编制依据', '工程概况', '施工部署', '施工进度计划', '施工准备与资源配置计划', '施工方法及工艺要求', '验收要求', '各项管理计划', '应急预案', '附图']
PHONE_RE = re.compile(r'(?<!\d)1[3-9]\d{9}(?!\d)')
VER_RE = re.compile(r'现行版本\s*\|?\s*([\d.]+)')
AUDIT_PY = r'C:\Users\dengw\.dsh\skills\engineering-review\scripts\audit_plan.py'
PY = sys.executable


def check_rule(rid, label, level, ok, detail=''):
    return {'id': rid, 'label': label, 'level': level, 'pass': bool(ok), 'detail': detail}


def extract_docx_text(path):
    """提取 DOCX 段落、表格和页眉页脚文本，供文字闸门使用。"""
    if not path or not os.path.isfile(path):
        return ''
    try:
        import docx
    except Exception:
        return ''
    try:
        document = docx.Document(path)
        parts = [p.text or '' for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    parts.append(cell.text or '')
        for section in document.sections:
            for container in (section.header, section.footer,
                              getattr(section, 'first_page_header', None),
                              getattr(section, 'first_page_footer', None),
                              getattr(section, 'even_page_header', None),
                              getattr(section, 'even_page_footer', None)):
                if container is None:
                    continue
                try:
                    parts.extend(p.text or '' for p in container.paragraphs)
                    for table in container.tables:
                        for row in table.rows:
                            for cell in row.cells:
                                parts.append(cell.text or '')
                except Exception:
                    pass
        return '\n'.join(x.strip() for x in parts if x and x.strip())
    except Exception:
        return ''


def analyze(body, opts):
    text = str(body or '')
    checks = []
    hits = [p for p in PLACEHOLDERS if p in text]
    checks.append(check_rule('noPlaceholders', '无占位符/待定内容', 'P0', not hits, '、'.join(hits) if hits else '未发现占位符'))
    absent = []
    for canonical in ORDER31:
        aliases = ORDER31_ALIASES.get(canonical, [canonical])
        if not any(alias and alias in text for alias in aliases):
            absent.append(canonical)
    checks.append(check_rule('order31', '建办质〔2018〕31号九项齐全', 'P0', not absent, '缺少：' + '、'.join(absent) if absent else '九项齐全（按同义章节/内容识别）'))
    chapters = [k for k in CSCEC_CHAPTERS if k in text]
    if opts.get('cscecChapters', True):
        miss = [k for k in CSCEC_CHAPTERS if k not in text]
        checks.append(check_rule('chapterSkeleton', '八局十章骨架齐全', 'P1', not miss, '缺少：' + '、'.join(miss) if miss else '十章齐全'))
    leak = [k for k in DESC_LEAKS if k in text]
    checks.append(check_rule('descriptionLeak', '无描述语句残留', 'P1', not leak, '、'.join(leak) if leak else '无残留'))
    phones = sorted(set(PHONE_RE.findall(text)))
    checks.append(check_rule('personContact', '无手机号/联系方式残留', 'P1', not phones, '、'.join(phones) if phones else '无残留'))
    if opts.get('municipal'):
        bl = [k for k in BUILDING_LEAKS if k in text]
        checks.append(check_rule('professionalFit', '市政方案无房建残留', 'P1', not bl, '、'.join(bl) if bl else '无残留'))
    vers = set(VER_RE.findall(text))
    checks.append(check_rule('versionConsistency', '规范现行版本一致', 'P1', len(vers) <= 1, '发现版本：' + '、'.join(sorted(vers))))
    missing_sec = [k for k in ['交底三方签字', '公示牌', '验收合格牌', '作业人员登记']
                   if not any(w in text for w in ({'交底三方签字': ['三方签字', '专职安全生产管理人员签字'], '公示牌': ['公示牌', '公告牌'], '验收合格牌': ['验收标识牌', '验收合格牌'], '作业人员登记': ['作业人员登记', '人员登记表']}[k]))]
    checks.append(check_rule('wdaItems', '危大四要件留痕', 'P1', not missing_sec, '缺少：' + '、'.join(missing_sec) if missing_sec else '齐全'))
    return checks


def run_audit_py(docx, pdf):
    if not docx or not os.path.isfile(docx) or not os.path.isfile(AUDIT_PY):
        return None
    out = tempfile.mkdtemp(prefix='ewb-audit-')
    argv = [PY, '-X', 'utf8', AUDIT_PY, docx, '--out', out]
    if pdf and os.path.isfile(pdf):
        argv += ['--pdf', pdf]
    try:
        r = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=180,
                           env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
        read = lambda n: (open(os.path.join(out, n), encoding='utf-8', errors='replace').read()
                          if os.path.isfile(os.path.join(out, n)) else '')
        m = re.search(r'发现\s*(\d+)\s*项问题', r.stdout or '')
        return {'ok': r.returncode == 0, 'exit': r.returncode, 'issueCount': int(m.group(1)) if m else None,
                'report': read('audit_report.md'), 'outline': read('outline.txt'),
                'paras': read('paras.txt'), 'tables': read('tables.txt'), 'stdout': r.stdout, 'stderr': r.stderr}
    except Exception as e:
        return {'ok': False, 'error': str(e)}


def main():
    req = json.loads(sys.stdin.read() or '{}')
    body = req.get('text') or ''
    docx_path = req.get('docx') or ''
    if not body and docx_path:
        body = extract_docx_text(docx_path)
    opts = req.get('opts') or {}
    checks = analyze(body, opts)
    deep = None
    if docx_path:
        deep = run_audit_py(docx_path, req.get('pdf'))
        if deep and deep.get('ok') and deep.get('issueCount') is not None:
            checks.append(check_rule('docxStructure', 'DOCX 结构体检', 'P1', deep['issueCount'] == 0,
                                     '发现 %d 项结构问题' % deep['issueCount']))
    blocking = [c for c in checks if not c['pass'] and c['level'] == 'P0']
    failed = [c for c in checks if not c['pass']]
    lines = ['# 方案体检报告', '', '生成时间：' + datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), '',
             '结论：%s（通过 %d / 共 %d，P0 阻断 %d）' % ('可报审' if not blocking else '存在 P0 阻断', len(checks) - len(failed), len(checks), len(blocking)),
             '', '| 级别 | 规则 | 结果 | 说明 |', '|---|---|---|---|']
    for c in checks:
        lines.append('| %s | %s | %s | %s |' % (c['level'], c['label'], '通过' if c['pass'] else '不通过', str(c['detail']).replace('|', '／')))
    if deep and deep.get('report'):
        lines += ['', '## 结构体检原文（audit_plan.py）', '', deep['report']]
    print(json.dumps({'ok': True, 'passed': len(checks) - len(failed), 'failed': len(failed),
                      'blocking': len(blocking), 'releasable': not blocking, 'checks': checks,
                      'deep': deep, 'report': '\n'.join(lines)}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False))
