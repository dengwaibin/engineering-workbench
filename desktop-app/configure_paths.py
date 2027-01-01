# -*- coding: utf-8 -*-
"""把应用内的模板绝对路径改成当前机器的模板目录。

用法：
  python configure_paths.py --template-dir "D:\\工程模板库"
  python configure_paths.py --template-dir "D:\\工程模板库" --worklib "D:\\工作文件库"
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN_DATA = os.path.join(HERE, 'backend', 'engines', 'plan-data')
LEGACY = 'E:\\工作文件库'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--template-dir', default='')
    ap.add_argument('--worklib', default='')
    ap.add_argument('--shared-url', default='')
    ap.add_argument('--shared-token', default='')
    ap.add_argument('--shared-github', default='')
    args = ap.parse_args()

    cfg_path = os.path.join(HERE, 'config.json')
    cfg = {}
    if os.path.isfile(cfg_path):
        try:
            cfg = json.load(open(cfg_path, encoding='utf-8'))
        except Exception:
            cfg = {}
    if args.worklib:
        cfg['worklib'] = os.path.abspath(args.worklib)
    if args.shared_url:
        cfg['sharedKbUrl'] = args.shared_url.rstrip('/')
    if args.shared_token:
        cfg['sharedKbToken'] = args.shared_token
    if args.shared_github:
        cfg['sharedKbGithubIndexUrl'] = args.shared_github
    with open(cfg_path, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    print('wrote config.json ->', cfg_path)

    if args.template_dir:
        new_root = os.path.abspath(args.template_dir).rstrip('\\/')
        changed = 0
        for name in os.listdir(PLAN_DATA):
            if not name.endswith('.json'):
                continue
            p = os.path.join(PLAN_DATA, name)
            try:
                raw = open(p, encoding='utf-8').read()
            except Exception:
                continue
            if LEGACY not in raw and 'E:\\\\工作文件库' not in raw:
                continue
            new = raw.replace('E:\\\\工作文件库', new_root.replace('\\', '\\\\'))
            new = new.replace(LEGACY, new_root)
            if new != raw:
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(new)
                changed += 1
                print('rewrote', name)
        # 同步更新模板索引的 meta.tplDir（若存在）
        idx_path = os.path.join(PLAN_DATA, 'template_index.json')
        if os.path.isfile(idx_path):
            try:
                j = json.load(open(idx_path, encoding='utf-8'))
                if isinstance(j, dict) and isinstance(j.get('meta'), dict):
                    j['meta']['tplDir'] = new_root
                    with open(idx_path, 'w', encoding='utf-8') as f:
                        json.dump(j, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print('warning: update template_index meta failed:', e)
        print('template dir configured:', new_root, 'files changed:', changed)
    if not args.template_dir:
        print('未指定 --template-dir：模板库路径保持原值（可在应用配置中手动修改）。')


if __name__ == '__main__':
    main()
