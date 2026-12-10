---
状态: 待触发（票面已排，未动任何东西）
触发窗口: 2026-12-17 前后（上次切正 2026-11-05 + 42 天）
现役: v0.2.2-rc.1 · 候选: 0.2.3 线（**只看 rc，alpha 不升**）
依赖: 各票的「来源」列指向详细文档，本文只排期与判据，不重复论证
---

# 下一次升级：作业票

## 1. 上游什么时候发 rc（2026-11-30 实测）

`gh release list` 全量 → 按线拆开看 alpha→rc 的间隔：

| 线 | 关键日期 | alpha 到来 |
|---|---|---|
| 0.2.1 | alpha.1 `10-03` → **rc.1 `10-17`** → rc.5 `10-30` | alpha.1 到 rc.1 = **14 天** |
| 0.2.2 | alpha.2 `10-28`、alpha.3 `11-03` → **rc.1 `11-04`** → rc.5 `11-18` | alpha.3 到 rc.1 = **1 天** |
| 0.2.3 | alpha.1 `11-22`、alpha.2 `11-22`、alpha.3 `11-28` | **至今 8 天，无 rc** |

`main` 最近一次提交 = `2026-11-28` 的 `0.2.3-alpha.3` 发版合并，**没有 alpha.4 在路上**。

**判断**：0.2.3 这条线在 alpha.2 做了一次大改（工具执行器 → 根注册表），alpha.3 还在补
MCP 连接器 / IM / 语音这些新面 ⇒ **rc.1 早则 12 月上旬，晚则 12 月中**。按 42 天窗口（12-17）
排正好，届时大概率能拿到 `rc.1` 甚至 `rc.2`。

## 2. 触发判据（满足任一即启动）

1. **0.2.3-rc.1 已发布且满 7 天没有 rc.2**（说明线稳了）；
2. 出现对我们直接相关的**安全修复**（MCP / 认证 / 沙盒任一）；
3. 到 **2026-12-17** 仍无 rc：不升，把票面顺延一轮，但 §4 的干跑照跑（见 T8 的理由）。

## 3. 票面总表

| # | 票 | 闸 | 验收判据 | 来源 |
|---|---|---|---|---|
| T1 | 工具面：先 A（MCP 按需加载） | 行为 | 目录段落实测字符数；真实任务 0 次 schema 猜测错误 | `DSH-工具面-放弃PTC与点名schema.md` |
| T2 | 行名迁移：`tool-executor-*` → `tool-registry-*` | **阻塞** | `./start-web.py --status` 起得来，日志无未知插件行 | alpha.2 升级指南 |
| T3 | 连接鉴权接缝 7 条 + Include 5 条 | 行为 | 逐条过，手机改设置仍要 `--trusted-host` | `DSH-0.2.3-alpha.1-连接鉴权接缝-勘察.md` |
| T4 | Cordis / Loader / 配置校验迁移面 | **阻塞** | 19 个 bundle 逐包预判，六条硬命中重核 | `DSH升级-0.2.2-rc.1-调查与方案.md` 当模板 |
| T5 | 自写插件事件面 | 阻塞 | guard 的 `llm/stream` / `agent/pre-step` / `request/header` 仍存在且语义未变 | 本文 §5 |
| T6 | 4 个 UI/源码补丁重放 | 阻塞 | 每个 `manifest.toml` 的 `applied_marker` 核对 + 重放 | `补丁/*` |
| T7 | 皮肤锚点 + composer 座位回归 | 外观 | 对照表运行时复核；折叠「工作记录」不跑偏 | `皮肤/DSH皮肤锚点对照表.md` |
| T8 | 搜索计费口径**反转** | 文档 | 「不按次收费」是否落我们这条路由；成本闸门文档改写 | `部署/搜索成本闸门-禁原生搜索.md` |
| T9 | opencode-go 单请求 30 张图 | 配置 | `maxRequestImages: 30` 键仍在、语义未变 | `部署/2026-11-20-...` |
| T10 | 提示词段与 PTC SDK | 行为 | 段名未改名、SDK 段确实在、MCP 首行 ≤160 | 本票 §T10 |
| T11 | **自写源码包 `dsh-tool-session-info` 重放** | **阻塞** | `session_info()` 能返回 session id + log_glob；`node_modules/@deepseek-ai/dsh-tool-session-info` 软链在；五个 preset 各有 `tool-session-info` 条目 | `升级/MCP首行与严格化-清单.md` §8 |
| T12 | `session_event_search` 索引处置（`openAt` 实验） | 行为 | 在 **dry-run profile**（独立 cache 前缀，不碰现役）里挂 `openAt: never`：能建会话、`session/cancel` 正常、工具明确报 `SESSION_QUERY_SEARCH_DISABLED`；通过再决定是否搬现役。不许在现役热重载上试 | `升级/MCP首行与严格化-清单.md` §8.5 |
| T13 | Cordis 三处行为变更（`ctx.emit` 全量监听+AggregateError / 服务访问错误生成方式 / **HMR 只读已求值模块**） | **阻塞** | allowlist 与 session-info 两个自写插件逐条过；改插件代码必须重启才生效 | alpha.4 changelog |
| T14 | Slot Factory 与 React 注入方式变更 | 阻塞 | 4 个 UI 补丁（T6）+ 皮肤锚点（T7）重放策略重估 | alpha.4 changelog |
| T15 | **累积 ChangeLog 汇总**（当前 `v0.2.2-rc.1` → 目标版本） | 前置 | 一份文档收齐所有中间版本的「新增/调整/修复」，标出命中我们已知问题的条目 | alpha.3/alpha.4 changelog 已各有一条命中 |
| T16 | **Markdown 语义纪律**：行内 code ≠ 高亮 / ≠ 引用 | 行为 | 新 persona 段落地后，抽查 3 篇产出物：引用用 `>`、强调用 `**`/`==`、行内 code 只出现在代码与标识符 | 本票 §10 |

