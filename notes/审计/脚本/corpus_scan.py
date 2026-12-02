# -*- coding: utf-8 -*-
"""全库横评：每个会话的 (峰值 ctx, 压缩代数, 退化串, 推理语言 ASCII 占比)。
用途：检验「长度 / 压缩代数 / 语言」这些候选变量，哪个能区分出退化会话。
输出按 ASCII 降序 + 末尾打印所有 maxrun>=8 的会话与分组计数。

用法: python3 corpus_scan.py [--json]
注意：这是**未去重**的总表（fork 会复制历史，峰值可逐 token 相同）。
      要按同族去重看 family_compare.py。
"""
import json, re, subprocess, os, glob, sys, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ROOT = os.path.join(WORKSPACE, "dsh-domus-0.2.2-rc.1", "sessions")
CJK = "\u4e00-\u9fff"
RUN = re.compile(r"([%s])(?:\s*\1){3,}" % CJK)


def main():
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, "*", "session-*", "session.v4.jsonl.zstd"))):
        if os.path.getsize(p) < 4096:      # 迁移空壳
            continue
        sid = os.path.basename(os.path.dirname(p))[8:16]
        proc = subprocess.Popen(["zstd", "-dc", p], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        n_sum = peak = runs = maxrun = 0
        ascii_n = chars = turns = 0
        for raw in proc.stdout:
            try:
                e = json.loads(raw)
            except Exception:
                continue
            t = e.get("type")
            if t == "compaction/summary":
                n_sum += 1
            elif t == "turn/start":
                turns += 1
            elif t == "assistant/message":
                d = e.get("data") or {}
                u = d.get("usage") or {}
                peak = max(peak, (u.get("inputTokens") or 0) + (u.get("cacheReadTokens") or 0))
                for b in (d.get("message") or {}).get("content") or []:
                    if not isinstance(b, dict) or b.get("type") != "reasoning":
                        continue
                    txt = b.get("text") or ""
                    chars += len(txt)
                    ascii_n += sum(1 for c in txt if ord(c) < 128)
                    for m in RUN.finditer(txt):
                        runs += 1
                        maxrun = max(maxrun, sum(1 for c in m.group(0) if c == m.group(1)))
        proc.wait()
        rows.append(dict(sid=sid, turns=turns, peak=peak, cgen=n_sum, runs=runs, maxrun=maxrun,
                         ascii=(ascii_n / chars if chars else 0)))
    if "--json" in sys.argv:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    rows.sort(key=lambda r: -r["ascii"])
    print("%-9s %5s %8s %4s %5s %5s %6s" % ("id", "turns", "peak", "cgen", "runs", "maxrun", "ascii%"))
    for r in rows[:15]:
        print("%-9s %5d %8d %4d %5d %5d %5.0f%%" % (r["sid"], r["turns"], r["peak"], r["cgen"],
                                                    r["runs"], r["maxrun"], 100 * r["ascii"]))
    print("...")
    for r in rows:
        if r["maxrun"] >= 8:
            print("DEGEN %-9s turns=%d peak=%d cgen=%d runs=%d maxrun=%d ascii=%.0f%%" %
                  (r["sid"], r["turns"], r["peak"], r["cgen"], r["runs"], r["maxrun"], 100 * r["ascii"]))
    print()
    print("会话数=%d  ASCII 中位=%.0f%%  最高峰值=%d（%s，maxrun=%d）" %
          (len(rows), 100 * statistics.median(r["ascii"] for r in rows),
           max(r["peak"] for r in rows),
           max(rows, key=lambda r: r["peak"])["sid"],
           max(rows, key=lambda r: r["peak"])["maxrun"]))
    for thr in (480000, 600000):
        g = [r for r in rows if r["peak"] >= thr]
        print("峰值 >=%dK: %d 个，退化 %d 个" % (thr // 1000, len(g), sum(1 for r in g if r["maxrun"] >= 8)))


if __name__ == "__main__":
    main()
