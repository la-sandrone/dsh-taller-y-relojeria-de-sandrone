# -*- coding: utf-8 -*-
"""跨会话扫描：统计各会话 reasoning 块里的「同一汉字连续 >=4（容忍空白）」退化串。

用法:
    python3 rot_scan.py [sessions_root]
默认从脚本位置推工作区，再扫 dsh-domus-*/sessions 下的 session.v4.jsonl.zstd。
判据与阈值说明见 ../退化取证-判据与指标表.md §一。
"""
import json, re, subprocess, sys, os, datetime, glob

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def default_roots():
    return sorted(glob.glob(os.path.join(WORKSPACE, "dsh-domus-*", "sessions")))


ROOTS = [sys.argv[1]] if len(sys.argv) > 1 else (default_roots() or [WORKSPACE])
CJK = "\u4e00-\u9fff"
run_re = re.compile(r"([%s])(?:\s*\1){3,}" % CJK)


def scan(path):
    sid = os.path.basename(os.path.dirname(path))
    proc = subprocess.Popen(["zstd", "-dc", path],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    runs = chars = maxrun = 0
    turns = set()
    last_time = 0
    for raw in proc.stdout:
        raw = raw.strip()
        if not raw:
            continue
        try:
            e = json.loads(raw.decode("utf-8", "replace"))
        except Exception:
            continue
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        last_time = max(last_time, e.get("time") or 0)
        for b in (d.get("message") or {}).get("content") or []:
            if not isinstance(b, dict) or b.get("type") != "reasoning":
                continue
            for m in run_re.finditer(b.get("text") or ""):
                k = sum(1 for c in m.group(0) if c == m.group(1))
                runs += 1
                chars += k
                maxrun = max(maxrun, k)
                turns.add(d.get("turn"))
    proc.wait()
    return sid, runs, chars, maxrun, len(turns), last_time


def fmt(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return "?"


def main():
    paths = []
    for root in ROOTS:                      # 不给参数就扫全部 dsh-domus-*/sessions
        for dirpath, _dirnames, filenames in os.walk(root):
            for fn in filenames:
                if fn == "session.v4.jsonl.zstd":
                    paths.append(os.path.join(dirpath, fn))
    rows = [scan(p) for p in paths]
    rows.sort(key=lambda r: -r[2])
    print("%-40s %6s %7s %6s %6s %-16s" %
          ("session", "runs", "chars", "maxrun", "turns", "last_time"))
    for sid, runs, chars, maxrun, nturns, lt in rows:
        if runs <= 0:
            continue
        print("%-40s %6d %7d %6d %6d %-16s" % (sid[:40], runs, chars, maxrun, nturns, fmt(lt)))
    print()
    print("scanned: %d, with runs: %d" % (len(rows), sum(1 for r in rows if r[1] > 0)))


if __name__ == "__main__":
    main()
