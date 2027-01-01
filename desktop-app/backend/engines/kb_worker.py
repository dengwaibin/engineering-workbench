# -*- coding: utf-8 -*-
"""知识库后台索引 worker：按优先级依次抽取工作文件库正文并分块入 FTS。

用法：python -X utf8 kb_worker.py [--only-priority 0,1] [--limit N]
支持停止：在同目录创建 kb_worker.stop 文件后优雅退出；退出时把 indexing 状态复位为 pending。
"""
import os
import sys
import json
import time
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import kb_hub

PID_FILE = os.path.join(kb_hub.KB_ROOT, 'worker.pid')
STOP_FILE = os.path.join(kb_hub.KB_ROOT, 'kb_worker.stop')


def _now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def _write_meta(meta):
    con = kb_hub._connect()
    try:
        kb_hub._meta_set(con, 'worker', meta)
        con.commit()
    finally:
        con.close()


def main():
    args = sys.argv[1:]
    priorities = [0, 1, 2, 3]
    limit = None
    for i, a in enumerate(args):
        if a == '--only-priority' and i + 1 < len(args):
            priorities = [int(x) for x in args[i + 1].split(',') if x.strip().isdigit()]
        if a == '--limit' and i + 1 < len(args):
            limit = int(args[i + 1])
    os.makedirs(kb_hub.KB_ROOT, exist_ok=True)
    with open(PID_FILE, 'w', encoding='utf-8') as f:
        f.write(str(os.getpid()))
    try:
        if os.path.exists(STOP_FILE):
            os.remove(STOP_FILE)
    except Exception:
        pass
    kb_hub.init_db()
    # 复位上次异常退出的 indexing 记录
    con = kb_hub._connect()
    con.execute("UPDATE docs SET content_status='pending' WHERE content_status='indexing'")
    con.commit()
    ph = ','.join('?' * len(priorities))
    total_all = con.execute("SELECT COUNT(*) c FROM docs WHERE content_status='pending' AND plan_scope=1 AND priority IN (%s)" % ph,
                            priorities).fetchone()['c']
    con.close()
    started = _now()
    t_start = time.time()
    done_total = 0
    ok_total = 0
    err_total = 0
    last_meta = [0.0]

    def flush_meta(current='', running=True):
        meta = {'running': running, 'startedAt': started, 'total': total_all,
                'done': done_total, 'current': current or '', 'ok': ok_total, 'error': err_total,
                'progressAt': _now(), 'pid': os.getpid()}
        if not running:
            meta['finishedAt'] = _now()
            meta['seconds'] = round(time.time() - t_start, 1)
        try:
            _write_meta(meta)
        except Exception:
            pass

    def stop_requested():
        return os.path.exists(STOP_FILE)

    def on_progress(done_b, total_b, name, out):
        nonlocal done_total, ok_total, err_total
        done_total += 1
        if out and out.get('status') == 'error':
            err_total += 1
        else:
            ok_total += 1
        now = time.time()
        if now - last_meta[0] >= 1.0 or done_total % 10 == 0:
            last_meta[0] = now
            flush_meta(current=name, running=True)

    flush_meta(running=True)
    remaining = limit
    stopped = False
    try:
        for pr in priorities:
            while True:
                if stop_requested():
                    stopped = True
                    break
                lim = 50 if remaining is None else min(50, remaining)
                if lim <= 0:
                    break
                con = kb_hub._connect()
                n = con.execute("SELECT COUNT(*) c FROM docs WHERE priority=? AND content_status='pending' AND plan_scope=1", (pr,)).fetchone()['c']
                con.close()
                if n == 0:
                    break
                res = kb_hub.run_index(limit=lim, priorities=[pr], reset_stuck=False,
                                       progress=on_progress, stop_flag=stop_requested, include_errors=False)
                if remaining is not None:
                    remaining -= res.get('done', 0)
                if res.get('done', 0) == 0:
                    break
                if stop_requested():
                    stopped = True
                    break
            if stopped:
                break
    finally:
        try:
            kb_hub.shutdown_word()
        except Exception:
            pass
        # 安全复位：把仍在 indexing 的记录放回 pending，便于续跑
        try:
            con = kb_hub._connect()
            con.execute("UPDATE docs SET content_status='pending' WHERE content_status='indexing'")
            con.commit()
            con.close()
        except Exception:
            pass
        flush_meta(running=False)
        if os.path.exists(PID_FILE):
            try:
                os.remove(PID_FILE)
            except Exception:
                pass


if __name__ == '__main__':
    main()
