---
状态: 切正中（12-16：试跑通过、改动完成，待用户终端执行 cutover；见 §17/§18）
触发窗口: **2026-12-16（周三，原神 7.3）** —— §12 定的日子（原写 12-17 前后，是「上次切正 + 42 天」的旧口径；§12 改成跟原神卡池后即为 12-16）
现役: v0.2.2-rc.1 · 候选: **v0.3.0-rc.2**（2026-12-14 发布；12-16 早上以当时最新 rc 为准，**只看 rc，alpha 不升**）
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
| T17 | **表格补丁先禁用，看上游默认行为** | 行为 | 把 `TABLE_PATCH` 置 `false`，在一屏宽表上比对：上游「先换行、仍放不下则表内横向滚动」是否满意；满意就永久删掉该段，不满意再调 `TYPE_TABLE_CHARS` | 本票 §11 |
| T18 | **Computer Use 研究与启用评估** | 研究 | 两个驱动 README 的已知限制读完；确认**跑在 Windows 侧还是 WSL 侧**、能否摸到 Windows 窗口；`ctx.cuaAccess` 权限粒度；UI 开关能开起来 | 本票 §13 |
| T19 | **自造假 `session-query-sqlite`（MariaDB 后端）可行性** | 研究 | 先查 `searchSessions`/`searchEvents` 契约与 workspace 授权边界，再决定是否动工；见 §19 | 本票 §19 |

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

## 9. 记入一行：locale / HOME 事故的教训（2026-12-16 已写进 System Prompt）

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

### 9.1b 要加进 System Prompt 的段落（校正版；2026-12-16 已贴入新 home 5 个 persona）

**插入位置**：「运行环境」/「时间读数」之后、「工具与身份」之前（原定「沙盒草稿区」之前，实际落在其前的工具段前）。

> **2026-12-16 落地更新**：用户已把沙盒环境修复写进 `~/.bashrc`（HOME/USER 补全）；按用户要求，段落**首句**先加：「当前已通过 `bash -lc` 勉强绕过该问题（指在 `~/.bashrc` 文件里下了用户信息补全），请所有命令经过 `bash -lc` 执行」。落地文本已同步这层现状（5 个 persona 各一份）。
>
> **2026-12-16 二次校订（用户指出）**：起效的是 login shell 的 **`-l`**（读 /etc/profile 与 `~/.bashrc`），`-c` 用不用看情况（简单单行可以 `bash -l -c '…'`）；**单行 bash 是转义重灾区**，复杂/多行逻辑改为写临时 sh 文件（`/tmp/.dsh-tmp/xxx.sh`）再 `bash -l /tmp/.dsh-tmp/xxx.sh`。同步精简了 HOME/区域/Unicode 条目（`LANG=zh_CN.UTF-8`、禁 `LC_ALL`、避 `en_US`、MariaDB utf8mb4/uca1400、字素簇/码点/码元）；已更新 5 个 persona。
>
> **2026-12-16 三次校订**：再补一句「临时 sh 也不要过于复杂——一旦超出简单环境配置等任务，直接转进 Python（bash 的怪癖众所周知）」；5 个 persona 同步。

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

## 11. 表格补丁总开关（T17，2026-12-11 用户裁定）

**背景**：v0.3.0-alpha.1「修复回复中的多列表格超出正文宽度的问题：**优先在正文内换行，仍放不下时在表格内横向滚动**」。
我们 12-06 刚把 `TYPE_TABLE_CHARS` 设成 `0`（填满），两者可能叠加或互相抵消。

**裁定**：

> 升级后**先把表格相关补丁整个禁用**，直接看表格默认行为是否满意。
> 满意 ⇒ 永久删掉这段补丁（少一处维护面）；不满意 ⇒ 再打开开关按需调 `TYPE_TABLE_CHARS`。

**已做的准备**：`client.js` 里加了总开关，不必删代码就能关：

```js
// ★ 表格补丁总开关（2026-12-11）：false ⇒ 完全不发下面那条表格规则，表格回到上游默认行为。
var TABLE_PATCH = true;
```

关的时候整段 CSS 都不发出（连选择器一起），不是只把 `max-width` 改成 `none` —— 因为
`margin-left/right: auto !important` 也会改变上游的对齐行为。

**验收**：

1. `TABLE_PATCH = false` → 硬刷新 → 造一张 8 列宽表；
2. 观察：是否在正文宽度内换行、仍放不下时是否出现**表内**横向滚动（不是整页滚动）；
3. 与 `TABLE_PATCH = true` 的表现对比截图，定夺删还是留。

## 12. 升级节奏：跟随原神卡池（2026-12-12 用户裁定）

**规则**：

> 升级工作按 **原神大版本（42 天一轮）** 排期 —— 在**每个大版本更新那个周三**，
> 截取**当时最新的 rc 版本**作为升级目标。
> **除非有极为值得升级的版本，才打破这个规矩。**

**为什么这么定**：上游发布节奏是每周一次（实测 11-04 / 11-11 / 11-13 / 11-17 / 11-18 / 11-22×2 / 11-28 / 12-05 / 12-11 / 12-12），
跟着追会永远在迁移、永远不上线。固定一个 42 天的窗口，等价于「**定期把移动靶钉成静止靶**」。

**当前锚点**：

| 项 | 值 |
|---|---|
| 下一个升级窗口 | **2026-12-16（周三）**，对应原神 7.3 |
| 目标版本 | 届时取**最新 rc**（此刻是 `v0.3.0-rc.1`，2026-12-12） |
| 若出现 rc.2 | **先重跑累积 changelog，再动手**；不追 alpha |
| 累积 changelog | `升级/累积ChangeLog-v0.2.2-rc.1→v0.3.0-rc.1.md`（640 行，去重口径：rc.1 当索引，早期版本当细节） |

**例外条款**：只有「极为值得升级」才提前 —— 判据要写进票面（例如某个修复正好解掉我们卡住的阻塞项），
并且**必须能说出它解掉了哪一条**，否则一律等窗口。

### 12.1 rc 阶段的实际节奏（2026-12-14 观察）

| 版本 | 日期 | 距上一版 |
|---|---|---|
| v0.3.0-alpha.1 | 12-11 | — |
| v0.3.0-rc.1 | 12-12 | **1 天**（正文是 0.3.0 周期累积汇总，294 条） |
| v0.3.0-rc.2 | 12-14 | **2 天**（rc.1 之后又 40 个 commit） |

⇒ **rc 阶段是小步快跑**，不要每天重跑累积 changelog。按 §12 的规矩：
**窗口当天（周三）早上跑一次**，用当时最新的 rc。

### 12.2 rc.2 的两条与我们相关的判定

**① 「兼容旧版 profile 中弃用的 `agents` 配置导致启动失败」—— 我们不中。**

实测（2026-12-14）：

- `cordis.patch.yml` 里 **`agents:` 配置 0 处**，`agentLoop` / `agent-loop` 也 0 处；
- 只有 5 处历史注释提到「0.2.2 移除 list-agents 子路径」；

⇒ T13 里「agent-loop 移除」这一条的**风险降一档**：
不再是「可能启动失败」，而是「只要改我们插件里的 API 用法」。

**② Computer Use / cua-mcp 官方模板 —— 与我们无关**（我们没启用该功能）。

## 13. Computer Use 研究（T18，2026-12-14 起意）

**为什么现在值得看**：两侧同时到位了 ——

| 侧 | 变化 |
|---|---|
| 模型 | 2026-12-14 的 `V4.1-Flash-1214`：**OSWorld V2.1 83.3**，明确适配 **DSH CUA / Trycua / Codex CUA** 后端 |
| DSH | rc.2：「Computer Use 可在插件页的**内置插件配置**中开启」+ 辅助程序 npm 签名 |

**当前源码里已有什么**（v0.2.2-rc.1 勘察）：

- `packages/computer-use/computer-use`：**provider 注册器**，每次只能挂一个驱动，挂第二个直接失败并报已注册名；**自己不含模型可见工具**
- `experimental/computer-use-cua-driver-native`、`...-cua-driver-mcp`：两个驱动
- 服务 `ctx.cuaAccess`：权限控制

**要回答的四个问题（按顺序）**：

1. **跑在哪一侧**：驱动在 WSL 里能不能摸到 Windows 的窗口？摸不到就等于装上也是摆设
2. **权限粒度**：`cuaAccess` 是按应用授权、按时长、还是一次一授？alpha.4 提过「默认不请求占用系统键鼠、用户操作时抑制指令」
3. **驱动选型**：`native` 与 `mcp` 两个驱动差别在哪（依赖、稳不稳、要不要额外程序）
4. **价值判断**：它唯一不可替代的场景是**操作没有 API 的东西**（Typora / Excel / Firefox 的界面操作），要拿这个来试，不要拿能命令行做的事试

**不占升级窗口**：安排在窗口之后 1–2 天（12-17/18 左右），那时环境干净。


## 14. 2026-12-16 窗口执行方案（2026-12-15 23:20 前夜勘察）

> 本节是窗口前夜的调研快照 + 明天动手时的执行顺序。**前夜零动手**：没检出、没安装、没改配置、没碰现役实例。

### 14.1 上游现状（2026-12-15 23:20 实测）

- **最新 rc = `v0.3.0-rc.2`**（tag `dsh-v0.3.0-rc.2`，发布 2026-12-14 08:36Z = 16:36 CST；前一个是 rc.1，12-12）。
- `git ls-remote --tags` 里 0.3.0 线的 tag 只有 alpha.1 / rc.1 / rc.2 ⇒ 到此刻没有更新的 tag。
- 默认分支 `master` 最近提交 = 2026-12-14 07:48Z（rc.2 同步合并）；仓库 `pushed_at` = 12-14 08:37Z ⇒ rc.2 之后无新推送。
- 注：`gh api .../releases/latest` 返回 404 是**正常**（本仓所有版本都是 Pre-release，没有正式版）；用 `gh release list` 看。
- 12-16 早上**再查一次**：`HOME=~ gh release list -R deepseek-ai/deepseek-harness --limit 6`。若新出 rc.3 ⇒ 按 §12「先重跑累积 changelog，再动手」，目标版本改 rc.3。
- rc.1 / rc.2 自带的升级指南各一份，**都只谈 CUA**：
  - `docs/upgrade-guide/v0.3.0-rc.1/cua-bundle-retired`
  - `docs/upgrade-guide/v0.3.0-rc.2/cua-native-cleanup`
  ⇒ 现役不启用 Computer Use，与 T1–T16 无关；留给 T18 研究时读。

