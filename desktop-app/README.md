# 工程管理工作台 · 开源插件版（desktop-app）

一个面向建筑施工技术人员的本地一体化工作台：**方案编制、方案审核、进度计划、工程资料、方案台账、方案知识库**。既可以作为开源项目直接克隆安装，也可以作为插件包分发；知识库支持连接共享服务或 GitHub 公共镜像，让所有安装者共享同一份知识。

## 一、快速安装（给其他人）

### Windows

**方式 A：下载 Release 压缩包（推荐给非开发者）**

下载仓库 Releases 中的 `engineering-workbench-desktop-app-v1.0.0.zip`，解压后在该目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

**方式 B：克隆仓库安装**

```powershell
git clone https://github.com/dengwaibin/engineering-workbench.git
cd engineering-workbench\desktop-app
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

安装脚本会：
1. 检查 Python 3.9+ 并安装 `requirements.txt` 依赖；
2. 复制程序到 `%LOCALAPPDATA%\EngineeringWorkbench`；
3. 自动生成网页桌面端页面（无需 Node/Electron）；
4. 创建桌面快捷方式「工程管理工作台」。

也可以不安装，直接运行 `start.bat`，浏览器打开 `http://127.0.0.1:18766/`。

### Linux / macOS

```bash
git clone https://github.com/dengwaibin/engineering-workbench.git
cd engineering-workbench/desktop-app
bash install.sh
```

### 可选参数

```powershell
# 指定安装目录、模板库目录、工作文件库目录、团队共享知识库
.\install.ps1 -InstallDir "D:\EngineeringWorkbench" `
  -TemplateDir "D:\工程模板库" `
  -Worklib "D:\工作文件库" `
  -SharedKbUrl "http://192.168.1.20:8790" `
  -SharedKbToken "your-token"
```

- 模板库：应用按 `template_index.json` 读取施工方案模板 DOCX；`-TemplateDir` 会把规则/索引中的模板根路径改写到本机目录。
- 共享知识库：不填则默认使用 GitHub 公共镜像（免部署、只读、可离线缓存）；填写后可在页面发布知识给团队成员。

## 二、共享知识库

知识库页面现在包含三个视图：

| 视图 | 用途 |
| --- | --- |
| 文件知识库 | 扫描、索引、检索本机工作文件库（本地数据，不上传） |
| 共享知识库 | 检索/查看/同步团队共享知识，支持发布本地方案正文 |
| Open WebUI 知识引擎 | 可选的本机 AI 问答 sidecar |

### 三种共享模式

1. **GitHub 公共镜像（默认）**
   - 索引地址：`https://raw.githubusercontent.com/dengwaibin/engineering-workbench/main/desktop-app/shared-kb/index.json`
   - 所有安装者看到同一份内容；无需服务器；支持离线缓存；网络无法访问 raw 时自动回退 GitHub Contents API。
2. **团队共享服务（可发布）**
   - 使用 `shared-kb-server/` 一键部署（Docker Compose 或 Python 直接运行），零外部依赖，SQLite 存储；
   - 桌面端填写服务地址与写入口令即可在线检索、同步和发布；
   - 部署说明见 [shared-kb-server/README.md](shared-kb-server/README.md)。
3. **仅本地共享库**
   - 不连接网络，发布内容保存到本机 `knowledge-hub/shared-cache/shared.db`。

### 发布本地知识

在「文件知识库」列表里，对已索引（`已索引`）的本地文档点击 **⇪ 共享**，应用会抽取正文并发布到当前配置的共享知识库；未配置团队服务时会保存到本地共享库并提示。

### 共享知识种子

`shared-kb/` 内置 10 篇通用工程管理知识（方案编制流程、危大工程、模板支撑、脚手架、安全检查、审批交底、资料归档、共享协作约定、装饰装修、室外照明），使用 Markdown 维护：

```bash
python shared-kb/build_index.py
```

修改/新增 `shared-kb/docs/*.md` 后重新生成 `index.json` 和 `export.json`，提交到仓库即可让所有客户端同步到最新内容。

## 三、作为插件分发

`plugin.json` 是本应用的开放插件清单，`package.json` 提供 npm 脚本：

```json
{
  "name": "engineering-workbench-desktop",
  "type": "open-source-app-plugin",
  "entry": "server.py",
  "install": { "windows": "install.ps1", "unix": "install.sh" }
}
```

- 插件安装入口：`install.ps1` / `install.sh`
- 启动入口：`start.bat` / `start.sh`
- 默认端口：`18766`（工作台）、`8790`（共享知识库服务）
- 可通过 `config.json`（参考 `config.example.json`）覆盖：`workbench`、`worklib`、`sharedKbUrl`、`sharedKbToken`、`sharedKbGithubIndexUrl`、`port`

## 四、目录结构

```
desktop-app/
├─ plugin.json / package.json / requirements.txt / LICENSE
├─ install.ps1 / install.sh / start.bat / start.sh / configure_paths.py
├─ server.py                 # 本地 HTTP 服务（静态页 + 业务接口）
├─ shared_kb_server.py       # 独立共享知识库服务端（零依赖）
├─ build_desktop_html.py     # 构建单文件网页桌面端
├─ knowledge.js / plan-compile.js / plan-ledger.js / ...
├─ backend/
│  ├─ server.py              # 兼容入口
│  ├─ engines/               # 方案编制、审核、计划、资料、知识库等引擎
│  └─ zy-doc/                # 资料编制引擎
├─ data/                     # 便携工作目录（zy-doc、doc-data、知识库缓存等）
├─ electron-app/             # 可选 Electron 壳（默认用浏览器模式即可）
├─ shared-kb/                # 公共共享知识种子（Markdown + index/export）
└─ shared-kb-server/         # 团队共享服务 Docker/部署说明
```

## 五、数据与隐私

- 本地知识库（`data/knowledge-hub/`）、方案台账、生成文件、缓存等默认**不随开源仓库发布**；
- 发布到共享知识库前请确认内容有权共享，不要上传企业秘密、个人隐私或未授权的完整规范文本；
- 应用默认只监听 `127.0.0.1`；共享知识库服务监听 `0.0.0.0`，生产部署请配置写入口令、HTTPS 和访问控制。

## 六、开源许可与数据说明

- 程序代码采用 **MIT License**（见父仓库 `LICENSE`）。
- `backend/engines/plan-data/` 中的方案规则/模板索引由具体工程模板派生，可能包含原模板的受保护内容；对外公开发布或再分发前，请确认已获得所在单位或权利人的授权。如不需要这些规则，可删除该目录中对应 JSON，改用自己的模板库后运行 `configure_paths.py` 重新装配。
- 共享知识种子采用 CC BY-SA 4.0，欢迎提交 PR 补充通用工程管理知识。

## 七、常见问题

**Q：启动后页面空白？**
运行 `python build_desktop_html.py` 生成 `web/index.html` 后重启服务。

**Q：共享知识库显示“未连接”？**
默认 GitHub 镜像在某些网络环境可能被阻断，应用会自动尝试 GitHub Contents API；仍失败时检查网络/代理，或在共享知识库页切换到团队共享服务并配置地址。

**Q：我的模板库不在默认路径？**
运行 `python configure_paths.py --template-dir "你的模板目录"`，或使用安装脚本 `-TemplateDir` 参数，然后重启服务。

**Q：如何让团队成员发布知识？**
在服务器上部署 `shared-kb-server`，把地址和 `SHARED_KB_TOKEN` 发给成员，成员在「共享知识库」页填写并保存即可。
