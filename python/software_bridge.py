# -*- coding: utf-8 -*-
"""software_bridge.py — 工程软件桥接内核

不调用闭源软件的私有 API（品茗/筑业均无公开接口），而是：
  1) 索引并复用它们已安装的**内容资产**（品茗 158 张 DWG 节点详图、473 套 RTF 交底模板；
     筑业完整的工程资料归档目录树）；
  2) 用 AutoCAD COM 做真正的**自动绘图**（AutoCAD 2023 已实测可自动化）；
  3) 用 Word COM 把 RTF 模板转成可编辑 docx，直接进方案；
  4) 按筑业归档目录，真实生成项目资料目录树。

调用：python software_bridge.py <request.json>
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import traceback
import xml.etree.ElementTree as ET

# ---------------------------------------------------------------- 软件安装位置

SOFTWARE_ROOTS = {
    'pinming': [
        r'D:\品茗软件\品茗建筑云安全计算软件2024版（V3.0.2）',
        r'D:\品茗软件\品茗建筑云安全计算软件V2.0.2',
        r'D:\品茗软件\品茗建筑安全计算软件2019版（V13.7.5）',
    ],
    'zhuye': [
        r'D:\筑业建筑系列软件\筑业云资料',
    ],
    'autocad': [
        r'C:\Program Files\Autodesk\AutoCAD 2023\acad.exe',
    ],
}


class BridgeError(Exception):
    pass


def find_pinming() -> str:
    env = os.environ.get('BRIDGE_PINMING_ROOT', '').strip()
    if env and os.path.isdir(env):
        return env
    for p in SOFTWARE_ROOTS['pinming']:
        if os.path.isdir(p):
            return p
    return ''


def find_zhuye() -> str:
    env = os.environ.get('BRIDGE_ZHUYE_ROOT', '').strip()
    if env and os.path.isdir(env):
        return env
    for p in SOFTWARE_ROOTS['zhuye']:
        if os.path.isdir(p):
            return p
    return ''


def result(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False))


# ---------------------------------------------------------------- 资产索引

def index_pinming_details() -> list:
    """品茗「节点详图」下的 DWG 文件——可直接插入图纸或转 PDF。"""
    root = find_pinming()
    if not root:
        return []
    base = os.path.join(root, '节点详图')
    if not os.path.isdir(base):
        return []
    items = []
    for dirpath, _dirnames, filenames in os.walk(base):
        for fn in filenames:
            if not fn.lower().endswith('.dwg'):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, base)
            parts = rel.split(os.sep)
            items.append({
                'category': parts[0] if len(parts) > 1 else '',
                'name': os.path.splitext(fn)[0],
                'path': full,
                'size': os.path.getsize(full),
            })
    return items


def index_pinming_templates() -> list:
    """品茗「技术交底」下的 RTF 模板——可转 docx 直接进方案。"""
    root = find_pinming()
    if not root:
        return []
    base = os.path.join(root, '技术交底')
    if not os.path.isdir(base):
        return []
    items = []
    for dirpath, _dirnames, filenames in os.walk(base):
        for fn in filenames:
            if not fn.lower().endswith('.rtf'):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, base)
            parts = rel.split(os.sep)
            items.append({
                'category': parts[0] if len(parts) > 1 else '',
                'name': os.path.splitext(fn)[0],
                'path': full,
                'size': os.path.getsize(full),
            })
    return items


def index_zhuye_archives() -> list:
    """筑业归档目录 XML——各地/各专业的资料组卷结构。"""
    root = find_zhuye()
    if not root:
        return []
    items = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            if '归档目录' not in fn or not fn.lower().endswith('.xml'):
                continue
            full = os.path.join(dirpath, fn)
            items.append({
                'name': os.path.splitext(fn)[0],
                'path': full,
                'size': os.path.getsize(full),
            })
    return items


def score_match(text: str, query: str) -> int:
    """粗糙但确定的中文/英文匹配打分：整体包含 > 分词命中数。"""
    if not query:
        return 1
    t = text.lower()
    q = query.lower().strip()
    if q in t:
        return 100 + len(q)
    score = 0
    # 按 2 字滑窗切中文关键词
    tokens = set()
    for i in range(len(q) - 1):
        seg = q[i:i + 2]
        if re.fullmatch(r'[\u4e00-\u9fff]{2}', seg):
            tokens.add(seg)
    for tok in tokens:
        if tok in t:
            score += 10
    # 英文单词
    for w in re.findall(r'[a-z]{2,}', q):
        if w in t:
            score += 10
    return score


def search_assets(kind: str, query: str, limit: int = 20) -> dict:
    if kind in ('detail', 'dwg', 'cad', ''):
        pool = index_pinming_details()
        label = '品茗节点详图'
    elif kind in ('template', 'rtf', '交底'):
        pool = index_pinming_templates()
        label = '品茗技术交底模板'
    elif kind in ('archive', 'zy', '归档'):
        pool = index_zhuye_archives()
        label = '筑业归档目录'
    else:
        raise BridgeError('未知资产类型：' + kind + '（可用 detail / template / archive）')

    scored = []
    for it in pool:
        s = score_match(it['category'] + ' ' + it['name'], query)
        if s > 0:
            scored.append((s, it))
    scored.sort(key=lambda x: -x[0])
    hits = [dict(it, score=s) for s, it in scored[:limit]]
    return {'kind': kind, 'label': label, 'total': len(pool), 'returned': len(hits), 'items': hits}


def capabilities() -> dict:
    pm = find_pinming()
    zy = find_zhuye()
    acad = next((p for p in SOFTWARE_ROOTS['autocad'] if os.path.isfile(p)), '')
    details = index_pinming_details()
    temps = index_pinming_templates()
    archives = index_zhuye_archives()

    # 开源工程库（GitHub 生态）
    libs = {}
    for mod, label in (('ifcopenshell', 'BIM/IFC'), ('ezdxf', 'DXF 读写'),
                       ('shapely', '几何计算'), ('networkx', '网络分析')):
        try:
            __import__(mod)
            libs[label] = True
        except Exception:
            libs[label] = False

    return {
        'pinming': {
            'root': pm,
            'dwg_details': len(details),
            'rtf_templates': len(temps),
            'detail_categories': sorted({d['category'] for d in details if d['category']}),
        },
        'zhuye': {
            'root': zy,
            'archive_templates': len(archives),
            'names': [a['name'] for a in archives],
        },
        'opensource': libs,
        'autocad': {'exe': acad, 'note': 'COM 可用但对象模型不稳，稳定路径是 ezdxf 生成 DXF'},
        'notes': [
            '品茗/筑业为加密锁闭源商业软件，无公开 API，不调用其计算引擎，只复用内容资产。',
            'BIM/DXF/几何计算走 GitHub 开源生态（ifcopenshell / ezdxf / shapely / networkx），纯 Python、稳定可重复。',
        ],
    }


# ---------------------------------------------------------------- 筑业归档目录

def parse_archive_tree(xml_path: str) -> list:
    """解析筑业归档目录 XML 为扁平节点列表（含层级）。"""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    out = []

    def walk(node, depth, parent_path):
        for child in node:
            if child.tag != 'TreeNode':
                continue
            cap = child.get('Caption', '').strip()
            if not cap:
                continue
            # 去掉筑业用来标注必填的 √
            clean = cap.lstrip('√').strip()
            cur_path = parent_path + [clean]
            out.append({'depth': depth, 'name': clean, 'path': '/'.join(cur_path), 'raw': cap})
            walk(child, depth + 1, cur_path)

    walk(root, 0, [])
    return out


def build_archive(archive_name: str, out_dir: str, level: int = 3) -> dict:
    """按筑业归档目录，真实创建目录树。

    level = 展开到第几层（根为第 0 层）。默认 3 层：卷 → 分部 → 子项，
    这一层已经能对应到「A1.1 项目建议书」这类实际存放资料的目录。
    level=0 表示只建根，level=99 表示建全部（可能上千个）。
    """
    archives = index_zhuye_archives()
    if not archives:
        raise BridgeError('未找到筑业归档目录模板')
    target = None
    for a in archives:
        if archive_name and archive_name in a['name']:
            target = a
            break
    if target is None:
        target = archives[0]

    nodes = parse_archive_tree(target['path'])
    os.makedirs(out_dir, exist_ok=True)
    created = []
    existed = 0

    def safe_seg(s: str) -> str:
        return re.sub(r'[\\/:*?"<>|]', '_', s).strip()[:80] or '_'

    for n in nodes:
        # depth 从 0 开始；展开到 level 表示保留 depth < level 的节点
        if level > 0 and n['depth'] >= level:
            continue
        parts = [safe_seg(p) for p in n['path'].split('/')]
        full = os.path.join(out_dir, *parts)
        if os.path.isdir(full):
            existed += 1
            continue
        try:
            os.makedirs(full, exist_ok=True)
            created.append(full)
        except OSError:
            continue
    return {
        'template': target['name'],
        'total_nodes': len(nodes),
        'target_dirs': len(created) + existed,
        'created_dirs': len(created),
        'existed_dirs': existed,
        'level': level,
        'out_dir': out_dir,
        'preview': [n['path'] for n in nodes[:12]],
    }


# ---------------------------------------------------------------- Word/RTF

def rtf_to_docx(src: str, dst: str) -> None:
    import win32com.client as win32
    import pythoncom
    pythoncom.CoInitialize()
    app = win32.DispatchEx('Word.Application')
    app.Visible = False
    app.DisplayAlerts = 0
    doc = None
    try:
        doc = app.Documents.Open(src, ConfirmConversions=False, ReadOnly=True, AddToRecentFiles=False)
        doc.SaveAs2(dst, 16)  # wdFormatDocumentDefault = docx
    finally:
        try:
            if doc is not None:
                doc.Close(False)
        except Exception:
            pass
        try:
            app.Quit()
        except Exception:
            pass
    if not os.path.isfile(dst):
        raise BridgeError('RTF 转 docx 未生成文件：' + dst)


def rtf_to_text(src: str) -> str:
    """不依赖 Word 的粗读：剥 RTF 控制字。用于快速预览。"""
    with open(src, 'rb') as fh:
        raw = fh.read()
    txt = raw.decode('gbk', 'ignore')
    # 去掉图片与字体表
    txt = re.sub(r'\{\\\*?\\[^{}]*\}', '', txt)
    txt = re.sub(r'\\u(-?\d+)\?', lambda m: chr(int(m.group(1)) % 65536), txt)
    txt = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes([int(m.group(1), 16)]).decode('gbk', 'ignore'), txt)
    txt = re.sub(r'\\[a-zA-Z]+-?\d*\s?', '', txt)
    txt = txt.replace('{', '').replace('}', '')
    txt = re.sub(r'\n{3,}', '\n\n', txt)
    return txt.strip()


# ---------------------------------------------------------------- 开源工程生态
# 以下能力来自 GitHub 上的开源工程库，均为纯 Python，无需加密锁、不依赖商业软件：
#   ifcopenshell —— BIM/IFC 的行业标准库（OpenBIM），读写 IFC、构件属性、几何
#   ezdxf        —— DXF 读写与精确绘图（AutoCAD 原生格式的开放实现）
#   shapely      —— 平面几何计算（面积、长度、缓冲区、相交）
#   networkx     —— 关系网络（构件连接、工序依赖、关键路径）

def bim_open(path: str) -> dict:
    """读取 IFC 模型，给出真实的构件统计与楼层结构。"""
    import ifcopenshell
    import ifcopenshell.util.element as ue
    model = ifcopenshell.open(path)
    projects = model.by_type('IfcProject')
    proj = projects[0] if projects else None
    name = proj.Name if proj and proj.Name else os.path.basename(path)

    # 按 IFC 类型统计构件
    counts = {}
    for t in ('IfcWall', 'IfcWallStandardCase', 'IfcSlab', 'IfcBeam', 'IfcColumn',
              'IfcDoor', 'IfcWindow', 'IfcStair', 'IfcRoof', 'IfcSpace',
              'IfcBuildingStorey', 'IfcBuilding', 'IfcSite', 'IfcPipeSegment',
              'IfcDuctSegment', 'IfcCableCarrierSegment'):
        n = len(model.by_type(t))
        if n:
            counts[t] = n

    # 楼层
    storeys = []
    for st in model.by_type('IfcBuildingStorey'):
        elev = None
        try:
            elev = round(st.Elevation, 3) if st.Elevation is not None else None
        except Exception:
            pass
        storeys.append({'name': st.Name or '', 'elevation': elev})

    # 空间（房间）面积
    spaces = []
    for sp in model.by_type('IfcSpace')[:200]:
        area = None
        try:
            q = ue.get_psets(sp)
            for ps in q.values():
                for k, v in ps.items():
                    if 'Area' in k and isinstance(v, (int, float)):
                        area = round(float(v), 2)
                        break
                if area is not None:
                    break
        except Exception:
            pass
        spaces.append({'name': sp.Name or '', 'area': area})

    return {
        'file': path,
        'project': name,
        'schema': model.schema,
        'element_counts': counts,
        'total_elements': sum(counts.values()),
        'storeys': storeys,
        'space_count': len(spaces),
        'spaces': spaces[:60],
    }


def bim_list_elements(path: str, ifc_type: str = '', limit: int = 100) -> dict:
    """列出 IFC 构件及关键属性（用于检查、算量、导出清单）。"""
    import ifcopenshell
    import ifcopenshell.util.element as ue
    model = ifcopenshell.open(path)
    if ifc_type:
        elems = model.by_type(ifc_type)
    else:
        elems = model.by_type('IfcProduct')
    out = []
    for e in elems[:limit]:
        item = {'type': e.is_a(), 'guid': getattr(e, 'GlobalId', ''), 'name': getattr(e, 'Name', '') or ''}
        try:
            psets = ue.get_psets(e)
            flat = {}
            for psname, ps in psets.items():
                for k, v in ps.items():
                    if isinstance(v, (str, int, float)) and len(flat) < 12:
                        flat[k] = v
            item['properties'] = flat
        except Exception:
            pass
        out.append(item)
    return {'file': path, 'ifc_type': ifc_type or 'IfcProduct', 'returned': len(out), 'elements': out}


def dxf_draw(out_path: str, title: str, entities: list, layers: dict = None) -> dict:
    """用 ezdxf 直接生成 DXF 图纸（不依赖 AutoCAD，稳定可重复）。

    entities: [{"type":"line","start":[x,y],"end":[x,y],"layer":"..."},
               {"type":"lwpolyline","points":[[x,y],...],"closed":true},
               {"type":"text","text":"...","pos":[x,y],"height":5},
               {"type":"circle","center":[x,y],"r":10},
               {"type":"dim_linear","p1":[..],"p2":[..],"base":[..]}]
    """
    import ezdxf
    doc = ezdxf.new('R2018', setup=True)
    msp = doc.modelspace()

    # 中文字体，避免乱码
    try:
        doc.styles.add('CJK', font='simhei.ttf')
    except Exception:
        pass

    layer_defs = layers or {'图框': 7, '文字': 2, '图形': 3, '标注': 4}
    for lname, color in layer_defs.items():
        if lname not in doc.layers:
            doc.layers.add(lname, color=color)

    made = 0
    for e in entities:
        t = e.get('type')
        layer = e.get('layer', '图形')
        try:
            if t == 'line':
                msp.add_line(tuple(e['start']), tuple(e['end']), dxfattribs={'layer': layer})
            elif t == 'lwpolyline':
                msp.add_lwpolyline([tuple(p) for p in e['points']],
                                   close=bool(e.get('closed')), dxfattribs={'layer': layer})
            elif t == 'text':
                msp.add_text(str(e['text']), height=float(e.get('height', 5)),
                             dxfattribs={'layer': e.get('layer', '文字'), 'style': 'CJK'}) \
                   .set_placement(tuple(e['pos']))
            elif t == 'circle':
                msp.add_circle(tuple(e['center']), float(e['r']), dxfattribs={'layer': layer})
            elif t == 'dim_linear':
                dim = msp.add_linear_dim(base=tuple(e['base']), p1=tuple(e['p1']), p2=tuple(e['p2']),
                                         dxfattribs={'layer': '标注'})
                dim.render()
            made += 1
        except Exception as ex:
            raise BridgeError('绘制实体失败（%s）：%s' % (t, ex))

    # A3 图框
    if entities or title:
        for a, b in (((0, 0), (420, 0)), ((420, 0), (420, 297)),
                     ((420, 297), (0, 297)), ((0, 297), (0, 0))):
            msp.add_line(a, b, dxfattribs={'layer': '图框'})
        if title:
            msp.add_text(title, height=7, dxfattribs={'layer': '文字', 'style': 'CJK'}) \
               .set_placement((10, 278))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or '.', exist_ok=True)
    doc.saveas(out_path)
    return {'path': out_path, 'entities': made, 'layers': list(layer_defs.keys()),
            'size': os.path.getsize(out_path)}


def dxf_measure(path: str) -> dict:
    """精确几何测量：图层、线段总长、闭合面积、边界框。全部基于 DXF 原始坐标。"""
    import ezdxf
    from ezdxf import bbox
    from shapely.geometry import Polygon
    doc = ezdxf.readfile(path)
    msp = doc.modelspace()

    layer_len = {}
    layer_count = {}
    areas = []
    for e in msp:
        lay = getattr(e.dxf, 'layer', '0')
        layer_count[lay] = layer_count.get(lay, 0) + 1
        t = e.dxftype()
        try:
            if t == 'LINE':
                s, en = e.dxf.start, e.dxf.end
                d = ((en.x - s.x) ** 2 + (en.y - s.y) ** 2) ** 0.5
                layer_len[lay] = layer_len.get(lay, 0.0) + d
            elif t == 'LWPOLYLINE':
                pts = [(p[0], p[1]) for p in e.get_points('xy')]
                seg = sum(((pts[i + 1][0] - pts[i][0]) ** 2 + (pts[i + 1][1] - pts[i][1]) ** 2) ** 0.5
                          for i in range(len(pts) - 1))
                layer_len[lay] = layer_len.get(lay, 0.0) + seg
                if e.closed and len(pts) >= 3:
                    poly = Polygon(pts)
                    if poly.is_valid:
                        areas.append({'layer': lay, 'area': round(poly.area, 2)})
            elif t == 'CIRCLE':
                import math
                layer_len[lay] = layer_len.get(lay, 0.0) + 2 * math.pi * e.dxf.radius
        except Exception:
            continue

    ext = None
    try:
        b = bbox.extents(msp, fast=True)
        if b.has_data:
            ext = {'min': [round(b.extmin.x, 2), round(b.extmin.y, 2)],
                   'max': [round(b.extmax.x, 2), round(b.extmax.y, 2)],
                   'width': round(b.extmax.x - b.extmin.x, 2),
                   'height': round(b.extmax.y - b.extmin.y, 2)}
    except Exception:
        pass

    return {
        'file': path,
        'units': {0: '无单位', 1: '英寸', 2: '英尺', 4: '毫米', 5: '厘米', 6: '米'}.get(
            int(doc.header.get('$INSUNITS', 0)), str(doc.header.get('$INSUNITS', 0))),
        'layers': sorted(layer_count.keys()),
        'entity_count': sum(layer_count.values()),
        'layer_counts': layer_count,
        'layer_lengths': {k: round(v, 2) for k, v in layer_len.items()},
        'closed_areas': areas[:100],
        'total_area': round(sum(a['area'] for a in areas), 2),
        'extents': ext,
        'note': '数值 100% 基于 DXF 原始坐标，非视觉估算',
    }


def dxf_read_full(path: str, max_entities: int = 4000) -> dict:
    """完整读图：实体几何 + 图层 + 文字 + 尺寸 + 块，供画布 SVG 渲染与属性面板。
    坐标 100% 来自 DXF 原始值，不在渲染层重新量。实体数设上限防画布卡顿。"""
    import ezdxf
    from ezdxf import bbox
    doc = ezdxf.readfile(path)
    msp = doc.modelspace()

    entities = []   # 画布渲染: line / poly / circle / arc
    texts = []      # TEXT / MTEXT
    dims = []       # DIMENSION(读 measured / text_override)
    blocks = []     # INSERT + 块属性
    layer_count = {}
    layer_len = {}
    layer_color = {}
    n = 0
    for lay_obj in doc.layers:
        try:
            layer_color[lay_obj.dxf.name] = int(lay_obj.dxf.color)
        except Exception:
            pass

    for e in msp:
        lay = getattr(e.dxf, 'layer', '0')
        layer_count[lay] = layer_count.get(lay, 0) + 1
        t = e.dxftype()
        try:
            if t == 'LINE' and n < max_entities:
                s, en = e.dxf.start, e.dxf.end
                entities.append({'t': 'line', 'layer': lay,
                                 'p': [round(s.x, 2), round(s.y, 2), round(en.x, 2), round(en.y, 2)]})
                d = ((en.x - s.x) ** 2 + (en.y - s.y) ** 2) ** 0.5
                layer_len[lay] = layer_len.get(lay, 0.0) + d
                n += 1
            elif t == 'LWPOLYLINE' and n < max_entities:
                pts = [[round(p[0], 2), round(p[1], 2)] for p in e.get_points('xy')]
                entities.append({'t': 'poly', 'layer': lay, 'p': pts, 'closed': bool(e.closed)})
                seg = sum(((pts[i + 1][0] - pts[i][0]) ** 2 + (pts[i + 1][1] - pts[i][1]) ** 2) ** 0.5
                          for i in range(len(pts) - 1))
                layer_len[lay] = layer_len.get(lay, 0.0) + seg
                n += 1
            elif t == 'CIRCLE' and n < max_entities:
                c = e.dxf.center
                entities.append({'t': 'circle', 'layer': lay,
                                 'p': [round(c.x, 2), round(c.y, 2), round(e.dxf.radius, 2)]})
                import math
                layer_len[lay] = layer_len.get(lay, 0.0) + 2 * math.pi * e.dxf.radius
                n += 1
            elif t == 'ARC' and n < max_entities:
                c = e.dxf.center
                entities.append({'t': 'arc', 'layer': lay,
                                 'p': [round(c.x, 2), round(c.y, 2), round(e.dxf.radius, 2),
                                       round(float(e.dxf.start_angle), 2), round(float(e.dxf.end_angle), 2)]})
                n += 1
            elif t in ('TEXT', 'MTEXT') and len(texts) < 600:
                ins = getattr(e.dxf, 'insert', None)
                raw = e.dxf.text if t == 'TEXT' else getattr(e.dxf, 'text', '')
                if t == 'MTEXT':
                    raw = e.text
                texts.append({'layer': lay,
                              'pos': [round(ins.x, 2), round(ins.y, 2)] if ins else [0, 0],
                              'text': str(raw)[:200]})
            elif t == 'DIMENSION' and len(dims) < 600:
                val = None
                try:
                    val = e.get_measurement()
                except Exception:
                    val = e.dxf.get('actual_measurement', None)
                mp = getattr(e.dxf, 'text_midpoint', None)
                dims.append({'layer': lay,
                             'pos': [round(mp.x, 2), round(mp.y, 2)] if mp else [0, 0],
                             'measured': round(float(val), 2) if isinstance(val, (int, float)) else None,
                             'override': str(e.dxf.get('text', '')) or None})
            elif t == 'INSERT' and len(blocks) < 400:
                ins = e.dxf.insert
                attrs = []
                try:
                    for a in e.attribs:
                        attrs.append([str(a.dxf.tag), str(a.dxf.text)[:120]])
                except Exception:
                    pass
                blocks.append({'layer': lay, 'name': e.dxf.name,
                               'pos': [round(ins.x, 2), round(ins.y, 2)], 'attrs': attrs[:20]})
        except Exception:
            continue

    ext = None
    try:
        b = bbox.extents(msp, fast=True)
        if b.has_data:
            ext = {'min': [round(b.extmin.x, 2), round(b.extmin.y, 2)],
                   'max': [round(b.extmax.x, 2), round(b.extmax.y, 2)],
                   'width': round(b.extmax.x - b.extmin.x, 2),
                   'height': round(b.extmax.y - b.extmin.y, 2)}
    except Exception:
        pass

    units = {0: '无单位', 1: '英寸', 2: '英尺', 4: '毫米', 5: '厘米', 6: '米'}.get(
        int(doc.header.get('$INSUNITS', 0)), str(doc.header.get('$INSUNITS', 0)))
    return {
        'file': path, 'units': units,
        'layers': sorted(layer_count.keys()), 'layer_counts': layer_count,
        'layer_lengths': {k: round(v, 2) for k, v in layer_len.items()},
        'layer_colors': layer_color,
        'entities': entities, 'entity_count': sum(layer_count.values()),
        'rendered': len(entities), 'texts': texts, 'dims': dims, 'blocks': blocks,
        'extents': ext,
        'note': '实体坐标 100% 基于 DXF 原始值，渲染层不重新量尺寸',
    }


def cad_draw_any(out_path: str, title: str, entities: list) -> dict:
    """统一绘图入口：优先生成 DXF（稳定）；需要 DWG 时再经 accoreconsole 转换。"""
    return dxf_draw(out_path, title, entities)


# ---------------------------------------------------------------- AutoCAD COM

def acad_connect():
    """连接 AutoCAD。

    实测：GetActiveObject 拿到的对象调 Documents.Add 会报 `<unknown>.Add`，
    必须用 Dispatch 取到带类型信息的实例；首次启动还需等它就绪，故带重试。
    """
    import win32com.client as win32
    import pythoncom
    pythoncom.CoInitialize()
    last = None
    for attempt in range(3):
        try:
            acad = win32.Dispatch('AutoCAD.Application.24')
            acad.Visible = True
            # 触碰一次属性，确认 COM 已就绪
            _ = acad.Version
            return acad
        except Exception as e:
            last = e
            time.sleep(2.0 + attempt * 2.0)
    raise BridgeError('无法连接 AutoCAD（请确认已安装并能正常启动）：' + str(last))


def _open_doc(acad, path: str):
    """打开图纸，带重试（AutoCAD 首次打开文件较慢）。"""
    last = None
    for attempt in range(3):
        try:
            return acad.Documents.Open(path)
        except Exception as e:
            last = e
            time.sleep(1.5 + attempt)
    raise BridgeError('AutoCAD 打开图纸失败：' + path + '（' + str(last) + '）')


def cad_new_drawing(out_path: str, title: str, blocks: list) -> dict:
    """用 AutoCAD COM 新建图纸：写图框标题、图层、简单几何，另存 DWG。

    blocks: [{"type":"line","p1":[x,y],"p2":[x,y]}, {"type":"text","pos":[x,y],"text":"..."},
             {"type":"circle","center":[x,y],"r":100}]
    """
    acad = acad_connect()
    doc = acad.Documents.Add()
    time.sleep(0.5)
    msp = doc.ModelSpace
    draw = []
    try:
        # 图层
        for name, color in (('TK-图框', 7), ('TK-文字', 2), ('TK-图形', 3)):
            try:
                lay = doc.Layers.Add(name)
                lay.color = color
            except Exception:
                pass
        # 图框（A3 420x297）
        pts = [(0, 0), (420, 0), (420, 297), (0, 297), (0, 0)]
        for i in range(len(pts) - 1):
            msp.AddLine(pts[i], pts[i + 1]).Layer = 'TK-图框'
        for b in blocks:
            t = b.get('type')
            if t == 'line':
                msp.AddLine(tuple(b['p1']), tuple(b['p2'])).Layer = 'TK-图形'
                draw.append('line')
            elif t == 'text':
                msp.AddText(b['text'], tuple(b['pos']), float(b.get('height', 5))).Layer = 'TK-文字'
                draw.append('text')
            elif t == 'circle':
                msp.AddCircle(tuple(b['center']), float(b['r'])).Layer = 'TK-图形'
                draw.append('circle')
        if title:
            msp.AddText(title, (10, 275), 7).Layer = 'TK-文字'
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        doc.SaveAs(out_path)
        saved = doc.FullName
        return {'path': saved, 'entities': len(draw), 'blocks': len(blocks)}
    finally:
        try:
            doc.Close(True)
        except Exception:
            pass


def cad_insert_dwg(host_dxf: str, block_paths: list, out_path: str) -> dict:
    """把品茗节点详图作为外部参照/图块插入到宿主图纸，另存。"""
    acad = acad_connect()
    acad.Visible = True
    doc = acad.Documents.Open(host_dxf)
    msp = doc.ModelSpace
    inserted, failed = [], []
    x = 0.0
    for p in block_paths:
        try:
            blk = doc.Blocks.Add((x, 0), os.path.basename(p))
            request = 'INSERT' if False else None
            # 用 InsertBlock 插入外部 DWG
            msp.InsertBlock((x, 0, 0), p, 1.0, 1.0, 1.0, 0.0)
            inserted.append(p)
            x += 500.0
        except Exception as e:
            failed.append({'path': p, 'error': str(e)})
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    doc.SaveAs(out_path)
    doc.Close(True)
    return {'path': out_path, 'inserted': len(inserted), 'failed': failed}


def cad_to_pdf(dwg_path: str, pdf_path: str) -> dict:
    acad = acad_connect()
    acad.Visible = True
    doc = acad.Documents.Open(dwg_path)
    try:
        os.makedirs(os.path.dirname(os.path.abspath(pdf_path)), exist_ok=True)
        doc.Export(pdf_path, 'PDF', True)
    finally:
        doc.Close(False)
    if not os.path.isfile(pdf_path):
        raise BridgeError('CAD 导出 PDF 失败')
    return {'path': pdf_path, 'size': os.path.getsize(pdf_path)}


# ---------------------------------------------------------------- 入口

def ddc_skill_index() -> dict:
    """DDC 开源技能库索引（231 个技能，11 个领域）。"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ddc_index.json')
    if not os.path.isfile(p):
        raise BridgeError('未找到 DDC 技能索引：' + p)
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


