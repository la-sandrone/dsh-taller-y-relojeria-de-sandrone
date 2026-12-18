---
状态: 动议（未执行；2026-11-30 记，待用户拍板）
关联会话: session-9ec27135-fd6f-4f21-9304-4b048a0007d6（「闲聊（76.5）」）· session-fc815d60-8bf2-4723-b2fb-d64ce5829a55（「结果不好的案例（3）」）
---

# 工具面：放弃 PTC，改「点名几个 schema 进上下文」

## 一、动议原话（2026-11-30）

> 下次升级时放弃 PTC，看看能不能点名几个 schema 放进上下文——**工具对我们定制的 schema
> 识别效果并不好，屡屡搞出调用错误**。

## 二、动机：证据在两场会话里，不是印象

统计口径：`tool/result` 里 `isError:true` 或 `Error: code run failed` 的记录，按错误形态归类。

| 会话 | tool/call | 报错结果 | run_code 语法/词法 | 参数 schema 不符 | 未知工具/直接调用被拒 | 返回形状猜错 |
|---|---:|---:|---:|---:|---:|---:|
| 9ec27135（冰质星球闲聊） | 306 | 17 | 8 | 5 | 1 | — |
| fc815d60（案例 3 分析） | 311 | 20 | 5 | 1 | — | 3 |

错法清单（原文摘录，都是**我们自己 MCP 的 schema**）：

- `draftpad_write(content=[...])` ⇒ `content Input should be a valid string`（应为 `str`，给了数组）
- `calculate(expression=...)` ⇒ `calculateArguments exprs Field required`（真参数名是 `exprs`）
- `bing_search` ⇒ `missing required property "queries"` / `Input validation error`
- `todos[0]` ⇒ `"todos[0].content" is not a declared property; additionalProperties: false`
- 直接点名 `mcp__melquiades__draftpad_write`（不走 run_code）⇒ `only run_code is callable directly`
- `r.stdout.text` / `r.slice(...)` ⇒ `is not a function`（凭印象猜返回结构）
- `archive_grep(pattern=...)` 与 `archive_grep(query=...)` 轮流试一遍（真参数是 `query`）
- run_code 自身的 TS 语法错误 8 次（`Expected ','` / `Expected a semicolon`）

**这不是"偶发手误"**：两场合计 ~5.5% 的调用直接报错，且错误集中在"参数名/返回形状"这一类——
即 **schema 记忆失败**，而不是逻辑失败。PTC 下 schema 是**以生成的 TS 声明躺在系统提示词里**
（`run_code` 描述原话：「请按系统提示词中的声明，以 `await tools.name(args)` 调用工具」），
模型得靠读声明去"记"参数，而不是像原生函数调用那样由协议层直接给 JSON Schema + 结构化校验回执。

### 2.1 ★ 最严重的一例：把「没有」说成结论（2026-12-01 补记）

现场：`session-9ec27135`（「闲聊（76.5）」）seq 5300–5373，用户要「联网 + MCP KB tag=原神剧情 两路」搜一段剧情。

| # | 动作 | 返回 | 真实情况 |
|---|---|---|---|
| 5301 | `search_docs({query})` —— **没带 tags** | 《沉积岩石学》《黎明之剑》等无关命中 | 库里有 `原神剧情合集`，只是没过滤 |
| 5332 | 模型据此断言 | 「KB 里没有原神剧情专门的库」 | **假否定**——这是结论级错误，不是一次失败调用 |
| 5356 | `{query, tag}` | `tag: Unexpected keyword argument` | 参数名错 |
| 5356 | `{query, tags: ['原神剧情']}` | `tags: Input should be a valid string` | 类型错（真签名是 `tags: str`，逗号分隔） |
| 5356 | `{query, tags: '原神剧情'}` | ✅ 命中 `原神剧情合集` | 正确答案，**第四次才拿到** |
| — | `list_tags` / `list_buckets` | **从未被调用** | 它一直在工具列表里，调一次就能看见 tag 存在 |

四条独立证据说明这不是"模型笨"：

1. **请求里只有 1 个工具**：`request/header` 实测 `tools=["run_code"]`（该会话 seq 154 起；本笔记本场 seq 11/22/527 同样为 1）
   ⇒ 132 个工具的 JSON Schema **一个都没进请求**。
