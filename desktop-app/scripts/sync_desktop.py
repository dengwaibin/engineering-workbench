# -*- coding: utf-8 -*-
"""把桌面端源目录同步到开源分发包 desktop-app/（排除个人数据、缓存、备份与构建产物）。"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.dirname(HERE)
SRC = os.environ.get('DESKTOP_SRC', r'E:\DeepSeek工作区\engineering-split\desktop')
WB = os.environ.get('ENG_WORKBENCH', r'E:\DeepSeek工作区\engineering-workbench')

INCLUDE_FILES = [
    'server.py', 'shared_kb_server.py', 'build_desktop_html.py',
    'react.js', 'react-dom.js', 'desktop-core.js', 'plan-compile.js', 'plan-ledger.js',
    'plan-audit.js', 'project-plan.js', 'project-docs.js', 'knowledge.js',
    'scheduler.js', 'js-tokens.js', 'loose-envify.js', 'icon.ico',
]


def copy_file(src, rel):
    if not os.path.isfile(src):
        print('skip missing', src)
        return
    dst = os.path.join(TARGET, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    print('copied', rel)


def copy_tree(src, rel, ignore_names=()):
    if not os.path.isdir(src):
        print('skip missing dir', src)
        return
    for name in os.listdir(src):
        if name in ignore_names or name.endswith(('.pyc', '.bak')) or '.bak-' in name or '.bak_' in name or name == '__pycache__':
            continue
        s = os.path.join(src, name)
        t = os.path.join(TARGET, rel, name)
        if os.path.isdir(s):
            copy_tree(s, os.path.join(rel, name), ignore_names)
        else:
            os.makedirs(os.path.dirname(t), exist_ok=True)
            shutil.copy2(s, t)


def main():
    for name in INCLUDE_FILES:
        copy_file(os.path.join(SRC, name), name)
    copy_file(os.path.join(SRC, 'backend', 'server.py'), os.path.join('backend', 'server.py'))
    copy_tree(os.path.join(SRC, 'backend', 'engines'), os.path.join('backend', 'engines'))
    copy_tree(os.path.join(SRC, 'backend', 'zy-doc'), os.path.join('backend', 'zy-doc'))
    copy_tree(os.path.join(SRC, 'assets'), 'assets')
    # vendor/luckysheet、vendor/office-preview 为旧版网页预览资源，桌面端当前未引用，不随包分发
    for name in ('main.js', 'preload.js'):
        copy_file(os.path.join(SRC, 'electron-app', name), os.path.join('electron-app', name))
    # 便携运行所需的 zy-doc 引擎与种子项目数据
    copy_tree(os.path.join(WB, 'zy-doc'), os.path.join('data', 'zy-doc'))
    copy_tree(os.path.join(WB, 'doc-data'), os.path.join('data', 'doc-data'))
    print('DONE ->', TARGET)


if __name__ == '__main__':
    main()
