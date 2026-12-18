# server_bge Windows 转发器：设计规范（只做远程转发）

文件名: 用户笔记/检索/2026-11-20-server_bge-Windows转发器设计规范.md
摘要: 把 `server_bge.py` 的**远程转发分支**单独做成 Windows 侧常驻服务的设计规范。
      不含 torch / sentence-transformers / 本地模型；用于指导实现与验收。
依赖: `<挂载d>:/DataServices/MCP/memoria-del-hielo/server_bge.py`（逻辑母本，**改动须回灌本文**）
      `用户笔记/检索/server_bge-v2-公平限流队列设计.md`（限流器设计意图）
      `用户笔记/检索/server_bge-超窗处理与分块加权平均.md`（溢出三档策略）
状态: **设计文档 + 首版实现**（2026-11-20 定稿并落地 `server_bge_remoteonly.py`；
      同日二次修订：key 顺序、日志形态、`/health` 双模式、`local:`→404、等待预算与 deadline、重试策略、跨平台约束；
      WSL 侧母本 `server_bge.py` **保持不动**）

---

## 〇、定位与边界

### 0.1 为什么是「只做远程转发」

| 事实 | 推论 |
|---|---|
| 上游按 **API key** 结算 RPM/TPM | 配额真相必须单点持有 ⇒ 需要转发器 |
| WSL 侧现役实现含 torch + 本地模型（PSS 1.3 GB，其中 9006 纯转发进程也映射着 333 MB libtorch） | Windows 侧**不重复背这个包袱** |
| Windows 侧目标是 SCM 常驻、低内存、无 Python 生态依赖风险 | 只保留 httpx + 一个 HTTP 框架 |

**明确的非目标**：本地嵌入、本地重排、批作业调度、取号/轮询、模型下载、tokenizer 精确计数（见 §5）。

### 0.2 与既有实现的关系

- WSL 的 `server_bge.py`（9005 本地优先 / 9006 远端优先）**不动**，它是逻辑母本。
- 本文产物是**新文件**（建议名 `bge_gateway.py`，Windows 侧单文件），
  **只实现 9006 的语义**，端口沿用 9006（Windows 侧当前空闲；WSL 侧须先停）。
- 头注释必须写明：**本文件是镜像，逻辑改动须回到母本并回灌**。

---

## 一、不变量（违反即缺陷，不是性能问题）

| 编号 | 不变量 | 违反后果 |
|---|---|---|
| **INV-1** | 配额真相**只有一个持有者**：所有上游流量经本进程 | 多出口 ⇒ 各算各的 ⇒ 必超配额，且 429 无法归因 |
| **INV-2** | 准入 = **两维同时满足**（RPM 余量 ≥1 ∧ TPM 余量 ≥k ∧ inflight < limit） | 只看一维 ⇒ 另一维必爆 |
| **INV-3** | 扣减**事务式**：两维都够才扣；扣后不得回滚 | 先扣 RPM 再发现 TPM 不够 ⇒ 漏令牌/账本分裂 |
| **INV-4** | **令牌余量按时间戳惰性求值**，不设补充线程 | 有 tick 就有时钟漂移与空转 |
| **INV-5** | 派发路径**禁止阻塞**（IRQL/DISPATCH 纪律） | 一个同步调用卡住全部流量 |
| **INV-6** | settle 必须**同窗口**结算（窗口守卫） | 跨窗口结算把额度记到错的分钟 |
| **INV-7** | 单笔代价 > TPM 上限 ⇒ **立即 400**，不排队 | 桶容量就是上限，等待永不成立 |
| **INV-8** | `/health` 必须能区分「我是谁」（pid + host + started_at + 版本） | mirrored 网络下打错对象无法察觉（URL 不变） |

---

## 二、分层与线程模型

```
① 接入层    HTTP 解析、路由（/v1/embeddings、/v1/rerank、/health）
               ↓ 构造作业项 Req{cost=(1,k), deadline, body}
② 准入层    双令牌桶 + 并发闸（只做判定，永不阻塞）
               ↓ 放行
③ 派发层    单点调度器：FIFO（必要 aging），闭式解算下一次可发时刻
               ↓
④ 执行层    连接池（3–4 条 keep-alive，HTTP/1.1）→ 上游
               ↓
⑤ 对账层    用 response.usage 结算；喂 AIMD
               ↑
⑥ 观测层    /health（身份 + 桶 + 窗口 + lag）
```

### 2.1 IRQL 纪律（照搬内核词，便于自查）

| 位置 | 等级 | 规则 |
|---|---|---|
| ② 准入判定、③ 派发 | **DISPATCH** | 只做同步算术与入队出队；**禁止 await I/O、禁止 sleep、禁止日志刷盘** |
| ④ 执行（上游调用） | **PASSIVE** | 允许 await；但只能从 DISPATCH 段**外**进入 |
| ⑤ 对账/结算 | DISPATCH | 同步若干语句 |

实现约束（二十行的「执法」）：

- 一个 **loop 级** `_irql_depth: int`（模块级，不放 contextvars——那是 per-task，语义错）；
- DISPATCH 段进入 `+1`、退出 `-1`；
- PASSIVE 入口断言 `_irql_depth == 0`，否则**立刻抛"`；
- DISPATCH 段异常一律记日志 + 计数（不静默吞）。

> 为什么 per-loop 而不是 per-task：两个 task 可以各自「处于 DISPATCH 段」，
> 但它们是同一根线程，阻塞谁都会卡住全站。IRQL 是线程属性，不是任务属性。

---

## 三、准入算法（可直接实现）

### 3.1 状态

```
rpm_tokens: float   # 容量 = rpm，速率 = rpm/60 每秒，封顶
tpm_tokens: float   # 容量 = tpm，速率 = tpm/60 每秒，封顶
last_refill: monotonic
inflight: int
limit: int          # AIMD 窗口（起点 = max_inflight）
```

### 3.2 惰性补充（INV-4）

```python
def _refill(now):
    dt = now - last_refill
    rpm_tokens = min(rpm, rpm_tokens + rpm / 60 * dt)
    tpm_tokens = min(tpm, tpm_tokens + tpm / 60 * dt)
    last_refill = now
```

