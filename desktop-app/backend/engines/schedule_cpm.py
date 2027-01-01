# -*- coding: utf-8 -*-
"""进度计划 CPM 引擎：前推 ES/EF、后推 LS/LF、总浮时、关键线路、报审闸门。

输入 stdin JSON：{activities:[{id,name,duration,preds,owner}], contractDays?}
输出：{ok, releasable, totalDuration, criticalPath, rows, checks, blocking, report}
"""
import sys, json

sys.stdout.reconfigure(encoding='utf-8')
EPS = 1e-9


def compute(activities):
    acts = []
    for a in (activities or []):
        if not isinstance(a, dict) or a.get('id') is None:
            continue
        preds = []
        for p in (a.get('preds') or []):
            if isinstance(p, dict):
                preds.append({'id': str(p.get('id')), 'lag': float(p.get('lag') or 0)})
            else:
                preds.append({'id': str(p), 'lag': 0.0})
        acts.append({'id': str(a['id']), 'name': a.get('name') or str(a['id']),
                     'duration': max(0.0, float(a.get('duration') or 0)),
                     'preds': preds, 'owner': a.get('owner') or ''})
    by_id = {a['id']: a for a in acts}
    dangling = [{'activity': a['id'], 'pred': p['id']} for a in acts for p in a['preds'] if p['id'] not in by_id]
    succ = {a['id']: [] for a in acts}
    indeg = {a['id']: 0 for a in acts}
    for a in acts:
        for p in a['preds']:
            if p['id'] in by_id:
                succ[p['id']].append({'id': a['id'], 'lag': p['lag']})
                indeg[a['id']] += 1
    q = [a['id'] for a in acts if indeg[a['id']] == 0]
    topo = []
    while q:
        cur = q.pop(0)
        topo.append(cur)
        for s in succ[cur]:
            indeg[s['id']] -= 1
            if indeg[s['id']] == 0:
                q.append(s['id'])
    cycle = [a['id'] for a in acts if a['id'] not in topo] if len(topo) != len(acts) else []
    ES, EF = {}, {}
    for aid in topo:
        a = by_id[aid]
        ES[aid] = max([0.0] + [EF[p['id']] + p['lag'] for p in a['preds'] if p['id'] in by_id])
        EF[aid] = ES[aid] + a['duration']
    total = max([0.0] + list(EF.values()))
    LS, LF = {}, {}
    for aid in reversed(topo):
        a = by_id[aid]
        ss = [LS[s['id']] - s['lag'] for s in succ[aid]]
        LF[aid] = min([total] + ss) if ss else total
        LS[aid] = LF[aid] - a['duration']
    rows = []
    for a in acts:
        aid = a['id']
        tf = round(LS[aid] - ES[aid], 6)
        rows.append({'id': aid, 'name': a['name'], 'duration': a['duration'], 'owner': a['owner'],
                     'preds': [p['id'] for p in a['preds']], 'ES': round(ES[aid], 6), 'EF': round(EF[aid], 6),
                     'LS': round(LS[aid], 6), 'LF': round(LF[aid], 6), 'TF': tf,
                     'critical': aid in topo and abs(tf) <= EPS})
    order = sorted([r for r in rows if r['critical']], key=lambda r: (r['ES'], r['id']))
    return {'rows': rows, 'totalDuration': round(total, 6), 'criticalPath': [r['id'] for r in order],
            'criticalIds': [r['id'] for r in order], 'dangling': dangling, 'cycle': cycle}


def analyze(body):
    acts = body.get('activities') if isinstance(body, dict) else body
    contract = body.get('contractDays') if isinstance(body, dict) else None
    cp = compute(acts if isinstance(acts, list) else (acts or {}).get('activities') or [])
    checks = []

    def add(rid, label, level, ok, detail=''):
        checks.append({'id': rid, 'label': label, 'level': level, 'pass': bool(ok), 'detail': detail})

    add('notEmpty', '工序表非空', 'P0', len(cp['rows']) > 0, '%d 道工序' % len(cp['rows']))
    add('noDangling', '逻辑关系：无悬空前置', 'P0', not cp['dangling'], str(cp['dangling']) if cp['dangling'] else '全部前置指向存在的工序')
    add('noCycle', '逻辑关系：无循环', 'P0', not cp['cycle'], str(cp['cycle']) if cp['cycle'] else '拓扑排序完整，无环')
    add('criticalExists', '关键线路存在', 'P0', bool(cp['criticalIds']), ' → '.join(cp['criticalPath']) or '空集不予通过')
    try:
        c = float(contract) if contract not in (None, '') else None
    except (TypeError, ValueError):
        c = None
    if c and c > 0:
        add('withinContract', '总工期 ≤ 合同工期', 'P0', cp['totalDuration'] <= c,
            '计算 %.2f 天 / 合同 %.2f 天' % (cp['totalDuration'], c))
    hits = [r['name'] for r in cp['rows'] if any(k in r['name'] for k in ('养护', '检测', '验收', '检验', '试验')) and r['duration'] > 0]
    add('forcedIntervals', '强制间歇（养护/检测/验收）已列入', 'P1', bool(hits), '、'.join(hits) if hits else '未列出带持续时间的养护/检测/验收工序')
    miss = [r['id'] for r in cp['rows'] if not str(r['owner']).strip()]
    add('ownerAssigned', '每道工序有责任人', 'P1', cp['rows'] and not miss, '缺少责任人：' + '、'.join(miss) if miss else '全部工序有责任人')
    blocking = [x for x in checks if not x['pass'] and x['level'] == 'P0']
    failed = [x for x in checks if not x['pass']]
    lines = ['# 进度计划报审闸门报告', '', '结论：%s（通过 %d/%d，P0 阻断 %d）' % (
        '可报审' if not blocking else '存在 P0 阻断', len(checks) - len(failed), len(checks), len(blocking)), '',
        '总工期：%s 天' % cp['totalDuration'], '关键线路：%s' % (' → '.join(cp['criticalPath']) or '（无）'), '',
        '| 级别 | 规则 | 结果 | 说明 |', '|---|---|---|---|']
    for x in checks:
        lines.append('| %s | %s | %s | %s |' % (x['level'], x['label'], '通过' if x['pass'] else '不通过', str(x['detail']).replace('|', '／')))
    lines += ['', '| 工序 | 名称 | 工期 | ES | EF | LS | LF | TF | 关键 |',
              '|---|---|---|---|---|---|---|---|---|']
    for r in cp['rows']:
        lines.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            r['id'], r['name'], r['duration'], r['ES'], r['EF'], r['LS'], r['LF'], r['TF'], '★' if r['critical'] else ''))
    lines += ['', '> 边界：仅纯逻辑 CPM 与文本可判定闸门；资源平衡、实测实量、赶工成本需人工或专业软件复核。']
    return {'ok': True, 'releasable': not blocking, 'level': 'PASS' if not blocking else 'FAIL',
            'passed': len(checks) - len(failed), 'total': len(checks), 'failed': len(failed),
            'totalDuration': cp['totalDuration'],
            'criticalPath': cp['criticalPath'], 'rows': cp['rows'], 'checks': checks,
            'blocking': len(blocking), 'report': '\n'.join(lines)}


if __name__ == '__main__':
    try:
        print(json.dumps(analyze(json.loads(sys.stdin.read() or '{}')), ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False))
