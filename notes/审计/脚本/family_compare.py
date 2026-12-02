# -*- coding: utf-8 -*-
"""同族会话横评：把标题含某个关键词的会话全部跑一遍指标卡，出一张表（默认去 fork）。

为什么需要去 fork：DSH 的 fork 会**复制整段历史**，于是同一段早期对话在多个 session
里各有一份，峰值 ctx 甚至逐 token 相同（实测三个「落实（77）」峰值都是 500,623，
首个 turn 时刻都是 11-04 20:23:12）。不去重会把 n 虚增。

用法:
    python3 family_compare.py [关键词]        默认「落实」
    python3 family_compare.py 落实 --no-dedup
输出：按峰值 ctx 降序，末段给出「峰值 ≥480K / 压缩代数 ≥N」的分组计数。
"""
import json, subprocess, sys, os, glob, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ROOT = os.path.join(WORKSPACE, "dsh-domus-0.2.2-rc.1", "sessions")
MET = os.path.join(HERE, "rot_metrics.py")


def titles(key):
    out = {}
    for p in glob.glob(os.path.join(ROOT, "*", "session-*", "session.v4.jsonl.zstd")):
        if os.path.getsize(p) < 4096:
            continue
        proc = subprocess.Popen(["zstd", "-dc", p], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        t, n = None, 0
        for raw in proc.stdout:
            n += 1
            if n > 400:
                break
            try:
                e = json.loads(raw)
            except Exception:
                continue
            if e.get("type") == "session/title":
                d = e.get("data") or {}
                if d.get("title"):
                    t = d["title"]
        proc.kill()
        if t and key in t:
            out[p] = t
    return out


def first_turn_time(path, limit=400):
    proc = subprocess.Popen(["zstd", "-dc", path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = 0
    for raw in proc.stdout:
        n += 1
        if n > limit:
            break
        try:
            e = json.loads(raw)
        except Exception:
            continue
        if e.get("type") == "turn/start":
            proc.kill()
            return e.get("time")
    proc.kill()
    return None


def main():
    key = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "落实"
    dedup = "--no-dedup" not in sys.argv
    rows = []
    for p, t in titles(key).items():
        r = subprocess.run([sys.executable, MET, p, "--json"], capture_output=True)
        if r.returncode != 0:
            print("FAIL %s" % p, file=sys.stderr)
            continue
        m = json.loads(r.stdout.decode("utf-8", "replace"))
        rows.append(dict(sid=os.path.basename(os.path.dirname(p))[8:16], title=t,
                         turns=m.get("turns"), peak=m.get("peak_ctx"), onset=m.get("onset_ctx"),
                         runs=m.get("runs"), maxrun=m.get("maxrun"),
                         short=m.get("short_ratio"), cgen=m.get("compaction_gen"),
                         slope=m.get("post_onset_slope"), t0=first_turn_time(p)))
    if dedup:
        groups = {}
        for r in rows:
            groups.setdefault(r["t0"], []).append(r)
        for t0, g in groups.items():
            if len(g) > 1:
                print("同源（首个 turn 时刻相同，按 fork/多份导出处理）×%d：%s" %
                      (len(g), ", ".join(x["sid"] for x in g)))
        rows = [max(g, key=lambda x: x["turns"] or 0) for g in groups.values()]
    rows.sort(key=lambda r: -(r["peak"] or 0))
    print()
    print("%-9s %-14s %5s %8s %9s %6s %6s %5s %5s" %
          ("id", "title", "turns", "peak_ctx", "onset_ctx", "runs", "maxrun", "短行%", "cgen"))
    for r in rows:
        print("%-9s %-14s %5s %8s %9s %6s %6s %5.1f %5s" %
              (r["sid"], r["title"], r["turns"], r["peak"], r["onset"] or "-",
               r["runs"], r["maxrun"], 100 * (r["short"] or 0), r["cgen"]))
    hi = [r for r in rows if (r["peak"] or 0) >= 480000]
    print()
    print("独立会话 %d 个；峰值 ≥480K 的 %d 个，其中有退化串的 %d 个" %
          (len(rows), len(hi), sum(1 for r in hi if r["runs"] > 0)))
    for thr in (1, 2, 3):
        g = [r for r in rows if (r["cgen"] or 0) >= thr]
        if g:
            print("压缩代数 ≥%d：%d 个，退化 %d 个（%s）" %
                  (thr, len(g), sum(1 for r in g if r["runs"] > 0),
                   ", ".join(r["sid"] for r in g if r["runs"] > 0) or "无"))


if __name__ == "__main__":
    main()