**没有 tick、没有补充线程**。任何需要读数的地方（判定/快照）先调它一次。

### 3.3 放行判定（INV-2/INV-3）

```
admit(k):
    _refill(now)
    if inflight >= limit: return BLOCKED
    if rpm_tokens < 1.0:  return BLOCKED
    if tpm_tokens < k:    return BLOCKED
    rpm_tokens -= 1; tpm_tokens -= k; inflight += 1   # 事务式，无回滚
    return ADMITTED
```

### 3.4 下一次可发时刻（闭式解，替代盲轮询）

```
def seconds_until(k):
    if inflight >= limit: return None          # 等 release 事件
    need = 0.0
    if rpm_tokens < 1.0: need = max(need, (1.0 - rpm_tokens) / (rpm/60))
    if tpm_tokens < k:   need = max(need, (k - tpm_tokens) / (tpm/60))
    return need
```

调度器据此装一个一次性定时器；**没有等待者时不装，避免空转句柄**。

**与 §6.1 的接口**：若请求带 deadline（`Prefer: wait` / `X-Max-Wait-Ms`），
调度器可顺手按 **EDF**（deadline 最早者优先）出队，替掉过弱的严格 FIFO；
并且 `seconds_until(队首) > 该请求剩余预算` ⇒ **立即 503**，不排。
EDF 自带老化（deadline 就是老化器），因此不会饿死。

### 3.5 队首阻塞（HOL）

严格 FIFO 防饥饿，但会浪费易腐令牌（队首大请求挡住小请求，桶满着在漏）。
**一期保留严格 FIFO**（简单、可预期）；二期若观测到`桶满且队首卡住`频繁出现，
再引入老化（跳过 N 次给队首加权）。

### 3.6 AIMD（第三维，与速率正交）

| 事件 | 动作 |
|---|---|
| 连续成功 ≥ **max(4, 2×limit)** | `limit += 1`（不超 `max_inflight`）——并发越高要求越长的成功 streak，学 Netflix concurrency-limits 的梯度；也对应多线程下载器「越接近上限越谨慎」的调法 |
| 429 / 超时 / 5xx | `limit = max(1, limit // 2)`，并进入 **冷却期**（`cooldown = 30 s`，期内不加速） |
| 其他 4xx | **中性**（语义错不是拥塞） |

> **默认值（用户 2026-11-20 定）：`max_inflight = 5`**，`aimd_min = 1`。
> 起点 = 天花板 = 5，即 **AIMD 只负责缩容与恢复，不负责扩容到 5 以上**——
> 因为实测只需 1.25–8.3 在途，5 覆盖常态；上游变慢时的吞吐下降是上游的问题，不该靠加并发弥补。

> **现实提醒**：按实测（§4.3），本系统的吞吐由 TPM 决定，
> 需要的在途数只有 1.25–8.3，`max_inflight=16` 基本永远不是瓶颈。
> **AIMD 是保护机制，不是吞吐机制**——别指望调它提吞吐。

---

## 四、计量：reserve + settle

### 4.1 为什么不能只用估算

现状（母本）用 `sum(len(text))` 扣 TPM，即「字符数当 token 数」。
对当前语料，这**高估 2.7 倍**（实测见 4.2），等于只用掉 37% 的配额。

### 4.2 真实语料的 tok/char（683 条生产 chunk 抽样）

| 主导文字 | 样本 | 中位 | p95 | max |
|---|---|---|---|---|
| Cyrillic | 449（66%） | 0.342 | 0.479 | 0.564 |
| Latin | 133 | 0.385 | 0.670 | 0.747 |
| CJK | 100 | 0.711 | 0.944 | 0.956 |
| Greek | 1 | 0.462 | — | — |
| **整体** | 683 | **0.367** | 0.746 | **0.956** |

最极端的样本是**逐字母/逐字加空格**的文本（`о б р е з а т ь`、`编 剧：叶式生`）与数字表格。

### 4.3 预算换算（用现有配额 rpm=2000 / tpm=500000）

| 量 | 值 | 含义 |
|---|---|---|
| 两维同时绑死的分界 | **250 token/笔**（= tpm/rpm） | 之上 TPM 绑死，之下 RPM 绑死 |
| TPM 满速请求率（1000 token/笔） | **8.33 笔/秒** | — |
| 此时 RPM 用量 | 500 / 2000 | **RPM 闲置四分之三** |
| 需要并发（0.15 s 延迟） | **1.25** | 单连接 80%，故 **3–4 条连接**足够 |
| 需要并发（1 s 长尾） | 8.3 | 同上 |

⇒ **三期结论：本系统 TPM 绑死、RPM 闲置、并发不是瓶颈。**
调并发、切 chunk、改调度器，对吞吐的边际收益≈0；**只有计量口径能带来 2.7 倍**。

### 4.4 上游会给真实 token 数（必须用）

| 端点 | 字段 | 实测口径 |
|---|---|---|
| `/v1/embeddings` | `usage.prompt_tokens` | 每段 **+2** 特殊符（本地 6+11=17 → 上游 21） |
| `/v1/rerank` | `meta.tokens.input_tokens`（`billed_units` 同值） | 每对 (q,doc) 计 `q+d+4`（本地 18 → 上游 31） |

### 4.5 策略

```
预留：k_est = ceil(字符数 × 脚本系数)          # 见下
放行：admit(k_est)
结算：k_real = usage（取不到则用 k_est）
      差额回填：tpm_tokens += (k_est - k_real)，并按同窗口守卫
```

脚本系数（**保守，宁可略高**）：`Cyrillic 0.40 / Latin 0.45 / CJK 0.80`，
混合文本按字符占比加权，再加 10% 余量。**这是估算，不是计量**——账本准确性由 settle 保证。

> 若将来需要本地精确计数：用 `sentencepiece` + `sentencepiece.bpe.model`（4.9 MB），
> **82 MB 常驻 / 0.43 s 加载**，与正式 tokenizer 682/683 完全一致。
> 对照：`transformers.AutoTokenizer` 要 **1104 MB / 8 s**——不要用。

---

## 五、溢出策略（对齐母本 `EMBED_OVERFLOW_MODE=reject`）

