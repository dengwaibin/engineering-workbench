# -*- coding: utf-8 -*-
"""工艺图示（图文结合）素材匹配引擎。

方案正文按分项工程配置“模拟动画效果图 / 工艺示意图”，做到图文结合、图表化、有针对性：
1) 素材库位于 ``<WORKBENCH>/assets/process-photos``（manifest.json + 图片文件）；
2) 项目实拍照片优先：放在 ``<WORKBENCH>/project-photos``，文件名为 ``<slug>.jpg/png`` 即覆盖素材库示意图；
3) 图题统一为“图{n}-{序号}  {标题}工艺示意图”，不使用素材来源/类型等元信息字样；
4) ``photo_specs(n, business, library)`` 与 ``build_photo_figures(...)`` 共用同一排序/编号口径，
   保证第 6 章正文引用的图号、图题与 plan_figures 输出的图片一一对应。
"""
import os
import json

WORKBENCH = os.environ.get('ENG_WORKBENCH', r'E:\DeepSeek工作区\engineering-workbench')
ASSET_DIR = os.path.join(WORKBENCH, 'assets', 'process-photos')
USER_DIRS = [os.path.join(WORKBENCH, 'project-photos'),
             os.path.join(WORKBENCH, 'output', 'project-photos')]

# 业务类别 → 该专业工艺图示 slug 顺序（slug 对应 manifest.json 的 items[].slug）
BIZ_SLUGS = {
    '装饰装修': ['diaoding', 'geqiang', 'mahu', 'dimian', 'fangshui', 'tushi', 'menchuang', 'bim'],
    '照明亮化': ['denggan_jichu', 'guanwang', 'denggan_zuli', 'dengju_anzhuang', 'peidian_jie', 'tiaoshi'],
    '机电安装': ['denggan_jichu', 'guanwang', 'dengju_anzhuang', 'peidian_jie', 'tiaoshi'],
    '智能化': ['guanwang', 'dengju_anzhuang', 'peidian_jie', 'tiaoshi'],
}
# 兼容旧常量（供参考/测试）
DECO_SPECS = [(s, '', s, []) for s in BIZ_SLUGS['装饰装修']]
LIGHT_SPECS = [(s, '室外照明工程', s, []) for s in BIZ_SLUGS['照明亮化']]
BIM_SPEC = ('bim', 'BIM深化', '装饰装修BIM深化效果图', ['BIM', '效果图', '模型', '排版', '深化'])


def _load_manifest():
    p = os.path.join(ASSET_DIR, 'manifest.json')
    try:
        with open(p, encoding='utf-8') as f:
            data = json.load(f)
        items = data.get('items') if isinstance(data, dict) else data
        out = {}
        for it in items or []:
            fn = str(it.get('file') or '')
            slug = str(it.get('slug') or os.path.splitext(fn)[0].split('_')[-1])
            it = dict(it)
            it['slug'] = slug
            it['path'] = os.path.join(ASSET_DIR, fn)
            out[slug] = it
        return out
    except Exception:
        return {}


def _norm(s):
    return str(s or '').strip()


def _resolve_biz(business, library=None):
    biz = _norm(business)
    if not biz and isinstance(library, dict):
        biz = _norm(library.get('business'))
    return biz


def _ordered_slugs(biz, library=None):
    """按方案库分项工程命中度排序：命中关键词多的排前，其余保持默认顺序。"""
    slugs = list(BIZ_SLUGS.get(biz) or [])
    if not slugs:
        return []
    man = _load_manifest()
    cats = ''
    if isinstance(library, dict):
        for si in library.get('subitems') or []:
            if isinstance(si, dict):
                cats += ' ' + _norm(si.get('cat')) + ' ' + _norm(si.get('part'))
        for x in library.get('processes') or []:
            if isinstance(x, dict):
                cats += ' ' + _norm(x.get('part'))
    scored = []
    for idx, slug in enumerate(slugs):
        kws = (man.get(slug) or {}).get('keywords') or []
        title = _norm((man.get(slug) or {}).get('title'))
        score = sum(3 for k in kws if k and k in cats) + (4 if title and title[:6] in cats else 0)
        scored.append((-score, idx, slug))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [x[2] for x in scored]


def _user_photo(slug):
    for d in USER_DIRS:
        for ext in ('.jpg', '.jpeg', '.png', '.JPG', '.PNG'):
            p = os.path.join(d, slug + ext)
            if os.path.isfile(p):
                return p
    return ''


def _width_cm(w, h):
    try:
        ratio = float(w) / float(h or 1)
    except Exception:
        return 14.0
    if ratio >= 1.25:
        return 14.5
    if ratio >= 1.0:
        return 12.5
    if ratio >= 0.8:
        return 10.5
    return 9.0


def photo_specs(n, business='', library=None):
    """返回第 n 章要插入的工艺图示清单（供正文块与出图共用）。"""
    biz = _resolve_biz(business, library)
    man = _load_manifest()
    specs = []
    idx = 2
    for slug in _ordered_slugs(biz, library):
        it = man.get(slug)
        if not it and not _user_photo(slug):
            continue
        it = it or {}
        title = _norm(it.get('title')) or slug
        cat = _norm(it.get('category')) or biz
        user = _user_photo(slug)
        src = user or it.get('path', '')
        if not src or not os.path.isfile(src):
            continue
        alt = title if user else (_norm(it.get('alt')) or title)
        try:
            from PIL import Image
            with Image.open(src) as im:
                w, h = im.size
            wcm = _width_cm(w, h)
        except Exception:
            wcm = 14.0
        specs.append({'key': 'photo_' + slug, 'slug': slug, 'cat': cat, 'title': title,
                      'kind': '项目实拍照片' if user else '模拟动画工艺示意图', 'alt': alt,
                      'file': src, 'source': '本项目' if user else '工艺图示素材库', 'is_user': bool(user),
                      'width_cm': wcm, 'caption': '图%s-%d  %s工艺示意图' % (n, idx, title)})
        idx += 1
    return specs


def _safe_name(text):
    import re
    return re.sub(r'[\\/:*?"<>|\s]+', '_', str(text or ''))[:90]


def build_photo_figures(outdir, n, business='', library=None, specs=None):
    """把匹配到的工艺示意图整理到出图目录并返回 figures 字典（key=photo_<slug>）。"""
    figs = {}
    specs = specs if specs is not None else photo_specs(n, business, library)
    if not specs:
        return figs
    os.makedirs(outdir, exist_ok=True)
    try:
        from PIL import Image
    except Exception:
        Image = None
    for sp in specs:
        src = sp.get('file') or ''
        if not src or not os.path.isfile(src):
            continue
        dst = os.path.join(outdir, _safe_name(sp['caption']) + '.jpg')
        try:
            if Image:
                with Image.open(src) as im:
                    im = im.convert('RGB')
                    im.thumbnail((1500, 1500))
                    im.save(dst, 'JPEG', quality=88)
            else:
                import shutil
                shutil.copyfile(src, dst)
        except Exception:
            continue
        figs[sp['key']] = {'key': sp['key'], 'caption': sp['caption'], 'png': dst, 'word_png': dst,
                           'vsdx': '', 'ok': os.path.isfile(dst), 'engine': 'process-illustration-library',
                           'kind': '工艺示意图', 'source': '', 'width_cm': sp['width_cm']}
    return figs
