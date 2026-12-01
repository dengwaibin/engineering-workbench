# -*- coding: utf-8 -*-
"""cad_to_model.py — CAD 图纸自动建模内核

管线：DWG→DXF(可选自动转换) → 提取闭合轮廓(ezdxf+shapely) → 拉伸/旋转重建(trimesh)
      → GLB + STL + report.json + viewer.html(自包含查看器)

设计原则：
  1) DWG 是二进制闭源格式，先转 DXF 再建模，不直接解析 DWG。
  2) 精确几何来自 ezdxf 原始坐标；图框/标注图层默认排除，避免把图框当成模型。
  3) 输出纯开源格式（GLB/STL），three.js 浏览器在线查看，不依赖任何商业软件。

可由 software_bridge.py 以 import 方式调用，也可独立运行：
  python cad_to_model.py <request.json>
"""
from __future__ import annotations

import base64
import json
import math
import os
import subprocess
import sys
import time
import traceback
from collections import defaultdict


class ModelError(Exception):
    pass


# 按图层着色（建模体块按图层区分）
LAYER_COLORS = [
    0x4A90D9, 0xE67E22, 0x2ECC71, 0x9B59B6,
    0xE74C3C, 0x1ABC9C, 0xF1C40F, 0x34495E,
    0xE84393, 0x00B894, 0x6C5CE7, 0xD35400,
]

# 默认排除的图层（图框、标注、文字、辅助线）——这些不是建模对象
DEFAULT_EXCLUDE_KEYWORDS = (
    "图框", "边框", "标题栏", "图签", "标注", "尺寸", "文字", "说明", "轴号",
    "辅助", "参考", "构造", "defpoints", "dimension", "text", "note", "title",
    "frame", "border", "hatch", "填充",
)


def _norm(s):
    return str(s or "").strip().lower()


def dwg_to_dxf(dwg_path: str, dxf_path: str = "", timeout: int = 120) -> str:
    """用 AutoCAD accoreconsole 把 DWG 转 DXF（轮询产物，不死等进程退出）。"""
    import tempfile
    if not os.path.isfile(dwg_path):
        raise ModelError("DWG 文件不存在：" + dwg_path)
    if not dxf_path:
        dxf_path = os.path.splitext(dwg_path)[0] + ".dxf"
    ac = r"C:\Program Files\Autodesk\AutoCAD 2023\acad.exe"
    console = os.path.join(os.path.dirname(ac), "accoreconsole.exe")
    if not os.path.isfile(console):
        raise ModelError("找不到 accoreconsole.exe，无法自动转 DXF；请先用 AutoCAD 另存为 DXF。")
    # DXFOUT 需要：文件名、精度(16)。用绝对路径并加引号，换行用 \n。
    scr = os.path.join(tempfile.gettempdir(), "dsh_dwg2dxf_%d.scr" % int(time.time() * 1000))
    with open(scr, "w", encoding="utf-8", newline="") as fh:
        fh.write('_.DXFOUT\n"%s"\n16\n_.QUIT\n' % dxf_path.replace("\\", "/"))
    try:
        proc = subprocess.Popen(
            [console, "/i", dwg_path, "/s", scr],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, windowsHide=True,
        )
        deadline = time.time() + timeout
        while time.time() < deadline:
            if os.path.isfile(dxf_path) and os.path.getsize(dxf_path) > 1000:
                time.sleep(0.4)  # 等写盘完成
                return dxf_path
            if proc.poll() is not None and (not os.path.isfile(dxf_path) or os.path.getsize(dxf_path) <= 1000):
                break
            time.sleep(0.5)
        if os.path.isfile(dxf_path) and os.path.getsize(dxf_path) > 1000:
            return dxf_path
        raise ModelError("DWG 转 DXF 超时或失败；请在 AutoCAD 中手动另存为 DXF 后重试。")
    finally:
        try:
            if proc.poll() is None:
                proc.kill()
        except Exception:
            pass
        try:
            os.remove(scr)
        except Exception:
            pass