### 14.2 rc.2 相对 rc.1 的增量（notes 5 条 + compare 里看到的相关提交）

| 条目 | 来源 | 命中 | 处置 |
|---|---|---|---|
| Computer Use 可在插件页「内置插件配置」中开启 | notes | T18 | 窗口后（12-17/18）研究 |
| 对 npm 发布的 CUA 辅助程序签名 | notes | T18 | 同上 |
| 修复旧版 profile 弃用的 `agents` 配置导致启动失败 | notes | §12.2 已核 | 现役 profile 里 `agents:` = 0 ⇒ 风险降档，不阻塞 |
| 修复会话面板展开行为 | notes | T7 同域 | 试跑时顺手对比「折叠工作记录时 composer 座位跑偏」（11-11 记录） |
| cua-mcp 官方模板（`dsh --profile cua-mcp`） | notes | T18 | 窗口后 |
| `feat(llm-pi-ai): upgrade the adapter and OAR runtime to pi-ai 1.10.0` | compare（**未进 notes**；**但 rc.2 tag 实际仍是 pi-ai 1.9.0**，见 §15.3 T9） | **T9** | 若明天目标仍是 rc.2，按 1.9.0 核 `maxRequestImages`；若出 rc.3 再按 1.10 核 |
| `fix(llm): DeepSeek model listing loads only when the listing changes` | compare | 无 | 无感 |
| `fix(adapter-lark)…` / docs / ci / lsp Windows 等 | compare | 无 | 无关 |

### 14.3 累积 ChangeLog 的状态

- 现文档 `累积ChangeLog-v0.2.2-rc.1→v0.3.0-rc.1.md` 终点是 rc.1（12-12 生成），**rc.2 未并入**。
- 按 §12.1 与 §8.2：**窗口当天早上重跑一次**（只清空不追加），终点定成当时最新 rc；rc.2 增量已列在 14.2，重跑时并进去。

### 14.4 12-16 执行顺序（明天照此，仍全程不碰现役直到阶段 6）

0. **早上复核版本**（先查后动）
   - `gh release list` 定目标版本；若新出 rc ⇒ 重跑累积 ChangeLog、确认 §3「会打断我们的」顺序未变。
1. **阶段 0 · 备份快照（零风险）**
   - 现役 home 不停：`tools/backup-dsh.sh`；`python3 tools/check-profile-links.py`；`package.json` / `pnpm-lock.yaml` / `cordis.patch.yml` 三件套快照 → `/tmp/.dsh-tmp/snap-0.3.0/`。
2. **阶段 1 · 新基座检出 + build**
   - `git clone --depth 1 --branch dsh-v0.3.0-rc.2 git@github.com:deepseek-ai/deepseek-harness.git 原始代码研究/v0.3.0-rc.2`（带代理的终端；失败退路见 0.2.2 文档 §七阶段 1）
   - 判据：`git -C 原始代码研究/v0.3.0-rc.2 describe --tags` = `dsh-v0.3.0-rc.2`；`package.json` version = `0.3.0-rc.2`
   - `pnpm install --store-dir .pnpm-store --frozen-lockfile` → `pnpm run build` → `pnpm run build:native-system`（判据：`apps/web/dist`、各 `lib`、`system.node` 齐；构建怪错先 `NODE_OPTIONS= pnpm …` 复跑）
3. **阶段 2 · 机械核查**
   - `node tools/check-plugin-compatibility.mjs --profile dsh-domus-0.2.2-rc.1/profiles/web --checkout 原始代码研究/v0.3.0-rc.2`（现役 profile 的 20 个 bundle 逐个预判，照 0.2.2 文档 §3.1 模板，T4）
4. **阶段 3 · 建新 home `dsh-domus-0.3.0-rc.2`**
   - `python3 tools/stage-upgrade-home.py --src dsh-domus-0.2.2-rc.1 --dst dsh-domus-0.3.0-rc.2`（先干跑，再 `--apply`；**默认值还是旧的 0.2.1→0.2.2，必须显式传**）
   - `python3 tools/repair-profile-links.py --home dsh-domus-0.3.0-rc.2 --checkout 原始代码研究/v0.3.0-rc.2`
   - 第一次启动前：照 0.2.2 阶段 5 的警告**先建解析拦截层**（缺它 `check_patch_layers` 只报几十个 id 而非全量，会触发全量重建）；`required_markers` 与版本信息说明一起定（见第 6 步）
5. **阶段 4 · 配置与插件迁移**（顺序照 §5：T2 → T5 → T6 → T4 → T3 → T1 → T8/T9 → T7）
   - T2 行名：`tool-executor-native/ptc` → `tool-registry-native/ptc`（按锚点搜，别按行号：行会漂）
   - T4 Cordis/Loader/配置校验迁移面；T5 自写插件事件面；T6 补丁重放（guard 自动重放，人工过输出）；T11 `dsh-tool-session-info`；T13 Cordis 三处；T14 Slot Factory
   - T10 提示词段与 PTC SDK；T17 `TABLE_PATCH = false` 先看上游默认；T9 核 `maxRequestImages`（rc.2 仍是 pi-ai 1.9.0，§15.3）；T7 皮肤锚点 + composer 座位回归
6. **阶段 5 · `--try` 试跑**
   - 先写 `启动器配置和日志/版本信息说明/v0.3.0-rc.2.toml`（照 `v0.2.2-rc.1.toml` 结构；`[upstream]` git_tag = `dsh-v0.3.0-rc.2`、version = `0.3.0-rc.2`；`[profile] required_markers` 写新 home 里能命中的标记）
   - `./start-web.py --try v0.3.0-rc.2`（端口 9008+ 自动避让，不碰现役）
   - 验收：0.2.2 阶段 6 的 15 条 + 本轮各票判据（§4 / §7 / §8）；额外看 rc.2 的「会话面板展开」与 T7 回归。
7. **阶段 6 · 切正（仅当试跑全过 + 用户点头）**
   - 改 `启动器配置和日志/当前配置.toml` 的 `version`（**人写的决定**，工具不代写）
   - `tools/cutover.sh --dry-run` → `--to-ver v0.3.0-rc.2`（自己的终端）
8. **窗口后（12-17/18）**
   - T18 Computer Use 研究（rc.2 已把入口放到插件页内置配置；两份 CUA 升级指南一起读）。

### 14.5 前夜标的三个大未验面（明天最先撞）

1. Cordis 4.0.0-rc.12 + Loader/Include 迁移面（T4）—— 配置校验、插件 API。
2. 工具执行器 → Native/PTC 注册表（T2 / T11 / T13）—— 行名、`ctx.tools.register`、事件面。
3. React 19 + ui-slots 包化 + Slot Factory（T6 / T7 / T14）—— 4 个补丁与皮肤锚点的重放座位。

> 以上三条都要等明天新检出落地后用源码核，**今晚无源码可看**（现役检出是 v0.2.2-rc.1）。

## 15. rc.2 源码核对（2026-12-15 夜，检出 `原始代码研究/v0.3.0-rc.2`）

> 用户已把 rc.2 浅克隆到 `原始代码研究/v0.3.0-rc.2`（`git describe` = `dsh-v0.3.0-rc.2`，`package.json` = `0.3.0-rc.2`）。本节只写**源码级**结论，不重复 §14 的排期。

### 15.0 先查上游是否已修（三条补丁对应问题）

查了四处：`累积ChangeLog-v0.2.2-rc.1→v0.3.0-rc.1.md` 全文、rc.2 release notes、`rc.1→rc.2` 改到的文件清单、以及 rc.2 源码本体。**三条都没被上游修掉，补丁仍然必需**：

| 补丁对应问题 | Changelog / notes | rc.2 源码证据 | 判定 |
|---|---|---|---|
| 空回复兜底（thinking-only 被当成功） | 0 命中（搜 `EMPTY_RESPONSE` / 空响应 / 空回复 / 内容为空 / 无内容 / 只有思考 / 思考链 / reasoning-only / thinking-only） | `llm-deepseek/src/translate.ts:180` 仍是 `blocks.size === 0 && reason.kind === 'stop'`；`llm-pi-ai/src/stream.ts:192-202` 仍是 `message.content.length === 0`；且 `llm-pi-ai/tests/convert.spec.ts:892` 还留着 `keeps a thinking-only stop successful (any block counts as content)` —— **上游把旧行为写成了测试契约** | 未修，补丁仍必需 |
| defer 全延期兜底（全延期 ⇒ 400） | 0 命中（搜 defer / 延期 / 延迟加载 / All tools / 至少一个 / addition-only / 工具声明） | `llm/src/index.ts:1106` 直接 `projectToolUpdates(...)` 后无任何兜底；`llm-deepseek/src/serialize.ts:165` 只机械映射 `defer_loading`；llm-pi-ai 只对 **Anthropic** 加了 `DeferredToolPlaceholder`（`adapter.ts:76-83`），不覆盖 DeepSeek 路由 | 未修，补丁仍必需（上游只给 Anthropic 自己的占位符，DeepSeek 没有） |
| Markdown 渲染（用户消息按字面渲染） | 0 命中（搜 用户消息 / 用户输入 / Markdown / UserText / 格式化；只有「用户操作扩展槽」这类无关条目） | `UserText.tsx` 的 text 节点仍走 `UserTextRun`，没有 `MarkdownText`；上游仍维持 2026-07-23 ADR 的「产品选择」口径 | 未修，补丁仍必需 |

- 补充：`rc.1 → rc.2` 的 40+ 个 commit **没有触碰这四个目标文件**（compare files 过滤 0 命中）；`master` 在 rc.2 后也没有新提交。
- `docs/upgrade-guide/` 下没有任何 EMPTY_RESPONSE / defer_loading 相关的迁移指南。
- 若明早出 rc.3，裁量同上：先按 §8.2 重跑累积 ChangeLog 与源码 diff，再决定是否继续打补丁（判据就是这张表）。

### 15.1 升级指南通读（0.3.0 线 3 篇 + 0.2.3 线关键篇）