2. **`tools:sdk` 段没有进上下文**：该会话 `system/message` 仅 14,797 字符、本场 17,972 字符，通篇是散文；
   `declare const tools` / `ToolArgsMap` 在会话日志里 **0 次命中**，而 `run_code` 的描述却写着
   「按系统提示词中的声明调用工具（per the declarations in the system prompt）」——**指向一段不存在的文本**。
3. **错误信号被吃掉**：漏参数时工具**成功返回无关结果**；`archive_grep({pattern})` 回的是业务错误
   「query 不能为空」而不是 schema 错；`grep_myfilesystem_files` 三次不同参数全 `Internal server error`。
4. **我们自己的提示词写错了签名**：「`archive_find` → `archive_grep(record_id, 关键词)` → `archive_fetch(record_id, seq)`」
   —— 真签名是 `archive_grep(record_id, query, limit, session)`。PTC 下没有权威 schema 覆盖这句错的散文。

**性质判定**：PTC 的最坏情形把「函数调用」退化成「HTTP 200 + 猜」——
**能力不可见**（不知道有哪些工具/参数）+ **校验不权威**（错误不可归因）+ **静默成功**（假否定）。

**对既定方案的修正**：A 路线（`toolLoading: on-demand`）**修不了这一条**——目录只给「名字 + 首行 ≤160 字符」，
schema 仍要在加载后进 PTC 的 SDK 段；若 SDK 段本身缺失，on-demand 只会让"看不见"更彻底。
⇒ **先查 SDK 段为什么没进上下文（本地 5 分钟可验），再决定 A/C。**

---

## 三、为什么 0.2.2-rc.1 上"点名几个 schema"做不到

1. **PTC / native 是部署级开关，不是 per-preset**：
   `packages/bundle/base/cordis.patch.yml:501-506` 同时挂 `tool-executor-native`（默认开）与
   `tool-executor-ptc`（默认 `disabled: true`）；我们的 `profiles/web/cordis.patch.yml:3973-3977`
   把两者对调。**rc.1 里 `tools.mode` / `presentAs()` / `modeFor(scope)` 已全部移除**
   （`packages/core/tools/src/index.ts` 无这两个符号；`dsh-tool-executor-ptc` 的 Config 只剩
   `maxParallelSubCalls`）⇒「只在一个 preset 上试 PTC」这条 0.2.1 时代的路已经失效。
2. **native 下没有"点名单"配置项**：config-catalog 全文无 `toolFilter` / `allowedTools`；
   有的只是 `ToolRestriction`（`restrict({allow,deny})`），**必须在插件里用 scoped ctx 调用**，
   第一方没给"profile 里写个列表"的入口。
   ⇒ 关掉 PTC = 所有可见工具 schema 全量进提示词（我们这份部署 202 个工具、实测 native JSON Schema
   ≈ 164.9 k 字符 / 41.2 k token，见 `用户笔记/提示词/DSH-工具描述空间-体检与优化面.md`）。
3. 该笔记当时的结论也支持这次动议：PTC 名义只省 ~9.7 k token（−23%，且是**下界**），
   代价是行为契约改变；在 1M 窗口 + 稳定前缀缓存下，"省 4% 换 5% 的调用错误率"不划算。

## 四、官方新版本里已经有的两条真路（Changelog 累计核过）

核过 `dsh-v0.2.2-rc.1` → `rc.2 / rc.3 / rc.4 / rc.5 / 0.2.3-alpha.1 / alpha.2 / alpha.3` 全部 notes。

### 4.1 MCP 工具按需加载（0.2.3-alpha.1 起）——最接近"点名几个 schema"的官方版

notes 原文：「新增可选的 MCP 工具按需加载模式，减少模型请求的上下文占用。」（@grllll）

配置面（`docs/config-catalog.zh.md`，alpha.1 起才有；rc.5 里 0 命中）：

```ts
/** 'on-demand' lists the server's tools for agents to load instead of registering them (default eager). */
toolLoading: 'eager' | 'on-demand'
/** Maximum characters of each tool's summary in an on-demand server's prompt catalog (default 160). */
catalogDescriptionMaxLength: number
```

