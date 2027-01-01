# -*- coding: utf-8 -*-
"""官方公开标准表式正文 → 结构化可编辑栏目/行/签字位。

输入为官方标准文本（GD-2024-body.json 等），仅按版式与中文表式惯例解析，
不读取、不反编译、不复制任何筑业私有程序或专有数据库。
"""
import re

HEADER_LABELS = [
    '单位（子单位）工程名称', '单位(子单位)工程名称', '工程项目名称', '工程名称',
    '分部（子分部）工程名称', '分部(子分部)工程名称', '分项工程名称', '分部/子分部/分项',
    '总承包施工单位', '项目负责人', '检验批容量', '专业承(分)包单位', '检验批部位',
    '施工、验收依据', '隐 蔽 部 位', '隐蔽部位', '验 收 时 间', '验收时间',
    '工程地点', '工程地址', '结构类型/层数', '建筑面积', '开工日期', '完成日期',
    '竣工日期', '合同工期', '建设单位', '监理单位', '勘察单位', '设计单位',
    '施工单位', '编号', '工程项目名称：', '单位全称（公章）',
]

SIGN_ROLES = [
    '施工员', '质量员', '专业监理工程师', '总监理工程师', '建设单位项目负责人',
    '施工单位项目负责人', '施工单位企业技术负责人', '施工单位法定代表人',
    '施工单位技术负责人', '建设单位项目专业技术负责人', '建设单位项目专业负责人',
    '建设单位代表', '项目专业质量检查员', '项目专业工长', '项目专业技术负责人',
    '法定代表人', '施工班组长', '核查人', '专业承包单位', '分包单位',
    '场地移交单位', '专业分包单位', '项目负责人',
]

NOISE_LINES = {
    '广东省住房和城乡建设厅', '广东省建设工程质量安全监督检测总站',
    '广西建设工程质量安全监督总站编制',
}
VALIDATION_HEADERS = [
    '设计要求及\n规范规定', '设计要求及', '最小/实际抽样数\n量', '最小/实际\n抽样数量',
    '最小/实际抽样数量', '检查记录', '检\n查\n结\n果', '检查结果',
]
COMMON_HEADERS = [
    '验收项目', '序号', '项次', '项目', '检查项目', '类别', '资料名称', '分项',
    '隐蔽工程内容', '质 量 要 求', '质量要求', '施工单位自检记录',
    '监理（建设）单位验收意见', '项目内容', '施工单位自检情况',
]


def _norm(s):
    return re.sub(r'\s+', '', s or '')


def _strip_noise(lines):
    out = []
    for l in lines:
        s = l.strip()
        if not s or s in NOISE_LINES:
            continue
        out.append(s)
    while out and re.fullmatch(r'\d{1,4}', out[0]):
        out.pop(0)
    # 去掉页尾重复的水印
    if len(out) > 1 and out[-1] == out[-2] == '广东省住房和城乡建设厅':
        out = out[:-1]
    return out