- **v0.3.0-alpha.1**：`client-ui-rewind-removed` —— `@deepseek-ai/dsh-client-ui-rewind` / `ctx.rewind` / `rewind` Remote 全移除。我们没用过 rewind（home 配置 0 命中）⇒ 无影响。
- **v0.3.0-rc.1**：`cua-bundle-retired`；**v0.3.0-rc.2**：`cua-native-cleanup` —— 都是 CUA（自动电脑操作）从可选包移入内置配置、以及旧实验目录构建产物清理。现役无 CUA ⇒ 归 T18。
- **v0.2.3-alpha.2**（与我们直接相关）：`tool-registry-roots`（行名与 API）、`bundle-row-package-selection`（bundle 行加载 bundle 自家包）、`react-19-client-runtime`、`client-packages-dynamic-plugins`（`/client` 子路径）、`factory-content-roots` / `list-item-roots`（DOM 根元素）、`apply-patch-default-on`（`apply_patch` 默认出现）、`invalid-tool-arguments-code`（`INVALID_TOOL_ARGUMENTS` 可重试）、`sqlite-event-rows`（冷归档 `coldAfterDays` 30）。
- **v0.2.3-alpha.3**：`cordis-emit-error-isolation`（全监听 + AggregateError）、`cordis-listener-removal-snapshot`（分发中移除即跳过）、`session-data-package` / `session-store-package` / `session-construction-data`（`dsh-session` 拆库、`ctx.sessionData`）、`pi-ai-request-defaults`（1.8.0 默认值）。
- **v0.2.3-alpha.4**：`agent-creation-registry`（只走 `ctx.agents`）、`declarative-agent-config`（`agents:` 配置直接校验失败）、`exec-host-rename`（`environment*` → `exec-host*`）、`ptc-bootstrap-protocol`（协议 5 → 6）。

### 15.2 四个本地补丁：**全部需要 rebase**（已实测）

在 rc.2 检出上逐个 `git apply --check`：**4 个全部失败**。原因与改法（已用一次性脚本生成 rebase 版并再次 `git apply --check` 全部通过；**rebase 版未落盘**，明早按此改法更新 `补丁/*/*.patch` 后重放）：

| 补丁 | 失败原因（rc.2 漂移） | rebase 结果 |
|---|---|---|
| 空回复兜底 · messages | `translate.ts` 的 `else` 分支里插入了 `usage.totalTokens` 与 refusal 处理，补丁的上下文块对不上；目标行本身仍在 | 把 delivered 判定插到 `if (reason === undefined …)` 之后；语义不变，**已验证可应用** |
| 空回复兜底 · pi-ai | `mapStopReason` 新增 `response` 参数、doc 注释改写、错误文案附近结构变化 | 只替换 `message.content.length === 0` 判定与新文案；类型名 `toolCall` / `text` 在 pi-ai 1.9 仍成立，**已验证可应用** |
| defer 全延期兜底 | `projectToolUpdates` 重构：`toolDeclarations(tools, toolUpdate, history)` → `toolDeclarations(projectedHistory)`，前后还多了 `retainedUpdateIds` | 把守卫插到 `const declarations = toolDeclarations(projectedHistory)` 之后；**已验证可应用** |
| Markdown 渲染 | 目标文件的 import 已改成 `@deepseek-ai/dsh-client-ui-slots/client` 与 `@deepseek-ai/dsh-client-ui-primitives/client`（补丁的 pre-image 是包根） | 只给 import 增加 `MarkdownText`（路径保持 `/client`），其余 hunk 不变；`MarkdownLabels` 形状逐字段一致（`code.copyLabel` / `copiedLabel` / `toolbarLabels` / `footnotes`）；**已验证可应用** |

- 四个 `applied_marker` 在 rc.2 里**都不存在**（`grep` 0 命中）⇒ 开机护栏 `guard_ui_patches` 会尝试重放，但会**因补丁过期而失败**。明天第一步必须是更新 `补丁/*/*.patch`，再跑护栏。
- 测试文件 hunk 两个仍能按偏移应用（messages 偏移 17 行、pi-ai 偏移 2 行），但测试里的旧意图要跟着 rebase 后的实现复核。

### 15.3 逐票命中（源码级，file:line 为 rc.2 检出）

**T2 行名迁移 —— 确认，且只有 4 处**
- 新 base：`packages/bundle/base/cordis.patch.yml:544-549` → `tool-registry-native` / `tool-registry-ptc`（ptc 默认 `disabled: true`）。
- 现役 home：`profiles/web/cordis.patch.yml:4105-4110` —— 两行注释 + `- id: tool-executor-native` / `- id: tool-executor-ptc`；home 全仓再无其他 `tool-executor` 引用。
- 示例文件也改名：`apps/cli/config/examples/ptc.yml` 现在是 `tool-registry-*`。

**T4 Cordis / Loader / 配置校验 —— 版本比票面新**
- 不是 changelog 的 4.0.0-rc.12：rc.2 **vendor 了** `@deepseek-ai/cordis 4.2.0`、`cordis-plugin-loader 1.2.0`、`cordis-plugin-include 1.2.0`、`cordis-plugin-hmr 1.2.0`、`schemastery 3.20.0`（`vendor/*/package.json`）。
- `ToolsService.Config`（`packages/core/tools/src/index.ts:114-117`）里 `mode` 与 `maxParallelSubCalls` 都是 `z.never()`（「已移除，请挂 native/PTC 根注册表」）⇒ 任何 profile 写了这两个键都会**配置校验失败**；我们 0 命中。
- `@deepseek-ai/dsh-session` 不再是插件：base 的 `session` 行已指向 `@deepseek-ai/dsh-session-store`，并挂 `session-data-persisted`（base:40-41 / 149-150）。我们没覆盖该行 ⇒ 不阻塞。
- `bundle-row-package-selection`（alpha.2）：**bundle 插入的行加载 bundle 自家的包**，profile 顶层同名副本不再覆盖它；我们自己 `insert:` 的行仍加载 profile 副本。明天用 `dsh --dump-config` 核 `llm-*` / 预设里的行。

**T5 自写插件事件面 —— 主路径活着，一条分支已死**
- `llm/stream`、`agent/pre-step`、`request/header` 都还在；`Object.freeze` 仍在（`packages/core/agent-loop/src/agent.ts:716-717`）。
- `ctx.on()` 的 `global` / `prepend` 在 cordis 4.2.0 仍在（`vendor/cordis/src/events.ts:124-126`）⇒ guard 的注册方式可加载。
- **`tools.schemas()` 已被移除**（alpha.2 指南明写；rc.2 的 `ToolsService` 也无此方法）⇒ guard 的 `repairMode: series` 分支会静默 no-op。现役配置是 `repairMode: observe`，**不受影响**；若以后要开 series，必须按 `ToolStep.capture` / `ctx.tools.getAll()` 重写。
- allowlist：`system-prompt/assemble` 事件仍在（`packages/core/system-prompt/src/index.ts:42`）；keep 名单逐个命中（见 T10）。

**T11 `dsh-tool-session-info` —— API 全在，但包还在旧检出**
- `defineTool` 仍从 `@deepseek-ai/dsh-tools` 根导出（`src/index.ts:612` re-export `schema.ts:559`）；`ctx.tools.register`（`src/index.ts:168`）、`exec.agent`（`contracts.ts:262`）、`ctx.systemPrompt.variable`（`system-prompt/src/index.ts:643`）都在。
- 参数 DSL 未变：仍按每个属性写 `required: true`（`schema.ts:97-104`）⇒ 我们的 output schema 原样可用。
- **冲突**：home 的依赖仍是 `file:../../../原始代码研究/v0.2.2-rc.1/packages/session/tool-session-info` ⇒ 新 home 必须把包复制到新检出（或稳定目录）、版本改 `0.3.0-rc.2`、重建后再换路径。

**T13 Cordis 行为 —— 三条全部确认**
- `ctx.emit()` 现在跑完全部监听器、同步错误聚合成 `AggregateError`（`vendor/cordis/src/events.ts:230-253`，指南 `cordis-emit-error-isolation`）。
- 分发中移除的监听器会被跳过（指南 `cordis-listener-removal-snapshot`）。
- HMR 读已求值模块（`vendor/hmr 1.2.0`，指南 `HMR only reads evaluated modules`）⇒ 改插件代码必须重启，验收里写死。

**T14 Slot Factory / React 19 —— 影响面比票面小**
- `ui-slots` / `ui-primitives` 现在推荐 `/<包名>/client`；`ui-primitives` 的 `./client` 导出确含 `MarkdownText`（`src/client/index.ts:131`）。Markdown 补丁的 import 已是 `/client`，rebase 只加一个名字。
- `factory-content-roots` / `list-item-roots` 增加 DOM 根元素；我们的皮肤 CSS 用后代选择器（`[data-slot="..."] [class*="..."]`），**未用直接子选择器 / `:empty`** ⇒ 低风险，试跑时用 F12 复核。
- React 19：suigintou 的 client 半区只注入 CSS/挂 DOM 事件，不 import React ⇒ 无编译面变化。

**T10 提示词段与 PTC SDK —— 段名全部命中**
- `tools:ptc-only` / `tools:sdk`（`packages/core/tool-registry-ptc/src/index.ts:182,188`）、`tool:bash`（tool-bash:321）、`tool:jobs`（tool-jobs:318）、`tool:web_search`（tool-web/search.ts:417）、`tool:web_fetch`（fetch.ts:517）、`tool:subagent`（subagent:46）、`tool:workflow`（tool-workflow:329，默认 `toolName=workflow`）、`plan:policy`（plan-mode:203）、`team:policy`（tool-agent-team:131）、`deployment:persona-prefix`（system-prompt:249）。
- MCP 段仍是 `mcp:<server>` / `mcp:<server>:tools`（mcp-client/server-context.ts:36、tool-loading.ts:59）⇒ allowlist 的 `mcp:` 前缀继续有效。
- **行为风险**：0.3.0 新增的 `tool:goal` / `tool:schedule` 等没进 keep 名单，会被白名单丢掉（不报错）；升级后要决定是否补进 keep。

**T12 `session_event_search` 与 `openAt`**
- `openAt` 三档（`startup` / `first-search` / `never`）未变（`session-query-sqlite/src/index.ts:208`）；`never` 仍以 `SESSION_QUERY_SEARCH_DISABLED` 拒绝。
- `_ensureReady` 只负责打开库（:370-381），`_reconcile` 仍在**每次搜索的同步路径**上（:277-278、:305-306）⇒ 「首次搜索重建索引」的结构没变，原 30 s 超时风险仍在。
- 「闲置会话归档」不在本包：它在 `session-persistence-sqlite`（`coldAfterDays` 默认 30，alpha.2 指南 `sqlite-event-rows`）。我们用的是 JSONL 持久化 ⇒ 不直接受它影响；T12 若配 SQLite 后端要另核。