机制（`.agents/notes/implemented/feature/2026-10-08-mcp-on-demand-tool-loading.zh.md`）：

- 该服务器的工具**不进工具注册表**；改为注册一个加载器 `mcp__<serverName>__load_tools`；
- 系统提示词里只留一个段落 `mcp:<serverName>:tools`：**工具原始名 + 描述首行（≤160 字符）**；
- 模型先调加载器"点名加载"，这一步才把完整 schema 注册到该 agent 的作用域，下一次请求带上；
- 每次加载都会改变工具列表；**PTC 程序要到下一个程序才能看到在 run_code 里加载的工具**；
- 判据：能看到加载器就能加载目录里任何工具（类比 `skill`）。

⇒ 这就是"点名几个 schema 进上下文"的**官方实现**，而且比手写 allow-list 更细：
目录常驻（便宜）、schema 按需（精确）。

### 4.2 PTC 自身的演进（都不解决 schema 记忆问题）

| 版本 | PTC 变更 |
|---|---|
| 0.2.2-rc.1 | 执行器拆成 native/ptc 两个插件、PTC 走 overlay 启用；Node PTC 加 VM Script 模式；控制通道换 birpc（SSH 协议 2→3）；取消改报 `ABORTED` |
| 0.2.2-rc.2 | 运行时限内限制子调用总量，超限终止代码并清空保留状态；Windows 额外目录授权不再扩到 PTC |
| 0.2.3-alpha.1 | Node PTC **默认跨调用保留变量**、支持 `inspect`、超限输出截断；**移除 Python PTC** |
| 0.2.3-alpha.3 | PTC 工具说明明确"直接 inspect 工具结果＝显示该次调用的文本"；会话视图里 PTC 交互优化 |
| 0.2.3-alpha.2/3 | `tool-executor-native/-ptc` → `tool-registry-native/-ptc`（`setRoot()` 按**作用域**选根注册表） |

**关于 4.2 最后一条**：alpha.2/3 起根注册表是**按作用域**选的（`ctx.tools.setRoot(registry)`），
理论上能做到"这个 preset 用 native、那个用 PTC"。但接口是**程序化的 setRoot**，
不是配置项——要落地得自己写插件或改 bundle 行。

## 五、迁移风险：换面 = 系列边界，别在活 home 上直接翻

2026-11-05 已实测过**反方向**的同构事故：老会话（原生 132 工具）在 PTC 面下重开 ⇒
工具历史基线与当前工具面不相交 ⇒ 全部 `defer_loading` ⇒ 官方模型 400、会话永久不可用。
现在架构反过来，但机制对称：**PTC 出生的会话，历史基线就是 `run_code`**，
翻到 native 后新面是 155+ 个工具，交集只剩空。

⇒ 三件事必须一起改，缺一样就是重演：

1. `profiles/web/cordis.patch.yml:3973-3977` 的两行对调；
2. `dsh-old-session-toolface-guard` 的 `residentTool`（当前写死 `run_code`，理由见该段注释）要换成
   native 面里真实存在的一条工具，`cutoff` 要改成本次切换时刻；
3. 先 `./start-web.py --try <新版本>` 起隔离实例验证，别动现役 home。

## 六、已拍板（2026-11-30）

- [x] **先 A**：升级后只开 MCP `toolLoading: on-demand`，**PTC 保留**（改动最小、不碰换面）
- [x] **A 不行再 C**：回 native、不做限制（schema 全量进提示词）
- [x] **两件都等升级**——不在 0.2.2-rc.1 上动手（rc.1 没有 on-demand，且换面风险最高）
- [ ] B（自写 `restrict({allow})` 小插件）**暂不作候选**：要写代码且要同步改守门插件

## 七、★ 黄金空间：目录首行 ≤160 字符

**这是 on-demand 模式下唯一常驻的东西，升级后所有自写 MCP 都要做配套改写。**

机制复述（alpha.1 起，`docs/config-catalog.zh.md` + 设计注释）：

- 目录段 `mcp:<serverName>:tools` 每条 = **工具原始名 + 描述的第一行**，
  按 `catalogDescriptionMaxLength` 截断，**默认 160 字符**；