## 4. 逐票细则

### T1 工具面（本轮的动议，详见专文）

- **A 路线**（默认）：升级后对 `melquiades` 单开 `toolLoading: on-demand`，目录每条 = **描述首行 ≤160 字符**；
  自写 MCP 共 **66 个工具**要做首行改写（清单见专文 §7.2），预算 ≈ 10.5 k 字符 / 2.6 k token。
- **A 不行的判据**：切换后真实任务里仍出现「参数名/返回形状」类猜测错误 ⇒ 转 **C**（回 native 全量）。
- 走 C 时**必须同步**：守门插件 `residentTool`（当前 `run_code`）+ `cutoff` → 切换时刻；顺序见专文 §五。
- ⚠️ on-demand 的工具不进注册表 ⇒ `restrict()` 过滤不到；要按名禁就用 `tools.guard`（专文 §7.3）。

### T2 行名迁移（最容易踩死的一张）

0.2.3-alpha.2 起：`@deepseek-ai/dsh-tool-executor-native` / `-ptc` → `@deepseek-ai/dsh-tool-registry-native` / `-ptc`，
Loader 行名 `tool-executor-*` → `tool-registry-*`，**配置字段不变**。
我们在 `profiles/web/cordis.patch.yml:3973-3977` 点名了这两行（对调 disabled）——
**不改行名 = 那两行指向不存在的插件**。A 路线保留 PTC ⇒ 改完应为
`tool-registry-native: disabled true` / `tool-registry-ptc: disabled false`（与现状同义）。

### T3 连接鉴权

照抄勘察稿 §6 的 7 条 + §8.4 的 5 条。重点仍是**栅栏位次**（`isTrustedRequest()` 是否挪到 provider 之后）。

### T4 Cordis 迁移面

按 `DSH升级-0.2.2-rc.1-调查与方案.md` 的六条硬命中当模板重核。已知 0.2.3 配套：
`@deepseek-ai/cordis` 4.0.0-rc.12、`cordis-plugin-loader` 1.1.0、`include` 1.2.0-alpha.1（本机 profile 无 `include:` 行）。

### T5 自写插件事件面（`profiles/web/packages/`）

| 插件 | 依赖的事件/接口 | 要核什么 |
|---|---|---|
| `dsh-old-session-toolface-guard` | `llm/stream`、`agent/pre-step`、`request/header` | 事件名与载荷形状；`llm/stream` 的 options 是否仍 `Object.freeze`；`request/header` 是否仍允许 `{reason:'series'}` |
| `dsh-suigintou-ui-patches` | UI slot / 组件 | alpha.2 动了 client 包动态插件与 React 19 runtime ⇒ 重放前先读 `docs/upgrade-guide/v0.2.3-alpha.2/*` |

> 已核（2026-11-30）：guard 的实际代码**没有**用 `ctx.tools.schemas()/resolve()/setExecutor()`
> （那些只出现在 README 的「试过且有害」记录里）⇒ 不必按工具 API 迁移，但事件面要重核。

### T6 补丁重放

`补丁/` 现有 4 个：空回复兜底 / defer全延期兜底 / Markdown渲染 / 历史。
流程照旧：`guard_ui_patches` 会自动核对上游结构 → 重放 → 漂移就大声报；升级后人工过一遍输出。

### T7 皮肤与 UI

