# -*- coding: utf-8 -*-
"""退化取证·指标卡：一条命令把「怪味」拆成可比的数字。

用法:
    python3 rot_metrics.py <会话>/session.v4.jsonl.zstd
    python3 rot_metrics.py /tmp/a.jsonl --json

输出六段：基本 / 退化 / 逐 turn / 上下文 / 外部信号 / 阴性检查。
判据与判定规则见 ../材料/退化取证-判据与指标表.md。
"""
import json, re, sys, os, glob, subprocess, datetime, statistics

CJK = "\u4e00-\u9fff"
# tight：同一个汉字紧挨着重复（「而 而 而 而」）——容忍空白
RUN_RE = re.compile(r"([%s])(?:\s*\1){3,}" % CJK)
# 计划语：正文里出现这些，说明推理通道漏进了答案通道
META_RE = re.compile(r"\bLet me\b|\bHmm\b|\bI need to\b|让我先|让我想想|我先算")
# 自诊/恢复：模型自己报告「脑子乱了/文本坏了」并改策略。注意要按块类型分开统计——
# 出现在 reasoning 里是「自诊」，出现在 text 里更可能是「泄漏」（见 planning_leak）。
# 自诊/恢复要**两级**，因为实测裸词误报极高：
#   · 裸 truncated：14 条里 12 条是「工具输出被截断」；
#   · 裸 let me just write：正常规划语（"let me just write the column…"），占多数；
#   · 裸 garbled：有时是在说**引文/草稿**有错字（turn 69/85），不一定是自己脑子乱了。
# 所以只有「自指 + 坏了」的搭配算 strong，其余只记为 weak，供人看。
RECOVERY_STRONG_RE = re.compile(
    r"my thinking got\s+(?:truncated|garbled)|"
    r"thinking got\s+(?:truncated|garbled)|"
    r"(?:that|this|the)\s+(?:last\s+bit|bit|段|句)[^。\n]{0,24}(?:garbled|乱|坏)|"
    r"我(?:的)?(?:思考|思路|推理)[^。\n]{0,10}(?:乱|坏|碎|断)",
    re.I)
RECOVERY_WEAK_RE = re.compile(r"\bgarbled\b|let me just write", re.I)
# 承诺未执行：一个 turn 的**最后一条**消息里宣告了「我现在就做 X」，却没有任何 tool-call。
# 实测纯文本精度约 50%：对用户的指示（"直接回复她那封 ok 就行"）、带条件的提议（"如果需要…"）
# 都会命中 ⇒ 只当**候选**报，判定要人看一眼。
PROMISE_RE = re.compile(r"我现在|下一件事|接下来我|我这就|让我(?:先|来)?|我去|我先把|Let me\b", re.I)
COND_RE = re.compile(r"如果|要是|需要的话|要不要|还是|你只要|你看|或者你|等你")
# loose：同一个 1–2 字单元用标点/空白隔开重复（「做。做。做。做。」）——覆盖 10-25/11-03 那两例
LOOSE_RE = re.compile(r"([%s]{1,2})(?:[。、，！？,.\s]{0,3}\1){3,}" % CJK)


HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # 用户笔记/审计/脚本 -> 工作区根


def session_roots():
    return sorted(glob.glob(os.path.join(WORKSPACE, "dsh-domus-*", "sessions")))