- 该服务器的工具**不在注册表里**，模型没加载前，它看见的就只有这一行；
- 所以这一行不是"摘要"，是**货架标签**：模型靠它决定要不要花一次调用把它取下来。

### 7.1 写法判据（升级后逐条过）

1. **≤160 字符**（按 `catalogDescriptionMaxLength` 计，**是字符不是 token**；中文一字算一个）。
2. **首行必须自成一句**：不依赖下文展开；现在是"东

—— 用途: …" 这种换行分段的，
   首行往往只是一句口号，截到 160 正好什么也说不出。
3. **首行要带判据或边界**：干什么 + 什么时候别用它（`scan_quote` 那条「★ 什么时候别用它」的做法对，
   但要挪到**首行**）。
4. **同一 server 内首行不许同头**：15 条都以「检索…」开头，目录看起来就是一片空白。
5. 反面样本（现场）：`archive_grep` 的 0 命中提示「先换词族再下结论」写着写着变成
   「0 命中多数是词不同，不是没有」——**在目录里这一行会把人往错方向带**。

### 7.2 配套清单（升级后按此表逐 server 改）

现役 MCP 共 **11 个 server / 71 个工具**（`run_code` 里 `Object.keys(tools)` 实测）。
自写 66 个，第三方 tavily 5 个不用管。

| server | 工具数 | 备注 |
|---|---:|---|
| melquiades | 15 | 最重的一档：draftpad 5 + archive 6 + search_OMNIA / scan_quote / message_context |
| filesystem | 13 | `*_myfilesystem_*` 前缀在目录里会吃掉一大截字符 ⇒ 首行要更省 |
| mcp-entropia | 13 | 纯分布抽样，首行可以模板化（每个只差分布名） |
| mcp-memoria | 7 | |
| mcp_eqsolve | 6 | |
| linkdigest | 5 | |
| pergaminos | 2 | |
| bingcn | 2 | |
| cloakbrowser | 1 | 单工具 server 也要改 |
| mcp-calculator | 1 | |
| mcp_pysyntaxcheck | 1 | |

**预算算术**（给个上限感）：66 条 × 160 字符 ≈ **10,560 字符 ≈ 2.6 k token**。
对照 native 全量 164.9 k 字符 / 41.2 k token、PTC SDK 126.1 k 字符 / 31.5 k token ——
**目录常驻 + schema 按需**才真正把工具面压到 5% 以下。

### 7.3 顺带要一起想的两件事

- **按名字的守卫会失效**：on-demand 工具不进注册表，`restrict()` 过滤不到它们；
  设计注释原话「能看到加载器就能加载目录中的任何工具……用 `tools.guard` 可按名称禁止可加载的工具」。
  ⇒ `dsh-old-session-toolface-guard` 与审批/权限规则要按 `tools.guard` 口径复核一遍。
- **每次加载都会变工具列表**：声明了 `toolUpdate` 的路由能保住旧前缀，其他路由从加载那一步新起一段
  请求序列 ⇒ 缓存会掉一次。**PTC 下更要等下一个程序**才看得见刚加载的工具。

## 八、待办（升级后按序）

1. 升级 → 打开 `toolLoading: on-demand`（先只对 `melquiades` 一个 server 试）
2. 按 §7.1 判据改写该 server 每条工具的描述首行，实测目录段落字符数
3. 量一次：目录 token 数 vs PTC SDK 章节 token 数 vs native 全量（`tools/ptc_sdk_render_probe.ts` 可复用）
4. A 若在真实任务里仍出现 schema 猜测错误 ⇒ 走 C（回 native），此时按 §五 同步改守门插件



## 九、复查命令

```bash
# PTC 相关全部 notes（含中间版本，别只看目标版本）
for t in dsh-v0.2.2-rc.1 dsh-v0.2.2-rc.2 dsh-v0.2.2-rc.3 dsh-v0.2.2-rc.4 dsh-v0.2.2-rc.5 \
         dsh-v0.2.3-alpha.1 dsh-v0.2.3-alpha.2 dsh-v0.2.3-alpha.3; do
  echo "== $t"; gh release view "$t" --repo deepseek-ai/deepseek-harness --json body -q .body \
    | grep -i -E 'PTC|run_code|工具交互|工具扩展|MCP'
done

# on-demand 加载是否已进某个 tag
gh api "repos/deepseek-ai/deepseek-harness/contents/docs/config-catalog.zh.md?ref=<tag>" \
  --jq .content | base64 -d | grep -c toolLoading
```