本服务**不做切分**（切分是调用方职责，母本的设计意图就是「服务端不替调用方猜」）：

- 预估 `k_est > max_length(8192)` → **413**，附 `{"error":"content too large","est_tokens":k,"max":8192}`；
- 预估 ≤ 8192 则放行；上游若仍 413，**透传 413**（不重试、不降级）。

判据支持：实测 683 条 chunk 无一超 8192（最大 2502），
故基于保守上界的判定**几乎不会误杀**——**不需要 tokenizer**。

---

## 六、HTTP 语义

| 情况 | 响应 | 说明 |
|---|---|---|
| 正常 | 200 + 上游 JSON（**剥掉 `meta.billed_units`**） | 不向上游透传计费细节 |
| 排队超时（默认 60 s，见 §9 待定） | **503 + `Retry-After`** | HTTP 里唯一的「叫醒」机制 |
| 单笔超 TPM | **400** | 等待永不成立（INV-7） |
| 溢出 | **413** | 见 §5 |
| 上游 429（重试 3 次后仍失败） | **502** | 带上游摘要，截断 300 字符 |
| 上游 4xx（非 429） | **502** | 我们的问题，不是拥塞（不喂 AIMD） |
| **本地模型请求**（`local:` 前缀 / `MODELS` 里 `remote_available=false` 的模型 / 未开启本地分支的任何调用） | **404** | Windows 版**只做远程转发**；404 而非 400，语义是「这里没有这个资源」 |
| **标定期（warmup，默认 30 s）** | **503 + `Retry-After` + `X-Warmup: 1`** | 含 `/health` 在内的**所有**端点；正文仍给完整快照/剩余秒数 |

**不做取号/轮询（202+ticket）**：取号需要结果存储 + TTL/GC + 幂等键 + 状态机，
为省几根线程引入一整套作业系统，不划算。批处理客户端已有「busy 就跳过、下轮续跑」的语义，
排队压力交给客户端更合适。

### 6.1 等待预算与 deadline 声明（用户 2026-11-20 定）

#### 6.1.1 先例（都不是拍脑袋）

| 先例 | 语义 | 关键事实 |
|---|---|---|
| **RFC 7240 §4.3 `Prefer: wait=N`** | 客户端声明"服务端处理最多花多久"的**上限** | 原文：超时后服务端"**可以**改用异步模型，例如返回 **202**"；且明说 `wait` **could be ignored**、**客户端会自行放弃** |
| **gRPC `grpc-timeout`** | 每请求 deadline | 值 = ≤8 位数字 + 单位（`H/M/S/m/u/n`），毫秒可用；规范要求**下游递减** |
| **AWS SQS `WaitTimeSeconds`** | 长轮询上限 | **0–20 秒**（20 是硬上限），0 = 立即返回 |
| **K8s `?timeoutSeconds=`** | list/watch 上限 | 同族 |
| **Envoy `x-envoy-upstream-rq-timeout-ms`** | 代理层每请求超时 | 默认**剥离外部传入**的 `x-envoy-*`（防伪造）；回写 `x-envoy-expected-rq-timeout-ms` |

**三条从中读出的结论**：

1. 没有一家把这类头当**硬契约** —— 所以我们必须**显式承诺**"遵守 `Prefer: wait`，超出一律 503，不静默延长"，否则调用方不敢依赖（母本"静默"的教训）；
2. 没有任何先例给**"排队"**单独开语义（它们的 `wait` 都指"处理时间"）—— 我们的"排队 + 处理"两段是超出标准的，需自己定义（见 6.1.3）；
3. gRPC 的 **deadline 传播**必须抄（见 6.1.4）。

#### 6.1.2 头语义

| 项 | 决定 |
|---|---|
| 主用 | **`Prefer: wait=N`**（秒；标准、他人可读） |
| 内部客户端 | **`X-Max-Wait-Ms`**（毫秒；Memoria 需精确控制时用） |
| 冲突 | **毫秒头优先**（更精确，且是本机自己人发的） |
| 语义 | **硬上限**。超过 → **503 + `Retry-After`**（**不采用** RFC 建议的 202——本服务不提供异步模式） |
| `wait=0` | **不排队**，立刻判定：桶够就放，不够立即 503 |
| 非法值（负数/非数字/超长） | **400**（显式拒绝，不静默回落） |
| 钳制 | 超过硬上限时钳到 `HARD_MAX_WAIT_MS`，并**回写 `X-Effective-Max-Wait-Ms`**（学 Envoy） |
| 不带头 | 用置顶默认（**45 s**）⇒ **现有调用方零改动** |
| 透传 | 这两个头**不得**发往上游（转发前剥掉） |

优先级链（与 key 同构）：`--max-wait-ms` > `BGE_MAX_WAIT_MS` 环境变量 > `DEFAULT_MAX_WAIT_MS` 常量。
硬上限 `HARD_MAX_WAIT_MS = 55_000`（超过等于"让连接挂着等客户端放弃"）。

#### 6.1.3 两段预算（这是标准里没有、我们必须自己定义的部分）

```
deadline        = now + effective_wait(`Prefer`/`X-Max-Wait-Ms`/默认，再被硬上限钳制)
queue_budget    = deadline - now                       # 排队段
upstream_budget = deadline - now_after_dequeue          # 处理段：逐段递减，不许重置
```

**判定提前化**：算出队首要等 `seconds_until` 后，若 `seconds_until > queue_budget` ⇒
**立刻 503**，不必等到超时才失败（分母为 0 的等待不该发生）。

#### 6.1.4 超时预算三层（母本的倒挂必须修掉）

| 层 | 母本现值 | Windows 版 | 依据 |
|---|---|---|---|
| 客户端 → 网关 | **60 s**（`local_client(60.0)`，embed 与 rerank 共用） | 不变 | 实测 `src/core/embedding.py:91` |
| 网关排队 | **120 s** | **默认 45 s**，上限 55 s | 必须 **< 60 s**，否则给空气排队 |
| 网关 → 上游 | **120 s** | connect **5 s** / read **min(15 s, 剩余预算)** / write **10 s** | 排队 + 处理 ≤ 客户端超时 |