**T9 `maxRequestImages` 与 pi-ai 版本**
- rc.2 tag 里 `@earendil-works/pi-ai` 仍是 **^1.9.0**（`packages/llm/llm-pi-ai/package.json:56`；`pnpm-workspace.yaml:84` 钉 1.9.0），不是 notes 之外的 1.10.0 —— 1.10.0 那条只在 master（rc.2 tag 之后）。
- `maxRequestImages` 键仍在（`llm-pi-ai/src/config.ts:195,232`，`:509` 传入上下文）⇒ 若明天目标仍是 rc.2，按 1.9.0 复核；若出 rc.3 再看 1.10。

**T8 搜索计费**
- `deepseek-search-api` / `deepseek-fetch-api` 仍在（`packages/web/web-deepseek-api/src/index.ts`），计费按 `searchBilling` / `fetchBilling` 与凭据类型（account / api-key）选择；是否按次收费仍要 `tools/check-search-billing.py` 实测，源码不给出结论。

**T17 宽表**
- 上游已有 `MarkdownText.module.css` 的 `tableScroll` / `md-table-wide` 与 `overflow-x`（:206-247）⇒ 「先关 `TABLE_PATCH` 看默认」的判据成立。

**T1 MCP 按需加载**
- `toolLoading: eager | on-demand` 仍在（`packages/mcp/mcp-manager/src/entry.ts:47,76`；`mcp-client/src/connection.ts:150`），目录描述默认上限 **160**（`mcp-client/src/config.ts:23`）⇒ 与 §7 的首行纪律一致。

### 15.4 两个新增的硬冲突面（明天最先处理）

1. **补丁过期**：4 个补丁全部不能原样重放（§15.2）。这是**阻塞**：护栏会失败，但按设计只大声报、不挡开机。
2. **session-info 包路径**：仍指向 `v0.2.2-rc.1` 检出（§15.3 T11）。不换 = 新 home 里 plugin 加载的还是旧包（体积/版本都对不上）。

### 15.5 三个「不阻塞但会让行为悄悄变」的点

- `apply_patch` 默认跟随 `edit`（alpha.2）⇒ 模型会多看到一个工具与一段指引；若要保留旧行为，在 `tool-fs` 行写 `applyPatch: false`。
- 白名单丢了 0.3.0 新增的 `tool:goal` / `tool:schedule` 等段（§15.3 T10）。
- `bundle-row-package-selection`：profile 顶层副本不再覆盖 bundle 行的包（§15.3 T4）；我们用 `insert:` 的行不受影响，但 base 行要用 `--dump-config` 核。

## 16. 壁纸引擎 1.5.4 主题接管研究（2026-12-16 试跑，待决策）

> 试跑（0.3.0-rc.2 + dsh-plugin-wallpaper-engine 1.5.4）发现：设置 → 外观的三张主题卡被锁（红框红叉 +「主题已被 DSH Wallpaper Engine 接管，请勿在此处修改」）。以下 file:line 均指 `dsh-domus-0.3.0-rc.2/profiles/web/node_modules/dsh-plugin-wallpaper-engine/lib/client.js`（1.5.4，2.93 MB）；文档另见该包 README/README.beginner/plugin-detail 与上游 docs/CHANGELOG、HOW-IT-WORKS、UPGRADING、TOKEN-CONTRACT。

### 16.1 机制（为什么锁、何时生效）

- **锁是静态 CSS，无条件**：`ensurePluginCss()` 在模块求值时注入 `<style data-plugin-css="dsh-wallpaper-engine/styles-v3">`；行 9245-9305 用结构选择器 `[data-slot="settings.general.item"] div:has(> div > button[aria-pressed])` 给原生外观行加 `pointer-events:none !important` + 红框 + 红叉，文案读 `--we-theme-takeover-hint`（`glassThemeSyncTakeoverHint` 行 34656）。**无 `body[data-we-*]` / `data-dsh-skin` 门控** ⇒ 只要插件加载，无论是否选壁纸、是否皮肤让路，锁都在。1.4.0 无此串/规则；1.5.2 起「玻璃成为独立主题」，1.5.3 双 id + 主题基底。
- **主题接管**：两个注册 id：`wallpaper-glass`（dark，行 34545）/ `wallpaper-glass-light`（light，行 34547），tokens 仅 `--dsw-alias-bg-base: transparent`。`glassThemeEnsure()` 调 `ctx.theme.register({id,colorScheme,tokens})`；`glassThemeReassert()`（行 34901）在 hostLoaded + glass 子包可用 + `themeMode==='glass'` 且活动 id ≠ target 时 `setTheme(target)`；`theme/change` 订阅里非本插件写的切换会 reassert（除非 2s 内 pointerdown 落在原生外观行，行 34930）。DSH `ThemeRuntime.setTheme(custom id)` 不落 settings（preference 仅 light/dark/system 持久化）⇒ 重启仍由插件抢回。
- **默认值迁移**：`DEFAULTS.themeMode='glass'`（settings-schema.js:1171）；旧配置缺该键时被 schema 补齐。当前 `~/.dsh-wallpaper-engine/config.json`：`settings.id=''`（没选壁纸）、`themeMode='glass'`、`glassScheme='auto'`、`glassThemeBase='pure'`、`fontCustom=false`、`uiColorCustom=false`、`settingsVersion=10` ⇒ **没壁纸也接管主题**（玻璃与壁纸正交）。
- **皮肤让路**：`src/client/skin-interop.js`（行 41374+）只读 `html[data-dsh-skin]`；皮肤在台 ⇒ enterSkinYield：存 `skinYieldRestoreId/Rotation`、清壁纸、玻璃门控整族摘除、themeFollowRelease；但静态锁 CSS 不摘 ⇒ 皮肤在台时外观行仍被锁（可报上游）。
- **皮肤中心侧**：`@linxin666/dsh-client-ui-skin-center` `lib/index.js:1906 persistedExternalWallpaperActive()` 读 `~/.dsh-wallpaper-engine/config.json` 的 `settings.id` 非空 = 壁纸在台；其主题按钮 `theme.setTheme('light'/'dark')`（client.js:3118/3125/3444）会被 wallpaper 的 reassert 抢回。

### 16.2 配置口径

- 数据目录：`~/.dsh-wallpaper-engine/`（`DSH_WE_DATA_DIR` 可改；**跨 home 共享，与 dsh-domus 无关**）；主文件 `config.json`，顶层 `{fontSetId, settings, uploadDir, weAssetsDir}`；`settings` 约 160 键，schema 在 `lib/settings-schema.js`（DEFAULTS + 白名单 sanitize，settingsVersion=10）；host `PUT /settings` 按键合并；字体集 `fontsets/<id>.json`；另有 localStorage 记忆（如玻璃文字阴影）。
- 关键键：`id`（壁纸 id，''=无）、`themeMode`（glass|light|dark）、`glassScheme`（auto|light|dark）、`glassThemeBase`（pure/…）、`glassMode`、`glassColor`/`glassAlpha`/`glassFidelity`、`accent`、`uiColorCustom`/`themeColors`、`fontCustom`、`textShadow`、`chatVeil`、`glassSurfacePolicy` 等。
- 令牌通道：`ctx.theme.overrideTokens(source,{token:{light,dark}})`（source 如 `wallpaper-engine-typography` / 颜色层）→ DSH ThemePresenter 把结果以 **body 内联普通优先级** 写入；插件另有作者 `!important` CSS：`body[data-we-wallpaper]` 的 `--dsw-alias-bg-base:transparent !important`、`body[data-we-wallpaper][data-we-glass-page]` 的 `--dsw-specific-sidebar-fill:transparent !important`，玻璃页 184 条 gated 声明（官方 docs/TOKEN-CONTRACT.md：61 个 token；无门控仅 19 条白名单）。
- 字体口径：`THEME_TYPE_ROLES` 12 角色（markdown-h1..h4/base/small/code/code-block/table/table-head/xs-13/xxs-12）；写全局 `--dsw-font-family` + 角色四件套 + weight，不动 `--dsh-content-font-size`。
- DOM 门控：`body[data-we-theme-mode]`、`data-we-theme-base`、`data-we-wallpaper`、`data-we-glass-page`（玻璃包 applyGlass 恒挂）、`data-we-ui-color`、`data-we-inner-corners-beta` 等（applyEffects 行 35540-35660）。

### 16.3 与我们 UI 修改的冲突

- **字体层（当前默认不触发）**：我们的 `dsh-suigintou-ui-patches` 在 `:root` / `html body` 写 `--dsw-font-family` / `--ds-font-family-code` 及 `html body` 上 `--dsw-font-markdown-code*` 系列 `!important`（lib/client.js:163-275），**样式表 !important 胜插件 body 内联普通声明**。若插件 `fontCustom=true`：插件字族/角色字号被我们部分或全部压掉，形成「插件角色字号 + 我们的字族」杂交。
- **主题层**：锁外观行 / skin-center 主题按钮被抢，是 plugin 自身对 host/skin-center 的行为；我们的补丁不碰主题令牌，无直接冲突。皮肤在台时插件应整体让路（但锁 CSS 不摘）。
- **表格/KaTeX/代码族**：T17 已关 `TABLE_PATCH`；插件不碰 `--ds-font-family-code` / KaTeX token。

### 16.4 待决策：自建「壁纸引擎开关探测器 + 口径分流」

- 客户端信号（低成本、事件驱动）：`ctx.get('theme')` 快照 `active.id` ∈ {`wallpaper-glass`, `wallpaper-glass-light`} + `ctx.on('theme/change')`；`body[data-we-theme-mode]`；`body[data-we-wallpaper]` / `body[data-we-glass-page]`；`style[data-plugin="dsh-wallpaper-engine"]`（是否加载）；`html[data-dsh-skin]`（皮肤在台）。
- 宿主信号：读 `~/.dsh-wallpaper-engine/config.json` 的 `settings.id`（同 skin-center 口径）/ `themeMode` / `fontCustom` / `uiColorCustom`；可经我们 host 半区路由出 JSON。
- 分流：插件不在 → 现状全开；插件在但 `fontCustom`/`uiColorCustom` 关 → 现状不动；开了 → 让出对应令牌所有权（关 `fontVars`/`typeScale` 的 `!important` 或挂 `data-sgt-font-owner` 门），改走插件口径（读它解析后的 `--dsw-font-*` / 配置）。
- 切正前还需决定：如何对待 1.5.4 的默认 glass 主题接管（接受 / 配置 `themeMode` 改 light|dark / 用我们自己的补丁覆盖锁 CSS / 报上游）。**未动任何现役配置**。

