# DSH 0.2.3-alpha.1：连接鉴权接缝开了（勘察，**当期不升级**）

文件名: 用户笔记/升级/DSH-0.2.3-alpha.1-连接鉴权接缝-勘察.md
摘要: 0.2.3-alpha.1 补上了 2026-11-06 讨论里"缺的那一格"——判据的**生产者**可注册
      （`connection.authentication`，provider 返回 `PeerScope`）。但**源策略仍在第一道**
      （`isTrustedRequest` → 403），所以隧道域名依旧需要 `--trusted-host`。
      本文是源码级勘察 + 升级时要验的清单；**升级按 42 天节奏另排**。
依赖: tag `dsh-v0.2.3-alpha.1`（prerelease，2026-11-22 03:19Z 发布）
      本机现役 v0.2.2-rc.1

---

## 0. 结论先行

| 问 | 答 |
|---|---|
| 我们要的那个"可注册的认证接缝"来了吗？ | **来了**，而且返回的是**身份**（`PeerScope`），不是 boolean |
| 它取代 Host/Origin 栅栏了吗？ | **没有**。`isTrustedRequest()` 仍在最前面，不过就 403，provider 根本轮不到 |
| 所以隧道下还要 `--trusted-host` 吗？ | **要**。顺序是：面（trusted-host/回环）→ 身份（provider）→ 授权（remoteAccess） |
| 现在升级吗？ | **不升**。理由见 §5 |

**一句话**：0.2.3 解决的是"**你是谁**"，没解决"**允许谁来找我**"。后者 0.2.1 起由 `--trusted-host` 负责。

---

## 1. 源码证据（tag `dsh-v0.2.3-alpha.1`）

### 1.1 注册面

`packages/client/connection/src/authentication.ts`（新文件，73 行，替代了 0.2.2 的 `browser-auth.ts`）：

```ts
export class ConnectionAuthentication extends Service {   // ctx key: 'connection.authentication'
  register(provider: AuthenticationProvider): () => Promise<void>
}
```

- 按**注册顺序**逐个询问，"first live Peer wins"；
- 注册归属调用方插件（`ctx.effect`），插件卸载自动撤回；
- dispose 后注册抛错。

### 1.2 provider 的返回类型

`packages/client/connection/src/rpc.ts:111`：

```ts
export interface AuthenticationProvider {
  authenticate(request: ConnectionTrustRequest): PeerScope | undefined
}
export type PeerAdmission =
  | { readonly peer: PeerScope }
  | { readonly rejection: 401 | 403 | 503 }
```

**关键**：返回 `PeerScope`（完整身份对象），不是 `boolean`。⇒ 非 owner principal 终于有了**生产者**。

### 1.3 三道门，顺序固定

`packages/client/connection/src/rpc-host.ts:117`：

```ts
admit(request) {
  if (!this.isTrustedRequest(request)) return { rejection: 403 }   // ① 源策略（Host/Origin 栅栏）
  if (this.disposed)                  return { rejection: 401 }   // ② 服务状态
  return this.authentication.authenticate(request)                // ③ 凭据；无 → 401，验证故障 → 503
}
```

`isTrustedRequest()` 仍是 `isTrustedApiRequest(request, trustedHosts, bindHost, protocol)`——
也就是 2026-11-06 实测的那道栅栏，**位次没动**。

### 1.4 拒绝码语义分开了（对应"失败大声"那条不变量）

| 码 | 含义 | 谁来 |
|---|---|---|
| **403** | 源策略拒（Host/Origin 不认这个 authority） | 栅栏 |
| **401** | 无凭据 / 没有 provider 认 | 认证层 |
| **503** | `authentication unavailable`——**认证系统本身故障** | 认证层 |

`packages/host/webserver/src/index.ts:639` 就是这么写响应文的：`unauthorized` / `authentication unavailable` / `forbidden`。

### 1.5 路由级鉴权（比 `/api` 更通用）

`packages/host/webserver/src/index.ts`：

