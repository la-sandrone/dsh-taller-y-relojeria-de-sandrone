---
状态: 待办（升级前/后都要过；2026-12-01 建）
口径: 目录每条只取**描述首行、截 160 字符**（catalogDescriptionMaxLength）；错误必须**大声**且返回完整用法 + 兄弟工具
---

# MCP 首行 160 与严格参数：清单

## 0. 两条硬判据

1. **首行 ≤160 字符**，且首行必须自带「干什么 + 什么时候别用它」——目录里模型只看得到这一行。
2. **参数不对立刻报错**，且返回值 = 完整用法 + 参数表 + 兄弟工具（C 语言式：没有默认参数、少一个就报错）。

现役实测（2026-12-01，64 个 MCP 工具）：**5 个首行超 160**、**9 个首行不足 20 字符**。

## 1. 统一错误格式

用【三行表头 + 参数表 + 兄弟工具 + 一行示例】四段，别写散文。

实现要点：pydantic `extra='forbid'` + 全部字段必填（可选即 `str | None` 且不给默认值）+ 一个 `usage()` 渲染器。

## 2. 逐工具现状（按 server 分组）

> 🟡 首行 <20 字符（目录等于没说）；🔴 首行 >160（会被截断）

### bingcn（2 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `bing_search` | 5 → **97** ✅ | `bing_search(query, num_results?) → 中文必应搜索，返回结果数组（每项带 result_id 供 fetch_bingpage 用）` |
| `fetch_bingpage`（原 `fetch_webpage`） | 0 → **92** ✅ | `fetch_bingpage(result_id) → 按 bing_search 返回的 result_id 抓取该网页正文（Markdown/文本）` |

**改名理由**（2026-12-01）：同一会话里同时挂着三个"抓网页"的工具 —— DSH 自带
`fetch_webpage`、cloakbrowser 的 `fetch`、bingcn 的这个。名字撞车时模型极易点错，
然后拿到一句"未知工具"。**工具名就是接口契约的一部分**，撞名要改，不是靠描述去区分。

### cloakbrowser（1 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `fetch` | 75 | 使用 stealth Chromium (CloakBrowser) 直接抓取任意网页的完整 URL，返回 Markdown（默认）或原始 HTML。 |

### filesystem（13 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `convert_myfilesystem_text_file` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `copy_myfilesystem_file` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `gc_myfilesystem_file` | 30 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统。 |
| `grep_myfilesystem_file` | 42 | ⚠️ 此工具操作 WSL 本地文件系统，不要与 AI 客户端内置的附件文件搜索混淆！ |
| `grep_myfilesystem_files` | 42 | ⚠️ 此工具操作 WSL 本地文件系统，不要与 AI 客户端内置的附件文件搜索混淆！ |
| `list_myfilesystem_allowed_directories` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `list_myfilesystem_directory` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `read_myfilesystem_text_file` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `scan_myfilesystem_indices` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `search_myfilesystem_files` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `set_myfilesystem_search_context` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `stat_myfilesystem_file` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |
| `write_myfilesystem_text_file` | 47 | ⚠️ 此工具操作你的 WSL/Windows 本地文件系统，不要与 AI 客户端内置功能混淆！ |

