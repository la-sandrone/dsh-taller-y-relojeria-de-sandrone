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
