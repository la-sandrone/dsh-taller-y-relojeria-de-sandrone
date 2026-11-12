文件名: 用户笔记/部署/MCP-代理与重试-8994事故与HTTP1.1落地.md
摘要: 2026-11-08 两个抓取型 MCP 全挂（bingcn / cloakbrowser）的取证、根因与修法；
      顺带把「代理变量链路」「HTTP/1.1 强制」「EOF 重试」三件事在配置层面落位。
依赖: mcp服务.toml、mcp启动器.py、零散单项工具/cloakbrowser_fetch.py、
      ai-services/bing-mcp-cn-enhanced（本地 fork）

# MCP 代理与重试：8994 事故与 HTTP/1.1 落地（2026-11-08）

## 一、症状与取证

两个抓取型工具**同时全挂**，报同一个错：

```text
mcp__bingcn__bing_search     → Failed to navigate to Bing: net::ERR_PROXY_CONNECTION_FAILED at https://www.bing.com/?mkt=zh-CN
mcp__cloakbrowser__fetch     → [Error: 重试 3 次均失败 — net::ERR_PROXY_CONNECTION_FAILED at https://example.com/]
```

拨号取证（**不要用 `ss` 判端口死活**——mirrored 网络下 Windows 侧监听在 WSL 里看不见，
但 127.0.0.1 实际可通）：

```bash
curl --http1.1 -x http://127.0.0.1:8999 -sS -m 12 -o /dev/null -w '%{http_code}\n' https://api.github.com/zen   # 200
curl --http1.1 -x http://127.0.0.1:8994 -sS -m 5  -o /dev/null -w '%{http_code}\n' https://api.github.com/zen   # 000，0ms 就挂
```

## 二、根因（三处，缺一不可）

1. **端口属于「会变的东西」，却写在代码里**。
   `cloakbrowser_fetch.py` 硬编码 `proxy="http://127.0.0.1:8994"`。
   8994 是 **Clash Ninja 的 HTTP 口**（端口表见会话 `session-1a6014f8`「用hosts域名替代端口分配」），
   那个客户端退役后端口就死了；现役是 **Clash Verge 混合口 8999**。
2. **代理变量只有「注入」没有「配对」**。
   `[common].scrub_env` 会清掉 8 个代理变量（这是对的），但只有写了 `proxy=` 的服务才重新注入，
   而 `no_proxy` **从来没人补** ⟹ 一旦带代理，连 127.0.0.1 的内部请求也会被送去 Windows 侧代理。
3. **「不挂代理」不能靠注释**。
   bingcn 的 `#proxy` 是**结论**（代理侧按地域分拣，走代理可能解析到国际版 bing），
   但 **Chromium 在 Linux 上自己会读 `http_proxy`**：实测没传 `--proxy-server`，浏览器仍走了 env 里的死端口。
   ⟹ 不挂代理这件事，真正的保障是 `scrub_env` 把继承来的变量洗干净。

## 三、改了什么

| 文件 | 改动 |
|---|---|
| `mcp服务.toml` `[vars]` | 拆成 `proxy_host` / `proxy_port` / `proxy` 三段（**一处真相**；回撤 NAT 时把 host 换成 `windows.test` 即可） |
| `mcp服务.toml` `[common]` | 新增 `no_proxy = ["localhost","127.0.0.1","::1"]`，**声明式**，执行器负责成对注入 |
| `mcp服务.toml` `[services.cloakbrowser]` | 加 `proxy = "${proxy}"`（脚本不再硬编码端口） |
| `mcp服务.toml` `[services.bingcn]` | 注释扩写：为什么不挂代理、以及「删 scrub 等于偷偷挂代理」 |
| `mcp启动器.py` | 新增 `merge_no_proxy()`；⑤ 代理块改为**大小写双写** + **成对注入 no_proxy/NO_PROXY**；`--dump` 增加「直连 = …」一行 |
| `零散单项工具/cloakbrowser_fetch.py` | 代理改从 env 读（`CLOAK_PROXY` → `https_proxy` → `http_proxy`）；加 `args=["--disable-http2"]`；重试改 **5 次 / 1→2→4→8s**；错误分 fatal/transient/unknown，**fatal 立刻失败**；加 `--proxy/--no-proxy`；日志补「第几次/分类/耗时」 |
| `ai-services/bing-mcp-cn-enhanced/src/index.ts` | 加 `withRetry()`（同上一套分类与退避）+ launch args 加 `'--disable-http2'`；三处 `page.goto`（about:blank / bing 首页 / 目标页）包进 withRetry；`npx tsc` 重新 build |

