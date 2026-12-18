# T19 研究笔记：MariaDB 后端接管 DSH `sessionQuery`

文件名: 用户笔记/检索/2026-12-16-sessionQuery-MariaDB后端接管-研究笔记.md
摘要:   DSH 内置 session-query-sqlite 首次搜索整库重建超时不可用；记录用 MariaDB 既有
        dsh_message / dsh_message_fts 接管 ctx.sessionQuery 的调研依据、设计决策与实测数字，
        并保留 DSH 工具实测验证结果。
状态:   已定稿（2026-12-16 上线实测通过；对应 melquiades T19 发布）
依赖:   melquiades/session_query.py · melquiades/event_surface.py · plugins/dsh-session-query-mariadb
        上游文档见正文；失败复盘：../升级/2026-12-16-dsh-hmr热加载切换sessionQuery事故复盘.md

---
日期：2026-12-16　对接：DSH `v0.3.0-rc.2`　工作区：melquiades
关联失败复盘：`../升级/2026-12-16-dsh-hmr热加载切换sessionQuery事故复盘.md`

## 一、问题与边界

DSH 内置 `@deepseek-ai/dsh-session-query-sqlite` 的 `searchSessions` / `searchEvents` 每次搜索前做全语料
`_reconcile`：读全部会话日志、构造/克隆文档、同步 SQLite 事务；首次重建在约 868 MB 压缩日志的 home 上超过
工具 30 s 超时，超时后索引仍为空，下一次又从零重来（`cache/session-query.sqlite` 36 KB、`persisted_docs` 长期 0）。
同时 `DatabaseSync` 阻塞事件循环，abort 只在 await 点检查，内部队列串行。

任务不是给 SQLite 索引加速，而是让 MariaDB 的既有派生表直接提供 `ctx.sessionQuery` 服务，
保留上游 `SessionQueryEngine` 的所有精确读取/过滤/追踪/表层能力，仅实现两个 abstract 搜索方法：
`searchSessions` 与 `searchEvents`。

## 二、同类实践与文献

### 2.1 中文全文检索

- **Kwok 1997**（SIGIR，DOI `10.1145/278459.258531`）：中文 bigram 索引在检索效果上可与词级方法相当；
  Elasticsearch `cjk_bigram` filter 与 Lucene `CJKBigramFilter` 是成熟工程实践。
- SQLite FTS5 的 `unicode61` 对无空格中文整句成单 token，社区长期有「中文整句搜不到」的报告；SQLite 论坛与
  basic-memory #1294 都记录了该行为。
- 本仓 `melquiades/tokenizer.py` 已有 CJK unigram+bigram v2 分词，`dsh_message_fts.body_tokenized` 已建有
  FULLTEXT（`innodb_ft_min_token_size=1`）；本次直接复用，不重建索引。

### 2.2 会话检索产品/开源实现

- `@aiti-ai/pi-session-search`、`ai-session-search`（`--include-compaction false`）、`claude-recall`、
  `ai-conversation-search` 都采用「从会话日志抽取可检索文本表 + 全文索引」，而非每次搜索现场扫描所有原始日志。
- OpenWebUI issues #25110 / #32266：从每次搜索现场读日志迁移到抽取文本表 + FTS 后，查询从 5–16 s 降到
  0.09–1.9 s，并为短中文查询加 trigram 兜底。
⇒ 方向选择与业界一致：用既有 MariaDB 抽取表（`dsh_message` / `dsh_message_fts`）供检索。

### 2.3 MariaDB / 分词能力边界

本机 MariaDB `12.3.2-MariaDB-log` 无 MySQL ngram parser 及相关系统变量；MariaDB MDEV-10267 长期未合入
（PR #6001 WIP），替代方案通常是 Mroonga 等外部引擎。因此不重复造分词器，查询走既有 bigram tokenized 列。

### 2.4 授权谓词前推与分页

- **Securing the Agent**（DOI `10.1145/3786335.3813145`）强调授权/过滤谓词需在检索前下推，而非拿到结果后删；
  本方案把会话权限过滤转化为 `allowedSessionIds`，事件过滤下推 SQL WHERE，并拒绝后端返回未授权 sessionId。
- Elasticsearch PIT / `search_after` 文档与 keyset pagination 讨论都指出可变语料上的分页需要一致性快照/游标；
  本方案用规范化请求 fingerprint + 语料世代 hash + offset 构造不透明 cursor，世代变化报 `SESSION_QUERY_STALE_CURSOR`。

### 2.5 会话记忆与检索粒度

- MemGPT（arXiv 2310.08560）、LoCoMo（ACL 2024）、Mem0（arXiv 2504.19413）、T-Mem（EMNLP 2026）以及中文综述
  （DOI `10.7544/issn1000-1239.202660464`）都讨论检索粒度（session / event / block）与一致性、延迟的权衡。
  本方案保留 session 级 bestMatch 与 event 级搜索，表内按事件块去重到事件。
- Unicode UAX #29 区分字素簇/码点/码元；snippet 按 Python 码点截断，不按 UTF-16 单元硬切，前端不做二次截断。

