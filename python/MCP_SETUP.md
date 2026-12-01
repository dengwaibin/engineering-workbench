# CAD 读图与自动建模 MCP Server

把工程插件的 CAD 能力以标准 MCP（Model Context Protocol / stdio）暴露，任何 MCP 客户端都能调用。

## 提供的工具

| 工具 | 作用 |
|---|---|
| `cad_capabilities` | 本机 CAD 能力自检（ezdxf/shapely/trimesh/triangulate/AutoCAD 转换器） |
| `cad_read_info` | 读 DXF：单位、图层、实体统计、闭合区域面积、边界框（精确坐标） |
| `cad_extract_profiles` | 提取闭合轮廓并按图层统计（建模前置检查，不生成模型） |
| `cad_dwg_to_dxf` | DWG → DXF（本机 AutoCAD accoreconsole） |
| `cad_to_model_tool` | **自动建模**：DXF/DWG → 闭合轮廓 → 3D → GLB+STL+viewer.html+report.json |

## 依赖

```powershell
py -3 -m pip install "mcp>=1.0,<2" ezdxf shapely trimesh mapbox-earcut manifold3d
```

DWG 自动转换另需本机 AutoCAD（含 `accoreconsole.exe`）；仅处理 DXF 时不需要 AutoCAD。

## 接入配置（mcpServers）

在客户端的 MCP 配置里加入（把 Python 换成实际路径）：

```json
{
  "mcpServers": {
    "cad-modeling": {
      "command": "C:\\Users\\dengw\\AppData\\Local\\Programs\\Python\\Python311\\python.exe",
      "args": ["E:\\DeepSeek工作区\\engineering-workbench\\python\\cad_mcp_server.py"],
      "env": { "PYTHONIOENCODING": "utf-8" }
    }
  }
}
```

- Claude Desktop：`%APPDATA%\\Claude\\claude_desktop_config.json`
- DeepSeek Harness：设置 → MCP / 通过 `@deepseek-ai/dsh-mcp-manager` 添加 stdio server
- 其他客户端：按各自的 `mcpServers` 配置格式填入同样的 command/args

配置后重启客户端，应看到 5 个 `cad_*` 工具。

## 冒烟测试

```powershell
py -3 -c "from mcp.server.fastmcp import FastMCP; print('MCP SDK OK')"
# 直接列工具（无需客户端）
py -3 -c "import sys; sys.path.insert(0,r'E:\DeepSeek工作区\engineering-workbench\python'); import cad_mcp_server as s; print([t.name for t in s.mcp._tool_manager.list_tools()])"
```

## 与插件内工具的关系

本 MCP server 和工程插件里的 `eng_cad_to_model`、`eng_cad_measure` 等工具**共用同一套内核**
（`cad_to_model.py` + `software_bridge.py`），只是入口不同：

- 在 DSH 会话里直接用 `eng_cad_to_model`（无需 MCP，最方便）；
- 外部 MCP 客户端（Claude / Cline 等）通过本 server 调用；
- 两者产出的模型格式、校验报告完全一致。

## 设计边界

- DWG 是闭源二进制，先转 DXF 再建模；DXF 是开源生态可直接精确读取。
- 几何 100% 来自 DXF 原始坐标，非视觉估算；图框/标注图层默认排除。
- 自动建模针对「闭合轮廓拉伸」类（建筑平面体块、机电管线占位、场地轮廓）；
  复杂曲面的 3DSOLID、天正私有对象不在自动范围内，需人工深化。
- viewer.html 内嵌 three.js + 几何数据，完全离线，双击即可旋转/缩放查看。
