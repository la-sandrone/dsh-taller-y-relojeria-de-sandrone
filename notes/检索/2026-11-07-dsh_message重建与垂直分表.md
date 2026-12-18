文件名: 用户笔记/检索/2026-11-07-dsh_message重建与垂直分表.md
摘要:   dsh_message 整表重建 + 垂直分表的实测口径：七个「打捞不出来」机制各自的判据、
        VECTOR 索引逼出 COPY 的实测证据、分表后质量反而变好的原因（零向量污染 HNSW）、
        以及九条长任务/DDL 的坑。所有数字附复算命令。
状态:   已定稿（2026-11-07）。旧表 dsh_message_old_20261107_091254 仍在，观察后删。

---

# dsh_message 重建与垂直分表

## 一、起因：不是单一 bug，是七个机制叠加

侧边栏统一检索捞不到旧会话（`session-35e1830e-ae76-490b-a778-ff9f55619192`）。
拆开看是七件事，每一件单独看都表现为「没搜到」：

| # | 机制 | 判据 / 复算 |
|---|---|---|
| ① | 每路只取 5 条，结果 58% 是重复行 | `SELECT COUNT(*) FROM (SELECT body_sha256 FROM dsh_message GROUP BY 1 HAVING COUNT(*)>1) t` → 40,218 组 / 120,281 行 |
| ② | NL 查询被拼成 AND bigram，退化成「全词命中才算」 | `等离子体生命算不算生命` 只出 2 条，目标 0 条 |
| ③ | 当前会话自己污染结果 | `等离子生命` 查询里当前会话第 1、目标第 2 |
| ④ | 会话正文**没有向量路**（列有、数据有、索引没有） | `SHOW INDEX FROM dsh_message` 无 `idx_vec_message` |
| ⑤ | LIKE 路 `ORDER BY guid DESC` = 随机序 | guid 是 sha256，按它排序无意义 |
| ⑥ | 结果只有裸 session_id，没有工作区/标题 | — |
| ⑦ | 静默降级：3 条路 `except → return []` 却报 `ok:true` | 桥的 JSON 里 `stats.degraded_routes` 为空 |

## 二、重建（治 ①②④⑦）

### 分词口径 v2

旧正则 `([CJK]+)|(\w+)` 会把「拉丁/数字紧邻汉字」整段吞掉：
`X射线等离子体` → 一个 token。**39,409 行（19.1%）受影响**。

复算（重建前的表上跑）：
```sql
SELECT COUNT(*) FROM dsh_message WHERE body_tokenized REGEXP '[一-龥]{3,}';  -- 有吞汉字签名
```
⚠️ 必须用**字面汉字区间**。写 `[\u4e00-\u9fa5]` 会过 Python→SQL→PCRE 三层转义，
退化成十六进制字符集 `{u,4,e,0,-,9,f,a,5}`，**误报 182,126 行**；
而 PCRE2 根本不支持 `\u`（直接报 `Regex error ... does not support \u`）。

新 `tokenize_cjk_ub_v2` 先按字符类切块再各自处理。12 类语料实测：
俄文 / 希腊文（含词尾 ς）/ 变音拉丁 / 全角标点 / emoji ZWJ / 天城文 / 标识符 / 连字符串
**行为完全不变**，只有四类「吞汉字」变好。

另有 75 行是 2026-10-25 前旧正则的遗留（`Muérdago` → `Mu`+`rdago`，é 被丢），一并归零。
复算：
```sql
SELECT COUNT(*) FROM dsh_message WHERE body LIKE '%muérdago%' AND body_tokenized NOT LIKE '%muérdago%';
-- 重建前 75 → 重建后 0
```

### 事件白名单

收 `user/message` / `assistant/message` / `tool/result` / `tool/call` / `tool/ptc-dispatch`。
丢掉的：

| 事件 | 行数 | 为什么丢 |
|---|---|---|
| `agent/inbox/spliced` | 12,220 | 与同会话 `user/message` 是**同一 UserMessage 的两条记录**，99.9% 逐字相同（只有 12 条孤儿：后台任务/审批通知 + 1 条被取消的用户消息） |
| `system/message` | — | 含 44,883 字符的系统提示词 |
| `compaction/summary` | — | 压缩摘要已有独立的 `compactions` 源 |