- `皮肤/DSH皮肤锚点对照表.md` 的「运行时复核」段（升级后 F12 对数字）；
- `前端/2026-11-11-composer座位跑偏-折叠工作记录.md` —— 那份要的**回归测试**就是给 42 天一轮用的，
  升级后跑一遍，红/绿即刻可知。

### T8 搜索计费口径可能整个反转

**0.2.2-rc.5 原文**：「DeepSeek 模型使用 DeepSeek 服务端搜索，**搜索不按次收费**；其他模型默认使用 DeepSeek Search API。」

我们的 `搜索成本闸门` 是围绕「5 元/千次成功请求」写的（`searchMaxQueries: 3` 就是省钱阀门）。
若升级后确实免计费 ⇒ **该文档的纪律要重写**（不是删掉：第三方模型仍走计费 API）。
判据：升级后用 `tools/check-search-billing.py` 干跑 + 真打几次看余额是否变动。

### T9 opencode-go 图片上限

`maxRequestImages: 30` 是我们在 provider 级设的；alpha.1 复核过「修的不是张数」，升级到 0.2.3 后再核一次
该键是否仍在、默认值是否变化。

### T10 提示词段与 PTC SDK（**每次升级必校**，2026-12-01 新增）

背景：`persona.complete: true` 会把**所有** system-prompt section 压成一段，连带压掉 PTC 的 `tools:sdk`
（模型因此看不见任何工具参数，实测已造成「KB 里没有某库」的假否定）。已用 `dsh-prompt-section-allowlist` 收口。

升级后按顺序校：

1. **段总数与白名单**：`dsh-prompt-section-allowlist` 的 `keep` 名单里，名字升级后是否还叫这些
   （`tools:ptc-only` / `tools:sdk` / `tool:bash` / `plan:policy` / `team:policy` …）——上游改过 section 名就会**静默失效**。
2. **SDK 段确实在**：随便开一轮，量 `system/message` 的字符数（现在约 14.8k，带 SDK 应 >100k）；或直接 `renderToolsSdk` 复算。
3. **无重名段冲突**：`completeSection` 只能有一个，多个会抛 `multiple complete prompt sections are active`。
4. **MCP 首行**：`用户笔记/升级/MCP首行与严格化-清单.md` §4 三条。
5. **alpha.2+ 注意**：`tool-executor-*` → `tool-registry-*`（T2），PTC 段由 `PtcToolRegistry` 提供，
   名字可能随 `guidance` 机制变化——升级指南的 `tool-registry-roots` 篇要一起读。

## 5. 干跑顺序（不碰现役 home）

```bash
./start-web.py --try v0.2.3-rc.1      # 起隔离实例；端口自动避让
# 进去先看：工具面数量、request/header 字符数、启动日志里未知插件行
```

顺序：**T2 → T5 → T6 → T4 → T3 → T1 → T8/T9 → T7**（先让实例起得来，再看行为，最后看外观）。

## 6. 未定项

- 0.2.3 正式版（非 pre-release）尚未出现；若 rc.1 之后 rc.2/rc.3 连着来，等哪一版？
  **建议**：与 0.2.2 那次同口径——`rc.1` 起试跑，**转正取最后那个 rc**。
- 会不会顺手把 PTC 彻底关掉（专文 C 路线）取决于 T1 的实测结果，票面里不预设。

## 7. alpha.4 增补（2026-12-01，据 v0.2.3-alpha.4 changelog）

### 7.1 新增票

**T13 · Cordis 三处行为变更**

| 变更 | 为什么要验 |
|---|---|
| `ctx.emit()` 改为**执行全部监听器**，同步错误聚合成 `AggregateError` 抛出；已移除的监听器不再参与 | 自写插件的错误处理方式可能失效（原来第一个错误就中断，现在会跑完全部再抛） |
| Cordis **服务访问错误**生成方式变更 | 「操作错误栈的插件需按升级指南适配」 |
| **HMR 仅从已求值模块读取插件** | 直接推翻“改插件代码热加载生效”的假设 ⇒ **改完必须重启**（今天已被 ESM 缓存咬过一次） |

验收：`dsh-prompt-section-allowlist`（用 `ctx.on('system-prompt/assemble')` waterfall）与 `dsh-tool-session-info`（用 `ctx.tools.register` + `ctx.systemPrompt.variable`）都能正常加载；改一行代码后确认**必须重启**才生效（并把这个事实写进清单 §8）。

**T14 · Slot Factory 与 React 注入方式**

- 「新增可复用的 `directory.browser` 等 Slot Factory，自定义组合需按升级指南适配」
- 「调整 React 模块加载方式，支持开发者替换注入实现」

