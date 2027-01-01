# -*- coding: utf-8 -*-
"""Mermaid 工程图引擎：校验 + SVG 渲染 + 白底 Word PNG 生成。
离线优先：可用 mermaid-cli(mmdc) 时用 mermaid 原生渲染；否则按 Mermaid 流程图语法解析为
matplotlib 白底黑字图（与 plan_figures.py 出图风格一致，可直接插入 A4 方案 Word）。
"""
import os, re, sys, json, io, base64, subprocess, tempfile, shutil

PY_HERE = os.path.dirname(os.path.abspath(__file__))
if PY_HERE not in sys.path:
    sys.path.insert(0, PY_HERE)


def _clean(v):
    return str(v or '').replace('<br/>', '\n').replace('<br>', '\n').replace('&quot;', '"').strip()


def _strip_quotes(s):
    s = s.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        return s[1:-1]
    return s


def parse_flow(code):
    """解析 flowchart/graph TD|TB|LR 语法，返回 (direction, nodes{id:label}, edges[(a,b,label,style)], errors[])。
    校验括号/引号闭合、节点 ID 唯一、连线目标存在。"""
    errors = []
    lines = [ln.rstrip() for ln in str(code or '').splitlines()]
    header = next((ln.strip() for ln in lines if ln.strip()), '')
    m = re.match(r'^(flowchart|graph)\s+(TD|TB|LR|RL|BT)\b', header, re.I)
    if not m:
        return {'ok': False, 'errors': [{'line': 1, 'column': 1, 'message': '首行须为 flowchart TD|TB|LR|RL|BT 或 graph TD|TB|LR|RL|BT'}]}
    direction = m.group(2).upper()
    nodes, edges = {}, []
    refs = []
    for idx, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s or s.startswith('%%') or idx == 1:
            continue
        if re.match(r'^(subgraph|end|classDef|class|style|linkStyle|direction)\b', s):
            continue
        # 括号/引号平衡检查
        depth_sq = depth_cur = 0
        in_q = None
        for ci, ch in enumerate(s, 1):
            if in_q:
                if ch == in_q:
                    in_q = None
                continue
            if ch in ('"', "'"):
                in_q = ch
            elif ch == '[':
                depth_sq += 1
            elif ch == ']':
                depth_sq -= 1
            elif ch == '{':
                depth_cur += 1
            elif ch == '}':
                depth_cur -= 1
            if depth_sq < 0 or depth_cur < 0:
                errors.append({'line': idx, 'column': ci, 'message': '括号不匹配'})
                break
        if depth_sq or depth_cur or in_q:
            errors.append({'line': idx, 'column': len(s), 'message': '括号或引号未闭合'})
            continue
        # 节点定义（独立行）：A["文本"] / A{文本} / A([文本]) / A[文本]
        nd = re.match(r'^([A-Za-z_][A-Za-z0-9_-]*)\s*(\(\[|\[|\(\(|\[\[|\{)\s*(".*?"|\'.*?\'|[^\[\]\{\}]*?)\s*(\]\)|\]\)|\}\)|\]\]|\}|\])\s*$', s)
        # 含箭头的行永远按连线解析，避免把两个节点误吞成一个节点定义
        if nd and not re.search(r'-->|-\.->|==>', re.sub(r'"[^"]*"', '', s)):
            nid, label = nd.group(1), _clean(_strip_quotes(nd.group(3)))
            if nid in nodes and nodes[nid] != label:
                errors.append({'line': idx, 'column': 1, 'message': '节点 ID 重复定义：' + nid})
            nodes[nid] = label
            continue
        # 连线：A -->|标签| B / A -- 标签 --> B / A -.-> B / A ==> B
        # 端点允许直接带形状定义：A["首"] --> B{"合格?"} / A -->|是| C["验收"]
        # 先把双引号内的内容整体占位，避免 --> 被误吃进标签
        masked = re.sub(r'"[^"]*"', lambda m: '\x00' * len(m.group(0)), s)
        em = re.match(r'^(.+?)\s*(-->|---|-\.->|-\.-|==>|===|--\s+[^>]*-->)\s*(?:\|([^|]*)\|)?\s*(.+?)\s*$', masked)
        if em:
            left_end = len(em.group(1).rstrip())
            right_start = em.start(4)
            op, lbl = em.group(2).strip(), em.group(3)
            left = s[:left_end].strip()
            right = s[right_start:].strip()
            if lbl:
                lbl = _clean(_strip_quotes(lbl))
            else:
                lm = re.search(r'--\s+(.+?)\s+-->', op)
                lbl = _clean(lm.group(1)) if lm else ''
            if left.count('"') % 2 or right.count('"') % 2:
                errors.append({'line': idx, 'column': 1, 'message': '引号未闭合：' + s[:60]})
                continue
            lmnode = re.match(r'^([A-Za-z_][A-Za-z0-9_-]*)\s*(\(\[|\[|\(\(|\[\[|\{)\s*(".*?"|\'.*?\'|[^\[\]\{\}]*?)\s*(\]\)|\]\)|\}\)|\]\]|\}|\])$', left)
            if lmnode:
                lid = lmnode.group(1)
                llabel = _clean(_strip_quotes(lmnode.group(3)))
                if lid in nodes and nodes[lid] != llabel:
                    errors.append({'line': idx, 'column': 1, 'message': '节点 ID 重复定义：' + lid})
                nodes[lid] = llabel
            else:
                lid = left
            rmnode = re.match(r'^([A-Za-z_][A-Za-z0-9_-]*)\s*(\(\[|\[|\(\(|\[\[|\{)\s*(".*?"|\'.*?\'|[^\[\]\{\}]*?)\s*(\]\)|\]\)|\}\)|\]\]|\}|\])$', right)
            if rmnode:
                rid, rlabel = rmnode.group(1), _clean(_strip_quotes(rmnode.group(3)))
                if rid in nodes and nodes[rid] != rlabel:
                    errors.append({'line': idx, 'column': 1, 'message': '节点 ID 重复定义：' + rid})
                nodes[rid] = rlabel
            else:
                rid = right
            lid = re.sub(r'[^A-Za-z0-9_]', '_', lid)
            rid = re.sub(r'[^A-Za-z0-9_]', '_', rid)
            if not re.match(r'^[A-Za-z_]', lid):
                errors.append({'line': idx, 'column': 1, 'message': '无法识别连线起点：' + left[:40]})
                continue
            if not re.match(r'^[A-Za-z_]', rid):
                errors.append({'line': idx, 'column': 1, 'message': '无法识别连线终点：' + right[:40]})
                continue
            nodes.setdefault(lid, lid)
            nodes.setdefault(rid, rid)
            style = 'dotted' if '-.' in op or '-.-' in op else ('bold' if '==' in op else 'solid')
            edges.append((lid, rid, lbl, style))
            refs.append((lid, idx))
            refs.append((rid, idx))
            continue
        if re.match(r'^[A-Za-z_][A-Za-z0-9_-]*$', s):
            nodes.setdefault(s, s)
            continue
        errors.append({'line': idx, 'column': 1, 'message': '无法解析该行：' + s[:60]})
    return {'ok': not errors, 'direction': direction, 'nodes': nodes, 'edges': edges, 'errors': errors}