### linkdigest（5 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `check_balance` | 278🔴 | How many credits this API key has left, what each kind of read costs, and wher |
| `compare_links` | 726🔴 | Read a set of Xiaohongshu, Douyin, Weibo, TikTok, YouTube or X links as one ba |
| `digest_url` | 719🔴 | Read what a social media link actually says. Works on Xiaohongshu, Douyin, Wei |
| `list_batches` | 400🔴 | The last batches on this API key, newest first — including the ones the browse |
| `search_links` | 916🔴 | Find posts on a topic on xiaohongshu, douyin, youtube, x, web (web search scop |

### mcp-calculator（1 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `calculate` | 30 | 数值计算（mpmath 任意精度，默认 50 位有效数字）。 |

### mcp-entropia（13 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `bernoulli` | 89 | Bernoulli(p) 二值分布（0 或 1）。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥 |
| `beta` | 86 | Beta(α,β) 分布，值域 (0,1)。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码 |
| `binomial` | 90 | 二项分布 Binomial(n_trials,p)。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密 |
| `chi_squared` | 75 | 卡方分布 χ²(k)。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码盐值或安全令牌。 |
| `exponential` | 76 | 指数分布 Exp(λ)。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码盐值或安全令牌。 |
| `gamma` | 78 | Gamma(α,β) 分布。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码盐值或安全令牌。 |
| `lognormal` | 86 | 对数正态分布 LogNormal(μ,σ)。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码 |
| `normal` | 81 | 正态分布 N(μ,σ²) 浮点数。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码盐值或安全 |
| `poisson` | 80 | 泊松分布 Poisson(λ)。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码盐值或安全令 |
| `randint` | 83 | 离散均匀分布整数，[a,b] 闭区间。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码盐值或 |
| `std_normal` | 82 | 标准正态分布 N(0,1) 浮点数。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码盐值或安 |
| `uniform` | 85 | Uniform(0,1) 均匀分布浮点数。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密码盐 |
| `uniform_range` | 87 | Uniform(a,b) 区间均匀分布浮点数。⚠️ 非密码学安全。使用 Mersenne Twister / PCG-64 伪随机数生成器，严禁用于密钥、密 |

### mcp-memoria（7 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `find_books` | 51 | 书级语义检索（"找书"）：返回主题上最贴近查询的书（按书目卡片 = 书名 + 目录 的向量距离排序）。 |
| `list_books` | 34 | 列出图书清单（书名/guid/章节数/tags），可按桶与标签过滤。 |
| `list_buckets` | 15🟡 | 列出知识库的所有桶及其文档数。 |
| `list_tags` | 25 | 列出知识库的标签及出现次数（标签云，按次数降序）。 |
| `read_book_chunk` | 35 | 读取书中一个 chunk 的全文（S2B 钻取：小粒度搜、大粒度读）。 |
| `search_docs` | 48 | 搜索知识库内容（chunk 级双路：全文 + 向量）。典型耗时 0.3–1.5 秒，可直接调用。 |
| `set_default_tags` | 22 | 设置本场对话默认查找的 tag（逗号分割）。 |

### mcp_eqsolve（6 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `add_equation` | 28 | 添加方程。expr_str 为 SymPy 语法字符串。 |
| `clear` | 15🟡 | 清空当前会话的所有变量和方程。 |
| `declare_vars` | 39 | 声明变量（变量契约）。variables_json 是 JSON 数组字符串。 |
| `list_eqs` | 14🟡 | 列出当前会话中已添加的方程。 |
| `list_vars` | 18🟡 | 列出当前会话中已声明的变量及其属性。 |
| `solve` | 8🟡 | 求解当前方程组。 |

### mcp_pysyntaxcheck（1 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `check_syntax` | 18🟡 | 检查指定 Python 文件的语法。 |

### melquiades（13 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `_message_context_text` | 38 | 按 guid 取一条会话正文，并展开它前后的上下文（同一会话、同一代日志）。 |
| `archive_expand` | 39 | 展开一条压缩档案：返回摘要全文 + 遮蔽 seq 指针 + 防漏网层（可选）。 |
| `archive_fetch` | 48 | 取回被遮蔽事件的原文 —— 压缩档案闭环的最后一步。**seq 与 guid 两种入口都行**。 |
| `archive_find` | 26 | 检索 DSH 压缩档案（上下文被压缩时产生的摘要）。 |
| `archive_grep` | 43 | 在**某个压缩点的遮蔽区内**按关键词搜原文 —— 补上「定位到具体 seq」这一环。 |
| `archive_status` | 29 | 压缩档案与收割器状态：游标数、档案条数、最近收割运行记录。 |
| `draftpad_amend` | 38 | 批量追加修订（**不改原文**，在末尾追加指针段）—— 本项目的主力修订法。 |
| `draftpad_find` | 17🟡 | 多路检索（草稿纸 / 压缩档案）。 |
| `draftpad_scan` | 29 | 按游标顺序读账本（增量/浏览用，比搜索更省 token）。 |
| `draftpad_tags` | 34 | 枚举账本里用过的所有标签（含出现次数）—— 让 tags 真正可用。 |
| `draftpad_write` | 20 | 写入一条笔记到草稿纸（跨对话项目账本）。 |
| `message_context` | 38 | 按 guid 取一条会话正文，并展开它前后的上下文（同一会话、同一代日志）。 |
| `search_OMNIA` | 73 | 跨源统一检索：一次调用同时搜【草稿纸 + 会话正文 + 压缩摘要】，每个源按其能力走 向量 + FULLTEXT + LIKE，归一化后融合排序。 |

### pergaminos（2 个）

| 工具 | 首行字符 | 首行 |
|---|---:|---|
| `paper_oa` | 49 | 对账：给定 DOI / arXiv id / 标题，报告其**开放获取（OA）状态与收录位置**。 |
| `paper_search` | 44 | 检索学术论文，返回**元数据**（题名/作者/年份/摘要/DOI），**不下载全文**。 |

## 3. 施工顺序（从烧过人的开始）

1. **melquiades**（15 个）：`archive_grep` 的 `pattern` 被静默丢弃、`draftpad_write(content=[])` 类型错——两次实战事故都在这。
2. **filesystem**（13 个）：`grep_myfilesystem_files` 三种参数形状全 `Internal server error`，错误信号本身也要修。
3. **mcp-memoria**（7 个）：`tags` 是字符串不是数组，已有 pydantic 报错可作样板。
4. 其余（eqsolve / entropia / calculator / pysyntaxcheck / pergaminos / bingcn / linkdigest / cloakbrowser）：首行补齐 + 严格化。
5. 第三方（tavily / memory / duckduckgo）：改不了代码，只在目录首行标注「参数以报错为准」。

## 4. 每次升级必校

- [ ] 所有 MCP 工具首行仍 ≤160（用 `renderToolsSdk` 实测，不靠眼看）
- [ ] 随手挑 3 个工具故意漏参数，确认返回**用法卡**而不是业务错误
- [ ] `extra='forbid'` 仍在（升级 pydantic / MCP SDK 可能改变默认行为）

## 5. 施工进度（2026-12-01）

| server | 工具 | 首行 | 严格参数 | 状态 | 备注 |
|---|---:|---|---|---|---|
| melquiades | 15→**14** | ✅ | ✅ schema 闭合（extra=forbid） | **已完成** | `melquiades/strict.py`；撤掉内部 `_message_context_text` 注册；4 条契约测试；commit `47ab2ac` |
| filesystem | 13 | ✅ | ✅ 严格入口（call_tool 前置校验，能给用法卡） | **已完成** | 单文件 v4.9；13 个首行原来全是同一句 ⚠️；修掉 `grep_myfilesystem_files` 的 Internal server error |
| mcp-memoria | 7 | ✅ | ✅（fastmcp 4.x 自身 forbid；补空参守卫） | **已完成** | 首行显式写 `tags:str 逗号分割`；commit `05ec082`（CHANGELOG 因有他人未提交改动未含） |
| mcp_eqsolve | 6 | ✅ | ✅（共用 `mcp_strict.py` + 空参用法卡） | **已完成** | 首行 31–73 字符 |
| mcp-entropia | 13 | ⏳ | ⏳ | 待做 | 首行 75–90，可模板化 |
| mcp-calculator / mcp_pysyntaxcheck / cloakbrowser | 各 1 | ⏳ | ⏳ | 待做 | calculator 是 FastMCP（可复用 mcp_strict）；pysyntaxcheck 无 @mcp.tool，需先看它怎么注册 |
| pergaminos | 2 | ⏳ | ⏳ | 待做 | |
| bingcn | 2 | ⏳ | ⏳ | 待做 | Node/TS，改完要重跑 build |
| linkdigest | 5 | ❌ | ❌ | **不动** | 外部仓，首行 278–916 字符 |
| tavily / memory / duckduckgo | — | ❌ | ❌ | **不动** | 第三方 |

### 5.1 重启后的实测核验（2026-12-01 09:50）

提示词侧（会话 `session-52b3d89b` 的 `system/message` seq 1229）：

- 字符数 17,972 → **139,441**，含 `declare const tools` 与 `ToolArgsMap`（白名单插件生效）
- 新首行已在提示词里：`archive_grep(record_id:int?, query:str?, limit:int?, session:str?)→ …`
- `melquiades__archive_grep` 的类型声明 **无** `& Record<string, JsonValue>` ⇒ 参数 schema 已闭合
- `harness:identity` / `tool:read` / `tool:grep` 均已被白名单丢弃

工具侧（真调用）：

| 用例 | 结果 |
|---|---|
| `archive_grep({session})` 缺 query | **用法卡**（含完整签名 + 参数表 + 5 个兄弟工具） |
| `archive_grep({query, bogus})` 多键 | pydantic `Extra inputs are not permitted [extra_forbidden]`（点名了错键，但**没有**用法卡） |
| `grep_myfilesystem_files({dir, query, bogus})` 多键 | **用法卡**（"多余 bogus" + 完整用法） |

⇒ **已知不对称**：FastMCP 系（SDK 在验证阶段就拦）拿不到用法卡，只能给"点名错键"；
低层 server 系（自己拦）能给完整卡。要补齐只能改 SDK 内部，收益不抵风险，先记着。

**生效条件**：MCP 由启动器拉起 ⇒ 改动要**重启 DSH**（或单独重启 MCP 启动器）才生效。

## 6. 架构决定（2026-12-01 下午）：不再用 FastMCP

**结论**：错误长什么样，必须由我们决定 ⇒ 自己实现 `StrictServer`（保留 `@mcp.tool` 装饰器写法）。

### 为什么 FastMCP 是根本弱点

它在**调用函数之前**校验，且没有"校验失败返回什么"的钩子：

```
1 validation error for call[search_docs]
query
  Missing required argument [type=missing_argument, ...]
    For further information visit https://errors.pydantic.dev/2.13/v/missing_argument
```

模型缺的恰恰是"用法"，而这条报错里一个字的用法都没有。写错参数名同样只有
`Extra inputs are not permitted`。

### `StrictServer` 的设计（`src/core/strict_server.py`，约 260 行）

| 关注点 | 做法 |
|---|---|
| 装饰器 | `@mcp.tool` / `@mcp.tool()` 都支持，**与 FastMCP 逐字兼容**（换实现不换写法） |
| schema | 由 `inspect.signature(fn, eval_str=True)` 生成（支持 PEP 563 字符串注解 + PEP 604 `X \| None`） |
| 校验 | 未知键 / 缺必填 / 空串 / 类型不对，**调用前**全部拦下 |
| 错误 | 统一渲染成**用法卡**：错在哪 + 完整用法 + 参数表（必填/默认值）+ 本 server 其他工具 |
| schema.required | **故意不写**——写进去客户端会提前拒，模型又只剩一句 terse 报错 |
| 返回 | `str` 自动包成 `TextContent`；`list` 原样透传 |
| 兼容 | 内嵌 mcp 1.x/2.x 适配层（2.x 删了 `@server.list_tools()` 装饰器） |

### 实测（同一组用例，换实现前后）

| 输入 | FastMCP | StrictServer |
|---|---|---|
| `search_docs({})` | `Missing required argument` + 文档链接 | **用法卡**（缺少 query + 8 个参数的类型/必填/默认 + 兄弟工具） |
| `{query:"x", bogus:1}` | `Extra inputs are not permitted` | **用法卡**（多余 bogus） |
| `{query:"x", tags:["a"]}` | pydantic 类型错 | **用法卡**（tags 期望 string，给的是 list） |

**真机验证**：用 `mcp.client.stdio` 起子进程握手 → `initialize` + `list_tools` 全过（7 个工具），
缺参调用返回上述用法卡。⇒ 这个实现在 stdio 协议层是能跑起来的，不只是进程内单测。

### 迁移状态（2026-12-01 11:00）—— **全部完成**

| server | 工具 | 实现 | 状态 | 证据 |
|---|---:|---|---|---|
| melquiades | 14 | **StrictServer** + `_REQUIRED` 语义必填表 | ✅ | commit `e30c67f`/`eaaa3d1`；真 stdio 握手 14 工具；`archive_grep({})` 与 `{query:"x",bogus:1}` 都回卡 |
| memoria | 7 | **StrictServer** | ✅ | `b05e5b0`；线上实测两枪都是卡 |
| eqsolve | 6 | **StrictServer** | ✅ | 握手 OK；空参 → 卡 |
| pysyntaxcheck | 1 | **StrictServer** | ✅ | 握手 OK；空参 → 卡 |
| calculator | 1 | **StrictServer** | ✅ | 握手 OK；空参 → 卡 |
| filesystem | 13 | 低层 server（自有 call_tool） | ✅ | 13 条首行互不重复；修掉 Internal server error |
| entropia | 13 | 低层 + `strict_tools.py` | ✅ | 握手 OK；首行截掉 ⚠️ 尾巴；未知键 → 卡 |
| pergaminos | 2 | 低层 + `strict_tools.py` | ✅ | 握手 OK；未知键 → 卡 |
| bingcn | 2 | Node/TS：`registerTool` + `.strict()` | ✅ | 04... `43ad2fa`；`fetch_webpage`→**`fetch_bingpage`**（与 DSH/cloakbrowser 的抓取工具撞名）；原本**没有 description**；未知键 → `-32602 Input validation error`（点名键，但不是卡） |
| linkdigest / tavily / memory / duckduckgo | — | 第三方 | ❌ | 不改，只在清单里标注 |

**三套实现，一套语义**：

- `StrictServer`（`src/core/strict_server.py` / `melquiades/strict_server.py` / `零散单项工具/strict_server.py` …）：
  装饰器风格，换实现不换写法。支持 `required=(...)` 与构造参数 `required={name: (...)}`。
- `strict_tools.py`：低层 server 只加 `harden()` / `check()` 两个函数。
- **TS 侧**：`registerTool` + `z.object({...}).strict()` —— zod 默认 `strip`（静默丢弃），
  必须显式 `.strict()` 才会报 `unrecognized_keys`。TS 拿不到"卡"（SDK 在 handler 之前就拒），
  所以只能做到"点名错键 + 错误键名"，这一点与 FastMCP 同级别，**记录为已知缺口**。

**共同铁律**：schema 里**不写 required**（写进去客户端提前拒，用法卡到不了模型）；
必填由服务端自己判（缺键 / None / 纯空白）。

## 7. 工具命名审计（2026-12-01 11:40）

判据三条，按优先级：

1. **同一次选择里出现两个"看起来做同一件事"的名字 ⇒ 必改**（模型点错后拿到的错误还甩锅给"工具坏了"）。
2. **名字不表意 ⇒ 改**（fetch / search_OMNIA 这类，等于没起名）。
3. **改名成本 > 收益 ⇒ 记录不改**（第三方工具、外部仓）。

### 7.1 已改（本轮）

| server | 旧名 | 新名 | 为什么必须改 |
|---|---|---|---|
| bingcn | `fetch_webpage` | **`fetch_bingpage`** | 与 DSH 自带 `fetch_webpage` **完全同名**；而且它吃的是 `result_id` 不是 `url` |
| cloakbrowser | `fetch` | **`fetch_rendered`** | `fetch` 等于没名字；与 `web_fetch`（轻量）、`fetch_bingpage`（吃 id）三者并存，必须靠名字区分「stealth 渲染」这一实质 |
| filesystem | `grep_myfilesystem_files` | **`grep_myfilesystem_dir`** | 和 `grep_myfilesystem_file` 只差一个 `s`，语义却是「单文件 vs 整个目录」 |

### 7.2 已改（2026-12-01 12:00，用户批准）

| 旧名 | 新名 | 为什么 |
|---|---|---|
| `archive_grep` | **`compaction_grep`** | 只在压缩遮蔽区（全场 10~30%）搜；`archive` 让人以为能搜全档 |
| `scan_quote` | **`session_grep_quote`** | 扫整份日志、按原话字符级；`scan` 与另两个 scan 撞 |
| `draftpad_scan` | **`draftpad_browse`** | 是按游标序**读**账本，不是搜 |

23 个文件机械替换（代码 + README/DESIGN/NOTES/IMPLEMENTATION + tools/replay），
**CHANGELOG 不动**（历史记录），README 顶部加旧名对照表。实测握手 14 工具，
`compaction_grep({})` / `session_grep_quote({})` 都回用法卡。commit `6e7dcee`。

### 7.2b 已改：`search_OMNIA` → `omnia_search`（用户批准的方案，2026-12-01 12:20）

决策依据（用户口径）：OMNIA 是**故意**选的拉丁上位词（omnia = 一切），语义没问题；
问题在**唯一致命处**——63 个工具里它**唯一带大写字母**，而工具名大小写敏感，
模型/笔记里写成 `search_omnia` 就是错名。改名后：

```
omnia_search(query:str?, limit:int?, sources:str?, modes:str?…)
  → 跨源统一检索：草稿纸 + 会话正文 + 压缩摘要（omnia = 全部来源；拉丁 omnia 即「一切」）
```

- 拉丁词保留并**前置**，与 `compaction_grep` / `session_grep_quote` 的「范围_动作」同构；
- 9 个文件 33 处替换（代码 + 文档 + tools），CHANGELOG 不动；
- 真 stdio 握手：14 工具、首行如上、空参回 `[E_ARGS] omnia_search：缺少 query`；
- 113 条测试全过；commit `b8f3e45`。

### 7.4 用户笔记侧的处理口径

- **活跃文档**（速查、清单、工具面笔记）⇒ 改成新名；速查文件已改名
  `检索/速查-omnia_search与message_context.md`。
- **历史记录**（2026-10-25/11-07/11-10/11-28 的实测与事故记录）⇒ **不改**，
  那些是当时真实调用过的名字，改了等于篡改记录。
- `用户笔记/README.md` 顶部加了一张**双向对照表**（旧名→新名 + 为什么），
  搜新名也能落回旧案例。

### 7.2c 备选名被否：`search_summae`（2026-12-01 12:40）

用户提出用拉丁 *summa*（复数 *summae*，"大全 / 总论"）替代 *omnia*。**否掉**，三条理由：

1. **语义方向错**：*summa* 指「把内容压缩成要点的大全」（英文 *summary* / *sum* / *summit* 都由此来），
   是**文体/结果**；工具干的是「跨源通搜」，是**动作**。`search_summae` 读起来像「在一部大全里检索」。
2. **与自己要搜的源撞义（致命）**：这个工具要搜的三个源里就有**压缩摘要**。
   用 *summary* 的词根命名一个「连摘要一起搜」的工具，模型极易以为它只搜摘要（那是 `archive_find` 的活）——
   正是本清单要消灭的那类混淆。
3. **语法别扭**：*summae* 是属格/与格单数或主格复数，`search_summae` 最自然的读法就是「对大全的检索」。
   表达「一切」的拉丁词是 *omnia*（*omnis* 的中性复数），本身即可作「一切」解。

**结论**：保留 `omnia_search`。用户的拉丁上位词思路是对的，只是词选错了。

### 7.2d 已改：`message_context` → `message_neighbors`（同日）

`message_neighbors(guid, before?, after?)` → 按 guid 取**一条**会话正文，并把前后各 N 条一起展开。
`context` 太虚（什么都叫 context），`neighbors` 直接说明"看邻居"。8 文件 20 处替换，113 条测试全过，
真 stdio 握手：14 工具、**名字全小写**、空参回 `[E_ARGS] message_neighbors：缺少 guid`。commit `1b2ac16`。

## 8. 新增插件：`dsh-tool-session-info`（2026-12-01）

### 为什么（这决定了它不能是"提示词里的字")

`{{session_id}}` 原本是 persona 模板变量，**装配时把 id 写进提示词正文**。fork 会换 id，
于是 fork 之后提示词前缀整段变化 ⇒ **provider 侧 prompt cache 全废**。
所以 id 只能**运行时查询**，不能嵌入；而"怎么查"这条指令本身可以硬编码（它不随 fork 变）。

### 上游有没有现成的？（先查 docs，不跳 node_modules）

| 查项 | 结论 |
|---|---|
| `docs/tool-catalog.md` 的 5 个 session 工具 | `session_event_read/_search/_trace`、`session_search`、`session_trace` 都写着 *"Omit for the current session"* —— 它们**知道**当前会话，但**从不返回**这个 id |
| `DSH_SESSION_ID` | **未导出到 bash 环境**（实测 `<未设置>`），宿主进程里有，工具拿不到 |
| 唯一现成机制 | `{{session_id}}` 模板变量 —— 正是要拆的那个 |

⇒ 上游没有，**自己写**。

### 实现（程序目录里，源码级）

```
原始代码研究/v0.2.2-rc.1/packages/session/tool-session-info/
  package.json      @deepseek-ai/dsh-tool-session-info
  tsconfig.json     继承 tsconfig.base.json，outDir lib
  src/index.ts      与 packages/session/tool-working-directory 同构（inject=['tools'] + defineTool）
  lib/index.js      tsc 产出（node_modules/.bin/tsc -p …）
```

返回（`session_info()`）：

```json
{ "session_id": "session-<uuid>",
  "domus": "…/dsh-domus-0.2.2-rc.1",
  "program_dir": "…/原始代码研究/v0.2.2-rc.1",
  "sessions_root": "<domus>/sessions",
  "log_glob": "<domus>/sessions/*/session-<uuid>/session.v4.jsonl.zstd" }
```

### 装配方式与验证

- `node_modules/@deepseek-ai/dsh-tool-session-info` → 符号链接到包（等价于 pnpm install 的链接）
- 包内 `node_modules/@deepseek-ai/{cordis,dsh-tools}` 符号链接（pnpm 的隔离布局，必须自己补）
- `profiles/web/cordis.patch.yml` 五个 preset 各插一条 `tool-session-info`
- 校验：`!!js` 标签自建 loader 后解析 → **去掉新条目与原文件语义完全一致**；行数 4096 → 4111（+15，5×3）
- 代码留档：程序仓 commit `a05e8bd5`

### 撤销（原样贴进终端即可）

```bash
cp ~/deepseek-harness/草稿纸与垃圾桶/cordis.patch.yml.before-20261201-1130 \
   ~/deepseek-harness/dsh-domus-0.2.2-rc.1/profiles/web/cordis.patch.yml
rm -f ~/deepseek-harness/原始代码研究/v0.2.2-rc.1/node_modules/@deepseek-ai/dsh-tool-session-info
cd ~/deepseek-harness && ./start-web.py --stop && ./start-web.py
```

### 8.1 事故：第一次装配把**会话创建打挂**了（2026-12-01 12:30）

现象：新建会话报 `agent-preset/invalid: tool-session-info (@deepseek-ai/dsh-tool-session-info): never started`，
整个对话不可用，只能紧急回滚 `cordis.patch.yml` 才恢复。

**根因（读 `packages/preset/agent-preset-registry/src/mount.ts:142`）**：

```ts
if (fiber === undefined) { failed.push(`${id} (${name}): never started`) }
```

`never started` = 这一行**根本没有拿到 fiber**，即加载器**没能解析出这个包**。
我把它软链到了**程序树**的 `node_modules/@deepseek-ai/`，但 **profile 插件是从
`profiles/web/node_modules` 解析的** —— 那里没有它 ⇒ 解析失败 ⇒ preset 校验失败 ⇒
建会话直接失败（`patchReload: live`，改完立刻生效，所以是"一改就死"）。

**教训（写进判据）**：

> profile 里能挂哪些插件，由 `profiles/web/package.json` 的 dependencies + 那次 `pnpm install` 决定。
> 程序树里有没有、软链有没有，都不作数。**装配前必须先"从 profile 目录解析成功"**。

**修法（已做）**：

1. `profiles/web/package.json` 增加依赖：
   `"@deepseek-ai/dsh-tool-session-info": "file:../../../原始代码研究/v0.2.2-rc.1/packages/session/tool-session-info"`
   （备份：`草稿纸与垃圾桶/profiles-web-package.json.before-20261201-1240`）
2. 先用软链把同一路径接上 `profiles/web/node_modules/@deepseek-ai/dsh-tool-session-info`
   （等价于 pnpm 对 `file:` 依赖做的事；下次 `pnpm install` 会自己重建）
3. **改 `cordis.patch.yml` 之前先验证**：
   ```bash
   cd ~/deepseek-harness/dsh-domus-0.2.2-rc.1/profiles/web
   node -e "import('@deepseek-ai/dsh-tool-session-info').then(m=>console.log('OK',m.name))"
   ```
4. 再跑隔离测试（假 ctx 直接 `apply` + `execute`）：注册出 `session_info`、
   返回 `{session_id, domus, program_dir, sessions_root, log_glob}` —— 通过后才动 patch。

**新增判据（升级 T11 的验收项）**：

- `cd profiles/web && node -e "import('@deepseek-ai/dsh-tool-session-info')"` 必须 OK
- `profiles/web/package.json` 里有这条 `file:` 依赖
- 五个 preset 各有 `tool-session-info` 条目
- 新建一个会话**能建起来**（这条才是真正的验收：`never started` 是**阻塞级**故障）

### 8.2 提示词去硬编码（2026-12-01 13:20 完成）

原则：**允许写死的只有两处**，其余工具名一律不写（会漂）。

| 类别 | 处置 |
|---|---|
| MCP 工具名（会漂） | **全清**：`archive_grep` / `archive_find` / `archive_fetch` / `grep_myfilesystem_files` / `scan_myfilesystem_indices` / `draftpad_write` / `draftpad_find` / `calculate` / 早前改名的 4 个 —— 现网残留 **0** |
| 内置工具名（随版本稳定，且是行为规则的主语） | **保留**：`bash` / `subagent` / `skill` / `workflow` / `exit_plan_mode` / `todo_write`… |
| MCP **server** 名（配置里钉死） | 保留（`serverName:` / `id:` / 启动器参数），它不是模型调用的对象 |

**两处允许的硬编码**（写进 persona 的「工具与身份」小节）：

1. **判断 PTC / native + 怎么查工具与 Skills**：只有 `run_code` ⇒ PTC 态，工具名与签名在 `tools:sdk` 段
   （`ToolArgsMap`）；逐条列出 ⇒ native 态。用法一律看**用法卡**（少传/多传/类型错都会回一张）。
2. **怎么查当前 session id**：`session_info()`。

**会话 id 从提示词里彻底移除**（`{{session_id}}` 归零）：它随 fork 变，写进正文 = fork 后整段前缀缓存作废。

**两个常量路径改成变量注入**（便于升级换目录）：

| 变量 | 值 | 提供者 |
|---|---|---|
| `{{dsh_home}}` | domus 目录 | `dsh-tool-session-info` 插件（`ctx.systemPrompt.variable`） |
| `{{program_dir}}` | DSH 程序目录 | 同上（由 `import.meta.url` 上溯，不吃 cwd/环境变量） |

现网模板变量全量：`scratch_dir` / `model` / `dsh_version` / `cwd` / `dsh_home` / `program_dir` —— 全部已注册。

### 8.2.1 踩到的规矩：改 `{{变量}}` 之前先确认**提供它的插件已经在跑**

`{{…}}` 是**严格插值**（`system-prompt/src/index.ts:374`：未注册变量直接 `throw`），而 ESM 有模块缓存
——热重载 patch **不会**重新 import 插件代码。所以：改了插件（新增变量）必须**先重启**，
再把引用该变量的文本贴进 patch；顺序反了就是"提示词装配抛错 → 会话打不开"。

本轮按此顺序做：重启 → 确认宿主加载的是新构建（产物 mtime 早于宿主启动时间）→ 再贴文本。

### 8.3 备份表（每次改 patch 都留一份，回滚就靠它）

| 备份文件 | 覆盖的时刻 | 内容 |
|---|---|---|
| `cordis.patch.yml.before-20261201-1130` | 首次挂插件前 | 原始（无插件行） |
| `cordis.patch.yml.before-20261201-1250` | 加网络规则前 | 带插件行、无网络规则 |
| `cordis.patch.yml.before-20261201-1300` | 变量注入前 | 带网络规则 |
| `cordis.patch.yml.before-20261201-1320` | 去硬编码前 | 带变量注入 |

### 8.4 persona 内容型校对（2026-12-01 13:35）

不只对工具名，也核了**行为声明**。四类工具的参数错误形态实测如下：

| 工具类 | 多传一个键 | 类型错 | 带用法卡？ |
|---|---|---|---|
| **自建 MCP**（melquiades / filesystem / memoria / eqsolve / entropia / pergaminos / calculator / pysyntaxcheck / cloakbrowser） | `[E_ARGS] omnia_search：多余 bogus` | `[E_ARGS] … 参数类型不对` | **是** |
| **内置工具**（read / write / grep / glob / bash …） | **静默忽略**（`read(file_path, bogus)` 照常返回内容！） | `invalid arguments: "file_path" must be a string` | 否 |
| **第三方 MCP**（tavily / linkdigest / memory） | `Invalid params: 1 validation error … bogus` | pydantic 原文 | 否 |
| **bingcn**（TS） | `MCP error -32602: Input validation error` | zod 原文 | 否 |

**最要紧的一条**：**DSH 内置工具会静默丢弃未知键**——`read({file_path, bogus})` 成功了，
没有任何提示。这与 11-30 那次「MCP 丢弃 `pattern` 导致假否定」是**同一类病**，只是发生在宿主侧。
⇒ 写进 persona：**内置工具的参数一律照 `tools:sdk` 抄，错一个字不会被拦**。

### 8.5 附带发现：`session_event_search` 本部署不可用

三次调用（关键词 / 整句 / 两词）**全部 30s 超时**，无任何返回。
结合配置（`session-query-sqlite` 曾以 `path: :memory:` + `openAt: never` 挂载）判断：索引没开或查询路径失效。
persona 里原来那句「中文检索走 archive_grep，因为 session_event_search 的 unicode61 分词差」**只对了一半**
——它现在连返回都没有。已改成：「不要依赖内置会话事件搜索（实测直接超时）」，并保留 bigram 那半句。

> 待办（不进本次升级票）：`session_event_search` 超时是真故障，值得单独查一次
> （是 openAt 配置、还是索引文件过大、还是查询走全表扫）。它现在是「有工具但用不了」的状态。

### 8.5.1 `session_event_search` 超时：文档怎么说 vs 实际怎么回事（2026-12-01 13:50）

**文档说法**（`docs/config-catalog.zh.md` §`@deepseek-ai/dsh-session-query-sqlite`）：

| 键 | 文档原文要点 |
|---|---|
| `path` | 派生索引路径；`:memory:` 可用；文件按 owner-only 创建 |
| `openAt` | `startup` / `first-search` / `never`。**`never` = 关闭全文检索**：`searchSessions` / `searchEvents` 报 `SESSION_QUERY_SEARCH_DISABLED`，SQLite 根本不会被 import 或打开。默认 `startup` |
| `defaultLimit` / `maxLimit` / `snippetChars` | 分页与片段长度 |

**关键**：文档把"搜不到"建模成**两种明确状态**——要么开着能用，要么 `never` 报错。
**没有**「打开着、但查询会挂住」这一档。

**实际怎么回事**（读 `session-query-sqlite/src/index.ts:583` 起）：

索引是**派生**的，每次搜索前要：观察所有持久化会话 → 比对 revision → 对**变过的会话整段重建**
（`_replacePersistedSession`：先 `DELETE` 再逐事件 `INSERT INTO persisted_docs`）。

**实测证据**：

| 项 | 值 |
|---|---|
| 索引库 | `cache/session-query.sqlite`，**36 KB**，`persisted_docs` = **0 行**，`persisted_sessions` = **0 行** |
| 索引库创建时间 | 12:02（本次宿主启动） |
| 四次调用（关键词 / 整句 / 两词 / 指定别的会话） | **全部 30s 超时**，零返回 |

⇒ **自我锁死的失败模式**：

> 首次搜索要把整个会话库重建进索引 → 超过工具的 30s 超时 → 被掐断 → **索引一条都没写进去**
> → 下次从零再来 → 永远超时。**超时刚好阻止了那个能让它变快的工作。**

这也解释了"为什么 36 KB 却有表结构"：schema 建好了，数据一行没进去。

**两条出路**：

| 方案 | 做法 | 代价 |
|---|---|---|
| **A. 认了，关掉** | `openAt: never` | 搜索变成**明确报错** `SESSION_QUERY_SEARCH_DISABLED`（文档承诺的形态），不再假装有；中文检索本来就走我们自己的栈 |
| **B. 给一次不受 30s 限制的预热** | 让重建完整跑完一次（索引写进去之后单次查询是快的） | 要绕过工具超时（换个调用路径 / 临时放宽超时），且会话库继续长大时要再预热 |

**建议**：先按 **A** 落（fail-loud 比静默挂住好），把 B 记成"想要再说"。
persona 里已经写明「不要依赖它（实测直接超时）」——与 A 一致。

### 8.5.2 谁依赖 `sessionQuery`（2026-12-01 12:20 查证）

| 依赖方 | 位置 | 依赖声明 |
|---|---|---|
| **SessionController**（提供 `sessionController` 服务，命名空间 `session`） | `packages/api/session-controller/src/index.ts:136` | `static inject = [ … agents, sessions, sessionProjections,` **`sessionQuery`** `, typert, typertGateway, workspaceRegistry ]` |
| SessionSkillCatalog（同包，服务 `sessionSkillCatalog`） | `packages/api/session-controller/src/skill-catalog.ts:21` | `[ agents,` **`sessionQuery`** `, typert, workingDirectory ]` |
| session-reference（上下文段） | `packages/context/session-reference/src/index.ts:89` | `[ sessionQuery ]` |
| tool-session-query（那 5 个 session_* 工具） | `packages/experimental/tool-session-query/src/index.ts:19` | `[ tools, systemPrompt,` **`sessionQuery`** `, agents ]` |
| ui-deliverables（客户端） | `packages/client/ui-deliverables/src/index.ts:12` | `[ … sessionQuery, sessionController, … ]` |

**链路**：`session-query-sqlite` 行 → 服务 `sessionQuery` → `SessionController` 才能激活 → 网关 RPC（`session/cancel` 等）。
`sessionQuery` 一缺，整条链停在 pending，界面看到的就是
`active Service "sessionController" is unavailable (gateway/service-unavailable)`。

### 8.5.3 修正：那次「死了」很可能**不是** `openAt: never` 造成的

源码里 `never` 是干净守卫：

- `Service.init` 只在 `openAt` 等于 `startup` 时调 `_ensureReady()`（`session-query-sqlite/src/index.ts:264`）
- `_assertSearchEnabled()` 只在**搜索时**抛 `SESSION_QUERY_SEARCH_DISABLED`（同文件 334 行起）
- 服务注册在构造期完成，与 `openAt` 无关 ⇒ **不会**导致 `sessionQuery` 缺失

**时间线也是反证**：截图角标 12:14，而 `openAt: never` 写入时间是 **12:15**（备份 mtime）。
那一报错发生时，配置里还是 `startup`。

⇒ 更可能的解释：12:00–12:15 我连续改了**三次** patch（变量注入 / 去工具名 / 用法声明），
`patchReload: live` 每次都重建配置树，`sessionController` 在重建窗口里短暂不可用，
而你恰好在那几秒里点了「取消」。**这是热重载窗口的瞬时不可用，不是配置错。**

不过结论不变：**`never` 不再在现役上试**（省得再赌一次），`session_event_search` 维持现状；
若真要关，去 dry-run profile 验一次服务树能起来再说。

### 8.5.4 处置决定（2026-12-01 12:25，用户裁定）

**不在现役上搞。** 记进下一次升级（作业票 **T12**），理由：

> 那次是"干净运行"——可以起 dry-run profile、独立 cache 前缀、失败了也不会把人锁在外面。
> 现役是热重载，改服务树相关配置的失败代价 = 你可能进不来。**同样的实验，放在升级窗口里做，代价低一个量级。**

**现状（写下来免得下次重新排查）**：

| 项 | 状态 |
|---|---|
| `session_event_search` | 工具在列表里，**每次调用必 30s 超时**（索引 `persisted_docs` = 0 行） |
| `openAt` | 仍是 `startup` |
| persona | 已写明「不要依赖它；调用会超时，别当成"没搜到"」 |
| 中文检索 | 走我们自己的 MCP（melquiades / memoria），不受影响 |

**下次升级要带的判据**（T12 验收）：

1. dry-run profile 能起、能建会话；
2. 日志里**没有** `sessionController is unavailable`；
3. `session_event_search` 明确报 `SESSION_QUERY_SEARCH_DISABLED`（而不是挂住）；
4. 通过后再决定搬不搬现役；不通过就保持 `startup`，继续按"已知不可用"处理。

### 8.2.2 alpha.4 把「插件代码不热生效」变成明确规则 —— 这其实是好事

v0.2.3-alpha.4：「**调整 HMR 机制：仅从已求值的模块读取插件**」。

落地含义：改插件代码（`dsh-prompt-section-allowlist` / `dsh-tool-session-info`）后，
**必须重启**才生效，别再指望 `patchReload: live` 热更新代码。

**为什么这是好事**：现役 profile 是 `patchReload: live`，`cordis.patch.yml` 一改**立刻生效**
——今天就因为改了它被锁在外面一次。而插件代码不热生效，等于**多了一道缓冲**：
改错一句话不会立刻炸，重启前还有复核与回滚的窗口。

| 改动类型 | 生效方式 | 危险度 | 操作纪律 |
|---|---|---|---|
| `cordis.patch.yml`（配置树） | **立刻**（live） | 高：改错就建不了会话 | git 留档 → 副本改 → 全文校验 → 打印回滚 → 覆盖 |
| 插件源码（`.js` / 编译产物） | **重启后** | 低：有复核窗口 | 改完重启，重启前可先跑隔离测试（假 ctx 调 `apply`） |

**判据（写死，别再靠记性）**：

> 想知道"改完要不要重启"，看**改的是哪一层**：配置层立刻生效，代码层要重启。
> 两者混在同一次改动里时（比如今天既加变量又改文本），**先重启让代码生效，再贴引用它的配置** —— 顺序反了就是装配抛错。