⇒ 4 个 UI/源码补丁（T6）的**注入座位**与皮肤（T7）的**锚点**都可能变。逐条对 `manifest.toml` 的 `applied_marker` 复核 + 重放。

### 7.2 T11 验收加两条

1. **HMR 新规则**：插件改代码后必须重启才生效 —— 验收里写死这个预期，别再指望热加载。
2. **`dsh-session` 拆分**（SessionStore / SessionData，`Session.create` 等弃用）之后，`exec.agent.id` 语义不变（我们的 `session_info()` 依赖它）。

### 7.3 升级时可用的辅助：`dsh-upgrade-plugin` 技能

alpha.4 新增，专门「引导修复升级后因兼容性要求无法加载的已安装插件」。
**加入升级检查单**：T4（配置校验迁移面）之后、T5（自写插件事件面）之前跑一次，让它先把加载失败的插件点出来，再人工逐个处置。

### 7.4 实测项：会话日志上报的域名闸（**不是代理问题**）

alpha.4：「会话日志不再随模型请求发往未经明确允许的第三方网关；**默认仅允许发往 DeepSeek 域名**」。

**口径订正（2026-12-01 用户指出）**：`api.deepseek.com` 是**国内站，我们直连**，只有强制 HTTP/1.1 这一项改造；
宿主进程环境里实测**没有任何 proxy 变量**（`http_proxy`/`https_proxy`/`all_proxy` 全空）。
所以这条**不是**“代理会不会拦日志”，而是：**确认链路上没有第三方网关**（我们有没有配过自定义 baseURL / 中转）。

验收：`grep` 我们的 LLM 路由配置，确认 `baseURL` 指向 `api.deepseek.com`（或明确接受“日志不发”的后果）；再跑一轮对话确认上报正常。

## 8. alpha.3 增补（2026-12-01，据 v0.2.3-alpha.3 changelog）

### 8.1 五条里三条直接踩在我们头上

| alpha.3 变更 | 命中我们的什么 |
|---|---|
| **「原工具执行器改为可组合的 Native/PTC 注册表，自定义插件和配置需按新接口迁移」** | 这是 **T2**（`tool-executor-*` → `tool-registry-*`）的实体。它比改名大得多：工具面被重构成**可组合注册表**。⚠️ 我们的 `dsh-tool-session-info` 用的是 `ctx.tools.register(defineTool(...))` —— **这个接口可能一并变了**，T11/T13 必须验 |
| **「调整 PTC 工具说明，明确直接 inspect 工具结果会显示该次调用返回的文本」** | PTC 下我们看结果的方式。今天做的「用法卡」正是靠结果文本传达的，这条确认了那条通道 |
| **「调整可选的 SQLite 会话存储，支持 SQL 事件查询、调用统计和**闲置会话归档**」** | 直接打到 **T12**。今天诊断出 `session_event_search` 必超时的根因是「首次搜索要重建整库、超 30s 被掐断」。上游这里加了**闲置会话归档**——很可能正是为了解决同类问题。T12 的做法要重估：也许升级后根本不用 `openAt: never` |
| 「调整文件系统 API，新增 `writeBytes`，支持在本地/沙箱/SSH 环境原样写字节」 | 我们的 `write_myfilesystem_text_file` 是自己写的 MCP，不受影响；但如果将来改用 DSH 的 fs API 写字节，有这个 |
| **「修复 pi-ai 将无效工具参数误判为不可重试错误」** | 与 alpha.4 那条「DeepSeek Messages 收到无效工具参数改为重试」同一条线。**两版连续修**说明这是上游正在收紧的痛点 |

### 8.2 新票 T15：累积 ChangeLog 汇总（升级前置作业）

**为什么**：alpha.3/alpha.4 两条 changelog 里就已经各有一条**直接命中我们已知故障**的修复（工具参数重试、SQLite 闲置归档）。
逐个版本读会漏；一次性把 `v0.2.2-rc.1 → 目标版本` 的所有中间版本拉平，才看得出**哪些问题上游已经替我们解决了**、**哪些还得自己扛**。

**做法**（升级前有空就做，不占升级窗口）：

```bash
# 1) 列出版本区间内的所有 release（按发布时间升序）
gh release list -R deepseek-ai/deepseek-harness --limit 200
# 2) 逐条取正文（tag 形如 dsh-v0.2.3-alpha.4）
gh release view dsh-v0.2.3-alpha.4 -R deepseek-ai/deepseek-harness
# 3) 拼成一份「累积 changelog」文档，按 新增功能 / 体验优化 / 问题修复 / 其他变更 四类归并
```