def _mmdc_render(code, fmt='svg'):
    mmdc = shutil.which('mmdc')
    if not mmdc:
        return None
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, 'd.mmd')
        out = os.path.join(td, 'd.' + fmt)
        open(src, 'w', encoding='utf-8').write(code)
        p = subprocess.run([mmdc, '-i', src, '-o', out, '-b', 'white', '-s', '2'],
                           capture_output=True, text=True, timeout=60)
        if p.returncode == 0 and os.path.isfile(out):
            return open(out, 'rb').read()
    return None


def _mpl_render(parsed, title='', width_cm=15.2):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    for fn in ['Microsoft YaHei', 'SimHei', 'PingFang SC', 'Noto Sans CJK SC', 'DejaVu Sans']:
        try:
            font_manager.findfont(fn, fallback_to_default=False)
            plt.rcParams['font.sans-serif'] = [fn]
            break
        except Exception:
            pass
    plt.rcParams['axes.unicode_minus'] = False
    nodes, edges, direction = parsed['nodes'], parsed['edges'], parsed['direction']
    if not nodes:
        raise ValueError('图中没有节点')
    # 分层（拓扑/Kahn 最长路，回边不计入深度），决定横竖排布
    indeg = {n: 0 for n in nodes}
    adj = {n: [] for n in nodes}
    for a, b, _, _ in edges:
        if a in nodes and b in nodes and a != b:
            adj[a].append(b)
            indeg[b] += 1
    depths = {n: 0 for n in nodes}
    queue = [n for n in nodes if indeg[n] == 0]
    seen, safe_edges = set(), []
    while queue:
        a = queue.pop(0)
        seen.add(a)
        for b in adj[a]:
            safe_edges.append((a, b))
            if depths[b] < depths[a] + 1:
                depths[b] = depths[a] + 1
            indeg[b] -= 1
            if indeg[b] == 0:
                queue.append(b)
    for n in nodes:
        if n not in seen:
            depths[n] = max(depths.get(x, 0) for x in nodes if x in seen) + 1
            seen.add(n)
    layers = {}
    for n in nodes:
        layers.setdefault(depths[n], []).append(n)
    safe_set = set(safe_edges)
    edges = [(a, b, l, s) for a, b, l, s in edges if (a, b) in safe_set] + \
            [(a, b, l, s) for a, b, l, s in edges if (a, b) not in safe_set]
    horizontal = direction in ('LR', 'RL')
    compact_rows = horizontal and len(nodes) > 9 and len(layers) >= 5
    sorted_layers = sorted(layers)
    col_x = {d: i * 3.2 for i, d in enumerate(sorted_layers)}
    row_y = {d: -i * 2.0 for i, d in enumerate(sorted_layers)}
    xs, ys = {}, {}
    if compact_rows:
        # 长链流程按声明顺序蛇形回折排成网格，避免 16 级单向链被拉成一条超宽长图
        cols = 4
        for i, n in enumerate(nodes):
            r, k = divmod(i, cols)
            c = k if r % 2 == 0 else (cols - 1 - k)
            xs[n] = c * 3.6
            ys[n] = -r * 2.1
    else:
        for d in sorted_layers:
            names = layers[d]
            for i, n in enumerate(names):
                off = i - (len(names) - 1) / 2.0
                xs[n] = col_x[d] if horizontal else off * 3.6
                ys[n] = off * 1.5 if horizontal else row_y[d]
    if horizontal:
        max_x, max_y = max(xs.values()), max(ys.values())
        fig_w = max(6.0, (max_x + 4.0) * 0.75)
        fig_h = max(3.0, (max_y + 3.0) * 0.75)
    else:
        max_x = max((abs(v) for v in xs.values()), default=0)
        max_y = abs(min(ys.values()))
        fig_w = max(6.0, (max_x * 2 + 4.0) * 0.72)
        fig_h = max(3.0, (max_y + 3.0) * 0.72)
    if compact_rows:
        fig_w = min(fig_w, 13.6)
        fig_h = min(max(fig_h, 4.4), 10.0)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=220)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    ax.axis('off')
    box_w, box_h = (2.6, 0.86) if not compact_rows else (3.35, 0.92)
    if compact_rows:
        ax.set_xlim(-2.2, 3 * 3.6 + 2.2)
        ax.set_ylim(-((len(nodes) + 3) // 4 - 1) * 2.1 - 1.7, 1.7)
    for n, (x, y) in [(n, (xs[n], ys[n])) for n in nodes]:
        label = nodes[n]
        fc = '#f8fafc' if len(label) <= 12 else '#ffffff'
        patch = FancyBboxPatch((x - box_w / 2, y - box_h / 2), box_w, box_h,
                               boxstyle='round,pad=0.06,rounding_size=0.08',
                               linewidth=1.1, edgecolor='#111827', facecolor=fc, zorder=2)
        ax.add_patch(patch)
        fsize = 7.8 if compact_rows and len(label) > 12 else 9.5
        shown = label
        if compact_rows:
            if len(label) > 18:
                shown = label[:13] + '…'
        ax.text(x, y, shown, ha='center', va='center', fontsize=fsize, color='#111827', zorder=3,
                linespacing=1.25)
    def _ends(a, b):
        x1, y1 = xs[a], ys[a]
        x2, y2 = xs[b], ys[b]
        dx, dy = x2 - x1, y2 - y1
        if abs(dy) < 1e-6 and abs(dx) < 1e-6:
            return x1, y1, x2, y2
        if horizontal:
            if abs(dx) >= abs(dy) * 0.6:
                return x1 + (box_w / 2 if dx >= 0 else -box_w / 2), y1, \
                       x2 - (box_w / 2 if dx >= 0 else -box_w / 2), y2
            return x1 + (box_w / 2 if dx >= 0 else -box_w / 2), \
                   y1 + (box_h / 2 if dy >= 0 else -box_h / 2), \
                   x2 - (box_w / 2 if dx >= 0 else -box_w / 2), \
                   y2 - (box_h / 2 if dy >= 0 else -box_h / 2)
        if abs(dy) >= abs(dx) * 0.6:
            return x1, y1 + (box_h / 2 if dy >= 0 else -box_h / 2), \
                   x2, y2 - (box_h / 2 if dy >= 0 else -box_h / 2)
        return x1 + (box_w / 2 if dx >= 0 else -box_w / 2), \
               y1 + (box_h / 2 if dy >= 0 else -box_h / 2), \
               x2 - (box_w / 2 if dx >= 0 else -box_w / 2), \
               y2 - (box_h / 2 if dy >= 0 else -box_h / 2)

    for a, b, lbl, style in edges:
        if a not in xs or b not in xs:
            continue
        x1, y1, x2, y2 = _ends(a, b)
        arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=11,
                              linewidth=1.2 if style != 'bold' else 2.0,
                              linestyle=':' if style == 'dotted' else '-',
                              color='#111827', zorder=1,
                              connectionstyle='arc3,rad=0.0')
        ax.add_patch(arr)
        if lbl:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx + (0.08 if horizontal else 0.12), my + (0.12 if horizontal else 0.0),
                    lbl, ha='left' if horizontal else 'center', va='center', fontsize=8.5,
                    color='#111827', bbox=dict(facecolor='white', edgecolor='none', pad=1.0), zorder=4)

    ax.set_xlim(min(xs.values()) - box_w, max(xs.values()) + box_w)
    ax.set_ylim(min(ys.values()) - box_h - 0.6, max(ys.values()) + box_h + (0.9 if title else 0.4))
    ax.set_aspect('equal', adjustable='box')
    plt.tight_layout(pad=0.3)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', facecolor='white', bbox_inches='tight', pad_inches=0.15, dpi=220)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def insert_png_to_docx(docx_path, png_bytes, title='', width_cm=15.2):
    """把图插入已有 Word 末尾（含图题），返回新文件路径。"""
    import docx
    from docx.shared import Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    d = docx.Document(docx_path)
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(io.BytesIO(png_bytes), width=Cm(width_cm))
    if title:
        cap = d.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.add_run(title).bold = True
    out = os.path.splitext(docx_path)[0] + '_附图.docx'
    d.save(out)
    return out