def ddc_find(query: str, domain: str = '', limit: int = 20) -> dict:
    """按中文/英文关键词检索 DDC 技能，可按领域过滤。"""
    idx = ddc_skill_index()
    pool = idx['skills']
    if domain:
        pool = [s for s in pool if domain in s['domain']]
    q = (query or '').strip().lower()
    terms = expand_query(q)
    scored = []
    for s in pool:
        text = (s['id'] + ' ' + s['title'] + ' ' + s['domain']).lower()
        sc = 0
        if q:
            for t in terms:
                st = score_match(text, t)
                if st > sc:
                    sc = st
            if q in s['domain'].lower():
                sc += 30
        else:
            sc = 1
        if sc > 0:
            scored.append((sc, s))
    scored.sort(key=lambda x: -x[0])
    hits = [dict(s, score=sc) for sc, s in scored[:limit]]
    return {'total': idx['total'], 'by_domain': idx['by_domain'],
            'filtered': len(pool), 'returned': len(hits), 'items': hits}


def ddc_skill_detail(skill_id: str) -> dict:
    """读某个 DDC 技能的完整 SKILL.md 正文（供 Agent 按需加载）。"""
    root = os.path.expanduser(r'~\.dsh\skills')
    p = os.path.join(root, skill_id, 'SKILL.md')
    if not os.path.isfile(p):
        raise BridgeError('技能不存在：' + skill_id + '（可先用 ddc_find 检索正确 id）')
    with open(p, encoding='utf-8') as fh:
        txt = fh.read()
    # 去掉 frontmatter，返回正文
    if txt.startswith('---'):
        end = txt.find('\n---', 4)
        if end > 0:
            body = txt[end + 4:]
        else:
            body = txt
    else:
        body = txt
    return {'id': skill_id, 'size': len(body), 'body': body[:30000],
            'truncated': len(body) > 30000}