**注意**：`gh` 在沙盒里常因 `HOME` 缺失报未登录 ⇒ 由用户在本机执行，或改用 `curl --http1.1` 打 GitHub API（需代理）。

**产出判据**（做到什么算完）：

1. 每个中间版本都有一节，不合并、不省略；
2. 每条变更标注**是否命中我们的已知问题**（T1–T14 / 清单里的坑），命中的写清对应票号；
3. 单列一节 **「上游替我们修掉的」** —— 这些票可以降级或作废；
4. 单列一节 **「会打断我们的」** —— 阻塞级，进升级当天的执行顺序。

### 8.3 两条处置（2026-12-06 用户裁定）

**① T12：到时候研究新版代码，不预设结论。**

alpha.3「SQLite 会话存储支持 SQL 事件查询、调用统计和闲置会话归档」很可能是 `session_event_search` 必超时的解药，
但**不要据此预设**「配上 SQLite 就行」。升级前先读新版 `@deepseek-ai/dsh-session-query-sqlite` 的源码，确认：

1. 索引重建是否仍在**首次搜索的同步路径**上（还是改成了后台 / 增量）；
2. 「闲置会话归档」是否真的把归档会话排除出重建集合；
3. `openAt` 三档语义有没有变。

读完再决定 T12 是「配 SQLite 后端」还是「`openAt: never`」还是「维持现状」。

**② Python PTC：现役里不可达，升级时只需确认迁移无残留。**

见 §8.4 的代码勘察结论。

### 8.4 代码勘察：PTC runtime 是谁在干什么（v0.2.2-rc.1 源码）

| 角色 | 包 | 干什么 |
|---|---|---|
| 抽象层（seam） | `packages/ptc-runtime/ptc-runtime` | 定义 `PtcRuntime`：`run(request)` + `language: PtcSdkLanguage` |
| **现役实现** | `ptc-runtime-node`（`@deepseek-ai/dsh-ptc-runtime-node`） | TypeScript 运行时。**由 `packages/bundle/base/cordis.patch.yml:398` 挂载** ⇒ 所有 profile 继承，我们的 `run_code` 就是它 |
| 实验实现 | `packages/experimental/ptc-runtime-python` | CPython 3.10+ 子进程；`py/bootstrap.py` 2599 行 + `protocol.py` 139 行。README 明写「**没有已发布 profile 启用这个实验性 runtime**」 |
| 消费者 | `packages/core/tool-executor-ptc` | 挂 `run_code`；`inject = [tools, systemPrompt, ptcRuntime]`；`requirePtcRuntime()` 读当前 runtime，按 `language` 选 flavor（`runCodeFlavor` 的 typescript / python 两个分支），**不支持的语言直接拒** |
| workflow 集成 | `packages/workflow/workflow-ptc` | 让 `workflow` 脚本里能用 PTC。**我们 patch 里挂了 5 份**（每个 preset 一份） |

**我们部署的实测**：

- `cordis.patch.yml` 里 `ptc-runtime-python` 命中 **0**；
- 唯一的 `ptc` 相关条目是 `workflow-ptc` ×5；
- 我看到的 `run_code` 描述正是 `Execute a TypeScript program against the available tools` ⇒ **typescript flavor**。

⇒ **alpha.1「移除 Python PTC」对现役无影响**：python 分支在我们这里本来就不可达（没挂 python runtime，`requirePtcRuntime` 只会拿到 node 那份）。

升级时要做的只有两件小事：

1. `PtcSdkLanguage` 类型会缩成只剩 typescript，若**以后**写过 `language: python` 的调用或脚本要清理（目前没有）；
2. 确认新版 `bundle/base` 仍挂 `ptc-runtime-node`（而不是改名 / 换包）。

#### 为什么移除 Python PTC（官方未写理由，以下是从代码约束推的）

changelog 原文只有一句：「调整 PTC 运行与结果展示：Node PTC 默认在调用间保留变量，支持重复声明、用 `inspect` 展示文本、图片和工具结果，并截断超限输出；**移除 Python PTC 支持**。」——**没有给原因**。

但 `ptc-runtime-python` 自己的 README「已知限制」列出了四条**结构性**代价，足够解释：

| 限制（README 原文要点） | 含义 |
|---|---|
| 「**已发布 profile 均不挂载本提供方**」 | 零真实用户 |
| 「**运行之间不保留状态**——每次请求都在全新子进程中执行；持久 REPL 风格内核…保持延期」 | 而 alpha.1 让 **Node 版默认跨调用保留变量** ⇒ Node 反超，Python 成了功能更弱的那个 |
| 「**工作流执行需要 Node**——使用本 Python 提供方的组合**禁用 `workflow-ptc`、`tool-workflow` 和 `tool-ralph`**；工作流提供方在加载时拒绝不兼容的运行时」 | 用它就没有 workflow / ralph |
| 「**执行限于本地 Unix 宿主**——POSIX 资源限制与进程组信号；不支持 Windows 或远程执行提供方」 | 与 alpha.4 的 Environment（远端 SSH 执行）方向相反 |