def render(code, fmt='png', title='', docx_path=''):
    parsed = parse_flow(code)
    if not parsed['ok']:
        return {'ok': False, 'errors': parsed['errors']}
    def _mmdc_svg():
        try:
            return _mmdc_render(code, 'svg')
        except Exception:
            return None

    def _mpl_svg():
        png_bytes = _mpl_render(parsed, title=title)
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        import matplotlib.image as mpimg
        im = mpimg.imread(io.BytesIO(png_bytes))
        ih, iw = im.shape[:2]
        fig = plt.figure(figsize=(12, max(2.0, 12.0 * ih / max(1, iw))))
        fig.patch.set_facecolor('white')
        ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
        ax.imshow(im)
        buf = io.BytesIO()
        fig.savefig(buf, format='svg', facecolor='white')
        plt.close(fig)
        return buf.getvalue()

    svg = _mmdc_svg() if fmt == 'svg' else None
    png = None
    if fmt == 'png':
        try:
            png = _mmdc_render(code, 'png')
        except Exception:
            png = None
    if fmt == 'svg':
        if svg is None:
            svg = _mpl_svg()
        return {'ok': True, 'format': 'svg', 'svg': svg.decode('utf-8') if isinstance(svg, bytes) else svg,
                'nodes': len(parsed['nodes']), 'edges': len(parsed['edges']), 'renderer': 'mmdc' if shutil.which('mmdc') else 'matplotlib'}
    if png is None:
        png = _mpl_render(parsed, title=title)
    out_docx = ''
    if docx_path and os.path.isfile(docx_path):
        out_docx = insert_png_to_docx(docx_path, png, title=title)
    return {'ok': True, 'format': 'png', 'pngBase64': base64.b64encode(png).decode('ascii'),
            'nodes': len(parsed['nodes']), 'edges': len(parsed['edges']),
            'renderer': 'mmdc' if png and shutil.which('mmdc') else 'matplotlib',
            'docx': out_docx}


def main():
    body = json.load(sys.stdin)
    op = body.get('op', 'render')
    if op == 'validate':
        r = parse_flow(body.get('code', ''))
        out = {'ok': r['ok'], 'errors': r.get('errors', []), 'nodes': len(r.get('nodes', {})), 'edges': len(r.get('edges', []))}
    else:
        out = render(body.get('code', ''), body.get('format', 'png'), body.get('title', ''), body.get('docxPath', ''))
    sys.stdout.write(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    main()