## 四、实测证据（都是当次跑的，不是推断）

```text
[cloak] nextHopProtocol  无开关 → h2    ｜ --disable-http2 → http/1.1
[bing ] nextHopProtocol  无开关 → h2    ｜ --disable-http2 → http/1.1   （同一 Chromium 146 二进制）
[cloak] 死代理 8994       0.5s 立即返回「代理不可用（本机代理没起来…）」   （旧版是 3×20s 白等）
[cloak] 活代理 8999       3.1s 返回正文
[启动器 --dump]  cloakbrowser 代理=http://127.0.0.1:8999 直连=localhost,127.0.0.1,::1
[启动器 --dump]  bingcn       无代理变量（scrub 生效）
[重启后进程 env]  cloak 有 http_proxy/HTTPS_PROXY/no_proxy 全套；bing 一个都没有
[在线工具]      bing_search「深中通道」返回中文结果；fetch_webpage 抓到百度百科正文；cloak fetch 正常
```

## 五、怎么生效（不需要重启 DSH）

DSH 的 `mcp-client` **默认带自动重连**（`RECONNECT_DEFAULTS: enabled=true, initialDelayMs=500,
maxAttempts=10`，见 `packages/mcp/mcp-client/src/connection.ts`）。
所以改完只要杀掉对应子进程，宿主会用**新的 launcher → 新 env / 新代码**把它拉起来：

```bash
ps -eo pid,args | grep -E 'cloakbrowser_fetch|build/index.js'   # 找到子进程
kill <pid> ...                                                  # 等 5 秒，进程号变了即成功
```

本轮实证：1871/1881 → 16759/16740，env 与 `--dump` 完全一致。

## 六、代理怎么往下游走：最终口径（2026-11-08 定）

**四态 + 一层白名单 + 点名传播**，各管一件事，**别互相顶替**：

| 态 | 清单里写 | 落到下游 |
|---|---|---|
| **A 继承** | `[common].inherit_proxy_env = true` | **照抄父进程**：`http_proxy`/`https_proxy`/`all_proxy`/`no_proxy` + 被点名的变量，原样复制。**此时清单里的 proxy 一律作废**（并打一行 ⚠ 说明） |
| **B 故意无代理** | `proxy = "none"` | 一个都不注入。与「漏配」区分开：`--dump` 会打印「**故意无代理**」 |
| **C 指定代理** | `proxy = "${proxy}"` | `http_proxy`/`HTTP_PROXY`/`https_proxy`/`HTTPS_PROXY`/`all_proxy`/`ALL_PROXY`（大小写双写；Chromium 在 Linux 上自己读 env，实测有效） |
| **D 不写** | — | 同 B，但没有「这是结论」的声明 |
| 白名单 | `[common].no_proxy` + 服务级 `no_proxy` 追加 | `no_proxy`/`NO_PROXY`，**只在 C 态成对注入** |
| **点名传播** | `proxy_vars = "A_PROXY,B_PROXY"`、`no_proxy_vars = "A_NO_PROXY"`（逗号分割，可多个） | 同名变量 = 同一个值（额外落点，不替代上面几态） |

**预检（2026-11-08 定）**：C 态启动时先做一次 **TCP 连通性探测（300ms）**，不发 HTTP 请求。
探不通时按 `proxy_on_unreachable` 处置：

- `warn`（默认）⟹ **不注入任何代理变量 = 回滚到直连**，并在 stderr 大声说：
  `⚠ xxx: 代理不可达 http://…:8999（ConnectionRefusedError…）⟹ 已回滚到直连（本次不注入任何代理变量）`。
  理由：代理挂了时，**让服务拿真代理失败** 比 **让它拿一个死代理空转 40 秒** 有价值得多。
