# 任务书：用 MariaDB 后端接管 DSH 的 `sessionQuery` 搜索能力（T19）

**日期**：2026-12-16  
**接收方**：管理 MariaDB / melquiades MCP 的工作区  
**来源工作区**：`$HARNESS`  
**对接版本**：DSH `v0.3.0-rc.2`，home `dsh-domus-0.3.0-rc.2`  
**源码参考**：`原始代码研究/v0.3.0-rc.2` 下的 `packages/session-query/session-query`、`packages/session-query/session-query-sqlite`、`packages/experimental/tool-session-query`  
**关联票**：`用户笔记/升级/DSH-下一次升级-作业票.md` §19（T19）

## 1. 为什么要接管

DSH 内置的会话全文检索后端是 `@deepseek-ai/dsh-session-query-sqlite`。本部署里它在**首次搜索时整库重建索引**，重建耗时超过工具 30 s 超时，被掐断后索引仍是空的，于是每次再搜都从零重来（`cache/session-query.sqlite` 的 `persisted_docs` 长期 0 行）——不是查询慢，是永远无法完成首次索引。

目前现役 profile 已采取的临时处置：

- `session-query-sqlite` 设为 `openAt: never`：服务仍注册，但搜索直接报 `SESSION_QUERY_SEARCH_DISABLED`；
- `@deepseek-ai/dsh-tool-session-query` 整行 `disabled: true`：内置 5 个工具（`session_search` / `session_event_search` / `session_trace` / `session_event_trace` / `session_event_read`）当前不可用。

本任务要的是：**由 MariaDB 侧提供一个新的 `sessionQuery` 后端（host 插件）**，搜索改走 MariaDB，让内置会话检索工具重新启用并可用，彻底不再依赖 SQLite 索引。

## 2. 分工与边界

**接收方（MariaDB / MCP 工作区）负责**：

- 实现并交付一个 DSH host 插件（包名自定，例如 `dsh-session-query-mariadb`），提供 `sessionQuery` 服务；
- 数据映射、复用哪些既有表/索引、是否需要补查询能力，全部由该工作区自行决定，本任务书不规定；
- 交回本工作区：插件包路径与安装方式、配置项清单、实现/验证说明。

**本工作区（DSH 侧）负责**：

- profile 接线：停用 `session-query-sqlite` 行、挂新 provider 行、重新启用 `tool-session-query`；
- 最终 DSH 集成回归验收。接收方不需要改本工作区的 profile。

> 重要：这是接管**完整的 `sessionQuery` 服务**，不只是加一个搜索接口。基类已有的精确读取、列表、过滤、追踪、表层读取等能力由继承直接复用；注册的服务名必须是 `sessionQuery`，否则 `session-controller` 等依赖方会整体不可用。

## 3. 要实现的接口形状（DSH v0.3.0-rc.2）

### 3.1 继承关系与激活

`@deepseek-ai/dsh-session-query` 导出 `SessionQueryEngine extends Service`：

- 构造：`super(ctx, 'sessionQuery')`；`static inject = ['sessions', 'sessionProjections']`；
- 基类已实现全部非搜索行为：`listSessions`、`getListMetadata`、`readSession`、`filterSessions`、`filterEvents`、`readTitleSnapshots`、`listEvents`、`readSurface`、`readEvent`、`traceSession`、`traceEvent`、`observeSession` 等，基于 `ctx.sessions` / `sessionProjections` / 持久化日志；
- 基类 `[Service.init]()` 会注册 `sessionListMetadata` 投影。子类若覆写 `[Service.init]()`，必须先 `await super[Service.init]()`；
- 基类只留了 **两个 abstract 方法**：`searchSessions` 与 `searchEvents`。新 provider 只需实现这两个；
- **启动不能因数据库不可达抛错或挂住**：服务要照常注册、让 `sessionController`、会话创建/取消等存活；连接/查询失败留到搜索调用时明确报错；
- 可参考 `packages/session-query/session-query-sqlite/src/index.ts` 的继承与配置校验写法，但不要复用它的 SQLite 索引与整库重建逻辑。

### 3.2 方法签名

```ts
class MariadbSessionQueryEngine extends SessionQueryEngine {
  static override inject = ['sessions', 'sessionProjections']

  override async searchSessions(
    request: SessionSearchRequest,
    exec?: SessionSearchExecContext,
  ): Promise<SessionSearchPage<SessionSearchHit>>

  override async searchEvents(
    request: SessionEventSearchRequest,
    exec?: SessionSearchExecContext,
  ): Promise<SessionEventSearchPage>
}
```

### 3.3 请求 / 返回类型

完整类型定义在 `原始代码研究/v0.3.0-rc.2/packages/session-query/session-query/src/types.ts`，搜索请求的关键形状：