⇒ 三条叠加：**功能被反超 + 与一等公民功能互斥 + 平台受限**，而维护面是 2738 行 Python + 一套 fd-3 帧协议 + 跨语言镜像 e2e。删掉是合理的。

## 9. 记入一行：locale / HOME 事故的教训（待写进 System Prompt）

**来源**：`session-28ca3270-d116-47c0-9060-1ec4a688e84d` 中的MariaDB客户端事故。
**结论**：沙盒**不传递宿主环境变量**（`LANG` / `HOME` 为空，POSIX locale），依赖 locale 与 `HOME` 的 CLI 会静默改变行为或直接报错。

### 9.1 实测：按沙盒档位**白名单透传**，`HOME`/`USER` 任何档位都不传

2026-12-06 在本会话（`danger-full-access`）实测，宿主进程与沙盒 bash 对照：

| 变量 | 宿主进程 | 沙盒 bash | 结论 |
|---|---|---|---|
| `HOME` | `~` | **空** | 被沙盒剥掉，**即使最高档位也不传** |
| `USER` | `<user>` | **空** | 同上 |
| `LANG` | `zh_CN.UTF-8` | `zh_CN.UTF-8` | 高档位传 |
| `LANGUAGE` | `zh_CN:en_GB:en` | 同上 | 高档位传 |
| `LC_ALL` | 未设置 | 未设置 | 符合「不要用它」 |

**口径**（用户 2026-12-06 指出 + 隔壁会话刚测过 MariaDB 客户端行为）：

> 沙盒**按权限档位白名单透传**环境变量 —— 档位往高了开（`danger-full-access`）会传 `LANG` 一类；
> 往低了开（`read-only` / `workspace-write`）**不传**。而 `HOME` / `USER` 在本部署**任何档位都不传**。

当场复现的受害者：`fc-list` ⇒ `Fontconfig error: No writable cache directories`（因为 `HOME` 空）。

⇒ 所以准确表述**不是**「变量为空」，而是「**是否可见取决于档位，且 `HOME` 永远没有**」。

### 9.1b 要加进 System Prompt 的段落（校正版，待贴）

**插入位置**：「运行环境」段之后、「沙盒草稿区」之前。

```
沙盒**按权限档位白名单透传**环境变量：档位低（read-only / workspace-write）连 `LANG` 都不可见，档位高（danger-full-access）才传；但 `HOME` 与 `USER` **任何档位都不传**。**不要假设环境已就位——拿不准就先 `env | grep -E '^(HOME|LANG|USER)='` 自查。**

后果：fontconfig 报 “No writable cache directories”、ssh / gh CLI 找不到凭据、依赖 locale 的 CLI 可能退到 latin1（如 mysql 客户端）。这些都不是“命令坏了”，是环境没到位。

凡依赖 `HOME` 或 locale 的命令，**调用前显式补齐，不要依赖继承**：
- 需要默认配置：`HOME=~` + `source ~/.bashrc`（**写绝对路径，不要写 `~`**：`HOME` 空时 `$HOME` 是空串，而 `~` 走 passwd 查表，两者会分叉）
- 跑 bash 建议带 `-l`（login shell）：`bash -l -c "…"`，先读 /etc/profile 拿到正确环境；注意 `-l` **补不回 `HOME`**，要它就得显式赋值
- 字符集显式给（如 `--default-character-set=utf8mb4`）；Python 3.7+ 自带 UTF-8 mode，不受影响
- 区域与编码的**默认值**（用户显式指定时以用户为准）：区域 `LANG=zh_CN.UTF-8`；数据库按本机 **MariaDB 12.3.2** 口径，字符集习惯 `utf8mb4` + `utf8mb4_uca1400_ai_ci`
- 用户确实有大量**冷门 Unicode 材料**要处理，**按数据库级的严格度对待（不是「能显示就行」）**，三个口径别混：**字素簇**（人眼一个字，可能由多个码点组成）/ **码点**（code point）/ **码元**（UTF-16 的 16 位单元，代理对由此而来；UTF-8 下即字节）。常见坑：NFC 与 NFD 归一化后长度变化、ZWJ 组合表情、变体选择符 VS16、按码元数硬切会切坏字素簇。**无特殊指定的字符一律按 NFC 处理并输出**

**不要用 `LC_ALL` 去“统一”区域**：它会覆盖 `LANG` 与**所有** `LC_*`（`LC_ALL=C` 还会覆盖 `LANGUAGE`），只在排障时临时用，不进配置文件。要固定区域就设 `LANG`。

**避雷 `en_US`**：它会连带把度量衡与纸张带成英美制（inch / °F / Letter 纸）。需要英文环境用 **`en_GB`** 或 **`en_SG`**——直接给公制与 A4。
```