**预算等式（验收项）**：`默认等待 45 s + 上游 read 15 s = 60 s ≤ 客户端 60 s`。

母本现状是 120 + 120 vs 客户端 60 —— **三层倒挂**：客户端 60 s 就放弃，网关还要多排 60 秒队、
多等 60 秒上游，期间**占着并发槽、扣着令牌**，结果没人要。这不是浪费，是**挤掉别人**。

#### 6.1.5 deadline 传播

出站请求的 `read_timeout` 必须取 `min(配置值, deadline - now)`，**不重置**。
否则"排队 30 s + 上游 20 s"= 50 s，看似没超，实际已经把客户端的 60 s 吃到只剩 10 s 余量。

---

## 七、观测（`/health`）

必须返回：

```json
{
  "status": "ok",
  "identity": {"pid": 1234, "host": "HUTAO-PC", "started_at": "2026-11-20T10:00:00Z", "version": "gw-0.1.0"},
  "transport": {"http2": false, "keepalive": 4},
  "rpm": {"limit": 2000, "available": 1873.2, "used_last_60s": 126},
  "tpm": {"limit": 500000, "available": 412000.0, "used_last_60s": 88000, "accounting": "settled|estimated"},
  "concurrency": {"inflight": 3, "limit": 16, "peak": 9, "waiters": 0},
  "irql": {"depth": 0, "trips": 0},
  "loop_lag_ms": {"last": 0.8, "max_60s": 12.4},
  "upstream": {"state": "up", "last_probe_ms": 182, "fail_streak": 0}
}
```

`identity` 是**硬要求**（INV-8）：mirrored 网络下 WSL 与 Windows 共用 loopback，
搬迁期旧进程仍占 9006 时，URL 一模一样，只能靠它分辨。


### 7.2 `readiness` 与 `loop_lag_ms`（2026-11-20 新增）

| 字段 | 含义 |
|---|---|
| `readiness.ready` / `.state` | `warming_up` 或 `ok`；标定期内**所有端点 503**（含本端点），但正文照给快照——否则你看不到标定进度 |
| `readiness.warmup_left_s` | 还剩多少秒，与 `Retry-After` 同源 |
| `loop_lag_ms.baseline` | 标定期测出的**本机基线**（Linux ≈0.4 ms、Windows ≈9.5 ms，差 25 倍） |
| `loop_lag_ms.p95_60s` / `.ratio` | 近 60 s 的 p95 与「p95 / baseline」；**判据看 ratio，不看裸 ms** |
| `loop_lag_ms.over_threshold` | 超过「ratio > 5 且增量 > 50 ms」的次数 |

**为什么这个指标不可替代**：`irql.max_dispatch_ms` 只量**我们自己标注**的段；堵在第三方库、GC、磁盘、杀软扫描上的时间它看不见。loop lag 是唯一能抓到「没被标注的阻塞」的量。
### 7.1 两种渲染模式（用户 2026-11-20 定）

| 请求 | 响应 | 约束 |
|---|---|---|
| `GET /health` | **JSON**（默认） | `Content-Type: application/json; charset=utf-8` |
| `GET /health?mode=json` | JSON | 与默认完全一致 |
| `GET /health?mode=html` | **人读的 `<table>`** | `text/html; charset=utf-8`；**所有值必须 HTML 转义**（`& < > \"`），尤其 `host`/`version`/上游错误摘要 |
| 其他 `mode` 值 | **400** | 显式拒绝，不静默回落 |

HTML 模式的三条硬约束：

1. **绝不渲染 key**（连掩码都不给：`configured: true/false` 即可）；
2. 表格只做只读展示，不提供任何操作按钮（避免被 CSRF 顺手打）；
3. 数字列右对齐、时间给 UTC ISO8601 + 本地时区对照，别只给一种。

---

## 八、服务化（Windows）

### 8.1 形态：WinSW 包 Python

- 服务名：`bge-gateway`；启动类型 **Automatic (Delayed Start)**；
- wrapper：WinSW 3（单 exe + XML），负责 SCM 握手、stdout/stderr 重定向、失败重启；
- **不要**把裸 `python.exe` 注册成服务（30 秒超时 → error 1053）。

### 8.2 必须显式给的运行环境

| 项 | 为什么 |
|---|---|
| Python 绝对路径 + venv | 服务账户的 PATH 与登录用户不同 |
| 上游 API key | 取用顺序见 **§8.4**；本机自用可接受命令行明文，但要知情 |
| 工作目录 `<cwd>` | 显式，绝不依赖默认 |
| 日志 | 见 **§8.5**：`--log-file` 自建 UTF-8 + LF，不依赖 stdout、不依赖 locale |
| `HOME`/`USERPROFILE` 相关 | 若将来需要 tokenizer 模型，务必显式路径（服务账户会在 `systemprofile` 下重下） |

### 8.3 健康判据

- **服务 Running ≠ 可用**：冷启动/pytorch 级依赖不存在，但仍可能因端口占用、
  key 未生效而「Running 但全 502」；
- 判据只看 `/health`（含 identity），**不看 SCM 状态**；
- WinSW 的 `<onfailure>` 设 restart，延迟 ≥ 10 s，避免崩溃循环。

### 8.4 上游 API key 的取用顺序（用户 2026-11-20 定）

优先级（高 → 低）：

```
--api-key <值>  >  --api-key-file <路径>  >  环境变量 SILICONFLOW_API_KEY  >  置顶常量
```

- 两者都给时以 `--api-key` 为准；启动日志**记录来源**（`api_key_source=cli|file|env|const`），**绝不记录值**；
- 命令行明文在 `Win32_Process.CommandLine`、任务计划 Actions 历史里可见 —— **本机自用可接受**（用户 2026-11-20 判断），但实现要在日志里注明来源，便于日后审计；
- 置顶常量兜底且**留空即未配置**：此时启动日志标 `api_key=未配置`，`/health` 的 `upstream.state` 为 `unconfigured`（**不要**报成「上游故障」——母本踩过：中文占位符导致 header 组装抛 UnicodeEncodeError，表面像连不上）；
- key 含非 ASCII ⇒ 启动即拒（httpx 组装 header 会抛 UnicodeEncodeError）。