def _split_header_line(line, code):
    """把一行里并列多个表头标签拆成独立单元格，返回 [(label, value)]。"""
    s = line.strip()
    if not s:
        return []
    if re.fullmatch(r'\d{1,4}', s) or re.fullmatch(re.escape(code) + r'[□\s\d]*', s):
        return []
    # 在紧凑（去空格）副本上定位，避免"单 位"这类竖排和空格差异干扰
    compact = _norm(s)
    norm_labels = {_norm(lab): lab for lab in HEADER_LABELS}
    # 整行本身就是一个已知表头标签：直接返回，避免子串误命中（如"岗位证书及编号"→"编号"）
    if compact.rstrip('：:') in norm_labels:
        return [(norm_labels[compact.rstrip('：:')], '')]
    # 整行是「标签 + 填写内容」（如"验 收 时 间 年 月 日 至 年 月 日"）
    for lab in HEADER_LABELS:
        nlab = _norm(lab)
        if compact.startswith(nlab) and len(compact) > len(nlab):
            rest = compact[len(nlab):].lstrip('：:').strip()
            # 若后面跟着另一个表头标签，说明是并列多列，不按单标签整行处理
            if any(_norm(other) in rest for other in HEADER_LABELS if _norm(other) not in (nlab, '编号') and len(_norm(other)) >= 4):
                continue
            return [(lab, rest)]
    hits = []
    for lab in HEADER_LABELS:
        nlab = _norm(lab)
        start = 0
        while True:
            idx = compact.find(nlab, start)
            if idx < 0:
                break
            # 短标签不得嵌在更长的中文词组中间（如"岗位证书及编号"里的"编号"）
            if len(nlab) <= 4 and idx > 0 and re.match(r'[\u4e00-\u9fa5]', compact[idx - 1]):
                start = idx + 1
                continue
            hits.append((idx, lab))
            start = idx + 1
    if not hits:
        return []
    hits.sort()
    # 合并重叠命中，保留更具体的长标签
    merged = []
    for idx, lab in hits:
        prev = merged[-1] if merged else None
        if prev and idx < prev[0] + len(_norm(prev[1])):
            if len(_norm(lab)) > len(_norm(prev[1])):
                merged[-1] = (prev[0], lab)
            continue
        merged.append((idx, lab))
    out = []
    for i, (idx, lab) in enumerate(merged):
        end = merged[i + 1][0] if i + 1 < len(merged) else len(compact)
        val = compact[idx + len(_norm(lab)):end].replace('：', '').replace(':', '').strip()
        # 截断跨列混入的列标题文字（如"施工单位自检记录监理（建设）单位验收意见"）
        for stop in ('自检记录', '验收意见', '质量要求', '质 量 要 求', '隐蔽工程内容',
                     '项目名称', '核查意见', '（建设单位', '）', 'GB50202'):
            if stop in val and val.find(stop) > 0:
                val = val[:val.find(stop)]
                break
        # 若截断把规范编号的右括号切掉，补回成对括号
        if val.count('（') > val.count('）'):
            val += '）'
        if val.count('(') > val.count(')'):
            val += ')'
        if val in ('/', '□', '□□□') or re.fullmatch(r'[\s/]+', val):
            val = ''
        out.append((lab, val))
    return out


COLUMN_TOKENS = [
    '隐蔽工程内容', '质量要求', '施工单位自检记录', '监理（建设）单位验收意见',
    '验收项目', '设计要求及规范规定', '最小/实际抽样数量', '检查记录', '检查结果',
    '项目内容', '施工单位自检情况', '资料名称', '份数', '核查意见', '核查人',
    '类别', '序号', '项目职务', '姓名', '签名笔迹', '专业技术职称',
    '交接具体内容', '场地移交单位意见', '专业分包单位意见',
]


def _split_column_header(line):
    """识别一行里并列的表格列标题，返回列标题列表或 None。"""
    compact = _norm(line)
    hits = []
    for tok in COLUMN_TOKENS:
        idx = 0
        while True:
            p = compact.find(_norm(tok), idx)
            if p < 0:
                break
            hits.append((p, tok))
            idx = p + 1
    if len(hits) < 2:
        return None
    hits.sort()
    merged = []
    for p, tok in hits:
        if merged and p < merged[-1][0] + len(_norm(merged[-1][1])):
            if len(tok) > len(merged[-1][1]):
                merged[-1] = (p, tok)
            continue
        merged.append((p, tok))
    return [tok for _, tok in merged]


def _is_validation_table(lines):
    txt = _norm('\n'.join(lines))
    return ('主控项目' in txt or ('主控' in txt and '规范规定' in txt)) and \
           ('一般项目' in txt or '验收项目' in txt or '抽样数量' in txt)


def _is_numbered_row(line):
    return bool(re.match(r'^(\d{1,3})\s+(\S.*)$', line.strip()))