### 9.1c 两个雷点的实测依据（2026-12-06）

**① `~` 是雷：`$HOME` 与 `~` 会分叉**

```
$ bash -c 'echo "HOME=[$HOME]"; echo "~ 展开=[$(echo ~)]"'
HOME=[]
~ 展开=[~]
```

- `$HOME` 是**空**，`~` 却能展开 —— 因为 bash 在 `HOME` 未设时回退查 **passwd**。
- 于是在这里 `~/.bashrc` 能读，但 `$HOME/.bashrc` 会变成 `/.bashrc`；换台机器（或 uid 不同）`~` 也可能落到别处。
- ⇒ **一律写绝对路径**，别赌展开规则。

**② `bash -l` 并不会把 `HOME` 带回来（但值得加）**

```
$ bash -l -c 'echo "HOME=[$HOME]"; echo "LANG=[$LANG]"'
HOME=[]
LANG=[zh_CN.UTF-8]
```

- `HOME` 仍然空 —— 沙盒在**进程启动前**就把它剥掉了，login shell 补不回来；
- 但 `-l` 会先读 `/etc/profile`，PATH 与其他 profile 级设置更接近正常 shell，**所以该加还是加**；需要 `HOME` 就显式赋值。

### 9.2 强烈不推荐操作 `LC_ALL`

引用 Arch Linux Wiki（中文）：

> `LC_ALL`：测试和排除问题
>
> 这个变量的值会覆盖掉 `LANG` 和所有 `LC_*` 变量的值，无论它们是否设置。如果 `LC_ALL` 设置为 `C`，此变量将覆盖 `LANGUAGE`。
>
> 只有 `LC_ALL` 不能出现在 `locale.conf` 文件中：它只能为了测试和排除问题而设置，例如在 `/etc/profile` 中。
>
> 注意：`LC_ALL=C.UTF-8` 与 `LC_ALL=C` 不同，不会覆盖 `LANGUAGE`。请参考 glibc bug 16621 和 gettext bug 62815。

⇒ 落地口径：**用 `LANG` 而不是 `LC_ALL`**。`LC_ALL` 只在排障时临时指定，且不进配置文件。

### 9.3 尽一切可能避雷 `en_US`

`en_US` 会连带把**度量衡与纸张**带成英美制：引制单位（inch / mile / °F）、Letter 纸而非 A4。

| 需要英文环境时 | 用 |
|---|---|
| 一般英文 | **`en_GB`** 或 **`en_SG`** |
| 理由 | 这两个区域直接给**公制 + A4**，不会在排版、单位换算上埋雷 |

### 9.4 升级当天的验收

1. 新 prompt 段落确实进了系统提示（`session_info()` 那个会话里能看到「沙盒不传递宿主环境变量」这段）；
2. 实测三条：`mysql --help` 不因 locale 退 latin1 / `fc-list >/dev/null` 不报无 HOME / `gh auth status` 在给出 `HOME` 后正常；
3. ✅ **已扫（2026-12-06）**：启动器配置和日志 / tools / patches / `<挂载d>:/DataServices/MCP` / `~/.bashrc` / `/etc/profile*` / `/etc/locale.conf` —— **`LC_ALL` 零命中**，只有本工单自己的文字提到它。

### 9.1d 这段为什么这么写（审校记录）

原稿：「如果上游未传递/需要参考，用户的习惯区域设置是LANG=zh_CN.UTF-8 以MariaDB12.3.2口径书写的字符集习惯是 utf8mb4+utf8mb4_uca1400_ai_ci，供灵活推断和参考；用户真的存在处理大量Unicode冷门材料需求，请特别注意字素簇、码点、码元等Unicode特殊口径」

**意思没问题，但有四处要修**：