### 8.5 日志：自建文件，UTF-8 + LF（用户 2026-11-20 定）

| 参数 | 默认 | 说明 |
|---|---|---|
| `--log-file <路径>` | `<程序目录>/logs/gateway.log` | 由程序自建目录 |
| `--log-append` | **关**（每次启动截断） | 给了才追加 |
| 轮转 | **无** | 截断模式永不会长；`--log-append` 模式**无限追加**（用户 2026-11-20 定：不做按天轮转，长期跑就自己看着删） |

- **编码与行尾由我们决定**，与 locale 无关：
  `open(path, "w"\/"a", encoding="utf-8", newline="\n")` ⇒ **UTF-8 + LF**，Windows 记事本现在认 LF，且我们不用 cmd 处理日志；
- ⚠️ `logging.FileHandler` **没有 `newline` 参数**（3.12 签名：`filename, mode, encoding, delay, errors`）。
  要 LF 必须自己 `open()` 再 `logging.StreamHandler(fh)`，或在子类里覆盖 `stream`；
- ⚠️ `mode="w"` 有已知坑（bpo-42378）：解释器退出时的 logging shutdown **可能丢掉最后一条**。
  关键退出路径（`SIGTERM`/`/shutdown`）要显式 `logging.shutdown()`；
- **stderr 仍需重定向**：未捕获异常（含 asyncio 的 `Task exception was never retrieved`）走 stderr，
  不接住就等于「服务崩了没痕迹」。WinSW 的 `<log mode=\"append\">` 或 `2>>` 都可以；
- **必须每条 flush（用户 2026-11-20 提醒）**：PECMD/WinSW 收尾常常是 TerminateProcess，
  解释器没有收尾机会 ⇒ **用户态缓冲里的日志会直接丢**。
  做法：`open(..., buffering=1)`（行缓冲）+ 自定义 `_FlushHandler`（每记录 emit 后 flush）。
  **不需要 fsync**：os 内核缓存不属于进程，进程被杀后数据仍在；fsync 只对掉电有意义，且拖慢请求路径。
- **已实测（2026-11-20）**：

  | 平台 | 杀法 | 杀前/杀后行数 | 结论 |
  |---|---|---|---|
  | Linux | `kill -9` | 8 / 8 | ✅ 一条不丢 |
  | Windows | `taskkill /F`（TerminateProcess） | 8 / 8 | ✅ 一条不丢 |
- stdout 一律不用（`pythonw`/`Session 0` 下可能为 `None`）——**不依赖、不假设、不 print**。

---

## 九、待定（实现前须拍板）

**已定（2026-11-20 第二轮）**：key 取用顺序 → §8.4；日志形态 → §8.5；`local:` 请求 → §6（404）；
`/health` 的 `mode=json|html` → §7.1。下表只剩真待定项。

| # | 问题 | 选项 | 倾向 |
|---|---|---|---|
| 1 | ~~排队准入超时~~ | — | **已定：默认 45 s / 硬上限 55 s**（客户端实测 60 s，见 §6.1.4） |
| 2 | `max_inflight` | 8 / 16 | 8（实测只需 1.25–8.3） |
| 3 | 是否保留 `rerank` | 只嵌入 / 两者 | **两者**（客户端 `rerank_model` 依赖） |
| 4 | `/health` 是否暴露上游余额 | 是/否 | 否（余额是另一套 API） |
| 5 | Windows 侧先停 WSL 9006 的顺序 | 手工 / 脚本 | 手工 + 验收清单（§10） |

---

## 十、验收清单（实现完成必须逐条过）

| # | 判据 | 方法 |
|---|---|---|
| 1 | 9006 只有一个进程在听，且 identity 指向 Windows | `netstat` + `/health` |
| 2 | WSL 侧旧进程已停（否则打回旧实例） | WSL 里 `ss -ltnp` 无 9006 |
| 3 | TPM 账本与实际一致（误差 < 3%） | 连续 200 笔后比对 `usage` 累计 |
| 4 | 突发不撞 429 | 满速压 5 分钟，`congestion_events == 0` 或极少 |
| 5 | 队首阻塞可观测 | `waiters > 0` 且 `available` 见底时打点 |
| 6 | 溢出判定不误杀 | 用 683 条真实 chunk 全量送一遍，无一 413 |
| 7 | IRQL 断言有效 | 故意在 DISPATCH 段里 `await asyncio.sleep(0)` → 应立刻抛 |
| 8 | 服务重启后 self-heal | `sc stop/start` 后 30 s 内 `/health` 恢复 ok |
| 9 | 日志可读 | 文件里有启动 banner（含 identity + key 状态）与每笔摘要 |
| 10 | 内存 | 常驻 < 150 MB（无 tokenizer）/ < 250 MB（有 sentencepiece） |

---

## 十一、明确不做

- ❌ 本地嵌入/重排（无 torch、无 sentence-transformers）
- ❌ 精确 tokenizer（默认不用；确需时用 sentencepiece，见 §4.5 注）
- ❌ 202 + 取号 + 轮询
- ❌ 溢出自适应切分（调用方职责）
- ❌ 多 key 轮换（一期单 key；多 key 会让账本复杂化，需先解决「加总仍是同一配额池」的问题）
- ❌ 向上游透传 `meta.billed_units`

---

## 十二、与母本的双份维护（风险与纪律）

Windows 版与母本同源分叉。**风险**：以后改限流器改一处忘一处。

**纪律**：

1. 文件头注明「镜像自 `~/ai-services/server_bge.py`，逻辑改动须回灌」；
2. `/health` 的 `version` 字段带上母本的 commit 短哈希（无 git 则用手写版本号）；
3. 会变的只有几组常数（`REMOTE_QUOTAS`、AIMD 参数、超时），**它们全部从环境变量读**，
   不写死在代码里——变的是配置，不是逻辑。
---

## 十三、Windows 运行时实测（2026-11-20，本机）

