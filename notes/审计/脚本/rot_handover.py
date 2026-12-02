# -*- coding: utf-8 -*-
"""交接对照卡：把「索引交接」那次自然实验，做成一条命令。

核心认识（2026-12-02 用户指出的）：DSH 的 session.v4.jsonl 把原始数据整份记下来了，
所以交接实验的**原料不用当场手抄**，事后从两边日志里重放即可：
  · 索引原文      -> 旧会话 assistant 的 text 块（带 U+2591 标记那一块）
  · 压缩摘要      -> 旧会话 compaction/summary.summary
  · 交接点状态    -> 索引那一 turn 的 usage / 命中数
  · 任务重新表述  -> 新会话第一条 user/message 原文
  · 配对关系      -> 用新会话首条消息的签名去旧会话里扫（--auto）
只有**预登记的预测**不在日志里，那一句必须人记。

用法:
    python3 rot_handover.py <旧会话 id> <新会话 id>
    python3 rot_handover.py --auto <新会话 id>          # 自动找配对
判据与判定规则见 ../退化取证-判据与指标表.md §八。
"""
import json, sys, os, glob, datetime, subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rot_metrics as R

MARK = chr(0x2591)
HOME = R.WORKSPACE


def fmt(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000).strftime("%m-%d %H:%M")
    except Exception:
        return "?"


def title_of(ev):
    t = None
    for e in ev:
        if e.get("type") == "session/title":
            d = e.get("data") or {}
            if d.get("title"):
                t = d["title"]
    return t


def per_turn(ev):
    per = {}
    for e in ev:
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        t = d.get("turn")
        if t is None:
            continue
        a = per.setdefault(t, dict(ctx=0, runs=0, loose=0, maxrun=0, short=0, lines=0, time=0))
        u = d.get("usage") or {}
        a["ctx"] = max(a["ctx"], (u.get("inputTokens") or 0) + (u.get("cacheReadTokens") or 0))
        a["time"] = max(a["time"], e.get("time") or 0)
        for b in (d.get("message") or {}).get("content") or []:
            if not isinstance(b, dict) or b.get("type") != "reasoning":
                continue
            txt = b.get("text") or ""
            lens = R.runs_in(txt)
            lo = R.loose_in(txt)
            a["runs"] += len(lens)
            a["loose"] += len(lo)
            a["maxrun"] = max([a["maxrun"]] + lens + [n for _, n in lo])
            a["short"] += sum(1 for l in txt.split(chr(10)) if 0 < len(l.strip()) <= 4)
            a["lines"] += max(1, len(txt.split(chr(10))))
    return per


def hits(a):
    return max(a["runs"], a["loose"])


def texts_of(ev):
    """[(seq, turn, text)] —— assistant 的正文块"""
    out = []
    for e in ev:
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        body = "".join(b.get("text") or "" for b in (d.get("message") or {}).get("content") or []
                       if isinstance(b, dict) and b.get("type") == "text")
        if body:
            out.append((e.get("seq"), d.get("turn"), body))
    return out


def index_blocks(ev):
    """索引块：正文里含 U+2591 标记（或「对话索引」四字）的那些 text 块"""
    blocks = []
    for seq, turn, body in texts_of(ev):
        if MARK in body or "对话索引" in body:
            blocks.append(dict(seq=seq, turn=turn, text=body,
                                runs=len(R.runs_in(body)) + len(R.loose_in(body))))
    return blocks


def summaries(ev):
    out = []
    for e in ev:
        if e.get("type") != "compaction/summary":
            continue
        s = (e.get("data") or {}).get("summary")
        if isinstance(s, list):
            s = "".join(str(x) for x in s)
        s = s or ""
        out.append(dict(seq=e.get("seq"), time=e.get("time"), text=s,
                        shadowed=(e.get("data") or {}).get("shadowedTokenCount") or 0,
                        runs=len(R.runs_in(s)) + len(R.loose_in(s))))
    return out