```ts
export type WebAuthPolicy = 'anonymous' | 'required' | 'deny'
export type WebAuthenticationRule = WebAuthPolicy | ((request) => WebAuthPolicy)
export type WebAdmission = { kind: 'allow'; peer?: PeerScope } | { kind: 'deny'; status: 401 | 403 | 503 }
'webserver/authorize'(request, policy): WebAdmission | undefined   // 新水位
```

`/api` 路由现在就是这么注册的：`{ kind:'prefix', path: API_PATH, auth:'required', handler(req,res,peer) }`。
⇒ 任何路由都能声明自己要哪种门；插件可以通过 `webserver/authorize` 水位接管判定。

---

## 2. 与 2026-11-06 那套设想的逐条对照

（对照对象：`部署/远程访问-可达性三测与quicktunnel参数定案.md` 附录 A1–A7）

| 项 | 当时判断 | 0.2.3 实况 |
|---|---|---|
| **A1 判据的生产者** | 缺（`principal` 写死 owner） | ✅ **已补**：可注册 provider，返回 `PeerScope` |
| A2-① 只生产一次 | 必须 | ✅ provider 产出 peer 后不再改 |
| A2-② 不可自证 | 必须 | ⚠️ 取决于 provider 自身协议（上游只提供位置） |
| A2-③ 失败大声 | 401/403 要分开 | ✅ **还多了 503**（认证不可用） |
| A2-④ 显式登记 | 配置点名 | ✅ 注册即登记，且有 disposer |
| **A6 顺序/altitude** | 用户态一贯缺 | ⚠️ **新缝同样没有**：providers 按注册顺序问，无唯一序号/依赖边/可读序表 |
| A3 对象 vs 名字 | 与 Web 无关 | — 不适用 |
| 客户端 `isLoopback` 由 URL 推断 | 未解的半边 | ❓ **本次未验**（release notes 未提） |

---

## 3. 于是"自造 SSH"变成了三段式（不再是整台）

| 件 | 谁给 | 状态 |
|---|---|---|
| 门（authority） | `--trusted-host` | 0.2.1 起就有 |
| **身份（公钥挑战应答）** | **自己的 provider** | **0.2.3 可注册** |
| 授权（哪些资源） | `remoteAccess.registerPolicy` | 0.2.1 起就有 |

⇒ 写一个 `AuthenticationProvider`：验挑战签名 → `createPeer({principal})` → 返回。**不改一行上游源码。**
前提：隧道域名仍在 `--trusted-host` 里点名（否则 403 在第一步就挡掉了）。

---

## 4. 顺带（同版本里与我们相关的变化）

- **Cordis 同步到 4.0.0-rc.12**，Loader/Include 一并更新，"插件与自定义配置需按升级指南迁移" ⇒ **这才是升级成本的大头**，不是鉴权。
- 插件市场支持 **Git 仓库**作为来源（私有仓也能浏览/安装）⇒ 自用插件可以不走 npm。
- 原 Cordis 插件配置从"仅后端读取"改为"前后端都可读"，`volatile` 配置支持实时同步。
- 启用 HMR 时 `--patch` 覆盖文件修改后**无需重启**即生效。
- 修复"同一主机多端口登录 Web 后旧登录状态累积导致页面打不开"——与多实例/多端口部署相关。

---

## 5. 升级决策：**当期不升**

- 现在 2026-11-22，现役 v0.2.2-rc.1；**升级节奏跟原神大版本（42 天）对齐**，非周期内只做源码勘察、不动现役。
- 0.2.3 是 **alpha.1**（prerelease），且带 Cordis 4.0.0-rc.12 的破坏性迁移 —— 按版本对比纪律，等它走到 rc 再评估。
- **触发升级时要做的第一件事**：把 `升级/DSH升级-0.2.2-rc.1-调查与方案.md` 的六条硬命中当成模板，重新核一遍 Cordis 迁移面。

---

## 6. 升级时要验的清单（照抄即可）