def resolve(arg):
    """把「一个会话 id」变成日志路径。接受：文件路径 / 完整 id / 前 8 位 / 带 session- 前缀 / last。"""
    if os.path.isfile(arg):
        return arg
    key = arg[8:] if arg.startswith("session-") else arg
    roots = session_roots()
    if not roots:
        sys.exit("找不到任何 dsh-domus-*/sessions —— 这不是工作区布局？脚本位置：%s" % HERE)
    if key == "last":
        cands = [p for r in roots for p in glob.glob(os.path.join(r, "*", "session-*", "session.v4.jsonl.zstd"))]
        if not cands:
            sys.exit("last：没有找到任何会话日志")
        return max(cands, key=os.path.getmtime)
    hits = sorted({p for r in roots
                   for p in glob.glob(os.path.join(r, "*", "session-" + key + "*", "session.v4.jsonl.zstd"))})
    if not hits:
        sys.exit("没有匹配 session-%s* 的会话日志（工作区：%s）" % (key, WORKSPACE))
    # 迁移会在多个 domus 里留一份几百字节的空壳（只有 session 头），别拿它当现场
    real = [h for h in hits if os.path.getsize(h) >= 4096]
    if real and len(real) < len(hits):
        print("（跳过 %d 个 <4 KB 的迁移空壳）" % (len(hits) - len(real)), file=sys.stderr)
        hits = real
    if len(hits) > 1:
        print("id 前缀不唯一，候选 %d 个（用更长前缀重跑）：" % len(hits), file=sys.stderr)
        for h in hits:
            print("  %s  %s" % (datetime.datetime.fromtimestamp(os.path.getmtime(h)).strftime("%Y-%m-%d %H:%M"),
                                h), file=sys.stderr)
        sys.exit(2)
    return hits[0]


def load(path):
    # 注意：必须按 b"\n" 切，不能用 str.splitlines()——后者会把 JSON 字符串里的
    # U+2028 / U+0085 也当换行，把一条记录劈成两半（实测 json 解码在 char 0 处炸）。
    head = open(path, "rb").read(4)
    if head == b"\x28\xb5\x2f\xfd":   # zstd 魔数：按内容判，不按后缀判（后缀可能是 .zst / .zstd / 任意）
        raw = subprocess.run(["zstd", "-dc", path], capture_output=True, check=True).stdout
    else:
        raw = open(path, "rb").read()
    out = []
    for line in raw.split(b"\n"):
        line = line.strip()
        if not line:
            continue
        out.append(json.loads(line.decode("utf-8", "replace")))
    return out


def fmt(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000).strftime("%m-%d %H:%M:%S")
    except Exception:
        return "?"


def runs_in(txt):
    return [sum(1 for c in m.group(0) if c == m.group(1)) for m in RUN_RE.finditer(txt)]


def loose_in(txt):
    return [(m.group(1), m.group(0).count(m.group(1))) for m in LOOSE_RE.finditer(txt)]