## 三、落地设计与数据口径

| 问题 | 选择 | 依据 |
|---|---|---|
| 首次重建死锁 | 搜索不重建、不扫日志；启动不初始化数据库 | 勘察结论 + 实测 |
| 中文检索 | 复用既有 bigram FULLTEXT；单会话事件搜索走会话索引扫描 + token 匹配器 | Kwok / Lucene / 实测 |
| surface 真源 | 新增 `dsh_event_surface` 侧表（current/shadowed，缺行=log-only） | `is_shadowed` 和 `shadowed_guids` 都不准 |
| replace 区间 | 以 `surface_ord` 维护 surface 节点顺序（允许数值 `startSeq > endSeq`） | 实测日志存在该合法替换 |
| 过滤 | 会话元数据走基类 filter → `allowedSessionIds`；事件过滤下推 SQL | 授权前推 + 上游过滤器契约 |
| 分页 | 不透明 cursor + 规范化请求 fingerprint + 世代 hash | ES PIT/search_after + stale 语义 |
| 失败处理 | 短连接超时、无 60s 重试预算、结构化 `SESSION_QUERY_*` 错误码 | fail-loud 要求 |
| 会话搜索路径 | 小集合（≤128 会话且 ≤5 万行）扫描+LIKE；大集合 FTS 无 ORDER BY 流式 | 实测全局 FTS 过滤无命中会全量扫描超时 |

可搜索事件类型与上游 `extractSessionEventText` 对齐：`user/message`、`assistant/message`、`tool/call`、
`tool/result`、`todo/write`、`turn/end`；排除 `kind='reasoning'`，`body IS NULL` 不入搜索。
`dsh_message` 没有 tool/call 工具名字段，属于已知限制。

## 四、关键实测数字（2026-12-16 当前 home）

- 语料基线：318 个日志（v4 281 / v3 26 / v0 11）；`dsh_message` 约 54 万行；`dsh_event_surface` 回填 274,758 行，
  其中 current 82,017、shadowed 192,741，306 个会话有 surface 行；
- 中文事件搜索 `图莱杜拉的回忆`：单会话 0.014 s（首次测试 0.016 s）；全会话搜索 0.021 s；
- 跨会话 `口径`：0.088 s；单会话 `口径` 约 0.47 s；
- 注入/操作符查询（`OR`、`NEAR`、`*`、引号、`100%`、SQL 注入串）按字面/token 处理，无报错；
- MariaDB 指向错误端口：0.00 s 内抛 `SESSION_QUERY_INDEX_FAILED`；连接预算 connect 2 s（仅 errno 110 重试一次 +1 s）、
  read 8 s、`max_statement_time=6 s`；
- DSH 工具实测（新 provider 上线后）：
  `session_search("口径")` 返回 6 条；`session_event_search("MariaDB")` 返回 100 条上限；
  `session_event_search`（`口径` + `current` + 类型 + seq 范围）返回 4 条；`session_trace` 正常；
  `session_event_read(seq=2186)` 正常返回事件 JSON；
- 回归测试：Python `pytest -q` **128 passed**；Node provider 临时 harness 搜索/游标/过滤器/错误路径 `ALL OK`。

## 五、参考来源与链接（可复核）

- Kwok, K. L. (1997). *Comparing Representations in Chinese Information Retrieval*. SIGIR. DOI 10.1145/278459.258531
- Elasticsearch CJK bigram filter 文档；Lucene `CJKBigramFilter`
- SQLite FTS5 unicode61 中文论坛讨论；basic-memory issue #1294
- OpenWebUI issues #25110、#32266
- MariaDB MDEV-10267（ngram parser）；PR #6001（WIP）
- *Securing the Agent*（DOI 10.1145/3786335.3813145）
- Elasticsearch PIT / `search_after` 文档
- MemGPT arXiv:2310.08560；LoCoMo ACL 2024；Mem0 arXiv:2504.19413；T-Mem EMNLP 2026
- 中文信息检索综述 DOI 10.7544/issn1000-1239.202660464
- Unicode UAX #29（字素簇/码点边界）
- 上游 DSH 文档：`packages/session-query/session-query/README.zh.md`、`packages/api/session-controller/README.zh.md`、
  `packages/boot/hmr/README.zh.md`、`packages/boot/app-boot/README.zh.md`

## 六、遗留与后续观察

- 大允许会话集合且查询词在集合内完全无命中时，InnoDB FTS 仍可能扫全局命中后再过滤；目前靠 6 s statement timeout
  快速失败（小集合路径已规避）；若增长到频繁命中再考虑按会话分片 FTS。
- 语料世代只跟踪 `dsh_message_cursor`；手工修表或单独回填 surface 不更新世代。
- `dsh_message` 缺 tool/call 工具名；需要工具名时仍要回查原始日志或另建列。
- HMR/热加载风险见失败复盘：切换 `sessionQuery` 提供方必须在停机状态修改 profile，或确保新提供方先独立激活。