def _parse_validation(lines, start):
    """解析检验批主控/一般项目表：返回 (rows, next_index, headers)。"""
    rows = []
    section = '主控项目'
    headers = ['验收项目', '设计要求及规范规定', '最小/实际抽样数量', '检查记录', '检查结果']
    i = start
    num_re = re.compile(r'^\s*(\d{1,3})\s+(.*)$')
    spec_kw = re.compile(r'(不小于|不大于|设计要求|符合|≤|≥|±|GB\s*5\d{4}|GB/T\s*5\d{4}|允许偏差|\d+\s*%)')
    while i < len(lines):
        s = lines[i].strip()
        ns = _norm(s)
        if ns in ('主控项目', '一般项目'):
            section = ns
            i += 1
            continue
        if ns in ('主控', '一般') or (len(ns) <= 4 and ns.startswith(('主', '一')) and '\n' in s):
            section = '主控项目' if ns.startswith('主') else '一般项目'
            i += 1
            continue
        if '施工单位' in ns and '检查结果' in ns:
            break
        if '监理单位' in ns and '验收结论' in ns:
            break
        m = num_re.match(s)
        if m and int(m.group(1)) <= 30:
            num = int(m.group(1))
            rest = m.group(2).strip().rstrip('/ ').strip()
            # 项目名/规范规定可能拆成下一行（如"含水量（与要求的最优含水量比较）"+"（%）±2"）
            while i + 1 < len(lines):
                nxt = lines[i + 1].strip()
                nn = _norm(nxt)
                if _is_numbered_row(nxt) or nn in ('一般项目', '主控项目', '施工单位检查结果', '监理单位验收结论'):
                    break
                if re.match(r'^(注|备注|施工单位|监理单位|专业监理工程师|施工员|质量员|年\s*月\s*日)', nxt):
                    break
                if len(nxt) <= 30 and not any(ch in nxt for ch in '：:□') and (
                        spec_kw.search(nxt) or re.match(r'^[（(]', nxt) or not spec_kw.search(rest)):
                    rest += nxt
                    i += 1
                else:
                    break
            mm = spec_kw.search(rest)
            if mm and mm.start() > 0:
                name = rest[:mm.start()].strip()
                spec = rest[mm.start():].strip()
            else:
                name, spec = rest.strip(), ''
            if not name:
                name = spec or ('第 %d 项' % num)
                spec = '' if name == ('第 %d 项' % num) else spec
            rows.append({'section': section, 'no': num, 'name': name, 'spec': spec,
                         'sample': '', 'record': '', 'result': '', 'value': '', 'pass': None})
        i += 1
    return rows, i, headers


def _extract_signatures(lines):
    """从文本中提取签字/盖章栏角色（长名优先，剔除被长名包含的角色）。"""
    joined = '\n'.join(lines)
    hits = []
    for role in SIGN_ROLES:
        pat = r'\s*'.join(re.escape(ch) for ch in role)
        if re.search(role + r'\s*[：:]|' + pat, joined):
            hits.append(role)
    hits.sort(key=lambda r: -len(r))
    return [r for r in reversed(hits) if not any(r in longer and r != longer
            for longer in hits if len(longer) > len(r))]


def _extract_notes(lines):
    notes = []
    for l in lines:
        s = l.strip()
        if re.match(r'^(注[：:]|备注[：:]|说明[：:]|附件[：:]|抄送单位[：:])', s):
            notes.append(s)
    return notes


