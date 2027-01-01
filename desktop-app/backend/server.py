# -*- coding: utf-8 -*-
"""Electron/打包目录兼容入口。

历史上 backend/server.py 是一份精简旧服务，会绕过 Agent 流水线。
现在统一转发到桌面端根目录的主服务 server.py；打包后若根目录 server.py
位于 resources/server.py，也按同样规则查找。
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
CANDIDATES = [
    os.path.join(PARENT, 'server.py'),
    os.path.join(os.path.dirname(PARENT), 'server.py'),
]

for candidate in CANDIDATES:
    if os.path.isfile(candidate):
        sys.argv[0] = candidate
        runpy.run_path(candidate, run_name='__main__')
        break
else:
    raise SystemExit('未找到工程管理应用主服务 server.py：' + '；'.join(CANDIDATES))
