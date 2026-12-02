# -*- coding: utf-8 -*-
"""单会话退化时间线：逐 turn 列出上下文水位、退化串数/长度、reasoning 字符数，并标出压缩事件。

用法:
    zstd -dc <会话>/session.v4.jsonl.zstd > /tmp/a.jsonl
    python3 rot_detail.py /tmp/a.jsonl
判据与阈值说明见 ../材料/现场快照-20261202-session-a8401d73-而退化.md §六。
"""
import json, re, sys, datetime, collections

PATH = sys.argv[1] if len(sys.argv) > 1 else "/tmp/a.jsonl"
CJK = "\u4e00-\u9fff"
run_re = re.compile(r"([%s])(?:\s*\1){3,}" % CJK)


def fmt(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000).strftime("%m-%d %H:%M:%S")
    except Exception:
        return "?"


def main():
    events = [json.loads(l) for l in open(PATH, encoding="utf-8") if l.strip()]

    # 压缩事件（时间线锚点）
    comp = {}
    for e in events:
        t = e.get("type") or ""
        if t == "compaction/summary":
            comp[e.get("seq")] = (e["time"], e["data"].get("shadowedTokenCount"))

    per = collections.defaultdict(lambda: dict(chars=0, runs=0, runchars=0, lenmax=0,
                                               tin=0, out=0, time=0, seqs=[]))
    for e in events:
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        turn = d.get("turn")
        if turn is None:
            continue
        u = d.get("usage") or {}
        a = per[turn]
        a["tin"] = max(a["tin"], (u.get("inputTokens") or 0) + (u.get("cacheReadTokens") or 0))
        a["out"] = max(a["out"], u.get("outputTokens") or 0)
        a["time"] = max(a["time"], e.get("time") or 0)
        for b in (d.get("message") or {}).get("content") or []:
            if not isinstance(b, dict) or b.get("type") != "reasoning":
                continue
            txt = b.get("text") or ""
            a["chars"] += len(txt)
            lens = []
            for m in run_re.finditer(txt):
                k = sum(1 for c in m.group(0) if c == m.group(1))
                a["runs"] += 1
                a["runchars"] += k
                a["lenmax"] = max(a["lenmax"], k)
                lens.append(k)
            if lens:
                a["seqs"].append(lens)

    print("%-5s %-13s %10s %7s %6s %8s %7s  %s" %
          ("turn", "time", "ctx", "reas_ch", "runs", "runchars", "maxrun", "run_lengths"))
    first = None
    for turn in sorted(per):
        a = per[turn]
        if a["runs"]:
            first = first if first is not None else turn
        mark = " <-- 首现" if first == turn else ""
        lens = ";".join(str(x) for row in a["seqs"] for x in row)
        print("%-5s %-13s %10s %7d %6d %8d %7d  %s%s" %
              (turn, fmt(a["time"]), a["tin"], a["chars"], a["runs"],
               a["runchars"], a["lenmax"], lens[:70], mark))

    print()
    print("压缩事件：")
    for seq, (t, tok) in comp.items():
        print("  seq=%-5s %s  遮蔽 %s token" % (seq, fmt(t), tok))


if __name__ == "__main__":
    main()