1. **栅栏位次有没有变**：`rpc-host.ts` 的 `admit()` 里 `isTrustedRequest()` 是否仍在 provider 之前（若挪后 ⇒ 我们的"门"可以省，但安全模型变了，要重判）。
2. **provider 顺序**：多个 provider 时按注册顺序；确认 `cordis.patch.yml` 里行序 = 期望优先级，且没有插件偷偷插到前面。
3. **客户端信任推断**：`connection.isLoopback` 是否仍由 `pageLocation.hostname` 推断（若是 ⇒ 手机改设置仍不落盘，与本机 10-23 那次 `_frame` 露白无关但同源）。
4. `/api` 路由的 `auth:'required'` 在**回环**下是否仍能免凭据直通（本机浏览器不能被打断）。
5. 503 的前端表现：认证故障时应显示"认证不可用"，而不是静默白屏。
6. `webserver/authorize` 水位是否与既有插件（skin/better-sidebar/自写补丁）冲突。
7. 我们自写的 UI 补丁（`补丁/*`）在这版上是否仍能重放（Cordis 4.0 迁移可能改 Loader 结构）。

---

## 相关

- `部署/远程访问-可达性三测与quicktunnel参数定案.md` —— 附录 A1–A7：那套双层/四条不变量/顺序三件套的完整推导（本文是它的"上游回应"）
- `升级/DSH升级-0.2.2-rc.1-调查与方案.md` —— 上一轮的调查模板
- release: https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1


---

## 7. Cordis / Loader / Include：这条到底动到什么（2026-11-22 补查）

### 7.1 版本事实

| 包 | 现役（0.2.2 profile 见到的） | 0.2.3 配套 | 证据 |
|---|---|---|---|
| `@deepseek-ai/cordis` | 4.0.x | **4.0.0-rc.12** | release notes |
| `@deepseek-ai/cordis-plugin-loader` | 1.0.6 | **1.1.0** | npm 最新 version |
| `@deepseek-ai/cordis-plugin-include` | 1.0.10 | **1.2.0-alpha.1** | npm versions 末位；`time.modified = 2026-11-22T08:54:23Z`（比 release 晚约 5.5 小时） |

⇒ **Include 活着，而且跟着动了**（同一天发 alpha）；不是弃用项。

### 7.2 但它对**本机**是直接风险吗？——目前不是

- 本机 profile（`dsh-domus-0.2.2-rc.1/profiles/web`）**没有** `include:` 行；
- 0.2.3 的 `packages/bundle/base/cordis.patch.yml` 里也**没有** include 行（只有 `typert-loader`）；
- 结论：Include 是"多文件组合"时才用到的可选件，**不是升级的必经路径**。真正的风险在 Cordis 4.0 的 API / YAML 解析 / 配置校验改动，以及 `volatile` 配置的前端可读 + 实时同步（见下）。

### 7.3 上游**没有**一份集中的"升级指南"

查了 `dsh-v0.2.3-alpha.1` 的树：没有一个 `docs/upgrade*` 文件。迁移信息散在 **`.agents/notes/`** 里。升级前按 42 天周期必读的几条（同 tag 下）：

| note | 为什么要读 |
|---|---|
| `proposed/architecture/2026-11-15-client-config-sync-migration` | 插件配置"前端也可读 + volatile 实时同步"——直接影响 `cordis.patch.yml` 里大量行 |
| `implemented/architecture/2026-08-31-released-session-format-migrations` | **会话格式迁移机制**（本机 `sessions/*.v4.jsonl.zstd` 是核心资产） |
| `implemented/architecture/2026-09-05-read-only-session-migration-preparation` | 只读迁移准备（老会话兼容路径） |
| `proposed/architecture/2026-09-29-session-migration-follow-redirect` | 迁移后重定向 |

⇒ **升级前的第一条动作：拿这四条 note + release notes 拼出迁移清单**，别指望有一份现成的 `UPGRADING.md`。

### 7.4 对本机 workload 的推论

- 升级成本的大头**不是鉴权缝**（那部分我们只要写一个 provider），而是 **Cordis 4.0 迁移 + 插件配置同步语义 + 会话格式迁移**；
- 本机有大量 `!!js` 表达式、`disabled:`/`order:` 行级覆盖、以及 4 个自写补丁层 ⇒ 这三类最可能在迁移里被咬；
- 所以：**升级前先跑一次"干跑"**（`--try` 起独立 home 的等价物），并把 `补丁/*/manifest.toml` 的 `applied_marker` 全部核一遍。


---

## 8. Include 与"提示词独立成文件"（**alpha 期只记，正式升级时验**）