**用白名单不用黑名单**：DSH 升级新增的控制面事件会「默认自己漏进来」，
症状是沉默的、延迟发作的。升级适配 = 与 `known-event-types.ts` 做差集。

### 查询侧改 NATURAL LANGUAGE MODE

12 条金标实测（目标会话进前 50）：A 现状 AND **3/8** → **D（NL + 只 bigram + 停词）12/12**，
中位排名 4.5，61 ms。我们只负责「按停止词切块 + 丢 unigram」，排序交给引擎的 BM25。

⚠️ **禁止与 AND 路做任何融合（含 RRF）**：三种融合都把中位排名从 4.5 拉到 7~8。
原因是 AND 路的行基本是 NL 路的子集，给子集加固定分等于把排第 3 的压到第 8。

## 三、垂直分表（本次的架构改动）

### 审计：钱花在哪

| 列 | 体积 | 问题 |
|---|---|---|
| `embedding` | **807 MB** | 只有 34k 行（16.5%）有真向量，其余 17 万行**各存 4 KB 零** |
| `body_tokenized` | **719 MB** | 纯派生数据 |
| `body` | 445 MB | 真载荷 |
| 其余 18 列 | ~50 MB | |

复算：
```sql
SELECT SUM(LENGTH(embedding))/1048576, SUM(LENGTH(body_tokenized))/1048576,
       SUM(LENGTH(body))/1048576 FROM dsh_message;
```

### 结果

| 表 | 体积 | 内容 |
|---|---|---|
| `dsh_message` | 3,817 → **748 MB** | 元数据 + `body` |
| `dsh_message_fts` | 932 MB | `body_tokenized` + FULLTEXT |
| `dsh_message_vec` | ~163 MB | 向量，**只存已嵌的 40,698 行** |

### 为什么「只存已嵌的行」是质量修复而不只是省空间

零向量是**完全相同的点**，151,215 条一起进 HNSW 会把图搞坏。

| 配置 | @5 | @10 | @20 | MRR | 耗时 |
|---|---|---|---|---|---|
| 主表带 VECTOR 索引（含 15 万零向量） | 5/12 | 7/12 | 10/12 | 0.243 | 836 ms |
| **侧表（只含 4 万真向量）** | **9/12** | **10/12** | 10/12 | **0.336** | **674 ms** |

最直观：`Lyfe 四支柱是什么` 从**完全捞不到**变成第 **6**。

复算见 §五。

## 四、九条坑（都是实测，不是推断）

### ① `ADD VECTOR INDEX` 不支持 INPLACE —— 它把整条 ALTER 拖成 COPY

```
✓ ALTER ... ADD INDEX (sid),             ALGORITHM=INPLACE   → 接受
✓ ALTER ... ADD FULLTEXT INDEX ft (tok),  ALGORITHM=INPLACE   → 接受
✗ ALTER ... ADD VECTOR INDEX vi (emb),    ALGORITHM=INPLACE   → 拒绝
    OperationalError: ALGORITHM=INPLACE is not supported for this operation. Try ALGORITHM=COPY
```

**判据**：别查文档别猜，直接 `ALTER ... , ALGORITHM=INPLACE` 打过去，引擎会告诉你。
VECTOR 不支持 INPLACE 这件事，官方文档**一个字都没有**，只在错误消息里。

### ②「拆开建更快」是错的

```
拆开：  INPLACE 建 7 个  +  COPY 重建整表（连那 7 个一起重建）
现在：  COPY 重建整表（8 个一起建）
```
COPY 那步代价一样，拆开只是多干一遍前戏。

### ③ `read_timeout: 30` 掐死长查询，且伪装成网络故障

`read_timeout` 限制的是**任何一次从 socket 读响应**的等待，不是空闲超时。
跑 30 分钟的 ALTER 在**第 30 秒**被**客户端自己**断开：

```
index [0/0] copy to tmp table   :  已用 00:30
mariadb.InterfaceError: Lost connection to server during query
```

**判据**：WSL 侧与 Windows 原生侧**死在同一个 30 秒** ⇒ 不是网络。
（我当时把两次相同时间戳当成两次不同偶发，误诊成 WSL relay。）

修法：长 SQL 用独立连接，`read_timeout=7200`。

### ④ 断连 ≠ 取消

客户端 `Lost connection` 之后，服务端那条 ALTER **继续在跑**，
并且一直持着元数据锁 ⇒ 后续 ALTER 全在 `Waiting for table metadata lock` 排队，
看起来像卡死，实际是自己在等自己。

