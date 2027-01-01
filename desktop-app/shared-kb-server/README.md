# 团队共享知识库服务（可选部署）

桌面端默认从 GitHub 公共镜像读取共享知识，不需要任何服务器。若要让团队成员在线发布和共享知识，可在单位内网服务器或云主机部署本服务（零外部依赖，仅 Python 3.9+ 或 Docker）。

## 方式一：Docker Compose（推荐）

```bash
cd shared-kb-server
# 修改 docker-compose.yml 中的 SHARED_KB_TOKEN
docker compose up -d --build
```

服务地址：`http://<服务器IP>:8790`，浏览器打开即可看到共享知识库页面。

## 方式二：直接运行 Python

```bash
SHARED_KB_DATA=./shared-kb-data SHARED_KB_TOKEN=your-token python shared_kb_server.py 8790
```

首次使用可导入种子知识：

```bash
curl -X POST http://127.0.0.1:8790/api/kb/import \
  -H "Authorization: Bearer your-token" \
  -H "Content-Type: application/json" \
  --data-binary @../shared-kb/export.json
```

## 在桌面端连接

1. 打开应用「知识库」→「共享知识库」；
2. 连接方式选择「团队共享服务（可发布）」；
3. 填写服务地址（如 `http://192.168.1.20:8790`）和写入口令，点击「保存配置」；
4. 点击「同步到本地缓存」即可离线检索；在「文件知识库」列表中点击“⇪ 共享”可把本地方案正文发布到共享服务，其他成员同步后即可看到。

## 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| GET | `/api/kb/stats` | 统计信息 |
| GET | `/api/kb/list?q=&category=` | 检索列表 |
| GET | `/api/kb/doc?id=` 或 `?slug=` | 获取正文 |
| GET | `/api/kb/export` | 导出完整 JSON 包 |
| POST | `/api/kb/publish` | 发布/更新一篇知识（需 Bearer 口令） |
| POST | `/api/kb/import` | 批量导入（需 Bearer 口令） |

## 安全建议

- 生产部署请配置 `SHARED_KB_TOKEN`，并通过 Nginx/Caddy 配置 HTTPS 与访问控制；
- 定期备份 `shared-kb-data/shared-kb.db`；
- 发布内容请遵守 `shared-kb/docs/08-共享知识库协作与贡献约定.md`。