| 项 | 实测值 | 对实现的意义 |
|---|---|---|
| Windows Python | **3.12.10** @ `<C盘>:\Program Files\Python312` | 已有 httpx 0.28.1 / uvicorn 0.52.4 / starlette 1.6.0 / pydantic 2.13.4 / anyio 4.14.2，**无需新装** |
| asyncio 默认循环 | **`ProactorEventLoop`**（IOCP） | 真异步 I/O，不是 select 轮询；`uvloop` 在 Windows 上不可用，别惦记 |
| GIL（4 线程 CPU 密集） | 1x=0.05 s，4x=0.19 s，**ratio 4.07** | 纯 Python 计算**零并行**；网关是 I/O 型，等待上游时释放 GIL，不受影响 |
| 默认文件编码 | `open()` 不给 encoding ⇒ **cp936** | 语料 66% 西里尔文 ⇒ 日志必须显式 `encoding="utf-8"`（见 §8.5） |
| `-X utf8` | `sys.flags.utf8_mode=1`（有效） | 可用，但**不必依赖**：我们自己开文件写 UTF-8 |
| WSL→Windows 环境变量 | **不传递**（`FOO`/`PYTHONUTF8` 皆为 None） | 只影响「从 WSL 起 Windows 进程」的**调试手法**；生产走 PECMD/计划任务，不受此限 |
| `pythonw.exe` | 存在（104 KB，3.12.10 自带） | 但无控制台时 `sys.stdout/stderr` 可能为 `None`；PECMD 的 `!` 已隐藏窗口，**本方案不需要 pythonw** |
| 连接不可达端口耗时 | Linux **1–14 ms**；Windows **约 2047 ms** | 同一个「端口 9 拒绝」两种表现 ⇒「僵尸连接 <50 ms」启发式**只在 Linux 命中**；Windows 走正常退避。不是 bug，但阈值是平台敏感的 |
| **asyncio 定时器 lag**（sleep 50 ms 中位） | Linux **0.18 ms**；Windows **12.38 ms** | Windows 的 Proactor 循环挂在 `GetQueuedCompletionStatus` 超时上，受 **15.625 ms（64 Hz）** 节拍约束；`time.sleep` 反而是亚毫秒（3.11+ 用高精度 waitable timer）。**`timeBeginPeriod(1)` 实测无效**（两次对照 10.58→10.59 ms） |
| 系统节拍实测 | `GetSystemTimeAdjustment` → **156250 ×100ns = 15.625 ms = 64 Hz**；`timeGetDevCaps.wPeriodMin = 1 ms` | 官方数字被本机直接证实；Win10 2004 起 `timeBeginPeriod` 不再全局（调完再读仍是 15.625） |

**两条测试方法学提醒**（免得后人误判成代码问题）：

1. 从 WSL 用 interop 跑 Windows Python，**环境变量全丢** —— 不要用这种方式验证 `PYTHONUTF8`（我的第一次测试就是这么假阴的）；
2. 同理，interop 会给进程塞 stdout/stderr 句柄，于是 `sys.stdout` 看起来正常 —— 那只说明**测试环境有控制台**，不代表服务环境有。**别据此认为 print 可用。**

**结论**：Windows 版不需要 pythonw、不需要 `-X utf8`、不需要 CPU 并行；
只需要 `--log-file`（UTF-8 + LF）+ FileHandler/StreamHandler + 显式 stderr 重定向。


---

## 十四、跨平台：同一份代码在 Windows 与 Linux 都能跑

用户 2026-11-20 要求：「确保这个库 Windows 和 Linux 下都能运行」。
**结论：能做到，而且代价很小——因为本服务的依赖面只有 `asyncio + httpx + json + logging`，
没有一处需要平台特定实现。** 但有几处**默认值不同**，必须显式钉死。

### 14.1 天然可移植的（不要自作聪明去适配）

| 能力 | 说明 |
|---|---|
| `asyncio` | 事件循环策略自动选：Windows = `ProactorEventLoop`（IOCP），Linux = `SelectorEventLoop`（epoll）。**我们不直接碰 selector/IOCP** |
| `httpx` | 纯 Python + h11，无平台差异 |
| `time.monotonic()` | 两端都有；Windows 上是 `GetTickCount64`（~15.6 ms 粒度） |
| `json` / `logging` / `pathlib` | 标准库，跨平台 |
| 端口绑定 | 只用 `127.0.0.1`，两端同义；不触发防火墙弹窗 |

### 14.2 必须显式钉死的六处（默认值不同 ⇒ 静默出错）

| # | 坑 | Windows 默认 | Linux 默认 | 做法 |
|---|---|---|---|---|
| 1 | **文件编码** | `cp936`（locale） | `utf-8` | 所有 `open()` **显式** `encoding="utf-8", newline="\n"` |
| 2 | **换行** | `os.linesep = \r\n` | `\n` | 同上；HTTP body 不受影响 |
| 3 | **路径分隔符** | `\\` | `/` | 一律 `pathlib.Path`；**禁止**拼字符串路径 |
| 4 | **`reuse_address`** | asyncio **不设**（Windows 默认 False）⇒ 绑已占用端口抛 `OSError` | asyncio **默认 True**，但 `SO_REUSEADDR` 只复用 **TIME_WAIT**，**不允许两个监听套接字共存** | **两端都靠「绑定失败即退出」做单实例保护**。⚠️ 别在 Windows 上显式设 True——Windows 的 `SO_REUSEADDR` 语义特殊，**允许抢占**已被监听端口（MS 建议改用 `SO_EXCLUSIVEADDRUSE`）；也别为了「统一」在 POSIX 上强写 False——那会关掉 TIME_WAIT 复用，服务重启后可能白等 60 秒 |
| 5 | **信号** | 无 `loop.add_signal_handler`（`NotImplementedError`） | 有 | **不用** add_signal_handler；停止交给 WinSW/systemd 的 SIGTERM/SIGINT + `signal.signal` 兜底，或直接由宿主 kill |
| 6 | **文件锁** | 无 `fcntl`；`msvcrt.locking` 语义不同 | `fcntl` | **不用文件锁**——单实例靠端口独占（#4），别引第二套记账 |

### 14.3 禁止使用的（会破坏可移植性）

- ❌ `multiprocessing`（Windows 是 spawn，需 `__main__` 守卫、且重复 import）；
  **单进程足够**（实测只需 1.25–8.3 在途）
