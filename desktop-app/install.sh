#!/usr/bin/env bash
# 工程管理工作台 · Linux/macOS 安装脚本
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${1:-$HOME/EngineeringWorkbench}"
echo "== 安装到 $DEST =="
mkdir -p "$DEST"
for item in "$SRC"/*; do
  base="$(basename "$item")"
  case "$base" in
    .git|__pycache__|node_modules|dist|release-v3|shared-kb-data|config.json) continue;;
  esac
  rm -rf "$DEST/$base"
  cp -R "$item" "$DEST/$base"
done
PY="${ENG_PYTHON:-python3}"
if [ "${SKIP_DEPS:-0}" != "1" ]; then
  "$PY" -m pip install --disable-pip-version-check -q -r "$DEST/requirements.txt" || true
fi
if [ ! -f "$DEST/web/index.html" ]; then
  (cd "$DEST" && "$PY" -X utf8 build_desktop_html.py)
fi
cd "$DEST"
chmod +x start.sh
echo "安装完成：$DEST/start.sh"
echo "默认访问：http://127.0.0.1:18766/"