### ⑤ PCRE2 不支持 `\u` 转义

见 §二。误报 182,126 行，差点以为分词坏了。

### ⑥ 长 SQL 的进度上报：官方写了会没有

文档 Limitations 原文：
> when executing one of these commands against an InnoDB table with ALGORITHM=INPLACE
> (which is the default), progress is only reported during the merge sort phase
> while reconstructing indexes.

`TMP_SPACE_USED`（11.5 起）**明确不含** alter table 的引擎内部临时文件。
所以全程 `STAGE=0 / MAX_STAGE=0 / PROGRESS=0 / TMP_SPACE_USED=0` —— **不是 bug**。

**兜底信号**：`#sql-alter-*.ibd` 文件大小 ÷ 源表大小。过滤时**排除 `#i#` 开头的 FTS 附属文件**。

### ⑦ 长任务要开子进程，不能只开子线程

| | 能否无条件终止 | 依赖 |
|---|---|---|
| 线程 | **不能** | 合作，或存在外部取消句柄 |
| 进程 | **能** | 内核直接回收 |

Python 的坑更深：**信号只投递给主线程**，子线程卡在 C 调用里同样收不到 KeyboardInterrupt。
Win32 对此有专名 `CancelSynchronousIo`；对应到数据库就是「另一个连接发 `KILL <id>`」。

### ⑧ `.cmd` 文件必须 ASCII-only

cmd.exe 按 GBK 解析，UTF-8 中文注释会破坏行解析（实测：注释里的中文被当成命令执行）。

### ⑨ `DROP COLUMN` 可能比想象快两个数量级

预计 30–40 分钟的重建，实际 **12 秒** —— DROP COLUMN 是 INPLACE，只改定义不重写数据页。
反过来说明：**那 50 分钟全花在 VECTOR 的 COPY 上**，与表的其余部分无关。

## 五、复算命令（12 条金标）

金标集先验：每条查询的词在两个目标会话里**都真实存在**，所以指标有效。

```sql
-- 先验：'Lyfe' 在 35e1830e 有 16 行、在 b24095f7 有 33 行
SELECT session_id, COUNT(*) FROM dsh_message
 WHERE session_id IN ('session-35e1830e-ae76-490b-a778-ff9f55619192',
                      'session-b24095f7-ced5-45de-8f00-0b596349a19c')
   AND body LIKE '%Lyfe%' GROUP BY 1;
```

指标定义（**口径要写清**，否则数字不可比）：

- `@k` = 目标会话出现在**前 k 条**里的查询数 / 12
- `MRR` = 平均 `1/rank`（未命中记 0）
- 每次 `search(q, limit=5)`，返回条数常多于 5（去重后全给）

⚠️ **口径教训**：我中途报过一次「4/12 → 11/12」，两次都没按 top-20 截断；
按 top-20 重算是 4 → 8。**同一组对比必须同口径**。

## 六、被否决的两个方案（有数据）

| 方案 | 做法 | 结果 |
|---|---|---|
| 按源归一化 | 每源内部除以该源最高分 | MRR 0.225 → **0.087**。权重已表达偏好，再归一化是重复施加 |
| 提高 fulltext 权重 | 0.40 → 0.45…0.80 | @5 在 0.40–0.65 **完全平坦**，@20 非单调抖动，MRR **单调下降** |

**12 条样本调不动权重**：第一轮扫到「0.70 → 11/12」差点写进结论，细扫同档只有 9/12。
±1~2 条是噪声。要调权重，金标集至少几十条。

## 七、已知边界

| 问题 | 现状 |
|---|---|
| `Lyfe 四支柱是什么` 仍难捞 | 单独查「四支柱」排第 6，加上「Lyfe」反而变差 —— OR 语义下高频词淹没稀有词。要治得动**查询理解**（词权重/必需词判定），不是调融合参数 |
| 向量路是 HNSW 近似 | top-1 实测 92%、top-10 100%；**不可用于精确查找/判重** |
| `tools/rebuild_dsh_message.py` 已过时 | 它假定两列在主表上；下次整表重建要改成三段式 |
| memoria 的 `documents_book_chunk`（13 GB）未拆 | 那才是分表真正发挥价值的地方（`content_tokenized` 6.0 GB + `embedding` 2.6 GB） |