```ts
SessionSearchRequest {
  query: string
  sessionFilters?: readonly SessionResultFilter[]
  eventFilters?: readonly SessionEventMetadataFilter[]
  limit?: number
  cursor?: SessionSearchCursor
}

SessionEventSearchRequest {
  sessionId: SessionId
  query: string
  filters?: readonly SessionEventMetadataFilter[]
  limit?: number
  cursor?: SessionSearchCursor
}

SessionSearchExecContext { signal?: AbortSignal }
```

返回形状：

```ts
SessionSearchPage<T> { items: readonly T[]; nextCursor?: SessionSearchCursor }
SessionEventSearchPage extends SessionSearchPage<SessionEventSearchHit> { session: SessionHeader }

SessionSearchHit extends SessionRecord { bestMatch: SessionEventSearchHit }
SessionEventSearchHit extends SessionEventRecord { snippet: string }

SessionRecord {
  header: SessionHeader
  live: boolean
  persisted: boolean
  formatStatus?: 'current' | 'migration-required'
}

SessionEventRecord {
  sessionId: SessionId
  seq: SessionSeq
  type: SessionEventType
  time: number                 // Unix epoch 毫秒
  surface: 'current' | 'shadowed' | 'log-only'
}
```

过滤器联合类型（数组内 AND，同一子句的 `values` 内 OR）：

```ts
SessionResultFilter =
  | { kind: 'id'; values: readonly SessionId[] }
  | { kind: 'cwd'; values: readonly (string | null)[] }
  | { kind: 'created-at'; from?: number; to?: number }   // epoch 毫秒，含端点
  | { kind: 'parent'; values: readonly (SessionId | null)[] }
  | { kind: 'availability'; values: readonly ('live' | 'persisted')[] }

SessionEventMetadataFilter =
  | { kind: 'seq'; from?: number; to?: number }
  | { kind: 'time'; from?: number; to?: number }
  | { kind: 'type'; values: readonly SessionEventType[] }
  | { kind: 'surface'; values: readonly SessionEventSurface[] }
```

`SessionSearchCursor` 是提供方自有的不透明字符串（branded type），编码方式由 provider 决定。

### 3.4 行为要求

1. **`searchSessions`**：跨会话搜索，按会话分组，每会话一条 `SessionSearchHit`；`bestMatch` 是该会话最强命中事件（`SessionEventSearchHit`，带 `snippet`）；整页按相关性确定性排序。`header` 必须是真实会话 header（`cwd` / `parentSession` / `createdAt` 等不可伪造成占位值）。
2. **`searchEvents`**：只搜 `request.sessionId` 指定会话；返回 `SessionEventSearchPage`，其中 `page.session` 是与结果同世代的真实 `SessionHeader`；目标会话不存在时按合同报 `SESSION_QUERY_SESSION_NOT_FOUND`。
3. **查询语义**：`query` 视为字面数据/字面短语（首尾空白去掉、内部空白规范化；引号、`OR`、`NEAR`、`*` 等**只能当普通字符**，绝不能拼成可执行 FTS/SQL 语法或注入）。需支持**中文与 Unicode 文本查询**，不能退回 SQLite 的 `unicode61` 依赖。
4. **过滤器先于排序**：元数据过滤器必须在排名前缩小候选；各过滤器语义严格按上面的联合类型执行（空 `values` 不匹配任何结果；范围含端点；类型/表层精确匹配）。非法过滤器、非法 limit 等按基类错误分类抛出（如 `SESSION_QUERY_INVALID_FILTER` / `SESSION_QUERY_INVALID_LIMIT` / `SESSION_QUERY_INVALID_QUERY`），不要静默忽略。
5. **`cwd` 与工作区授权**：provider 本身不做调用者鉴权（授权由 `tool-session-query` 层做：它会把调用方 `cwd` 作为 `sessionFilters` 的 `{ kind: 'cwd' }` 传入，并在拿到结果后再次核对返回的 `header.cwd`；对 `searchEvents` 会预先用基类 `filterSessions` 授权目标，再核对 `page.session`）。所以 provider 必须**精确执行 `cwd` 过滤**并返回**真实 header**，否则会漏过滤或把合法结果误判为越权。另：`session_search` 会自行排除调用方自己的会话，provider 不需要处理。
6. **分页 / 游标**：`limit` 省略时用配置默认值（建议与 SQLite 对齐：默认 20、最大 100；`snippetChars` 默认 240，按 Unicode 码点截断）；`nextCursor` 不透明，且绑定规范化后的完整请求（范围、query、过滤器、limit；会话内搜索还绑 sessionId）；最后一页不给 `nextCursor`。非法游标报 `SESSION_QUERY_INVALID_CURSOR`；语料变化导致游标陈旧按合同报 `SESSION_QUERY_STALE_CURSOR`（不要静默从头重来、重复或漏项）。工具层会在内部消费游标直到达到结果上限（默认 100），分页必须能终止。
7. **错误与取消（fail-loud）**：MariaDB 不可达/查询失败/超时必须**明确报错并尽快返回**，不得挂住，不得吞错返回空结果假装“没搜到”。搜索调用要遵守 `exec.signal`，取消时按合同抛 `SESSION_QUERY_ABORTED`；单次搜索不能逼近工具 30 s 的超时（正常应秒级）。服务激活、`sessionController`、会话创建/cancel 不能依赖数据库可用性。
8. **延迟与数据新鲜度**：必须说明搜索数据相对实时会话的延迟上界（新会话/新事件多久可搜到；例如现有收割周期 60 s 或更优），以及未索引的新会话查询时的确定行为（空页 / 明确错误），不能伪造 header。
9. **不再有首次重建死锁**：搜索直接走已有/可维护的 MariaDB 查询路径，禁止首次查询全量重建索引；也不得回退到 SQLite 或调用 `openAt: never` 路径。snippet 应为命中点附近的纯文本摘要，长度受 `snippetChars` 约束（Unicode 码点）。
10. **配置**：配置键由 provider 自定，但请在交接说明列出；建议至少支持 `defaultLimit`（20）、`maxLimit`（100）、`snippetChars`（240），其余基类配置可按需透传。