- ❌ `os.fork` / `fcntl` / `select.select`（自己写轮询）
- ❌ `asyncio.get_event_loop()`（弃用中）；用 `asyncio.run()` / `get_running_loop()`
- ❌ 依赖 `sys.stdout`（`pythonw`/Session 0 下可能为 `None`）
- ❌ 时间测量用 `time.monotonic()` 算耗时的**微秒级**精度 —— 用 `time.perf_counter()`
  （Windows 上 monotonic 约 15.6 ms 粒度，测 50 ms 的 pump 会量出 0 或 15.6）

### 14.4 验收：同一份文件，两端各跑一遍

| # | 判据 |
|---|---|
| 1 | 同一 `.py` 在 Windows 与 WSL 各起一次，`/health` 的 `identity.host` 不同、其余字段齐全 |
| 2 | 两端日志均为 **UTF-8 + LF**（`file` 命令 + 十六进制查 `0d 0a` 缺失） |
| 3 | 两端各跑一条含**西里尔文**的嵌入请求，日志无乱码、无 `UnicodeEncodeError` |
| 4 | 端口被占用时，两端**都**启动失败并给出明确错误（验证 #4） |
| 5 | 额度耗尽场景（把 tpm 临时调小）两端都返回 503 + `Retry-After` |
| 6 | 无任何平台特判分支（`grep -n "sys.platform\|os.name\|win32"` 应为 0 处，或仅 1 处用于日志展示） |

> **可移植性的判据不是"能跑"，是"不写平台分支也能跑"。**
> 一旦出现 `if sys.platform == "win32"` 的**行为**分支，就说明某处依赖被漏掉了。

---

## 十五、剩余待定（需用户拍板）

| # | 问题 | 选项 | 影响 |
|---|---|---|---|
| 1 | ~~`max_inflight`~~ | — | **已定：5**（AIMD 只缩不扩，见 §3.6） |
| 2 | 上游 429 重试 | 保持母本 3 次（1/2/4 s）/ 降到 1 次 | 重试期间占着并发槽与预算 |
| 3 | ~~日志轮转~~ | — | **已定：默认截断；`--log-append` 无限追加，不做轮转**（见 §8.5） |
| 4 | ~~单实例与切换 SOP~~ | — | **已定：手工杀进程**（用户 2026-11-20）；仍要求「先停 WSL、再起 Windows」 |
| 5 | ~~自定义响应头~~ | — | **已定：只保留 `X-Effective-Max-Wait-Ms`**，其余信息进 `/health` |

---

## 十六、重试策略（讨论稿，**未定**）

### 16.1 症状错配：母本重试的那一类，恰恰是你最少遇到的

母本 `_embed_remote` 的逻辑：

```python
for attempt in range(3):
    resp = await http_client.post(...)
    if resp.status_code != 429 or attempt == 2:
        break
    await asyncio.sleep(2 ** attempt)      # 且在并发槽内睡
resp.raise_for_status()
```

即：**只重试 429，固定 1/2/4 s 退避，且在槽内阻塞。**

而本机网络的主要失败模式（按工作区 AGENTS.md 的实测纪律）：

| 症状 | 指纹 | 母本是否重试 |
|---|---|---|
| TLS 抖动 / EOF / socket hang up | 100–300 ms 才挂 | ❌ **不重试 → 直接 502** |
| 僵尸连接 | **0–12 ms** 就挂（根本没走网络） | ❌ 不重试 |
| 读超时 | 请求可能已被上游处理 | ❌ 不重试 |
| **上游 429** | 明确状态码 | ✅ 重试 |

**结论：该重试的（抖动）没重试；重试的（429）是最少见的。** 这是策略与症状的错配，不是参数问题。

### 16.2 分类表（建议）

| 错误类 | 重试 | 退避 | 喂 AIMD？ | 备注 |
|---|---|---|---|---|
| 连接层失败 **且 <50 ms** | ✅ 立即 | **0** | **不喂**（无效尝试，不是对端拥塞） | 对应 AGENTS「僵尸连接：重试即得」 |
| 连接层失败 ≥50 ms | ✅ ≤2 | 0.2 / 0.5 s + full jitter | 不喂 | 真走了网络 |
| 读超时 / EOF / socket hang up | ✅ ≤2 | 0.5 / 1 s + jitter | 喂乘性降（1 次） | ⚠️ 上游可能已处理 ⇒ 可能重复计 TPM |
| 429 | ✅ ≤2 | 有 `Retry-After` 用之；否则 1 s + jitter | 喂（1 次） | 我们桶没超却收到 429 ⇒ 上游窗口错位 |
| 5xx | ✅ ≤1 | 1 s + jitter | 喂 | — |
| 4xx（400/401/404/413） | ❌ | — | 不喂 | 语义错，重试无用 |

**full jitter**：`sleep = random(0, min(cap, base * 2**attempt))`（AWS 的 jitter 方案）。
理由：抖动是**全局**的，固定退避会让所有在途请求同时重试，形成自制的 thundering herd。

### 16.3 三个「位置」问题（比参数更重要）

**① 重试在哪睡？**

| 方案 | 行为 | 代价 |
|---|---|---|
| A 槽内睡（母本） | 占着 inflight 睡觉 | `max_inflight=5` 时，5 笔同时退避 ⇒ **管道堵死** |
| B 出队重排（建议） | 退避时**释放槽**，请求带 `not_before` 回队列，到点**重新走完整准入** | 记账要能「**退避期间把预留令牌还回去**」，否则重复扣 TPM |

**② 重试 vs deadline**：`now + backoff > deadline` ⇒ 立刻 502，不睡。否则客户端 60 s 已放弃，你还在重试。

**③ 重试预算（防风暴）**：学 Envoy 的 retry budget ——
**重试次数 ≤ 近 60 s 成功请求数 × 20%**，超预算直接 502。
在抖动网络里，这条比任何退避参数都重要（它防的是"抖动→全体重试→放大器"）。

### 16.4 双计费风险（必须知情）

embeddings **幂等但收费**：读超时后重试，上游可能已经把第一次算完并计了 TPM。
所以超时重试 **可能双倍消耗配额**。