def rank(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spear(xs, ys):
    if len(xs) < 3:
        return None
    rx, ry = rank(xs), rank(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = sum((a - mx) ** 2 for a in rx) ** 0.5
    dy = sum((b - my) ** 2 for b in ry) ** 0.5
    return None if dx * dy == 0 else num / (dx * dy)


def hits(p):
    """一个 turn 的「命中数」。tight 与 loose 是包含关系（紧挨着的串两边都能匹配），
    取 max 而不是相加——相加会把同一串数两遍（实测会把斜率直接放大一倍）。"""
    return max(p["runs"], p.get("loose", 0))


def slope(xs, ys):
    if len(xs) < 2:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    return None if den == 0 else sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def main():
    if len(sys.argv) < 2:
        sys.exit("用法: python3 rot_metrics.py <会话 id 前缀 | 日志路径 | last> [--json]")
    as_json = "--json" in sys.argv
    path = resolve(sys.argv[1])
    ev = load(path)

    # 标题：取最后一条 session/title（首条多是「首句兜底」，会被 provider / 用户覆盖）
    title, title_src = None, None
    for e in ev:
        if e.get("type") == "session/title":
            d = e.get("data") or {}
            if d.get("title"):
                title, title_src = d["title"], (d.get("source") or {}).get("kind")
    sid = None
    for e in ev:
        if e.get("type") == "session":
            sid = e.get("id")
            break

    meta = {}
    for e in ev:
        if e.get("type") == "request/context":
            meta = e.get("data") or {}
            break
    for e in ev:
        if e.get("type") == "request/header":
            cfg = ((e.get("data") or {}).get("header") or {}).get("config") or {}
            meta.update({k: v for k, v in cfg.items() if k not in meta})
            break

    turns = [e["data"].get("turn") for e in ev if e.get("type") == "turn/start"]
    tspan = [e.get("time") or 0 for e in ev if e.get("type") == "turn/start"]
    span = (max(tspan) - min(tspan)) / 86400000 if tspan else 0

    per = {}
    for e in ev:
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        turn = d.get("turn")
        if turn is None:
            continue
        a = per.setdefault(turn, dict(ctx=0, chars=0, runs=0, runchars=0, maxrun=0,
                                      out=0, time=0, aborted=False))
        u = d.get("usage") or {}
        a["ctx"] = max(a["ctx"], (u.get("inputTokens") or 0) + (u.get("cacheReadTokens") or 0))
        a["out"] += u.get("outputTokens") or 0
        a["time"] = max(a["time"], e.get("time") or 0)
        for b in (d.get("message") or {}).get("content") or []:
            if not isinstance(b, dict) or b.get("type") != "reasoning":
                continue
            txt = b.get("text") or ""
            a["chars"] += len(txt)
            lens = runs_in(txt)
            a["runs"] += len(lens)
            a["runchars"] += sum(lens)
            a["maxrun"] = max([a["maxrun"]] + lens)
            lo = loose_in(txt)
            a["loose"] = a.get("loose", 0) + len(lo)
            a["loose_top"] = max([a.get("loose_top", 0)] + [n for _, n in lo])
            # 短行：整行只有 1–4 个汉字 + 标点（「做。」「好。」「（做）」）——
            # 专治「仪式化节拍」：单元在换（做/写/好），逐字判据抓不到，但行长相不变。
            shorts = [l for l in txt.split(chr(10)) if 0 < len(l.strip()) <= 4]
            a["short"] = a.get("short", 0) + len(shorts)
            a["lines"] = a.get("lines", 0) + max(1, len(txt.split(chr(10))))

    # 压缩与中止
    # 压缩事件的 turn 不在 summary 里，在 compaction/start|end 里——按 compactionId 配对
    cid_turn = {}
    for e in ev:
        if e.get("type") in ("compaction/start", "compaction/end"):
            d = e.get("data") or {}
            if d.get("compactionId") and d.get("turn") is not None:
                cid_turn[d["compactionId"]] = d["turn"]
    comp = []
    for e in ev:
        if e.get("type") == "compaction/summary":
            d = e.get("data") or {}
            comp.append(dict(seq=e["seq"], turn=cid_turn.get(d.get("compactionId")),
                             time=e["time"],
                             shadowed=d.get("shadowedTokenCount") or 0))
    aborted = set()
    for e in ev:
        if e.get("type") != "turn/end":
            continue
        r = (e.get("data") or {}).get("reason") or {}
        if r.get("kind") == "aborted":
            aborted.add((e.get("data") or {}).get("turn"))
    retries = [e for e in ev if e.get("type") == "llm/retry"]

    onset = next((t for t in sorted(per) if per[t]["runs"] > 0 or per[t].get("loose", 0) > 0), None)
    onset_msg_time = None
    if onset is not None:
        for e in ev:
            if e.get("type") != "assistant/message":
                continue
            d = e.get("data") or {}
            if d.get("turn") != onset:
                continue
            reas = "".join(b.get("text") or "" for b in (d.get("message") or {}).get("content") or []
                           if isinstance(b, dict) and b.get("type") == "reasoning")
            if runs_in(reas):
                onset_msg_time = e.get("time")
                break
    peak_turn = max(per, key=lambda t: per[t]["ctx"]) if per else None

    # 共变量：累计历史退化字符（自模仿载荷）
    cum = 0
    for t in sorted(per):
        per[t]["cum_prior"] = cum
        cum += per[t]["runchars"]

    order = [t for t in sorted(per) if onset is not None and t >= onset]
    # 「压缩后」= 首现之后发生过至少一次 summary 的那些 turn
    comp_turns = sorted(c["turn"] for c in comp if c["turn"] is not None)
    post_cut = next((ct for ct in comp_turns if onset is not None and ct >= onset), None)
    post = [t for t in order if post_cut is not None and t > post_cut]

    out = dict(path=path, meta=meta, turns=len(turns), span_days=round(span, 2),
               short_lines=sum(p.get("short", 0) for p in per.values()),
               short_ratio=(sum(p.get("short", 0) for p in per.values()) /
                            max(1, sum(p.get("lines", 0) for p in per.values()))),
               runs=sum(p["runs"] for p in per.values()),
               runchars=sum(p["runchars"] for p in per.values()),
               maxrun=max([p["maxrun"] for p in per.values()] or [0]),
               onset_turn=onset, onset_time=fmt(onset_msg_time) if onset_msg_time else None,
               post_compaction_first_ctx=next((per[t]["ctx"] for t in post if per[t]["ctx"] > 0), None),
               onset_ctx=per[onset]["ctx"] if onset else None,
               peak_ctx=per[peak_turn]["ctx"] if peak_turn is not None else None,
               peak_turn=peak_turn,
               compaction_gen=len([c for c in comp
                                   if onset_msg_time is not None and c["time"] < onset_msg_time]),
               shadowed_total=sum(c["shadowed"] for c in comp),
               post_onset_slope=slope(list(range(len(order))), [hits(per[t]) for t in order]),
               post_compaction_slope=slope(list(range(len(post))), [hits(per[t]) for t in post]),
               aborts=len(aborted),
               aborts_near_onset=len([t for t in aborted if onset is not None and 0 <= (t - onset) <= 10]),
               retries=len(retries),
               corr_runs_ctx=spear([per[t]["ctx"] for t in order], [hits(per[t]) for t in order]),
               corr_runs_prior=spear([per[t]["cum_prior"] for t in order], [hits(per[t]) for t in order]),
               )

    # 阴性检查
    sumruns = 0
    for e in ev:
        if e.get("type") != "compaction/summary":
            continue
        s = (e.get("data") or {}).get("summary")
        if isinstance(s, list):
            s = "".join(str(x) for x in s)
        sumruns += len(runs_in(s or ""))
    out["summary_runs"] = sumruns

    # 泄漏：正文块里出现同样的重复（与 reasoning 是否退化无关，独立统计）
    # 注意盲区：落单一次的仪式词（11-03 那 2/944「写。」「做。」）抓不到，需要按词表另扫。
    leak = 0
    degen_msgs = 0
    planning_leaks = []
    recov = []
    weak_hits = []
    leak_runs = []
    promise_cand = []
    empty_steps = []
    by_turn = {}
    for e in ev:
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        by_turn.setdefault(d.get("turn"), []).append(e)
    for turn, ms in by_turn.items():
        ms.sort(key=lambda x: (x.get("data") or {}).get("step") or 0)
        blocks = ((ms[-1].get("data") or {}).get("message") or {}).get("content") or []
        # 收尾步只有 reasoning：没有 text 也没有 tool-call ⇒ 用户看到"思考在动、正文不出"
        # （2026-12-10 turn 587：5 次重试全这样，最后 turn/end 报 EMPTY_RESPONSE）
        kinds = {b.get("type") for b in blocks if isinstance(b, dict)}
        if "reasoning" in kinds and "text" not in kinds and "tool-call" not in kinds:
            empty_steps.append(turn)
        if any(isinstance(b, dict) and b.get("type") == "tool-call" for b in blocks):
            continue
        body = "".join(b.get("text") or "" for b in blocks
                       if isinstance(b, dict) and b.get("type") == "text")
        tail = body[-200:]
        if PROMISE_RE.search(tail) and not COND_RE.search(tail) and "？" not in tail and "?" not in tail:
            promise_cand.append(dict(turn=turn, tail=tail[-80:].replace(chr(10), " ")))
    for e in ev:
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        reas = "".join(b.get("text") or "" for b in (d.get("message") or {}).get("content") or []
                       if isinstance(b, dict) and b.get("type") == "reasoning")
        body = "".join(b.get("text") or "" for b in (d.get("message") or {}).get("content") or []
                       if isinstance(b, dict) and b.get("type") == "text")
        if runs_in(reas) or loose_in(reas):
            degen_msgs += 1
        body_runs = runs_in(body)
        if body_runs:
            leak += 1
            # 记住「正文里的串」在哪：位置比例 + 最长串（12-03 17:47 起，串已经漏进正文了）
            positions = [m.start() for m in RUN_RE.finditer(body)]
            leak_runs.append(dict(turn=d.get("turn"), step=d.get("step"), length=len(body),
                                  max_run=max(body_runs), pos_pct=100 * positions[0] // max(1, len(body))))
        # 第二种泄漏：不是重复串，而是**计划语**跑到正文里（"Let me …" / "Hmm —" / "让我先"）
        # 实测 2026-12-03 11:14 turn 328：正文前 1,096 字正常，随后切进 planning，
        # 并以「Let me run the calc and write.」结束 —— 而工具调用根本没发。
        m = list(META_RE.finditer(body))
        if m:
            # 位置很关键：末段（81–97%）与中段（55–59%）是两种形态——
            # 末段是「断头」，中段是「串台后又接上」。tail 就是接上之后还有多少字。
            planning_leaks.append(dict(
                turn=d.get("turn"), step=d.get("step"), length=len(body), count=len(m),
                first_pct=100 * m[0].start() // max(1, len(body)),
                last_pct=100 * m[-1].start() // max(1, len(body)),
                tail=len(body) - m[-1].end(),
                sample=[x.group(0) for x in m[:3]]))
        # 自诊/恢复事件：按块类型分别记，并给出「自诊前/后各有几个重复串」——
        # 只有 reasoning 里的才算「自己识破」，text 里的按泄漏处理。
        for b in (d.get("message") or {}).get("content") or []:
            if not isinstance(b, dict) or b.get("type") not in ("reasoning", "text"):
                continue
            t = b.get("text") or ""
            hit = RECOVERY_STRONG_RE.search(t)
            if hit:
                before = sum(1 for m2 in RUN_RE.finditer(t[:hit.start()]))
                after = sum(1 for m2 in RUN_RE.finditer(t[hit.end():]))
                recov.append(dict(turn=d.get("turn"), step=d.get("step"), block=b.get("type"),
                                  phrase=hit.group(0)[:40], pos=hit.start(), length=len(t),
                                  runs_before=before, runs_after=after))
                continue
            weak = RECOVERY_WEAK_RE.search(t)
            if weak:
                weak_hits.append(dict(turn=d.get("turn"), step=d.get("step"),
                                      block=b.get("type"), phrase=weak.group(0)))
    # 短行占比：任务相关（写作会话天然多短行），所以看「本会话内相对中位数的倍数」
    ratios = {t: (per[t].get("short", 0) / max(1, per[t].get("lines", 1)))
              for t in per if per[t].get("lines", 0) >= 5}
    med = statistics.median(ratios.values()) if ratios else 0.0
    burst = sorted(((t, r) for t, r in ratios.items() if r >= max(0.05, 2 * med)),
                   key=lambda x: -x[1])[:5]
    out["short_median_ratio"] = med
    out["short_burst"] = burst
    out["loose_runs"] = sum(p.get("loose", 0) for p in per.values())
    out["loose_max"] = max([p.get("loose_top", 0) for p in per.values()] or [0])
    out["degenerate_messages"] = degen_msgs
    out["leak"] = leak
    out["planning_leak"] = planning_leaks
    out["leak_runs"] = leak_runs
    out["recovery_events"] = recov
    out["recovery_weak"] = weak_hits
    out["promise_no_action"] = promise_cand
    out["empty_steps"] = sorted(empty_steps)
    errs = {}
    for e in ev:
        if e.get("type") != "turn/end":
            continue
        r = (e.get("data") or {}).get("reason") or {}
        if r.get("kind") == "error":
            code = (r.get("error") or {}).get("code") or "?"
            errs[code] = errs.get(code, 0) + 1
    out["error_turns"] = errs

    ascii_ratio = None
    if onset is not None:
        for e in ev:
            if e.get("type") != "assistant/message":
                continue
            d = e.get("data") or {}
            if d.get("turn") != onset:
                continue
            reas = "".join(b.get("text") or "" for b in (d.get("message") or {}).get("content") or []
                           if isinstance(b, dict) and b.get("type") == "reasoning")
            if reas:
                ascii_ratio = sum(1 for c in reas if ord(c) < 128) / len(reas)
                break
    out["ascii_at_onset"] = ascii_ratio

    # H3 反例：高上下文但零退化
    hi = []
    if peak_turn is not None:
        thr = per[peak_turn]["ctx"] * 0.9
        hi = [t for t in sorted(per) if per[t]["ctx"] >= thr and per[t]["runs"] == 0]
    out["high_ctx_no_runs"] = [(t, per[t]["ctx"]) for t in hi]

    if as_json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return

    print("== 基本 ==")
    print("  会话 %s（「%s」，标题来源=%s）" % (sid, title, title_src))
    print("  文件 %s" % path)
    print("  model=%s provider=%s ctxWindow=%s" % (meta.get("model"), meta.get("provider"), meta.get("contextWindow")))
    print("  turns=%d  turn 跨度=%.2f 天" % (out["turns"], out["span_days"]))
    print("== 退化 ==")
    print("  tight（同一字紧挨着）: runs=%d  runchars=%d  maxrun=%d" %
          (out["runs"], out["runchars"], out["maxrun"]))
    print("  loose（同一单元隔标点重复，含「做。做。」型）: 串数=%d  最长=%d" %
          (out["loose_runs"], out["loose_max"]))
    print("  短行（≤4 字，含「做。好。（做）」仪式行）: %d 行 / %.2f%% 的 reasoning 行（会话中位 %.2f%%）" %
          (out["short_lines"], 100 * out["short_ratio"], 100 * out["short_median_ratio"]))
    if out["short_burst"]:
        print("    短行占高峰（≥max(5%%, 2×中位)）: %s" %
              ", ".join("turn %d=%.0f%%" % (t, 100 * r) for t, r in out["short_burst"]))
    else:
        print("    短行占高峰: 无（≤2× 中位）")
    print("  涉及消息=%d 条" % degen_msgs)
    print("  首现: turn %s %s (ctx=%s)" % (onset, out["onset_time"], out["onset_ctx"]))
    print("== 逐 turn（首现前 3 到末尾）==")
    print("  %-5s %-13s %9s %8s %6s %8s %6s" % ("turn", "time", "ctx", "reas_ch", "runs", "runchars", "maxrun"))
    lo = (onset - 3) if onset else sorted(per)[0]
    for t in sorted(per):
        if t < lo:
            continue
        p = per[t]
        print("  %-5s %-13s %9d %8d %6d %8d %6d%s" %
              (t, fmt(p["time"]), p["ctx"], p["chars"], p["runs"], p["runchars"], p["maxrun"],
               "  <-- 首现" if t == onset else ""))
    print("== 上下文 ==")
    print("  峰值 ctx=%s @ turn %s" % (out["peak_ctx"], peak_turn))
    print("  首现前压缩代数=%d  累计遮蔽=%d token" % (out["compaction_gen"], out["shadowed_total"]))
    print("  首现后 runs~turn 斜率=%s（>0 = 没回落）" % out["post_onset_slope"])
    print("  压缩后 runs~turn 斜率=%s（>0 = 压缩后继续升级）" % out["post_compaction_slope"])
    print("  压缩后首个 turn 的 ctx=%s（与首现时 %s 对比：掉了还犯，长度说就不成立）" %
          (out["post_compaction_first_ctx"], out["onset_ctx"]))
    hi = out["high_ctx_no_runs"]
    if hi:
        print("  高上下文但零退化：%d 个 turn（ctx ≥ 90%% 峰值；范围 turn %d–%d，最高 %d）"
              % (len(hi), hi[0][0], hi[-1][0], max(c for _, c in hi)))
    else:
        print("  高上下文但零退化：无")
    print("== 外部信号 ==")
    print("  aborted:user=%d  其中首现后 10 turn 内=%d" % (out["aborts"], out["aborts_near_onset"]))
    print("  llm/retry=%d" % out["retries"])
    print("== 阴性检查 ==")
    print("  compaction/summary 里的退化串=%d（0 = 摘要干净，回灌假设不成立）" % sumruns)
    print("  正文漏出（重复串）=%d / %d 条退化消息" % (leak, degen_msgs))
    for r in out.get("leak_runs") or []:
        print("    turn %s step %s：正文 %d 字，最长串 %d，位于 %d%%" %
              (r["turn"], r["step"], r["length"], r["max_run"], r["pos_pct"]))
    if out["planning_leak"]:
        for r in out["planning_leak"]:
            print("  正文漏出（**计划语**）: turn %s step %s，正文 %d 字，命中 %d 次，位于 %d%%–%d%%，其后还有 %d 字" %
                  (r["turn"], r["step"], r["length"], r["count"],
                   r["first_pct"], r["last_pct"], r["tail"]))
    else:
        print("  正文漏出（计划语）: 无")
    if out["recovery_events"]:
        print("  自诊/恢复事件=%d 条：" % len(out["recovery_events"]))
        for r in out["recovery_events"]:
            where = "思考" if r["block"] == "reasoning" else "正文（更像泄漏）"
            print("    turn %s step %s %s 命中「%s」@%d/%d，前后串数 %d → %d" %
                  (r["turn"], r["step"], where, r["phrase"], r["pos"], r["length"],
                   r["runs_before"], r["runs_after"]))
    else:
        print("  自诊/恢复事件: 无")
    es = out.get("empty_steps") or []
    print("  收尾步只有 reasoning 的 turn=%d%s" %
          (len(es), ("：" + ", ".join(str(x) for x in es[:12])) if es else ""))
    if out.get("error_turns"):
        print("  turn/end 错误分布: " + ", ".join("%s=%d" % kv for kv in sorted(out["error_turns"].items())))
    pc = out.get("promise_no_action") or []
    print("  承诺未执行候选=%d（纯文本精度约 50%%，须人判：是无条件宣告，还是对用户的指示/带条件的提议）" % len(pc))
    for r in pc[:6]:
        print("    turn %s …%s" % (r["turn"], r["tail"]))
    if out.get("recovery_weak"):
        ws = out["recovery_weak"]
        print("  疑似（弱信号，误报多，只列不判）: %d 条 → %s" %
              (len(ws), ", ".join("turn %s/%s" % (w["turn"], w["block"][0]) for w in ws[:8])))
    print("  首现 turn 的 ASCII 占比=%s（高 = 英文推理，低 = 中文推理）" %
          ("%.0f%%" % (100 * ascii_ratio) if ascii_ratio is not None else "n/a"))
    print("== 共变量（判不了因果，只能看谁更像）==")
    def fnum(x):
        return "n/a" if x is None else "%.3f" % x
    print("  Spearman(runs, ctx)=%s   Spearman(runs, 累计历史退化字符)=%s" %
          (fnum(out["corr_runs_ctx"]), fnum(out["corr_runs_prior"])))


if __name__ == "__main__":
    main()