## 十、2026-12-01 落地记录：根因是 complete:true，白名单插件已上线

### 10.1 根因（源码级）

| 位置 | 内容 |
|---|---|
| `packages/preset/persona/src/index.ts:42-43` | `complete`：「Make the prefix the complete system prompt, **suppressing the suffix and every other section**」 |
| `packages/core/system-prompt/src/index.ts:693` | 装配后 `sections: completeSection === undefined ? transformed.sections : [completeSection]` |
| `packages/core/tools/src/index.ts:332-342` | PTC 的 `tools:ptc-only` / `tools:sdk` 正是经 `setExecutor()` 注册成 section 的 |

⇒ 我们 5 个 preset 全写 `complete: true` ⇒ **SDK 段被整段删掉**，
而 `run_code` 的描述仍在说「按系统提示词中的声明调用工具」——指向一段不存在的文本。

**注意装配顺序**：waterfall 在 complete 替换**之前**跑 ⇒ 任何插件都无法在 complete:true 下把 SDK 找回来，那个开关必须先关。

### 10.2 实测数字

- `tools:sdk` 段（官方 `renderToolsSdk` + 132 个真实 schema）= **108,072 字符 ≈ 27,000 token**
- 其余所有段合计 ≈ **3–4k 字符 ≈ 1k token**（bash 101、read 148、write 121、edit 105、grep 155、glob 93、jobs 401、web_search ~450、web_fetch 187、lsp 325…）
- `DELIVERABLE_FILE_REFERENCES`(1,305) 与 `HARNESS_SOURCE`/`WEB_SURFACE` **我们没装这两个包 ⇒ 不会出现**
- `HARNESS_IDENTITY` 只有一句「You are an AI agent powered by DeepSeek Harness.」（49 字符），**不含任何环境信息**；环境信息在 **context**（WORKING_DIRECTORY / SANDBOX_POLICY / APPROVAL_POLICY），而 context **不受 complete 影响** ⇒ 我们手写的「工作目录 / 沙盒 / 审批」三条与它重复。

### 10.3 已落地：`dsh-prompt-section-allowlist`

- 代码：`profiles/web/packages/dsh-prompt-section-allowlist/`（`lib/index.js` 48 行，`system-prompt/assemble` waterfall）
- 注册：`profiles/web/package.json` 的 deps（`file:packages/…`）+ `dsh.profile.bundles` 末尾；`node_modules` 是指向源码的**符号链接**
- 白名单（默认值写在插件 Config 里，可在 home patch 覆盖）：
  `deployment:persona-prefix`、`tools:ptc-only`、`tools:sdk`、`tool:bash`、`tool:jobs`、`tool:web_search`、`tool:web_fetch`、`tool:subagent`、`tool:workflow`、`plan:policy`、`team:policy` + 前缀 `mcp:` / `mcp-`
- 配套：`profiles/web/cordis.patch.yml` 的 5 处 `complete: true` → `false`（git `7075ada` 留档；语义 diff = 5 条，只有这一个布尔值变）
- **生效条件：重启**（bundle 在启动时装配）。live reload 只会应用 complete:false，插件要到下次启动才挂上 ⇒ **重启前提示词会短暂变长（多 27k token）**。

### 10.4 连带伤害：plan mode 半残

`PLAN_POLICY` 段的文本是我们在 patch 里配的那段（「Make the plan decision-complete…」），被 complete 一并压掉 ⇒
**plan mode 一直只有工具（`exit_plan_mode`）没有政策**。`TEAM_POLICY` 同理。两者都已在白名单里放行。

### 10.5 下一步：MCP 首行与严格参数

实测 64 个 MCP 工具：**5 个首行 >160 字符、9 个首行 <20 字符**。逐工具清单与施工顺序见
`用户笔记/升级/MCP首行与严格化-清单.md`。