### 16.5 决定（2026-12-16，用户裁定）：壁纸引擎数据目录迁回 domus

- **不再用 `~/.dsh-wallpaper-engine`**：跨 home 共享 = 升级/回滚会互相串配置（1.5.4 打开就把 1.4.0 的共享 config 迁移成 settingsVersion=10 并补了 `themeMode=glass`）。
- **落地做法（切正时执行，现在不动）**：
  1. `start-web.py` 的 `build_instance_env()` 里，与 `DSH_HOME`/`DSH_SCRATCH_ROOT` 同组注入：`os.environ["DSH_WE_DATA_DIR"] = str(paths.home_dir / "wallpaper-engine")`（在 sanitize 之前；sanitize 只剥临时/代理变量，不会剥 DSH_WE_DATA_DIR）。每个 home 一份，随 domus 走。
  2. 数据搬迁：`~/.dsh-wallpaper-engine` → `dsh-domus-0.3.0-rc.2/wallpaper-engine`（mv；旧 home 退役；回滚时反向 mv 或从备份恢复）。
  3. `启动器配置和日志/当前配置.toml` 的环境变量一节加注：说明 `DSH_WE_DATA_DIR` 由启动器按 home 注入到 `<domus>/wallpaper-engine`，勿再写回 `~/.dsh-wallpaper-engine`（原因 + 日期）。
  4. 迁移后重启 `--try` 实例，确认插件读写新目录、`~/.dsh-wallpaper-engine` 不再出现新写入。
- 在此之前不改启动器代码 / 不改 `当前配置.toml`（现役 0.2.2 仍指向旧路径；提前注入会让它开新空目录丢状态）。

### 16.6 我们的配置 ↔ 壁纸引擎对应位置（对照表，2026-12-16）

> 我们侧全部在 `dsh-domus-0.3.0-rc.2/profiles/web/packages/dsh-suigintou-ui-patches/lib/client.js`（`PATCH` 开关 :80-94、常量 :16-39）。插件侧 UI 路径 = 设置 → 壁纸引擎 → 外观 → 字体与排版；存储 = `~/.dsh-wallpaper-engine/fontsets/<活动id>.json`（`values`：`globalFamily`/`themeFamily`/`themeSize`/`themeWeight`/`componentFonts`/`themeColors`，总开关 `settings.fontCustom` 仍在 config.json）；落地 = `ctx.theme.overrideTokens` 写 body 内联。

| 我们的配置（键/当前值） | 插件对应（UI → 存储键 → 落地） | 冲突 | 对齐做法 |
|---|---|---|---|
| 正文字族 `SERIF_FAMILY`（Source Serif 4 VF→TNR→仿宋→思源宋体）；`PATCH.fontVars`（`:root`/`html body --dsw-font-family !important`）+ `fontFace` woff2 | 字体与排版→「默认字体」family（`values.globalFamily`）；角色表「字族」列（`themeFamily[role]`）；落 `--dsw-font-family` / `--dsw-font-<role>-font-family` | **是（fontCustom 开才触发）**：我们的 `!important` 压插件内联 | fontCustom 开 ⇒ 关 `fontVars`（或 `data-sgt-font-owner` 门让位）。注意：Source Serif 4 VF 是我们的随包 @font-face，不在插件「本机字体」下拉里 ⇒ 要插件那套就得换它的族，不能原样对齐 |
| 字号基准：DSH 设置→通用→字号大小 `--dsh-content-font-size`（10–22）；`typeScale` 只做倍率（`--sgt-content-size` 取基准），不写基准 | 字体与排版→「默认字体」size（`themeSize['markdown-base']`，默认 14，留空=默认）；插件**不写** `--dsh-content-font-size` | 潜在（设了角色绝对 px 就与 DSH 基准脱节） | 插件 size 留「默认 14 px」＝跟 DSH 字号；要插件管字号则 `typeScale` 让位 |
| 代码/行内代码字号与行高：`PATCH.typeScale`（`html body` 写 `--dsw-font-markdown-code*`/`code-block*` `!important`；CODE_RATIO=16/18，LINE=26/18，SMALL=24/18） | 「排版角色与组件字体」→ markdown-code / markdown-code-block「字号」列（`themeSize[...]`，默认 12/11 绝对 px）；组件「代码块」「终端块」size（`componentFonts.codeBlock/terminal.size`） | **是**：我们 token `!important` 压角色内联 | 插件管字号 ⇒ 关 `typeScale`；在插件里改角色/组件字号 |
| 代码族 `CODE_FAMILY`（Fira Code→仿宋→思源宋体→monospace）；`PATCH.fontVars`（`--ds-font-family-code !important`）+ `PATCH.codeFont`（`code,kbd,samp,pre` 元素级 `!important`） | 「等宽与终端」family（同时写 `componentFonts.terminal.family` + `componentFonts.codeBlock.family`）；角色 `themeFamily[markdown-code|markdown-code-block]`；组件走 `--dsl-code-block-content-font` / `--dsl-terminal-font` 钩子 | **是**：元素级 `!important` 压组件钩子 | 插件管代码族 ⇒ 关 `codeFont` 并让 `--ds-font-family-code`；插件里「等宽与终端」选同栈 |
| 代码块头部（语言标签/标题）：`PATCH.codeHeader`（`[data-code-block-banner]` 15/18 字号、22/18 行高） | 「组件字体→代码块」size 同时写 `--dsl-code-block-banner-font` 钩子（codeBlock dslHooks 含 banner） | **是**（两边都改 banner） | 插件开 fontCustom ⇒ 关 `codeHeader` |
| 侧栏字族 `SIDEBAR_FAMILY` + `PATCH.sidebarFont`（sidebar/rightbar 根重算 27 个 `--dsw-font-*` 简写 + `--dsw-font-family !important`；editorBody 例外） | **无侧栏组件**（组件白名单只有 markdown/codeBlock/terminal/table）；仅 `globalFamily` 经 `--dsw-font-family` 间接影响侧栏 | 低（我们最强；插件无对应 UI） | 无对应可改——侧栏继续归我们；不要为侧栏关 `sidebarFont` |
| 强调/粗体/标题换字面：`PATCH.typeSet`（em/i 楷体、strong/b 思源宋体、h1-h6 宋体、`font-synthesis-style:none`、`text-wrap:balance`） | **无对应**（12 角色无 em/strong；只可改 h1-h4 字号/字重/字族） | 标题族会被我们 `h1-h6 !important` 压住 | 保留；要插件管标题族则删 `typeSet` 的标题规则 |
| 行长/行高/居中：`PATCH.typeSet`（`TYPE_MEASURE_CHARS=0` 关、`TYPE_MEASURE_CENTER=true`、`TYPE_LINE_HEIGHT=1.78`；代码块/表格宽度） | **无对应**（插件不做行长/行高） | 无 | 保留 |
| 文字阴影/平滑：`PATCH.smoothing`（html,body 抗锯齿 + optical-sizing + 0.3px 伪加粗 text-shadow） | 字体与排版「文字阴影」switch（`settings.textShadow`，只作用对话正文，玻璃深浅档记忆） | 低（层级不同可并存） | 两层可并存；不要时插件里关 textShadow |
| 表格：`TABLE_PATCH=false`（T17 试跑已关）、`PATCH.tableWide`（`.md-table-wide` 宽度/断行/暗色边框）、`TYPE_TABLE_CHARS=0` | 组件字体「表格」（`componentFonts.table` size/weight/family）；`settings.tableReadability`（默认 true）；无宽度补丁 | 无（宽度不重名） | 保持关；表格字体可由插件管 |
| KaTeX：`PATCH.katex`（\text{} 走 SERIF/CODE） | **无对应** | 无 | 保留 |
| 会话标题 crumb / 编辑日志卡：`PATCH.crumb`、`PATCH.changedFiles` | **无对应**（组件白名单无这些） | 无 | 保留 |
| 配色/主题：我们的补丁不写颜色；主题来自 DSH 外观 / skin-center 皮肤 | 主题与配色：`themeMode`(light/dark/glass)/`glassScheme`/`glassThemeBase`/`accent`+`uiColorCustom`+`uiColor*5`/`themeColors` 5 级/`themeDarkSeparate` | 主题接管/锁外观行见 §16.1；与字体补丁不交叉 | 见 §16.4 待决策 |
| 配置形态：PATCH 开关 + 常量编译在 `lib/client.js`（无用户配置文件） | 整机预设/字体集为 JSON（`fontsets/<id>.json`、`glass-presets/*.json`，可导出/导入） | 口径不同 | 自建探测器读它的 JSON + 运行时信号 |

### 16.7 裁定（2026-12-16，用户）：字体自定义不让位 —— 关掉它、我们硬性接管

- **不让位的理由**：壁纸引擎 1.5.4 的字体系统承载不了我们的**公文多字体并行**——只有 `globalFamily`（单族键，fallback 固定为宿主快照）+ 12 个角色（`themeSize`/`themeWeight`/`themeFamily`）+ 4 个组件（`componentFonts` 仅 markdown/codeBlock/terminal/table），`themeFamily` 只认内置族或 `sys:<本机字体>`；**没有**多字体并行口径（正文 Source Serif / 中文仿宋 / 强调楷体 / 粗体思源宋体 / 标题宋体 / 代码 Fira Code 各走各的），也**不支持**用户注入自定义 CSS。
- **原方案取消**：此前「拟造一份插件字体配置把我们的配置映射进去」的想法作废（未落盘、未改任何 `~/.dsh-wallpaper-engine/config.json` 或 fontset）。
- **落地口径**：壁纸引擎的 `settings.fontCustom` 必须保持 `false`（切正前检查，数据目录迁到 `<domus>/wallpaper-engine` 后检查新 home 那份）；我们的 `dsh-suigintou-ui-patches` 字体补丁**硬性接管**：`fontVars`/`typeScale`/`codeFont`/`codeHeader`/`fontFace`/`typeSet`/`sidebarFont` 全部照旧，不因插件启用而让位。
- **万一插件 fontCustom 被打开**：**只打印警告到 stderr**，提示字体层会与公文排版错乱的风险；**不做强行修复**（我们也不知道该怎么强行解决）。落点：自建探测器的宿主半区（或 `dsh-suigintou-ui-patches` host 侧）检测 `config.json` 的 `settings.fontCustom === true` 时向 stderr 打一行警告。**本轮未实现**，记后续。
- **公开仓标注**：以后同步公开仓时须写明此兼容问题（壁纸引擎插件字体自定义与公文多字体并行不兼容 → 必须关 `fontCustom`、由本包硬性接管；若被打开只警告）。已记入 `用户笔记/部署/DSH公开仓-合集仓与导出管线.md` 待办第 6 条。