# 中→英 工程术语映射：让中文查询也能命中英文技能标题
ZH_EN_TERMS = {
    '碰撞': 'clash', '算量': 'qto quantity takeoff', '工程量': 'qto quantity',
    '造价': 'cost cwicr', '估算': 'estimat', '清单': 'boq takeoff',
    '进度': 'schedule gantt', '计划': 'schedule plan', '延误': 'delay',
    '关键线路': 'critical-path', '甘特': 'gantt',
    '图纸': 'drawing cad', '模型': 'bim model', '构件': 'element bim',
    '数据提取': 'extraction ifc-to-excel', '转换': 'convert converter',
    '安全': 'safety', '隐患': 'hazard', '检查': 'inspection',
    '质量': 'quality', '缺陷': 'defect', '整改': 'ncr',
    '碳': 'carbon co2', '能耗': 'energy', '绿建': 'leed green',
    '资料': 'document', '报审': 'submittal', '竣工': 'closeout as-built',
    '会议': 'meeting-minutes', '纪要': 'minutes',
    '变更': 'change-order', '索赔': 'claim', '付款': 'payment', '资金': 'cash',
    '物资': 'material', '采购': 'procure', '设备': 'equipment',
    '劳务': 'labor', '人工': 'labor',
    '风险': 'risk', '合同': 'contract', '条款': 'clause',
    '照片': 'photo', '现场': 'site', '无人机': 'drone', '天气': 'weather',
    '看板': 'dashboard kpi', '报表': 'report', '报告': 'report',
    '预测': 'predict forecast', '机器学习': 'ml model',
    '传感器': 'sensor iot', '数字孪生': 'digital-twin',
    '预制': 'prefab', '装配': 'prefab modular',
    '校验': 'validat check', '规则': 'rules',
    '成本': 'cost', '预算': 'budget', '偏差': 'variance',
    '资源': 'resource', '产能': 'capacity',
    '模板': 'template', '文档': 'docx pdf', '幻灯片': 'pptx',
    '邮件': 'email', '语音': 'voice', '任务': 'task',
}