def parse_body(form, body_text):
    """把官方表式正文解析为字段/明细行/签字位/说明/正文块。"""
    code = form.get('formCode', '')
    if not body_text:
        return {'fields': [], 'tables': [], 'signatures': [], 'notes': [], 'paragraphs': [], 'parsedFrom': 'none'}
    lines = _strip_noise(body_text.split('\n'))
    # 定位表号行：其后的内容才是表体
    code_idx = -1
    for i, l in enumerate(lines[:12]):
        if re.fullmatch(re.escape(code) + r'[□\s\d]*', l.strip()):
            code_idx = i
            break
    if code_idx >= 0:
        lines = lines[code_idx + 1:]
    fields = []
    seen = set()
    tables = []
    paragraphs = []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        ns = _norm(s)
        if not s:
            i += 1
            continue
        # 检验批主控/一般项目表（表头字段必须在进入明细表前先解析）
        if _is_validation_table(lines[i:]):
            pairs = _split_header_line(s, code)
            if pairs and all(lab in HEADER_LABELS for lab, _ in pairs):
                for lab, val in pairs:
                    fid = _norm(lab)
                    if fid in seen:
                        continue
                    seen.add(fid)
                    key = 'f_' + str(len(fields) + 1)
                    ftype = 'date' if ('日期' in fid or '时间' in fid) else 'text'
                    fields.append({'id': key, 'label': lab, 'type': ftype, 'value': val,
                                   'syncGroup': 'project' if any(k in fid for k in
                                   ('工程名称', '建设单位', '施工单位', '监理单位', '勘察单位', '设计单位')) else 'form'})
                i += 1
                continue
            rows, ni, headers = _parse_validation(lines, i)
            if rows:
                tables.append({'id': 'validation', 'label': '验收项目', 'headers': headers, 'rows': rows})
                i = ni
                continue
        # 表头字段行（含 OCR 逐行标签：独立标签或 标签+冒号/占位）
        pairs = _split_header_line(s, code)
        if not pairs:
            lab_only = _norm(s).rstrip('：:')
            if lab_only in HEADER_LABELS:
                pairs = [(s.rstrip('：:'), '')]
        if not pairs and len(s) <= 22:
            m = re.match(r'^([\u4e00-\u9fa5（）()]{2,14})\s*[：:]\s*(.*)$', s)
            if m and _norm(m.group(1)) in HEADER_LABELS:
                pairs = [(m.group(1), m.group(2))]
        if pairs and all(lab in HEADER_LABELS for lab, _ in pairs):
            for lab, val in pairs:
                key = 'f_' + str(len(fields) + 1)
                fid = _norm(lab)
                if fid in seen:
                    continue
                seen.add(fid)
                # 日期行里带"年 月 日"的按日期型
                ftype = 'date' if ('日期' in fid or '时间' in fid) else 'text'
                fields.append({'id': key, 'label': lab, 'type': ftype, 'value': val,
                               'syncGroup': 'project' if any(k in fid for k in
                               ('工程名称', '建设单位', '施工单位', '监理单位', '勘察单位', '设计单位')) else 'form'})
            i += 1
            continue
        cols = _split_column_header(s)
        if cols:
            tables.append({'id': 'cols_' + str(len(tables) + 1), 'label': ' / '.join(cols),
                           'headers': cols, 'rows': []})
            i += 1
            # 紧随列标题后的编号行归入该表
            while i < len(lines):
                nxt = lines[i].strip()
                m = re.match(r'^(\d{1,3})[\s、.．]+(\S.*)$', nxt)
                if m:
                    tables[-1]['rows'].append({'no': int(m.group(1)), 'name': m.group(2).strip(),
                                               'spec': '', 'value': '', 'record': '', 'result': '', 'pass': None})
                    i += 1
                else:
                    break
            continue
        # 长段落（依据/说明性正文）
        if len(s) >= 30 and not _is_numbered_row(s):
            paragraphs.append(s)
        i += 1
    # 非检验批表：把编号行和带占位符的正文行整理成通用可填明细行
    if not any(t['rows'] for t in tables):
        rows = []
        for idx, l in enumerate(lines):
            s = l.strip()
            if not s or re.match(r'^(注[：:]|备注[：:]|附件[：:]|抄送单位[：:])', s):
                continue
            m = re.match(r'^(\d{1,3})[\s、.．]+(\S.*)$', s)
            if m:
                rows.append({'no': int(m.group(1)), 'name': m.group(2).strip(),
                             'spec': '', 'value': '', 'record': '', 'result': '', 'pass': None})
            elif re.search(r'[：:]\s*_+|□|（\s*）|\(\s*\)', s) and len(s) <= 120:
                rows.append({'no': len(rows) + 1, 'name': s, 'spec': '', 'value': '',
                             'record': '', 'result': '', 'pass': None})
        if rows:
            tables.append({'id': 'items', 'label': '表内栏目', 'headers': ['序号', '项目/内容', '填写值', '检查结果'], 'rows': rows})
    return {
        'fields': fields, 'tables': tables,
        'signatures': _extract_signatures(lines),
        'notes': _extract_notes(lines),
        'paragraphs': paragraphs,
        'parsedFrom': 'official-standard-text',
    }