## 4. 验收判据（本工作区执行）

1. 隔离 profile / 试跑 home 挂新 provider、停用 `session-query-sqlite` 后能启动：`sessionController` 正常、可创建会话、可 cancel，无 `sessionController is unavailable`；即使 MariaDB 关闭，服务仍注册且非搜索功能存活。
2. 重新启用 `tool-session-query` 后 5 个工具都出现：`session_search`、`session_event_search` 返回符合上述形状的命中与 snippet（中文查询可用、分页正确、耗时秒级，不触发 30 s 超时）；`session_trace`、`session_event_trace`、`session_event_read` 的基类精确读取/追踪行为正常。
3. 过滤器语义正确：`id` / `cwd` / `created-at` / `parent` / `availability` 与 `seq` / `time` / `type` / `surface` 均按 AND/OR、含端点、先筛后排执行；畸形过滤器报对应 `SessionQueryError`。
4. 工作区边界负对照：只搜得到与调用方 `cwd` 严格相等的会话；别的工作区会话不可见；调用方自身会话在 `session_search` 中不出现；越权目标被工具层拒绝。
5. 新鲜度：交接文档写明延迟上界；实测新事件在下述上界内可搜到；未索引会话行为确定且 header 不伪造。
6. 关闭/阻断 MariaDB 时搜索明确报错、在限定时间内返回，不挂住；取消信号能中止；`sessionController` 与会话创建/cancel 不受影响。
7. 无 SQLite 依赖：搜索不打开/不重建 `cache/session-query.sqlite`，不回退到 SQLite 搜索。

## 5. 接收方需要交回的交付物

- provider 插件包所在路径与安装/挂载方式（或可直接安装的本地产物）；
- 配置项清单与默认值（row id/name 也请写明）；
- 交接说明：实现概述、查询语义（字面短语/大小写/中文与 Unicode 行为）、数据新鲜度与上界、未索引会话行为、MariaDB 不可用时的错误行为、已知限制；
- 验证记录：至少覆盖中文搜索、游标分页、过滤器、跨工作区负对照、MariaDB 关闭 fail-loud 这五项（可在该工作区自测并附结果摘要）。

## 6. 参考源码与相关位置

- `原始代码研究/v0.3.0-rc.2/packages/session-query/session-query/src/types.ts` —— 请求/返回/过滤器/分页类型真源；
- `原始代码研究/v0.3.0-rc.2/packages/session-query/session-query/src/index.ts` —— `SessionQueryEngine` 基类与抽象搜索方法；
- `原始代码研究/v0.3.0-rc.2/packages/session-query/session-query/src/config.ts` —— `SessionQueryError` 错误码分类；
- `原始代码研究/v0.3.0-rc.2/packages/session-query/session-query-sqlite/src/index.ts` 与 `README.zh.md` —— 现有 SQLite provider 的结构、默认值（`defaultLimit` 20 / `maxLimit` 100 / `snippetChars` 240）与行为说明（注意：不要沿用首次整库重建）；
- `原始代码研究/v0.3.0-rc.2/packages/experimental/tool-session-query/src/operations.ts` 与 `workspace-access.ts` —— 5 个工具如何调用 `searchSessions` / `searchEvents`、如何注入 `cwd` 过滤器并复核 header/授权；
- `用户笔记/升级/DSH-下一次升级-作业票.md` §19 —— T19 调查记录。