- `strict` ⟹ 拒绝启动（`ConfigError`，退出码 1）。留给以后「关键服务不许带病上线」的场景。

`--dump` 默认**不联网**；要探就 `--dump <svc> --probe`。

**为什么第 ③ 层是「点名」而不是「按服务 id 猜」**（用户 2026-11-08 定）：
服务各自的开关名毫无规律（`PERGAMINOS_PROXY`、`CLOAK_PROXY`），
执行器去猜 ⟹ 猜错时**静默失效**（变量名对了没生效，比报错难查）。
点名传播把「叫什么」留在清单里，执行器只负责照做。

配套规则：

- `proxy_vars` / `no_proxy_vars` 只是**额外落点**，不替代 ①②；
- 没写 `proxy` 就无从传播 ⟹ `--dump` 会打一行 ⚠ 提醒，不静默吞掉；
- 服务自己已有开关的（pergaminos 的 `PERGAMINOS_PROXY`），以后改走点名传播，
  `keep_env` 只留给**真正来自进程环境外部**的变量。

已落地的两例（都重启后实测进程 env）：

- `[services.cloakbrowser]` → `proxy_vars = "CLOAK_PROXY"` ⟹ env 里 `CLOAK_PROXY=…:8999`，抓取正常；
- `[services.pergaminos]` → `proxy = "${proxy}"` + `proxy_vars = "PERGAMINOS_PROXY"`
  （原来的 `keep_env` 已删）⟹ env 里 `PERGAMINOS_PROXY=…:8999`；在线检索 crossref + arxiv 都回，无失败源。
- `[services.bingcn]` → `proxy = "none"`，`--dump` 打印「故意无代理」。

**四种态实测证据（2026-11-08）**：

```text
死端口 8994 → ⚠ 代理不可达 … ⟹ 已回滚到直连；该服务最终 env 里 proxy 变量 = （无）
inherit=true（父进程 4321）→ ⚠ 清单里的 proxy=…:8999 被忽略；继承 http_proxy=http://127.0.0.1:4321
```

## 七、待办

1. ✅ **cloakbrowser 升级已完成（2026-11-08）**：0.5.11 → **0.6.5**（无 key 的最后一代）。
   复核：`launch_async(proxy=..., args=[...])` 签名不变；实测同一 URL `nextHopProtocol`
   无开关 `h2` / 加 `--disable-http2` `http/1.1`；抓取 2.6s 通过；重启子进程后在线工具正常。
   为什么不上 0.7.1：**0.7.0 起每次 launch 都要 license key**，MCP（无 tty）场景无 key 直接抛
   `CloakBrowserLicenseError`；免费 key 要邮箱换、限 1 并发会话。CHANGELOG 原文见
   `https://github.com/CloakHQ/CloakBrowser/blob/main/CHANGELOG.md`。
2. **bing 的 axios 死代码**：`searchBing()`（axios，H1 天然）**0 处调用**，真正走的是
   `searchBingWithBrowser()`。留着会让人误判「搜索走 axios」——待决定删或接成 fallback。
3. **papersearch 残留节**：`~/venv-mcp-papersearch` 已不存在，那节的 `proxy` 挂在死服务上。
4. **launcher ↔ MCP 通信**（用户 2026-11-08 提）：若以后要由启动器把代理名/端口下发给服务，
   `[vars]` 的 `proxy_host/proxy_port` 已经是唯一真相，可直接当作下发源。

## 八、可复用的判据

- **端口会变 ⟹ 端口不能写进代码**。写进代码的那一份，退役时没人会去改（8994 就是这么烂掉的）。
- **「设代理」和「划直连白名单」是同一件事的两半**，写一半等于没写。
- **「不挂代理」是配置结论，不是注释结论**；能不能保证不挂，取决于有没有人清理继承来的环境变量。
- **判端口死活靠拨号，不靠 `ss`**：mirrored 网络下 Windows 侧监听不可见。
