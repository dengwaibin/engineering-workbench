# -*- coding: utf-8 -*-
"""扫描 shared-kb/docs/*.md，生成 index.json（含正文，供公共镜像一次同步）与 export.json（完整导出包）。"""
import datetime
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, 'docs')

CATS = {
    '01': ('方案编制', '方案编制,审核要点,通用流程'),
    '02': ('安全管理', '危大工程,专项方案,专家论证'),
    '03': ('方案编制', '模板工程,支撑体系,计算书'),
    '04': ('方案编制', '脚手架,悬挑架,吊篮'),
    '05': ('安全管理', '安全检查,临时用电,消防,高处作业'),
    '06': ('管理流程', '审批,交底,验收,变更'),
    '07': ('资料管理', '验收台账,归档,质量证明'),
    '08': ('共享协作', '知识库,共享,贡献,部署'),
    '09': ('方案编制', '装饰装修,吊顶,隔墙,地面,门窗'),
    '10': ('方案编制', '室外照明,路灯,电缆,配电箱'),
}


def main():
    docs = []
    for i, name in enumerate(sorted(os.listdir(DOCS)), 1):
        if not name.endswith('.md'):
            continue
        p = os.path.join(DOCS, name)
        content = open(p, encoding='utf-8').read().strip()
        m = re.search(r'^#\s+(.+)$', content, re.M)
        title = m.group(1).strip() if m else os.path.splitext(name)[0]
        key = name[:2]
        cat, tags = CATS.get(key, ('通用', '工程管理'))
        plain = re.sub(r'[#>*`\[\]()]+', ' ', content)
        plain = re.sub(r'\s+', ' ', plain).strip()
        slug = re.sub(r'\.md$', '', name)
        docs.append({
            'id': i,
            'slug': slug,
            'title': title,
            'summary': plain[:160] + ('…' if len(plain) > 160 else ''),
            'category': cat,
            'tags': tags,
            'author': '工程管理工作台开源社区',
            'license': 'CC BY-SA 4.0',
            'version': 1,
            'updated_at': datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M:%S'),
            'sha256': hashlib.sha256(content.encode('utf-8')).hexdigest(),
            'contentUrl': 'docs/' + name,
            'content': content,
        })
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    index = {
        'format': 'eng-shared-kb-index-v1',
        'name': '工程管理共享知识库',
        'updatedAt': now,
        # index.json 直接内嵌正文：公共镜像被限流 / raw 被阻断时，一次 Contents API 请求即可完成同步，
        # 不再每篇文档单独发请求（匿名 API 每小时仅 60 次）。
        'docs': docs,
    }
    export = {'format': 'eng-shared-kb-v1', 'name': '工程管理共享知识库', 'exported_at': now, 'docs': docs}
    with open(os.path.join(HERE, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    with open(os.path.join(HERE, 'export.json'), 'w', encoding='utf-8') as f:
        json.dump(export, f, ensure_ascii=False, indent=2)
    print('indexed %d docs -> index.json / export.json' % len(docs))


if __name__ == '__main__':
    main()
