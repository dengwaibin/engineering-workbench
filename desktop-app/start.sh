#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
PY="${ENG_PYTHON:-python3}"
PORT="${ENG_PORT:-18766}"
if [ -x ".venv/bin/python" ]; then PY=".venv/bin/python"; fi
if [ ! -f "web/index.html" ]; then "$PY" -X utf8 build_desktop_html.py; fi
nohup "$PY" -X utf8 server.py "$PORT" >/tmp/engineering-workbench.log 2>&1 &
sleep 2
if command -v xdg-open >/dev/null 2>&1; then xdg-open "http://127.0.0.1:$PORT/" >/dev/null 2>&1 || true; fi
echo "工程管理工作台已启动：http://127.0.0.1:$PORT/"