判断：比"返回 502 让客户端整批重跑"便宜（那是整批重算）。故**建议读超时也重试**，
但要计入预算，并在 `/health` 单列 `retries_double_billed` 计数——异常时看得见。

### 16.5 待拍板

| 项 | A（简单） | B（正确） | 倾向 |
|---|---|---|---|
| 重试位置 | 槽内睡 | 出队重排 + 令牌返还 | **B** |
| 重试预算 | 无 | ≤20% 成功数 / 60 s | **B** |
| 僵尸连接特例 | 不区分 | <50 ms 立即重试、0 退避、不喂 AIMD | **B** |
| 429 是否重试 | 是（母本） | 是，但只在有 `Retry-After` 或 1 s 后 | **B** |

---

## 十七、实现状态（2026-11-20 首版）

产物：`<数据服务目录>\MCP\memoria-del-hielo\server_bge_remoteonly.py`（约 1250 行，单文件）。

### 17.1 已验证（本机实测）

| # | 判据 | 结果 |
|---|---|---|
| 1 | 语法检查（3.12.13） | ✅ valid |
| 2 | WSL 启动 + `/health` | ✅ 200，字段齐全（identity/config/rpm/tpm/concurrency/retry/irql/loop_lag/upstream） |
| 3 | `/health?mode=html` | ✅ 200 `text/html`，转义后渲染 |
| 4 | `/health?mode=xml` | ✅ 400（显式拒绝，不回落） |
| 5 | `local:` 前缀 | ✅ **404**（`model_not_found`） |
| 6 | 未知模型 | ✅ 404 |
| 7 | 坏 JSON / 非法 `X-Max-Wait-Ms` | ✅ 400 |
| 8 | 超窗（20000 汉字 → est 17602） | ✅ **413**，带 `est_tokens`/`max_length` |
| 9 | 上游不可达 | ✅ **502**，走「僵尸连接」路径（<50 ms，零退避重试 2 次） |
| 10 | 正常嵌入 + settle | ✅ 200；`charged_total`(预估) 与 `settled_total`(真实) 分列，互不冒充 |
| 11 | rerank | ✅ 200 且 `meta`（含 `billed_units`）**被剥掉** |
| 12 | 429 → 重试 → 200 | ✅ 用上游 `Retry-After` |
| 13 | `Prefer: wait=0` + 并发满 | ✅ 8 笔慢请求 → **5×200 / 3×503**，且 503 带 `Retry-After` 与 `X-Effective-Max-Wait-Ms` |
| 14 | Windows 侧导入 + `--help` | ✅ 同一份文件在 Windows Python 3.12.10 直接跑通（无需安装任何包） |
| 15 | 标定期闸门 | ✅ 启动 2 s 时 `/health` 与数据端点均 **503**，带 `Retry-After`+`X-Warmup`；7 s 后转 200 |
| 16 | loop lag 基线 | ✅ Linux `baseline=0.39 ms`；Windows `baseline=9.53 ms`（`ratio=1.21`）——同一码两端自动定标 |
| 17 | 生产实例上线（PECMD 拉起，port 9006） | ✅ pid 45672 → **重启后 46984**（含 502 修复）；`upstream=up`（探针 411 ms）；`baseline=9.81 ms`、`ratio=1.16`、`over_threshold=0` |
| 18 | 真实流量（8 段混合文字嵌入 / rerank / 12 并发） | ✅ 1024 维、`usage=54`；rerank 的 `meta` 已剥；12 并发全部 200、峰值 inflight=5 |
| 19 | 抖动压测（240 笔，stub 15% 500 + 15% 429） | ✅ 208×200 / 16×502；AIMD `5→1`（congestion 73）；重试 41 次 = 19.7%（预算上限 20%，拒绝 31 次）；`lag ratio=3.0` **未误报** |
| 20 | 上游 >=400 的错误映射 | ✅ 全部折 **502** 并带 `upstream_status`；修掉一个「上游 `error` 是字符串时原地改 dict 抛 TypeError → 500」的 bug |

### 17.4 压测发现与处置（2026-11-20）

| 发现 | 处置 |
|---|---|
| 上游 429/4xx 被**透传**给客户端，与 §6「一律 502」不符 | 已改：所有上游 >=400 统一 502，body 带 `upstream_status` 与截断摘要 |
| 上游 body 的 `error` 是**字符串**（如 `"boom"`）时，`err["type"]=...` 抛 TypeError → 500 | 已改：不原地改上游 body，重建标准错误对象（实测 502 且无 traceback） |
| `charged(预估)/settled(真实)` = **1.31**（真实流量）/ 0.96（压测） | 估算偏保守 31%，正是设计意图（宁可多扣后归还，不可少扣后补）；`settled_total` 单列使其可见 |
| 30% 错误率下 AIMD 收缩到 `limit=1` 且冷却 30 s | 行为正确但较激进；真实抖动率远低于 30%，暂不调参，留观测 |

### 17.2 未验证（需真实环境）

| # | 项 | 阻塞原因 |
|---|---|---|
| 1 | 真实硅基流动链路（含 settle 与真实 429） | 会消耗配额；建议首次用 1–2 笔小额请求验证 |
| 2 | Windows 常驻（WinSW / PECMD `--job`） | 需要注册服务/改计划任务 |
| 3 | 长跑稳定性（24 h） | 时间 |
| 4 | `loop_lag_ms` 的精度 | 当前是**占位实现**（返回 ~0），只保证字段存在；真实 lag 采样需要后台心跳任务 |

### 17.3 与母本的差异（有意为之）

| 项 | 母本 `server_bge.py` | 本实现 |
|---|---|---|
| 本地模型 | 有（9005 分支） | **无**，`local:` → 404 |
| 并发上限 | 16 | **5**，AIMD 只缩不扩 |
| 排队超时 | 120 s | **45 s 默认 / 55 s 硬上限** |
| 上游超时 | 120 s | connect 5 / read 15 / write 10 |
| 重试 | 仅 429，固定 1/2/4 s，槽内睡 | 分类重试 + full jitter + 重试预算 + 退款释放槽 |
| 记账 | 字符数即 token | 预估（脚本系数）+ **usage 结算** |
| 心跳 | 上游探针 | 探针 + IRQL 统计 + retry 预算 |