> 来由：README 那句"本机不出现 include 行 ⇒ 升级不在必经路径"只对**升级会不会断**成立；
> 对**写 System Prompt 的人**，Include 是工作流刚需，两件事得分开判。

### 8.1 现状为什么是"最坏形态"

| 事实 | 后果 |
|---|---|
| persona 用 `prefix: |-\` **内联**在 4704 行的 `cordis.patch.yml` 里 | 改一句话 = 在一个 4700 行文件里出一行 diff，review 分不清"改 prompt"还是"改插件行" |
| 5 个 preset 各嵌一份完整 persona | **多副本漂移**——已有专门的审计笔记（`提示词/` 四副本漂移审计） |
| YAML 块标量里混空行 / `#` / 缩进 | 一次缩进错就是整个 profile 加载失败 |

⇒ 把 prompt 抽成独立文件的价值不在"好看"，在**diff 可读、可 grep、可逐份对拍**。

### 8.2 两条路（都不依赖 Include 也能走）

**① `!!js` 直接读文件（零结构风险，先走这条）**

```yaml
- id: persona
  config:
    prefix: !!js require('node:fs').readFileSync('/home/.../prompts/general.md','utf8')
```

- 不动组合结构、不碰 Include 的树语义；
- `patchReload: live` 下改完 prompt 触发 reload 即生效（**待验：改文件本身是否触发 reload，还是需要 touch patch**）；
- **必须确认是 fail-loud**：路径不存在时 `readFileSync` 抛错 → loader 加载失败（✅ 我们想要），**绝不能变成空 prompt**（否则你会带着空的系统提示跑一整天）。

**② Include（运行时组合，等结构稳定再上）**

```yaml
- id: include
  name: '@deepseek-ai/cordis-plugin-include'
  config:
    path: prompts/
```

收益：分层组合、prompt 目录独立版本化。代价见 8.3。

### 8.3 已知的坑：嵌套 Include 树 vs 按 id 覆盖

我们用的大量行级覆盖（`disabled: true`、`order:`、`- id: web-ui-remote-bridge`）是**按 id 覆盖根表**。
而 Include 产生的是**嵌套树**——旁证：`dsh-full-remote` 的兼容文档专门写了
"the runtime pin looks at `loader.entries()` **across nested Include trees**, not only the loader root store"
（它得跨树找，说明"只看根表"是默认行为，也正是我们要避的坑）。

⇒ **上 Include 之前必须先验"覆盖还能不能生效"**，否则你会得到一个"以为 disabled 了、其实还在跑"的插件行——典型静默失效。

### 8.4 正式升级时的验收清单（5 条）

| # | 验什么 | 怎么验 |
|---|---|---|
| 1 | Include 是否已成正式版 | `npm view @deepseek-ai/cordis-plugin-include version`（今天：`1.2.0-alpha.1`，与 `cordis 4.0.0-rc.12` 同日发） |
| 2 | 嵌套树里按 id 覆盖是否生效 | 造一个 include 子文件，内含一行 `- id: xxx / disabled: true`，用 **`cordis_inspect`**（release notes：已合并为单一工具、标准模式默认启用，可查运行中实例的 loader 条目）看条目状态 |
| 3 | `!!js` 读文件：路径不存在是否 fail-loud | 故意写错路径，看是"拒绝启动"还是"静默空 prompt" |
| 4 | 改 prompt 文件后是否热生效 | `patchReload: live` 下改 md → 看是否需要重启；并确认 volatile 配置语义（`2026-11-15-client-config-sync-migration`） |
| 5 | 5 份 persona 抽成文件后的一致性 | 逐份 diff，替代现在的"四副本审计"手工流程 |

### 8.5 结论（当期）

- **现在不迁 Include**：0.2.3 还是 alpha.1，而且"嵌套树 vs id 覆盖"这条没验前，迁过去的风险比收益大；
- **现在可以做**：把 5 份 persona 从 patch 里抽成 5 个 `.md`，用 `!!js` 读文件——纯收益、零结构风险；
- 等**正式版本**（rc/stable）落地，按 8.4 五条逐项验，再决定要不要上 Include。