def expand_query(query: str) -> list:
    """把中文查询扩展出英文同义词，提高命中率。"""
    q = (query or '').strip().lower()
    terms = [q] if q else []
    for zh, en in ZH_EN_TERMS.items():
        if zh in q:
            terms.extend(en.split())
    # 也支持反向：英文查中文
    for zh, en in ZH_EN_TERMS.items():
        if any(w and w in q for w in en.split()):
            terms.append(zh)
    seen = []
    for t in terms:
        if t and t not in seen:
            seen.append(t)
    return seen


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    if len(sys.argv) < 2:
        result({'ok': False, 'error': '缺少 request'})
        return 2
    arg = sys.argv[1]
    try:
        if os.path.isfile(arg) and arg.lower().endswith('.json'):
            with open(arg, 'r', encoding='utf-8-sig') as fh:
                req = json.load(fh)
        else:
            req = json.loads(arg)
    except Exception as e:
        result({'ok': False, 'error': '参数解析失败：' + str(e)})
        return 2

    op = req.get('op', 'capabilities')
    try:
        if op == 'capabilities':
            result({'ok': True, 'data': capabilities()})
        elif op == 'search':
            result({'ok': True, 'data': search_assets(req.get('kind', ''), req.get('query', ''), int(req.get('limit', 20)))})
        elif op == 'archive':
            result({'ok': True, 'data': build_archive(req.get('template', ''), req.get('out_dir', ''), int(req.get('level', 3)))})
        elif op == 'rtf2docx':
            rtf_to_docx(req['path'], req['out'])
            result({'ok': True, 'data': {'out': req['out']}})
        elif op == 'rtf2text':
            result({'ok': True, 'data': {'text': rtf_to_text(req['path'])[:8000]}})
        elif op == 'bim':
            result({'ok': True, 'data': bim_open(req['path'])})
        elif op == 'bim_elements':
            result({'ok': True, 'data': bim_list_elements(req['path'], req.get('ifc_type', ''), int(req.get('limit', 100)))})
        elif op == 'dxf_draw':
            result({'ok': True, 'data': dxf_draw(req['out'], req.get('title', ''), req.get('entities', []), req.get('layers'))})
        elif op == 'dxf_measure':
            result({'ok': True, 'data': dxf_measure(req['path'])})
        elif op == 'dxf_read':
            result({'ok': True, 'data': dxf_read_full(req['path'], int(req.get('max_entities', 4000)))})
        elif op == 'ddc_find':
            result({'ok': True, 'data': ddc_find(req.get('query', ''), req.get('domain', ''), int(req.get('limit', 20)))})
        elif op == 'ddc_detail':
            result({'ok': True, 'data': ddc_skill_detail(req.get('id', ''))})
        elif op == 'ddc_index':
            result({'ok': True, 'data': ddc_skill_index()})
        elif op == 'cad_new':
            result({'ok': True, 'data': cad_new_drawing(req['out'], req.get('title', ''), req.get('blocks', []))})
        elif op == 'cad_pdf':
            result({'ok': True, 'data': cad_to_pdf(req['path'], req['out'])})
        elif op == 'cad_insert':
            result({'ok': True, 'data': cad_insert_dwg(req['host'], req.get('blocks', []), req['out'])})
        elif op == 'cad_model':
            import cad_to_model
            result({'ok': True, 'data': cad_to_model.run_request(req)})
        else:
            raise BridgeError('未知 op：' + op)
        return 0
    except BridgeError as e:
        result({'ok': False, 'error': str(e)})
        return 1
    except Exception as e:
        result({'ok': False, 'error': str(e), 'trace': traceback.format_exc()[-1000:]})
        return 1


if __name__ == '__main__':
    sys.exit(main())