def extract_profiles(path, include_layers=None, exclude_layers=None,
                     min_area=1000.0, auto_exclude=True):
    """从 DXF 提取闭合轮廓，按图层分组。返回 {layer: [shapely.Polygon, ...]}。"""
    import ezdxf
    from shapely.geometry import Polygon, LineString
    from shapely.ops import polygonize

    doc = ezdxf.readfile(path)
    msp = doc.modelspace()
    inc = set(_norm(x) for x in (include_layers or []))
    exc = set(_norm(x) for x in (exclude_layers or []))

    def _skip(lay):
        n = _norm(lay)
        if inc and n not in inc:
            return True
        if n in exc:
            return True
        if auto_exclude:
            for kw in DEFAULT_EXCLUDE_KEYWORDS:
                if kw in n:
                    return True
        return False

    profiles = defaultdict(list)

    # ① 显式闭合多段线 / 圆
    for e in msp:
        lay = getattr(e.dxf, "layer", "0")
        if _skip(lay):
            continue
        t = e.dxftype()
        pts = None
        closed = False
        if t == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in e.get_points("xy")]
            closed = bool(e.closed)
        elif t == "POLYLINE":
            try:
                pts = [(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
                closed = bool(e.is_closed)
            except Exception:
                pts = None
        elif t == "CIRCLE":
            c, r = e.dxf.center, e.dxf.radius
            pts = [(c.x + r * math.cos(2 * math.pi * i / 48),
                    c.y + r * math.sin(2 * math.pi * i / 48)) for i in range(48)]
            closed = True
        if pts and closed and len(pts) >= 3:
            try:
                p = Polygon(pts)
                if p.is_valid and min_area <= p.area < 1e13:
                    profiles[lay].append(p)
            except Exception:
                continue

    # ② 线段网络 polygonize 兜底（墙线常是散开的 LINE，未显式闭合）
    segs = defaultdict(list)
    for e in msp:
        lay = getattr(e.dxf, "layer", "0")
        if _skip(lay):
            continue
        t = e.dxftype()
        if t == "LINE":
            segs[lay].append(((e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)))
        elif t == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in e.get_points("xy")]
            for a, b in zip(pts, pts[1:]):
                segs[lay].append((a, b))
    for lay, ss in segs.items():
        if len(ss) < 3:
            continue
        try:
            for p in polygonize([LineString(s) for s in ss]):
                if p.is_valid and min_area <= p.area < 1e13:
                    profiles[lay].append(p)
        except Exception:
            continue

    # ③ 同图层内按面积去重（显式闭合与 polygonize 可能重复捕获同一区域）
    cleaned = {}
    for lay, polys in profiles.items():
        seen = []
        uniq = []
        for p in sorted(polys, key=lambda x: -x.area):
            if any(abs(p.area - q.area) < max(1.0, q.area * 0.001)
                   and p.centroid.distance(q.centroid) < 1.0
                   for q in seen):
                continue
            seen.append(p)
            uniq.append(p)
        if uniq:
            cleaned[lay] = uniq

    unit = {0: "无单位", 1: "英寸", 2: "英尺", 4: "毫米", 5: "厘米", 6: "米"}.get(
        int(doc.header.get("$INSUNITS", 0)), str(doc.header.get("$INSUNITS", 0)))
    return cleaned, unit, len(list(msp))


def build_scene(profiles, height=3000.0, base_z=0.0, mode="extrude"):
    """把闭合轮廓重建为 3D 场景。mode: extrude(建筑体块) / stack(按图层逐层堆叠)。"""
    import numpy as np
    import trimesh

    scene = trimesh.Scene()
    stats = []
    layers = sorted(profiles.keys())
    z = float(base_z)
    for idx, lay in enumerate(layers):
        meshes = []
        for poly in profiles[lay]:
            try:
                if mode == "stack":
                    m = trimesh.creation.extrude_polygon(poly, height)
                    # 逐层堆叠时把每层平移到不同 Z
                    m.apply_translation((0, 0, z))
                else:
                    m = trimesh.creation.extrude_polygon(poly, height)
                meshes.append(m)
            except Exception:
                continue
        if not meshes:
            continue
        merged = meshes[0] if len(meshes) == 1 else trimesh.util.concatenate(meshes)
        color = LAYER_COLORS[idx % len(LAYER_COLORS)]
        rgba = np.array([
            (color >> 16) & 255, (color >> 8) & 255, color & 255, 255
        ], dtype=np.uint8)
        try:
            merged.visual = trimesh.visual.ColorVisuals(
                mesh=merged, face_colors=np.tile(rgba, (len(merged.faces), 1)))
        except Exception:
            pass
        scene.add_geometry(merged, node_name=str(lay))
        stats.append({
            "layer": lay,
            "profiles": len(meshes),
            "area_per_layer": round(sum(p.area for p in profiles[lay]), 2),
            "watertight": bool(merged.is_watertight),
            "volume": round(float(merged.volume), 2),
        })
        if mode == "stack":
            z += float(height)
    return scene, stats


def scene_to_inline(scene):
    """把 trimesh 场景导出为可直接内嵌的 {vertices,faces,color} 图层数组，
    绕开第三方 GLBLoader 的解析缺陷，viewer 用 BufferGeometry 直接建 mesh。"""
    layers = []
    for name, geom in scene.geometry.items():
        try:
            verts = [round(float(x), 3) for v in geom.vertices for x in v]
            faces = [int(i) for f in geom.faces for i in f]
            if not verts or not faces:
                continue
            color = [0.35, 0.6, 0.9]
            try:
                fc = geom.visual.face_colors
                if fc is not None and len(fc):
                    color = [round(int(fc[0][0]) / 255.0, 3),
                             round(int(fc[0][1]) / 255.0, 3),
                             round(int(fc[0][2]) / 255.0, 3)]
            except Exception:
                pass
            layers.append({"name": str(name), "vertices": verts,
                           "faces": faces, "color": color})
        except Exception:
            continue
    return layers


VIEWER_TPL = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>__TITLE__ · CAD 自动建模在线查看</title>
<style>body{margin:0;overflow:hidden;background:#1e2229;font-family:system-ui,"Microsoft YaHei",sans-serif}
#hud{position:fixed;left:16px;top:16px;color:#e8e8e8;background:rgba(0,0,0,.45);padding:12px 16px;border-radius:8px;font-size:13px;line-height:1.7;z-index:9}
#hud b{color:#7fd1ff} #tip{position:fixed;right:16px;bottom:16px;color:#aaa;font-size:12px;z-index:9}</style>
<script>__THREEJS__</script>
<script>__ORBIT__</script>
</head><body>
<div id="hud"><b>CAD 自动建模</b><br>图层数：__LAYERS__<br>轮廓数：__PROFILES__<br>拉伸高度：__HEIGHT__ mm<br>单位：__UNIT__</div>
<div id="tip">左键旋转 · 滚轮缩放 · 右键平移（完全离线，无需联网）</div>
<script>
const scene=new THREE.Scene(); scene.background=new THREE.Color(0x1e2229);
const camera=new THREE.PerspectiveCamera(50,innerWidth/innerHeight,0.1,1e8);
scene.add(new THREE.AmbientLight(0xffffff,1.0));
const dl=new THREE.DirectionalLight(0xffffff,1.4); dl.position.set(1,1.4,0.8); scene.add(dl);
const dl2=new THREE.DirectionalLight(0xffffff,0.5); dl2.position.set(-1,0.5,-1); scene.add(dl2);
const renderer=new THREE.WebGLRenderer({antialias:true}); renderer.setSize(innerWidth,innerHeight); document.body.appendChild(renderer.domElement);
const controls=new THREE.OrbitControls(camera,renderer.domElement);
const LAYERS=__LAYERDATA__;
try {
  const group=new THREE.Group();
  LAYERS.forEach(L=>{
    const geo=new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(L.vertices,3));
    geo.setIndex(L.faces);
    geo.computeVertexNormals();
    const mat=new THREE.MeshStandardMaterial({color:new THREE.Color(L.color[0],L.color[1],L.color[2]),roughness:0.6,metalness:0.05,side:THREE.DoubleSide});
    const mesh=new THREE.Mesh(geo,mat); mesh.name=L.name; group.add(mesh);
    const edge=new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({color:0x0a1018,transparent:true,opacity:0.55}));
    group.add(edge);
  });
  scene.add(group);
  const box=new THREE.Box3().setFromObject(group); const c=box.getCenter(new THREE.Vector3()); const s=box.getSize(new THREE.Vector3());
  const d=Math.max(s.x,s.y,s.z)||1000;
  const grid=new THREE.GridHelper(d*1.5,20,0x556677,0x39424e);
  grid.position.set(c.x, box.min.y-1, c.z); scene.add(grid);
  controls.target.copy(c);
  camera.position.set(c.x+d*0.85,c.y+d*0.7,c.z+d*0.85); camera.near=Math.max(0.1,d/1e4); camera.far=d*100; camera.updateProjectionMatrix();
} catch(e){document.getElementById('hud').innerHTML+='<br><span style="color:#ff8a8a">加载失败：'+e+'</span>';}
addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight)});
(function animate(){requestAnimationFrame(animate);controls.update();renderer.render(scene,camera)})();
</script></body></html>"""


def model_from_dxf(path, out_dir, height=3000.0, mode="extrude",
                   include_layers=None, exclude_layers=None, min_area=1000.0,
                   auto_exclude=True, embed_viewer=True, title=""):
    """主入口：DXF → 3D 模型。返回产物清单与校验报告。"""
    if not os.path.isfile(path):
        raise ModelError("DXF 文件不存在：" + path)
    os.makedirs(out_dir, exist_ok=True)
    profiles, unit, entity_count = extract_profiles(
        path, include_layers, exclude_layers, min_area, auto_exclude)
    if not profiles:
        raise ModelError(
            "没有提取到可建模的闭合轮廓。可能原因：全部图元在排除图层（图框/标注）、"
            "图纸确实没有闭合区域、或 min_area 过大。可试 include_layers 指定图层或调小 min_area。")
    scene, stats = build_scene(profiles, height=height, mode=mode)
    if len(scene.geometry) == 0:
        raise ModelError("轮廓提取成功但三维重建失败（可能是自相交多边形）。")

    glb = os.path.join(out_dir, "model.glb")
    stl = os.path.join(out_dir, "model.stl")
    scene.export(glb)
    try:
        scene.export(stl)
    except Exception:
        stl = ""
    bbox = scene.bounds
    report = {
        "source": os.path.abspath(path),
        "unit_in_dxf": unit,
        "mode": mode,
        "extrude_height": height,
        "entity_count_in_dxf": entity_count,
        "layers_modeled": len(profiles),
        "profiles_total": sum(len(v) for v in profiles.values()),
        "per_layer": stats,
        "scene_bbox": {
            "min": [round(float(x), 2) for x in bbox[0]],
            "max": [round(float(x), 2) for x in bbox[1]],
        },
        "watertight_all": all(s["watertight"] for s in stats),
        "total_volume": round(sum(s["volume"] for s in stats), 2),
        "outputs": {"glb": glb, "stl": stl or None},
        "note": "几何 100% 来自 DXF 原始坐标；DWG 已按流程先转 DXF；单位为 DXF 原始单位（mm 需按 $INSUNITS 核对）。",
    }
    with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    viewer = ""
    if embed_viewer:
        try:
            # 直接内嵌顶点/面数据（绕开 GLBLoader），three.js vendor 也内嵌，完全离线
            layer_data = scene_to_inline(scene)
            vendor_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")
            def _vendor(name):
                p = os.path.join(vendor_dir, name)
                if os.path.isfile(p):
                    with open(p, "r", encoding="utf-8") as vf:
                        return vf.read()
                return ""
            html = (VIEWER_TPL
                    .replace("__TITLE__", os.path.splitext(os.path.basename(path))[0])
                    .replace("__LAYERS__", str(len(profiles)))
                    .replace("__PROFILES__", str(report["profiles_total"]))
                    .replace("__HEIGHT__", str(height))
                    .replace("__UNIT__", str(unit))
                    .replace("__THREEJS__", _vendor("three.min.js"))
                    .replace("__ORBIT__", _vendor("OrbitControls.js"))
                    .replace("__LAYERDATA__", json.dumps(layer_data, ensure_ascii=False)))
            viewer = os.path.join(out_dir, "viewer.html")
            with open(viewer, "w", encoding="utf-8") as fh:
                fh.write(html)
        except Exception as e:
            report["viewer_error"] = str(e)
    report["outputs"]["viewer"] = viewer or None
    with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    return report


def run_request(req):
    """桥接入口：参数同 model_from_dxf，另支持 input 为 .dwg 时自动转换。"""
    src = str(req.get("path") or req.get("input") or "")
    if not src:
        raise ModelError("缺少 path 参数（DXF/DWG 文件路径）")
    ext = os.path.splitext(src)[1].lower()
    tmp_dxf = ""
    if ext == ".dwg":
        tmp_dxf = os.path.join(os.path.dirname(src),
                               os.path.splitext(os.path.basename(src))[0] + "_dsh_conv.dxf")
        src = dwg_to_dxf(src, tmp_dxf)
    elif ext != ".dxf":
        raise ModelError("仅支持 .dxf / .dwg，收到：" + ext)
    out_dir = str(req.get("out_dir") or os.path.join(os.path.dirname(src), "model_output"))
    return model_from_dxf(
        src, out_dir,
        height=float(req.get("height", 3000)),
        mode=str(req.get("mode", "extrude")),
        include_layers=req.get("include_layers"),
        exclude_layers=req.get("exclude_layers"),
        min_area=float(req.get("min_area", 1000)),
        auto_exclude=bool(req.get("auto_exclude", True)),
        embed_viewer=bool(req.get("embed_viewer", True)),
        title=str(req.get("title", "")),
    )


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "error": "缺少 request"}, ensure_ascii=False))
        return 2
    try:
        arg = sys.argv[1]
        req = json.load(open(arg, "r", encoding="utf-8-sig")) if os.path.isfile(arg) and arg.lower().endswith(".json") else json.loads(arg)
        report = run_request(req)
        print(json.dumps({"ok": True, "data": report}, ensure_ascii=False))
        return 0
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e), "trace": traceback.format_exc()[-1200:]}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
