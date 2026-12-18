# DSH HMR 热加载切换 `sessionQuery` 把 `sessionController` 一起带塌（事故复盘）

文件名: 用户笔记/升级/2026-12-16-dsh-hmr热加载切换sessionQuery事故复盘.md
摘要:   改运行中的 profile `cordis.patch.yml` 触发 dsh-hmr 实时重载；同时停用唯一
        sessionQuery 提供方并新增 provider，导致 sessionController 依赖不满足而停用，
        网关报 session/cancel active Service sessionController is unavailable。
状态:   已定稿（2026-12-16 事故已复现、根因已确认、恢复并以停机改名方式上线）
依赖:   上游 packages/boot/hmr/README.zh.md · packages/boot/app-boot/README.zh.md
        packages/api/session-controller/README.zh.md · packages/session-query/session-query/README.zh.md

---

## 一、现象

Profile 切到新 provider 后，DSH Web 报：

```text
typert gateway: session/cancel: active Service "sessionController" is unavailable (gateway/service-unavailable)
```

当前会话无法继续发送/取消/加载，只能紧急撤销 profile 修改并重启恢复。

## 二、依赖链

1. `SessionController` 是 Host 服务，拥有 `ctx.sessionController` 及生成的 Client `session` / `skills` Remote namespace；
   Web 的创建、历史 follow、prompt、queue、cancel 都经过它。
2. 源码 `packages/api/session-controller/src/index.ts`：

```ts
static inject = [
  'agentDefaultModel', 'agents', 'attachments', 'fileUploads', 'llm',
  'remoteAccess', 'sessions', 'sessionProjections', 'sessionQuery',
  'typert', 'typertGateway', 'workspaceRegistry',
]
```

3. `ctx.sessionQuery` 必须由一个具体 provider 插件提供；上游 `session-query` 文档明确
   「无提供方协调器或回退——组合必须挂载具体后端；没有搜索提供方注册表或回退实现」。
4. 我们的 patch 同时禁用 `session-query-sqlite`（当时唯一提供方）并新增 `session-query-mariadb`；
   新 provider 在热重载时未及时激活/导入启动失败 ⇒ `sessionQuery` 空缺 ⇒ `SessionController` 依赖不满足而停用。
   网关找不到活跃的 `sessionController`，返回 `gateway/service-unavailable`。

## 三、为什么是「诡异热加载」

上游 `packages/boot/hmr/README.zh.md`：

- DSH Web 在存在 `profileContext` 时默认启用 `dsh-hmr`（`root: []` 仍监听 profile 配置）；
- 它监视 profile 的 `cordis.patch.yml`（以及 home patch / `--patch` overlay），**编辑即重新组合并应用到运行中进程**；
- 重载会停止/替换受影响插件及依赖方；**导入或启动失败的替换版本保持未激活，旧版本不会恢复**；
- 依赖缺失的条目「继续等待；补上缺失的提供方后可以激活」。
- 链接包目标也在 profile 重组合的比较范围内；在运行中改 linked plugin 文件同样可能触发替换。

因此，**在 DSH 运行时改 profile `cordis.patch.yml` 不是无害保存，而是一次 live 配置切换**。

## 四、正确操作

1. 切换 `sessionQuery` 这类核心服务提供方前：先停 DSH；或在隔离 profile/home 中完整验证。
2. 本次采用 `.old` / `.new` 两份 `cordis.patch.yml`：停机后 `mv cordis.patch.yml.new cordis.patch.yml` 再启动；
   回滚同理 `mv cordis.patch.yml.old cordis.patch.yml`。**不要在运行中改名/写入 profile。**
3. 切换前验证新 provider 真的提供等价服务：Cordis Context 中 `ctx.get('sessionQuery')` 为
   `MariadbSessionQueryEngine`，`instanceof SessionQueryEngine` / `Service`，基类 `listSessions`、`filterSessions`、
   `readSession`、`readSurface`、`traceSession`、`traceEvent`、`readEvent` 等方法齐全，`searchSessions/searchEvents` 存在。
4. 桥 `/health` 确认含 `/session-query/{sessions,events,generation}`；上线后实际调用 `session_search`、
   `session_event_search`、`session_trace`、`session_event_read` 验证。
5. 符号链接安装时还需插件目录内 `node_modules` 可解析 peer 依赖；该本机 symlink 不进发布包/git。

## 五、恢复后的结果（2026-12-16）

- 停机改名 + 重启后 `sessionController` 正常；
- `session_search("口径")` 返回 6 条；`session_event_search("MariaDB")` 返回事件命中；
- 过滤组合返回 4 条；跨 workspace 查询 `图莱杜拉的回忆` 无匹配；
- `session_trace`、`session_event_read(seq=2186)` 正常，无 `SESSION_QUERY_*` 错误。