### 16.8 归属划分（2026-12-16）：玻璃/主题/配色让给插件，字体与排版本体归我们

- **让给插件的**（我们补丁从来不写这些令牌，天然无冲突）：
  - 壁纸层、玻璃 UI 全套（背景/模糊/透明度/边框/可读性地板/薄纱/侧栏玻璃/设置窗玻璃/圆角/主题基底/内圆角 Beta），以及扩展（吉祥物/头像/点击与拖尾/视差/性能悬浮窗）；
  - 主题与配色：`themeMode`（glass/light/dark）、`glassScheme`、`glassThemeBase`、全局 UI 配色 `accent` + `uiColor*5`、文字颜色角色 `themeColors` 5 级、`themeDarkSeparate`。
  - 后果（接受）：插件启用时，主题管理走「设置 → 壁纸引擎 → 外观 → 主题与配色」；DSH 原生「设置 → 通用 → 外观」被插件锁住＝既定事实（不再当缺陷处理、不做覆盖锁 CSS 的补丁）。
- **仍归我们的**：字体层全部（`fontVars`/`fontFace`/`typeScale`/`codeFont`/`codeHeader`/`sidebarFont`，插件 `fontCustom` 必须 `false`，检测到 `true` 只打 stderr 警告，见 §16.7）；排版本体（`typeSet`：行长/行高/居中/强调楷体/粗体思源宋体/标题换字面）；表格宽度（`TABLE_PATCH=false` 暂关）；`crumb`；`changedFiles`；`KaTeX`；以及 DSH 的「字号大小」设置（`ui-theme.fontSize`，插件不写 `--dsh-content-font-size`，我们的倍率继续吃它）。
- **两个未决边界（留待实测/后续裁定）**：
  1. 插件默认 `themeMode='glass'` 且**没选壁纸也接管主题**（`settings.id=''` 时同样）；是否接受「无壁纸时也走玻璃主题」，或要求无壁纸时回到 DSH 原生 dark/light（插件自身不提供这个条件逻辑）。
  2. 与 skin-center 的互抢：皮肤在台时插件按契约让路（清壁纸、关玻璃、还主题），但锁外观行 CSS 无门控仍然锁着；皮肤中心自己的浅/深按钮调 `theme.setTheme` 会被插件的 reassert 抢回——两者同时启用时的实际表现需在试跑里选一款皮肤验证（当前 skin-center `active: null`）。

- **裁定（2026-12-16 用户）**：① **接受**「无壁纸也玻璃主题」（`themeMode='glass'` + `id=''` 时也接管，不改）；② skin-center 互抢**升级后实测行为再说**——列为升级后验收项（选一款皮肤看：锁外观行是否还在、皮肤中心浅/深按钮是否被抢回、插件是否让路）。

## 17. 核对（2026-12-16）：自写插件兼容性 + 剩余未定项

### 17.1 自写插件兼容核对（针对 v0.3.0-rc.2）

| 插件 | 结论 | 依据/动作 |
|---|---|---|
| `@deepseek-ai/dsh-tool-session-info`（0.3.0-rc.2，本仓自写） | **兼容**（静态/模块加载级） | 已复制进 rc.2 检出并重建；旧 home 的 `file:` 路径已改指向 rc.2 检出；`node_modules/@deepseek-ai/dsh-tool-session-info` 已装 0.3.0-rc.2；`import()` 成功（`name=tool-session-info`、`apply` 存在、`inject=['tools','systemPrompt']`）；`defineTool`/`ctx.tools.register`/`ctx.systemPrompt.variable`/`exec.agent` 均在（§15.3 T11）；`PROGRAM_DIR` 指向新检出。**待实测**：`session_info()` 真调一次。 |
| `dsh-old-session-toolface-guard`（host，自写） | **兼容** | `@deepseek-ai/schemastery` 3.20 的默认导出与 `z.union` 均可用；`llm/stream` 仍在（`GenerateOptions.sessionId` / `toolHistory` 仍在）；`agent/pre-step` 仍在；`ctx.get('sessions')` + `sessions.get()` + `Session.header`（含 `createdAt`/`isSeeded`）仍在；`ctx.on(..., {global,prepend})` 受支持。`repairMode: observe` 不触 `tools.schemas()`；`series` 分支按 §15.3 T5 已死（未启用）。 |
| `dsh-prompt-section-allowlist`（host，自写） | **能加载/能工作，但 keep 名单旧** | `system-prompt/assemble` 签名仍为 `(assembly, context, next)`，`PromptPresentation.sections[].name` 仍在；`inject=['systemPrompt']` 有效。**行为差**：默认 keep 名单没含 0.3.0 新段（至少 `tool:goal`、`tool:lsp`、`plan:status`），会被静默丢掉——待裁定是否补（§17.2 第 5 条）。 |
| `dsh-suigintou-ui-patches`（host+client，自写） | **兼容**（试跑实测） | host 字体路由实测 200（426,716 B + immutable/etag）；client 已进试跑 `__DSH_BOOT__.entries`（`id: dsh-suigintou-ui-patches`），`window.__ModuleLoader__.load({id,factory})` 形态仍被接受；试跑日志无 `disabling profile plugin`（preflight 未拦）；引擎门 `>=0.1.1-rc.1` 在 `includePrerelease:true` 下通过。仅试跑 home 改过 `TABLE_PATCH=false`。 |

补充：兼容性门（`plugin-compatibility.ts`）的 `satisfies` 带 `includePrerelease: true` ⇒ 本地插件的 `>=0.2.2-rc.1` / `>=0.1.1-rc.1` 对 `0.3.0-rc.2` 判定为 true；`session-info` 的 peer `workspace:*` 也按当前运行版本折算，通过。试跑实例（9013）无插件屏蔽日志。 |

### 17.2 剩余未定/待办（截至 2026-12-16 试跑在跑）

**切正前执行（已定，未做）**
1. 试跑目测余项（用户）：插件页 bundle 数、皮肤 `navia`/`war-thunder`、T17 宽表（`TABLE_PATCH=false`）、T7 composer 折叠回归、`session_info()`/`lsp`、侧栏。已确认：历史会话标题/可打开、Markdown 粗体+code、@ chip。
2. 壁纸引擎：数据目录迁 `<domus>/wallpaper-engine` + 启动器注入 `DSH_WE_DATA_DIR` + `当前配置.toml` 加注（§16.5）；确认 `settings.fontCustom=false`（§16.7）。
3. `try_port_from = 9008` 撞你 Windows 侧 9008 服务（今早 `--try` 首次就 EADDRINUSE 失败）——待定：改 `try_port_from`（如 9011）还是修空闲端口探测。
4. 切正本身：改 `当前配置.toml` version → `v0.3.0-rc.2` → `cutover.sh --dry-run` → `--to-ver`（未做；现役 9007 未动）。

**需裁定（不阻塞切正，但会悄悄改行为）**
5. `dsh-prompt-section-allowlist` 是否把 0.3.0 新段补进 keep（候选：`tool:goal`、`tool:lsp`、`plan:status`；不补＝这些段被静默过滤）。
6. `apply_patch` 默认跟随 `edit`（alpha.2）：是否在 tool-fs 行设 `applyPatch: false` 保留旧行为。
7. `bundle-row-package-selection`：用 `dsh --dump-config` /equivalent 核对 base 行加载的包（§15.5）。
8. 自建「壁纸引擎开关探测器」是否落地；字体 `fontCustom=true` 的 stderr 警告尚未实现（§16.7）。
9. 是否给上游报 issue（锁外观行 CSS 无门控 / 升级默认 glass 接管 / skin-yield 不撤锁）。
10. probe 残留：链接层 2 个 unresolved 旧包名；`better-sidebar 0.35.1`（peer react ^18）在 React 19 下的表现；外部链接 WARN。

**待实测/升级后**
11. skin-center × 壁纸引擎互抢（升级后选皮肤实测，§16.8）。
12. T11 `session_info()` 实际调用；T12 `session_event_search` / `openAt` 处置（仍未定，§8.3 说不预设结论）；T18 CUA 研究（12-17/18）。
13. `dsh-old-session-toolface-guard` 的 `series` 死分支：删或留（观察模式不受影响）。

### 17.3 已办（2026-12-16）

- **allowlist 补 0.3.0 新段**：新 home 的 `profiles/web/cordis.patch.yml` 末尾新增 `- id: prompt-section-allowlist` 覆盖块（`keep` 16 条：原 11 条 + `tool:goal` / `tool:lsp` / `tool:schedule` / `tool:session-query` / `plan:status`；`keepPrefixes` 保持 `mcp:` / `mcp-`）。YAML 解析通过；试跑重启后无 `disabling profile plugin` 且正常监听（9013，pid 286650，记录 20261216.091826-PID286641）。
- **System Prompt 新增排版强调段**：5 个 persona（coding / scifi / fantasy / academic / general）各插入一节 `# 排版强调的语义（别乱用粗体/斜体）`，锚在 `# 交流风格` 之前。内容：粗体→思源宋体、斜体/强调→楷体、标题→宋体；粗体只留给真正要强调的关键词/结论（同段至多一处），禁止整段/逐条加粗、禁止拿粗体当标题或分隔线；斜体同理；行内 code 只用于代码/标识符/命令/路径/文件名/字面量，引用用 `>` 或「」。
- 试跑地址（已重启生效）：`http://127.0.0.1:9013/?token=PiD5tWpksLrStRtXNv0QIymwWacRBWGyVCjlDsQMzuU`（现役 9007 未动）。
- 注意：源预设 `patches/0.1.7-agent-presets/*.patch.yml` 是 0.1.7 旧件（早于 0.2.x 的 persona 扩写），**未改**；以 profile 的 cordis.patch.yml 为准。

## 18. 2026-12-16 收尾改动与切正状态