def first_user_message(ev):
    for e in ev:
        if e.get("type") != "user/message":
            continue
        c = (e.get("data") or {}).get("content") or []
        txt = "".join(b.get("text") or "" for b in c if isinstance(b, dict))
        if txt.strip():
            return txt
    return ""


def signature(msg):
    """从首条消息里取一段签名：最长的那一行，前 48 字（索引块通常就是它）"""
    lines = [l.strip() for l in msg.split(chr(10)) if l.strip()]
    if not lines:
        return ""
    longest = max(lines, key=len)
    return longest[:48] if len(longest) >= 16 else msg.strip()[:48]


def auto_pair(new_id):
    """拿新会话首条消息的签名，回扫所有旧会话的 user/message。"""
    new_p = R.resolve(new_id)
    new_ev = R.load(new_p)
    sig = signature(first_user_message(new_ev))
    if len(sig) < 16:
        sys.exit("新会话首条消息太短，签名不可用——请手工指定旧会话 id")
    print("签名：%r" % sig)
    roots = R.session_roots()
    hits_found = []
    for root in roots:
        for p in glob.glob(os.path.join(root, "*", "session-*", "session.v4.jsonl.zstd")):
            if os.path.abspath(p) == os.path.abspath(new_p) or os.path.getsize(p) < 4096:
                continue
            try:
                ev = R.load(p)
            except Exception:
                continue
            for e in ev:
                if e.get("type") != "user/message":
                    continue
                c = (e.get("data") or {}).get("content") or []
                txt = "".join(b.get("text") or "" for b in c if isinstance(b, dict))
                if sig in txt:
                    hits_found.append((p, title_of(ev), os.path.getsize(p),
                                       datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%m-%d %H:%M")))
                    break
    if not hits_found:
        sys.exit("没有会话的用户消息里出现这段签名——这一对不是「粘贴交接」，可能手工改写过")
    hits_found.sort(key=lambda x: -x[2])
    print("候选旧会话 %d 个：" % len(hits_found))
    for p, t, sz, mt in hits_found:
        print("  %-46s %5.1fMB  %s  %s" % (os.path.basename(os.path.dirname(p))[:46], sz / 1048576, mt, t))
    if len(hits_found) > 1:
        print("→ 多个候选：挑「消息里那段签名所在位置最靠后 / 时间最晚」的那个，或直接手工指定 id")
    print("→ 直接跑： python3 rot_handover.py %s %s" %
          (os.path.basename(os.path.dirname(hits_found[0][0]))[8:16], new_id))
    return hits_found[0][0]


def main():
    if len(sys.argv) < 3:
        sys.exit("用法: python3 rot_handover.py <旧id> <新id>  |  python3 rot_handover.py --auto <新id>")
    if sys.argv[1] == "--auto":
        old_p = auto_pair(sys.argv[2])
        new_p = R.resolve(sys.argv[2])
    else:
        old_p, new_p = R.resolve(sys.argv[1]), R.resolve(sys.argv[2])
    old, new = R.load(old_p), R.load(new_p)
    op, np_ = per_turn(old), per_turn(new)

    print("== 两边是谁（日志自带，不用手记）==")
    for tag, ev, p in (("旧", old, old_p), ("新", new, new_p)):
        turns = [e["data"].get("turn") for e in ev if e.get("type") == "turn/start"]
        print("  %s %s（「%s」）turn=%d" % (tag, os.path.basename(os.path.dirname(p)), title_of(ev), len(turns)))

    print("== 旧会话：交接点（索引那一 turn 的状态，可直接从日志重放）==")
    blocks = index_blocks(old)
    if blocks:
        b = blocks[-1]
        a = op.get(b["turn"], {})
        print("  索引块 seq=%s turn=%s 长度=%d 字符 串=%d" % (b["seq"], b["turn"], len(b["text"]), b["runs"]))
        print("  该 turn  ctx=%s  hits=%s  maxrun=%s  (%s)" % (a.get("ctx"), hits(a) if a else "—",
                                                             a.get("maxrun") if a else "—", fmt(a.get("time")) if a else "—"))
        print("  更早的索引块：%d 个" % (len(blocks) - 1))
    else:
        print("  旧会话里没有找到索引块（可能索引是从别处粘过来的，或用了别的格式）")
    if op:
        last = max(op)
        peak_t = max(op, key=lambda t: op[t]["ctx"])
        first = next((t for t in sorted(op) if hits(op[t]) > 0), None)
        print("  最后 turn=%d ctx=%d hits=%d；峰值 ctx=%d @ turn %d；首现 turn=%s(ctx=%s)" %
              (last, op[last]["ctx"], hits(op[last]), op[peak_t]["ctx"], peak_t,
               first, op[first]["ctx"] if first else "—"))
        ref_ctx = op[first]["ctx"] if first else op[peak_t]["ctx"]
    else:
        ref_ctx = 0

    print("== 新会话：首条消息原文（H2 的唯一变量，日志里有）==")
    msg = first_user_message(new)
    flat = " ".join(msg.split())
    print("  %s%s" % (flat[:220], " …" if len(flat) > 220 else ""))
    print("  （长度 %d 字符）" % len(msg))

    print("== 新会话：前 10 个 turn ==")
    print("  %-5s %-12s %9s %6s %6s %7s %6s" % ("turn", "time", "ctx", "hits", "tight", "maxrun", "短行%"))
    for t in sorted(np_)[:10]:
        a = np_[t]
        print("  %-5s %-12s %9d %6d %6d %7d %5.0f%%" %
              (t, fmt(a["time"]), a["ctx"], hits(a), a["runs"], a["maxrun"],
               100 * a["short"] / max(1, a["lines"])))
    first_new = next((t for t in sorted(np_) if hits(np_[t]) > 0), None)
    if first_new is None:
        print("  → 前 10 turn 零命中")
    else:
        print("  → 新会话首现 turn=%s，ctx=%d（旧会话首现是 %d）" % (first_new, np_[first_new]["ctx"], ref_ctx))
        if ref_ctx and np_[first_new]["ctx"] < ref_ctx * 0.6:
            print("     ⚠ 在明显更低的上下文上就犯了 ⇒ 支持「不是长度」；看交接件是否携带、或任务驱动")

    print("== 交接件污染（新会话吃的就是这些，脚本直接扫）==")
    any_run = False
    for s in summaries(old):
        any_run = any_run or s["runs"] > 0
        print("  %-26s len=%-6d 遮蔽=%-7d 串=%d" % ("compaction/summary seq=%s" % s["seq"], len(s["text"]),
                                                  s["shadowed"], s["runs"]))
    for b in blocks or []:
        any_run = any_run or b["runs"] > 0
        print("  %-26s len=%-6d 串=%d" % ("索引块 seq=%s" % b["seq"], len(b["text"]), b["runs"]))
    if not any_run:
        print("  → 交接件里没有同形串：新会话若仍复现，不能归给「交接件携带退化文本」")

    print("== 判读（三条，逐条看，不替你下结论）==")
    print("  ① 新会话在 <60% 旧首现 ctx 上出现串 → 长度不是共同原因")
    print("  ② 新会话到「旧首现 ctx」仍为零     → 旧会话的原始历史（或其退化文本）是必要条件")
    print("  ③ 新会话到 ~同一 ctx 才再犯        → 每个会话各有自己的累积过程，换会话能重置")
    print()
    print("⚠ 若「新会话」就是你现在正在敲字的这一场，它的命中多半来自你自己在引用退化文本")
    print("  （取证者会变成病人）——先把当前会话排除，再拿数字说事。")


if __name__ == "__main__":
    main()