| # | 问题 | 处置 |
|---|---|---|
| 1 | **两句黏在一起**（「…是 LANG=zh_CN.UTF-8 以 MariaDB 12.3.2 口径…」），模型会把区域设置和字符集读成一句 | 拆成两条 bullet |
| 2 | 「供灵活推断和参考」没写边界 —— 用户显式指定时该听谁的 | 明确写「这是**默认值**，用户显式指定时以用户为准」 |
| 3 | 「字素簇、码点、码元」只列名词，帮助有限 | 每个给一句定义 + 四个具体坑（NFC/NFD、ZWJ、VS16、硬切） |
| 4 | ~~版本号无法验证~~ → **已从 Windows 侧验证**：`<E盘>:\DataServices\MariaDB\DESKTOP-8L94E2B.err` 首行 `Starting MariaDB **12.3.2**-MariaDB source revision 9f98f82b…`；`my.ini` 里 `character-set-server = utf8mb4` + `collation-server = utf8mb4_uca1400_ai_ci` | **版本与排序规则全部属实**，段落按原样落地。`utf8mb4_uca1400_ai_ci` 是 MariaDB 11.4+ 的 UCA 14.0.0 排序规则，12.3.2 完全成立 |

⇒ 落地版本见 §9.1b 那两条 bullet。

**为什么钉 NFC（而不是 NFD / NFKC）**：

| 形式 | 含义 | 为什么不用 |
|---|---|---|
| **NFC**（选它） | 规范合成：`e` + `◌́` → `é` | Web、数据库、绝大多数比较与索引的默认口径 |
| NFD | 规范分解 | macOS 文件系统（HFS+）遗留口径；与 NFC 比对会**判不相等** |
| NFKC / NFKD | 兼容分解后再合成，会把 `①`→`1`、全角→半角、`ﬁ`→`fi` | **丢信息**，不能做默认 |

⇒ 默认 NFC、特例另说；比较前先归一化，别再拿"看起来一样"当相等。

## 10. Markdown 语义纪律（T16 草案，2026-12-06）

**起因**：自己写笔记时习惯「拿行内 code 当高亮涂色」，结果一段希腊文（`ὅτι οὐ τὰ πάντα ἐγένετο`）落进等宽字体，
调号与粗气符掉 fallback，字形和正文不一致。**这不是排版小事，是语义用错**。

### 10.1 查到的口径

| 来源 | 说法 |
|---|---|
| **CommonMark 0.31.2**（权威） | 行内 code 由等长反引号界定，内容按**纯文本**处理（换行折成空格、首尾各去一个空格）——它是「字面文本」的容器 |
| 同上 | 块引用由 `>` 标记，可嵌套、可懒续行；规范里它就是**引用他人文字**的结构 |
| 同上 | **没有**高亮语法。`==x==` 是扩展（Pandoc 的 `mark`、Typora、Obsidian、Marktext 支持），渲染为 `<mark>`；GitHub 不认，会当普通文字 |
| 通行实践 | 多行引用 → `>`；出处写成单独一行 `> — 作者《作品》章节`；结构化出处用脚注 `[^1]` |

### 10.2 为什么「拿 code 当高亮」是反模式（三条理由，按严重度排）

1. **语义错**：code span 的契约是「这段是字面量，不要按 markdown 解释、不要自动换行断词、复制时原样」。
   塞一句希腊教义进去，等于告诉渲染器与下游工具“这是代码”——语法高亮、拼写检查、复制粘贴（会带上反引号）全被带偏。
2. **字体错**：code 走等宽栈，**等宽的字符覆盖范围天生比正文窄**。希腊多调、冷门拉丁、少数民族文字常常没有 ⇒ 掉 fallback，
   同一段文字里出现两种字形（本次实测即为如此）。
3. **可移植性错**：别人 clone 到 GitHub / VS Code 后，它仍是 code；想让“高亮”跨渲染器一致，只有 `<mark>` 可靠。

### 10.3 建议写进 System Prompt 的段落（草案）

```
Markdown 的每种行内标记都有**语义**，不要拿它当纯视觉手段：

- 引用他人原话：多行用 `>` 块引用；出处单独一行，写成 `> — 作者《作品》章节`；短引用直接用「」/“”。**不要用行内 code**
- 强调：`**粗体**`（中文习惯下会走黑体）；高亮：`==文字==`（Typora/Obsidian/Pandoc 支持，GitHub 不认）或 `<mark>`
- 行内 code 只用于：代码、标识符、命令、路径、文件名、字面量。**不要拿来涂色或当引用**
- 需要引用块内仍保留正文字体时，注意 code span 会强制等宽字体 —— 等宽字体的字符覆盖范围天生窄于正文
```

### 10.4 验收

抽查 3 篇产出物（笔记 / 报告 / 对话回复）：

1. 引用是否用 `>` 或有引号，且带出处；
2. `==高亮==` 与 `**粗体**` 是否各司其职；
3. 行内 code 是否只出现在代码、标识符、命令、路径、文件名、字面量上 —— **出现“给中文句子涂色”即不合格**。