### 18.1 已落地（试跑已停；仅现役 9007 v0.2.2-rc.1 在线）

- **试跑验收**：用户「基本过关」，目测余项切正后继续看（已确认历史会话、Markdown 粗体+code、@ chip）。
- **端口挑法（start-web.py）**：`pick_try_port()` 先用 curl + TCP + ss 探 `try_port_from`（9008 被 Windows 侧服务占：实测 `port_responds(9008)=True`）→ 被占就用 PRNG 在 10000–65535 摇到空端口（实测 9008→56506、9013 在线时→60176）。
- **壁纸数据目录**：`start-web.py` `build_instance_env()` 注入 `DSH_WE_DATA_DIR = <home>/wallpaper-engine`；`当前配置.toml` 的 `try_port_from` 注释更新、环境变量一节加注 `DSH_WE_DATA_DIR`；`~/.dsh-wallpaper-engine`（90 M）已 mv 到 `dsh-domus-0.3.0-rc.2/wallpaper-engine`；核对 `fontCustom=false`、`themeMode=glass`。
- **T12 处置**：新 home profile 中 `tool-session-query` 行 `disabled: true`（内置 5 个 session_* 工具停用）；`session-query-sqlite` 的 `openAt: never`（服务仍注册，sessionController 不依赖索引；不建索引、不再 30s 超时；检索走 MariaDB MCP）。试跑 09:36 启动正常，`cache/session-query.sqlite` 未被再打开。
- **壁纸引擎探测器 + stderr 警告**：`dsh-suigintou-ui-patches/lib/index.js` 新增 `detectWallpaperEngine()`（profile bundle/node_modules + `DSH_WE_DATA_DIR/config.json`）：启用打一行 stderr 状态；`fontCustom=true` 再打一行错乱风险警告（不强改）。实测：试跑日志有 `[sgt-we-detector] 壁纸引擎已启用（themeMode=glass, fontCustom=false）…`；伪造 fontCustom=true 能打警告。客户端不再分支（主题/玻璃归插件、字体归本包，无竞争规则）。
- **guard 死分支删除**：`dsh-old-session-toolface-guard/lib/index.js` 删掉 `repairMode='series'`（`attachSeriesRestart` + Config union + apply/llm-stream 分支），留注释记历史；`node --check` 过、硬链接已复原。
- **`--dump-config` 核对**：exit 0；300 行无重复 id；allowlist 覆盖块（16 keep）、`tool-session-query disabled: true`、`session-query-sqlite openAt: never` 均生效；删除 profile 里 `office-to-pdf` 的 stale `disabled` 行（0.3.0 无此 entry，之前 `entry not found` 警告已消）。
- **上游 issue**：暂不报（2026-12-16 用户裁定：是功能设计非 bug，不是人人有书法品味要求）。
- **`当前配置.toml`**：`version = "v0.3.0-rc.2"` 已改。

### 18.2 切正（须在用户自己的终端执行 —— cutover.sh 拒绝在 DSH 会话里跑）

- 已 dry-run（`--force`）：源在线 pid 97125/97126（旧主实例）；差异：sessions 更新 2、attachments 新增 1178、dsh-session-archive 更新 1、projcache 更新 3（待搬 1184 / 一致 956）。加 `--apply` 前必须先停双方（脚本会停旧主实例）。
- 因 config version 已提前改成 rc.2，cutover 必须显式 `--from`：
  ```
  cd ~/deepseek-harness && ./tools/cutover.sh --from dsh-domus-0.2.2-rc.1 --to-ver v0.3.0-rc.2 -y
  ./start-web.py            # 前台起主实例（或 --background）；DSH_WE_DATA_DIR 已自动注入
  ```
- 回滚：`python3 tools/port-conversations.py --restore backups/port-conversations-<时间戳>` + config version 改回 `v0.2.2-rc.1` + 把 `dsh-domus-0.3.0-rc.2/wallpaper-engine` mv 回 `~/.dsh-wallpaper-engine`。

## 19. T19（2026-12-16 新建）：自造假 `session-query-sqlite`（MariaDB 后端）可行性

**动机**：T12 已把内置 SQLite 索引关掉（`tool-session-query` 停用、`session-query-sqlite` `openAt: never`）。我们的会话全文检索已有 MariaDB 栈（melquiades / omnia_search / session_grep_quote 等）。问题：能否自写一个 provider 提供同名 `sessionQuery` 服务，让 DSH 内置的会话检索/列表/引文等消费 MariaDB，而不是 SQLite？

### 19.1 0.3.0-rc.2 源码事实（`原始代码研究/v0.3.0-rc.2`）

- **服务契约**：`@deepseek-ai/dsh-session-query`（0.3.0-rc.2）导出 `SessionQueryEngine extends Service`，构造 `super(ctx, 'sessionQuery')`，`static inject = ['sessions', 'sessionProjections']`。基类**已实现** exact reads / `listSessions` / `traceSession` / `observeSession` / `getListMetadata` / `readSurface`（基于 `sessions` / `sessionProjections` / 持久化日志），只把 **`searchSessions` / `searchEvents` 留 abstract**（`packages/session-query/session-query/src/index.ts:102,149,172,183,193,329,346`）。⇒ 可继承基类只覆写两个抽象搜索方法；exact 行为与 lineage 不用重写。
- **现役实现**：`SqliteSessionQueryEngine extends SessionQueryEngine`（`packages/session-query/session-query-sqlite/src/index.ts:203`，`static inject = ['sessions','sessionProjections']`），服务名同为 `sessionQuery`；`openAt: never` 时搜索报 `SESSION_QUERY_SEARCH_DISABLED`，服务本身仍在。
- **消费方**（都依赖 `sessionQuery` 服务在场）：`session-controller`（inject 含 sessionQuery；用到 `observeSession` / `traceSession` / `listSessions` / `getListMetadata` / `readSurface`）、`session-reference`、`skill-catalog`、`agent`。
- **插件侧**：`@deepseek-ai/dsh-tool-session-query` 的 5 个工具（session_search / session_event_* 等）调用 search/read/trace；现已在 profile `disabled: true`。

### 19.2 候选方案

1. **薄适配（推荐先试）**：新建本地 host 插件（如 `dsh-session-query-mariadb`），`class MariadbSessionQueryEngine extends SessionQueryEngine`（import `@deepseek-ai/dsh-session-query`），只覆写 `searchSessions` / `searchEvents` → 查询 MariaDB（把 cursor / filters / snippet 形状映射过去）；profile 里把 `session-query-sqlite` 行 `disabled: true` 并挂我们的行，保证 `sessionQuery` 在 `session-controller` 激活前提供。
2. **只提供 disabled 服务**：不查 MariaDB、搜索继续报错（= 今天 `openAt: never`，价值≈0）。
3. **先扩 MariaDB 索引**：如果 MariaDB 会话表没覆盖 event 粒度 / workspace 归属，可能得先扩 melquiades 的 harvest 索引（60s 延迟）。

### 19.3 动工前必须先查清

- `searchSessions` / `searchEvents` 的精确入参/返回类型、filter 语义、cursor 世代、snippet 形状、abort signal（看 `packages/session-query/session-query/src` 的 types/filters/sources）。
- **授权 / workspace 边界**：官方 provider 只允许当前 workspace 的会话检索（`tool-session-query` 明写 workspace-authorized）；MariaDB 里跨 workspace 的数据必须按同一口径过滤，否则是越权泄露（必须有负对照测试）。
- MariaDB 现有表能不能对上：melquiades 侧 `dsh_message` / `draftpad` / `dsh_compaction` 等表结构，是否含 sessionId / workspace / seq / role / content / 时间；harvest 延迟（60s）对新会话的影响；中文/Unicode 检索（我们自己的 bigram 栈 vs MariaDB fulltext）。
- provider 接线：`session-query-sqlite` 行是否可 `disabled: true` 而不破坏 `sessionController` 激活（它 inject sessionQuery）；继承 `Service` + `super(ctx,'sessionQuery')` 是否足够 provide；基类 `Service.init` 会注册 list metadata projection，必须 `super[Service.init]()`。
- 失败模式：MariaDB 连不上时搜索明确报错（不挂住），不拖垮 sessionController / 会话创建 / cancel。

### 19.4 验收判据（若动工）

1. 新 home 试跑：sessionController / 会话创建 / cancel 正常，无 `sessionController is unavailable`；
2. 重新启用工具后，`session_event_search` / `session_search` 返回 MariaDB 命中：中文查询、cursor 翻页、snippet 形状正确、耗时秒级（不得 30s 超时）；
3. 越权：别的 workspace 的会话不可见（负对照）；
4. 最新事件延迟与 harvest 同口径（≤60s），并在文档写明；
5. 关闭 MariaDB 时搜索明确报错、其余服务存活（fail-loud）。

**优先级**：探索性，不阻塞升级；窗口后先做 19.3 前两项静态核对再决定是否动工。

## 20. 第三方插件上游核对（2026-12-16，v0.3.0-rc.2 切正后；只核对，未装）

方法：npm view 最新版 + GitHub 源查提交；候选 tarball 到 `/tmp/.dsh-tmp/upd/`；逐个跑 `tools/check-plugin-compatibility.mjs --checkout 原始代码研究/v0.3.0-rc.2 --manifest`；比对 cordis.patch / package.json / client.inject / profile 覆盖行。

### 20.1 有更新的（建议升级）

