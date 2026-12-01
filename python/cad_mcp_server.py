# -*- coding: utf-8 -*-
"""cad_mcp_server.py — CAD 读图与自动建模 MCP Server（stdio）

把 engineering-workbench 的 CAD 能力以标准 Model Context Protocol 暴露，
任何 MCP 客户端（Claude Desktop / DeepSeek Harness / Cline 等）都能调用。

提供的工具：
  cad_capabilities   —— 本机 CAD 能力自检
  cad_read_info      —— 读 DXF：图层/实体/闭合区域/边界框（精确坐标）
  cad_extract_profiles —— 提取闭合轮廓并按图层统计（建模前置检查）
  cad_dwg_to_dxf     —— DWG 转 DXF（AutoCAD accoreconsole）
  cad_to_model       —— 图纸自动重建 3D（GLB+STL+viewer+report）

启动：
  python cad_mcp_server.py
在 MCP 客户端配置为 stdio server（见同目录 README 或 MCP_SETUP.md）。
"""
from __future__ import annotations

import json
import os
import sys

# 复用同目录的建模内核与桥接内核
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    sys.stderr.write("需要 MCP SDK：pip install \"mcp>=1.0,<2\"\n")
    sys.exit(2)

import cad_to_model

mcp = FastMCP("cad-modeling")


def _j(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


@mcp.tool()
def cad_capabilities() -> str:
    """检查本机 CAD 读图与自动建模能力：DXF/BIM/几何库、建模三角化引擎、AutoCAD 转换器是否就绪。"""
    caps = {"dxf_read": False, "geometry": False, "model_3d": False,
            "triangulate": False, "dwg_convert": False, "mcp": True}
    detail = {}
    try:
        import ezdxf
        caps["dxf_read"] = True
        detail["ezdxf"] = ezdxf.__version__
    except Exception as e:
        detail["ezdxf"] = "缺失：" + str(e)
    try:
        import shapely
        caps["geometry"] = True
        detail["shapely"] = shapely.__version__
    except Exception as e:
        detail["shapely"] = "缺失：" + str(e)
    try:
        import trimesh
        caps["model_3d"] = True
        detail["trimesh"] = trimesh.__version__
    except Exception as e:
        detail["trimesh"] = "缺失：" + str(e)
    try:
        import mapbox_earcut
        caps["triangulate"] = True
        detail["triangulate"] = "mapbox-earcut 就绪"
    except Exception:
        try:
            import triangle
            caps["triangulate"] = True
            detail["triangulate"] = "triangle 就绪"
        except Exception:
            detail["triangulate"] = "缺失：pip install mapbox-earcut"
    ac = r"C:\Program Files\Autodesk\AutoCAD 2023\acad.exe"
    console = os.path.join(os.path.dirname(ac), "accoreconsole.exe")
    caps["dwg_convert"] = os.path.isfile(console)
    detail["autocad_console"] = console if caps["dwg_convert"] else "未找到 accoreconsole.exe"
    return _j({"ok": True, "capabilities": caps, "detail": detail})


@mcp.tool()
def cad_read_info(path: str) -> str:
    """读取 DXF 图纸的精确信息：单位、图层清单、实体统计、闭合区域面积、边界框。数值 100% 来自 DXF 原始坐标。

    Args:
        path: DXF 文件的绝对路径
    """
    if not os.path.isfile(path):
        return _j({"ok": False, "error": "文件不存在：" + path})
    try:
        import software_bridge
        data = software_bridge.dxf_measure(path)
        return _j({"ok": True, "data": data})
    except Exception as e:
        return _j({"ok": False, "error": str(e)})


@mcp.tool()
def cad_extract_profiles(path: str, include_layers: list[str] | None = None,
                         exclude_layers: list[str] | None = None,
                         min_area: float = 1000.0, auto_exclude: bool = True) -> str:
    """提取 DXF 的闭合轮廓并按图层统计，用于建模前的可行性检查（不生成模型）。

    Args:
        path: DXF 文件绝对路径
        include_layers: 只统计这些图层，缺省全部
        exclude_layers: 额外排除的图层
        min_area: 最小轮廓面积阈值（图纸单位平方，默认 1000）
        auto_exclude: 是否自动排除图框/标注/文字图层，默认 true
    """
    if not os.path.isfile(path):
        return _j({"ok": False, "error": "文件不存在：" + path})
    try:
        profiles, unit, entity_count = cad_to_model.extract_profiles(
            path, include_layers, exclude_layers, min_area, auto_exclude)
        summary = {lay: {"count": len(polys),
                         "total_area": round(sum(p.area for p in polys), 2)}
                   for lay, polys in profiles.items()}
        return _j({"ok": True, "unit": unit, "entity_count": entity_count,
                   "layer_count": len(profiles), "profiles_total": sum(len(v) for v in profiles.values()),
                   "layers": summary})
    except Exception as e:
        return _j({"ok": False, "error": str(e)})


@mcp.tool()
def cad_dwg_to_dxf(path: str, out_path: str = "", timeout: int = 120) -> str:
    """把 DWG 转成 DXF（本机 AutoCAD accoreconsole）。DWG 是闭源二进制，建模前必须先转 DXF。

    Args:
        path: DWG 文件绝对路径
        out_path: 输出 DXF 路径，缺省为同目录同名 .dxf
        timeout: 转换超时秒数，默认 120
    """
    try:
        dxf = cad_to_model.dwg_to_dxf(path, out_path, timeout)
        return _j({"ok": True, "dxf": dxf, "size": os.path.getsize(dxf)})
    except Exception as e:
        return _j({"ok": False, "error": str(e)})


@mcp.tool()
def cad_to_model_tool(path: str, out_dir: str = "", height: float = 3000.0,
                      mode: str = "extrude", include_layers: list[str] | None = None,
                      exclude_layers: list[str] | None = None, min_area: float = 1000.0,
                      auto_exclude: bool = True, embed_viewer: bool = True) -> str:
    """CAD 图纸自动重建 3D 模型：转 DXF→提取闭合轮廓→拉伸重建→导出 GLB+STL+viewer.html+report.json。
    几何 100% 来自 DXF 原始坐标。DWG/DXF 均支持（DWG 自动转换）。

    Args:
        path: DWG 或 DXF 文件绝对路径
        out_dir: 输出目录，缺省为图纸同目录/model_output
        height: 拉伸高度（图纸单位，默认 3000mm）
        mode: extrude（同一基准面拉伸，默认）或 stack（按图层逐层堆叠）
        include_layers: 只建模这些图层
        exclude_layers: 额外排除的图层
        min_area: 最小轮廓面积阈值，默认 1000
        auto_exclude: 自动排除图框/标注/文字图层，默认 true
        embed_viewer: 生成内嵌模型的 viewer.html，默认 true
    """
    try:
        req = {"path": path, "out_dir": out_dir or "", "height": height, "mode": mode,
               "include_layers": include_layers, "exclude_layers": exclude_layers,
               "min_area": min_area, "auto_exclude": auto_exclude, "embed_viewer": embed_viewer}
        report = cad_to_model.run_request(req)
        return _j({"ok": True, "data": report})
    except Exception as e:
        return _j({"ok": False, "error": str(e)})


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    mcp.run()