| 包 | 已装 → 最新 | 兼容判据 | 适配 / 注意 |
|---|---|---|---|
| dsh-context | 0.81.2 → **0.95.3** | engines.dsh 含 `>=0.3.0-rc.2`；README 明写 0.3.0-rc.2 已验证；gate ✅ | cordis.patch 不变；client inject 无新增（同旧 6 个）；无 profile 覆盖。首次启动可能自动把 `session_projcache` 旧 `contextTimeline` ver36 压成 head-only ver37（自带迁移日志） |
| dsh-industry-research | 0.3.23 → **0.3.37** | engines.dsh `>=0.2.2-0 <0.4.0-0`；README 明写 dsh-v0.3.0-rc.2 核验（12-15）；gate ✅ | cordis.patch 新增默认 `skillsLocale: zh`、`reportLocale: zh`、`track.storeSnapshots: true`、`maxSnapshotBytes: 1e6`（合口径，无需覆盖）；新增 client toolview（inject locale/renderer/conversation/tool，rc.2 均有）；新增 `industry_source`、RSS/feed、后台 jobs、可选 officeKit（缺席优雅退化）、可选 `/industry-research`；0.3.35 已做 0.3.x 审计对齐 |
| dsh-research-report | 0.3.30 → **0.5.0** | engines.dsh `>=0.2.2-0 <0.4.0-0`；README 明写 dsh-v0.3.0-rc.2 核验；gate ✅ | cordis.patch 新增默认 `includeEvidence: bound`、`maxBundleBytes`、`maxSourceFileBytes`、`signingKeyPath`、`advisoryEnabled: false` 等；**相对 ledgerRoot/reportRoot 改为按调用会话 workspace 解析**（会话 cwd 是 harness 根；无既有 `.research-ledger`/`research-reports`）；`sessionRef` 走 `ctx.sessionQuery.readSession`（基类有，openAt never 仍可用）；新 client 卡 inject locale/slots/tool 都在；peer `dsh-data-quality` 是 optional |
| dsh-session-insights | 0.7.0 → **0.10.1** | engines.dsh `>=0.3.0-rc.2`；README 明写要求 DSH >=0.3.0-rc.2 / Node ^24.22.3||>=26.13.1（26.14 ✓）；gate ✅ | cordis.patch 不变（row id `session-insights`）；无 client inject；源码只用 `sessionQuery.listSessions` / `observeSession`（不碰 search；openAt never 无碍）；无 profile 覆盖 |
| dsh-linkdigest（github 源） | **ea7178ee → 6aade29**（main，12-15） | package.json 无 diff；cordis.patch 仅注释 diff；gate ✅（dsh.engines.dsh `>=0.1.2-rc.1`） | 纯 MCP 配置 + skills：skills 1 → **50** 个（新增/更新 remake-reference、对标账号、直播评论等），README/server.json 更新；无运行时 API 适配 |

### 20.2 无更新的（已最新，维持现状）

| 包 | 已装=最新 | 兼容性备注 |
|---|---|---|
| @changfenhuang/dsh-annotation | 1.4.11 | gate ✅；无 engines.dsh（peer cordis ^4.0.1 涵盖 4.2）；已加载 |
| @linxin666/dsh-client-ui-session-id | 0.4.27 | `dsh.engines.dsh >=0.3.0-rc.2` ✅ |
| @linxin666/dsh-web-all | 0.4.27 | `dsh.engines.dsh >=0.3.0-rc.2` ✅；子包全部钉死 0.4.27 |
| @perrylink/dsh-plugin-kit | 0.1.26 | gate ✅（但 engines.dsh `>=0.2.1-0 <0.3.0`，靠 rc 预发布语义过）。bundle patch 是空数组 `[]`（纯库，不挂行）⇒ 运行时无关；**0.3.0 正式版会过不了 preflight，需上游或届时处理** |
| dsh-better-sidebar | 0.35.1 | engines.dsh `>=0.3.0-rc.1 <0.4.0` ✅；peer react 仍写 `^18.2`（宿主 React 19.3.1），靠 engines.dsh 放行；配置键 `agentOpenTools`/`workspaceFence` 在 0.35.1 仍有效；试跑已加载 |
| dsh-deepread | 1.0.1 | gate ✅；无 engines.dsh，peers 为 `*`；无更新 |
| dsh-plugin-wallpaper-engine | 1.5.4 | engines `^0.2.0-rc.1 \|\| ^0.3.0-rc.1` ✅；口径见 §16 |
| dsh-security-pack | 3.0.5 | engines `>=0.2.0-0 <0.4.0-0` ✅；peer 区间旧（<0.3.0-0）但 engines.dsh 优先，预检放行 |
| dsh-omnibus-search | 0.1.0（link:<挂载d>:/.../melquiades） | 本地 link 源无远端；melquiades 工作树干净（master b552080）；gate ✅ |

### 20.3 适配项与风险

- **allowlist 顺带发现**：`dsh-research-report` 注册的 `dsh-research-report:workflow` 段（旧 0.3.30 也注册）目前被 `dsh-prompt-section-allowlist` 静默过滤；若希望研究引擎工作流提示进入模型，需加进 profile allowlist 的 `keep`（`dsh-context:prompt-prefix/suffix` 默认空，无需处理）。
- **0.3.0 正式版地雷**：`dsh-plugin-guide`（最新 0.5.12 仍声明 `>=0.2.2-0 <0.3.0`，最近核验 0.2.3-alpha.1，纯技能包）与 `@perrylink/dsh-plugin-kit`（`<0.3.0`）届时会被 preflight 判不兼容；plugin-guide 0.4.3→0.5.12 只是文档更新（SKILL 58→68 行、新增 security 段），当前 rc.2 能过但非 0.3 支持，建议等上游或按需升。
- **升级命令**（待点头后执行；会改 profile package.json / pnpm-lock，需重启主实例；先备份）：`DSH_HOME=$PWD/dsh-domus-0.3.0-rc.2 ./bin/dsh plugin --profile web add dsh-context@0.95.3 dsh-industry-research@0.3.37 dsh-research-report@0.5.0 dsh-session-insights@0.10.1`；`dsh-linkdigest` 用 pnpm update / 指定 commit 6aade29；若 `minimumReleaseAge` 拦截需往 `profiles/web/pnpm-workspace.yaml` 的 `minimumReleaseAgeExclude` 追加。

### 20.4 已执行升级（2026-12-16 10:18–10:24，用户指示「备份然后升级」）

- **备份**：`backups/plugin-upgrade-20261216-101813/`（package.json / pnpm-lock.yaml / pnpm-workspace.yaml / cordis.patch.yml + `profile-web-node_modules.tar.zst` 94M）。
- **升级结果**：dsh-context 0.95.3、dsh-industry-research 0.3.37、dsh-research-report 0.5.0、dsh-session-insights 0.10.1、dsh-plugin-guide 0.5.12（用户口径：DSH 长期只有 alpha/rc，不按「正式版」等上游）。pnpm 写入精确版本号；自动追加 3 条 `minimumReleaseAgeExclude`（industry-research@0.3.37 / research-report@0.5.0 / session-insights@0.10.1）。
- **linkdigest**：pnpm 解析 github: 时对 github.com HEAD 超时（UND_ERR_HEADERS_TIMEOUT），改用 codeload tarball URL 安装 pinned commit `6aade29234a648637d923ba23c9ad3749572938b`（package.json specifier 相应变成该 URL；skills 1 → 50）。
- **适配改动**：profile allowlist `keep` 追加 `dsh-research-report:workflow`；当前会话 System Prompt 已出现该段与新工具（industry_source / research_trail / session_insights_prepare 新签名）。
- **验证**：`check-plugin-compatibility` 89 包全过；`check_patch_layers` 293 id 无重复；`check-profile-links` 无 FAIL（1 项已知外部 WARN）；`--dump-config` exit 0，新插件行与新默认配置均合成（industry-research skillsLocale/reportLocale=zh、storeSnapshots=true；research-report includeEvidence=bound 等）；pnpm peers check 仅有既有的 cordis 等宿主提供型 peer 警告。
- **待做**：主实例完整重启（前台终端 Ctrl+C 后 `./start-web.py`）+ 浏览器刷新，以加载新的客户端半区（新 toolview 卡片等）；重启时启动守卫会复核。

## 21. 迁移缺口：`storages/workspace.json` 的归档/置顶名单未随 home 迁移（2026-12-16）

- **现象**：升级 0.3.0-rc.2 后，原先在侧栏归档/隐藏的旧会话全部重新出现（用户发现）。
- **根因**：归档/置顶状态存在 `storages/workspace.json` 的 `global.archivedSessionIds` / `pinnedSessionIds`（0.2.2-rc.1 与新 home 同 schema `unit version=2`）。旧 home 有 archived **72**、pinned **2**；新 home staged 时只复制 `storages/session_projcache`（`tools/stage-upgrade-home.py` `COPY_STORAGES`），`tools/port-conversations.py` 的 `TREES` 只有 `sessions / attachments / dsh-session-archive / storages/session_projcache`，不含 `storages/workspace.json`；新 home 首启自己生成了空名单的 workspace.json（workspace ID 也重新生成）。⇒ 不是新版 UI 策略变化，是迁移漏了该文件。
- **已恢复**：把旧 home 的 arch 72 / pinned 2 合并写回 `dsh-domus-0.3.0-rc.2/storages/workspace.json`（全部 id 在新 home sessions/workspaces 中均存在）；备份 `backups/workspace-archive-restore-20261216-111357/`（新 home 改前 + 旧 home 原件）。**需重启主实例**才让内存中的 workspaceRegistry 读到；重启前别在 UI 做归档/置顶操作（内存态空名单可能写回覆盖）。
- **下次升级建议**：`port-conversations.py` 对 `storages/workspace.json` 做字段级合并（至少 `global.archivedSessionIds`、`global.pinnedSessionIds`；workspace 表按新 home 生成的不动），或在迁移清单补该文件并验证 workspace 归属；验收：旧 home 归档数 == 新 home 归档数。

## 22. 旧版本 0.2.1-rc.2 退役清理（2026-12-16）

- 删除旧 home `dsh-domus-0.2.1-rc.2`（1.2G）与旧检出 `原始代码研究/v0.2.1-rc.2`（2.3G）。删前核验：旧 home 的 142 个会话、354 个附件在 0.2.2-rc.1 / 0.3.0-rc.2 中均存在；当前 home 的本地包/皮肤为旧 home 超集；无进程引用。
- 清理 `.pnpm-store/v11/projects/` 中指向这两处的两条 pnpm project 符号链接。
- 工具接线清理：删除一次性 `tools/upgrade-0.2.1-prep.sh`；`tools/stage-upgrade-home.py` 与 `tools/sync-home-data.py` 去掉写死的 0.2.1→0.2.2 默认值，改为 `--src/--dst` 必填；`pyrightconfig.json` 去掉旧 home 排除项；`tools/cutover.sh` 用法示例改现版本。
- 保留：0.2.2-rc.1 home（回滚点）、版本信息说明 `v0.2.1-rc.2.toml`（历史台账，同 0.1.7/0.2.0 旧条目）、历史笔记；当前 home `cordis.patch.yml` 的迁移标记 `0.2.2 迁移物（staged-from-0.2.1-rc.2）` 是预检 marker 的一部分，不能删；`.pnpm-store` / lockfile 里上游依赖版本区间中的 `0.2.1-rc.2` 属于包元数据，未动。

