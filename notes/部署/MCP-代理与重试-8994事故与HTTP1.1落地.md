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

---

## 九、反爬判据（2026-11-09 定，含实测，勿重开讨论）

**优先级（一条就够，以后按这个排）**：

```text
P0 连通性  >  P1 一刀切检测  >  P2 出口性质  >  P3 四元组自洽  >  P4 协议指纹  >  P5 行为
```

### 9.1 出口实测（这是判据的地基，不是理论推导）

```json
{ "country": "Hong Kong", "isp": "Akari Networks Limited",
  "as": "AS38136 Akari Networks", "proxy": true, "hosting": false }
```

- 是**香港**出口、**非机房 IP**；`proxy:true` 是「VPN/代理出口」标记。
- 香港 + `zh-CN` + `Asia/Shanghai`（同 UTC+8）⟹ **四元组基本自洽**，不是矛盾组合。
- 518 万级的中文区用户日常就是这个画像（Clash/机场），它**不是判别特征**。

### 9.2 三条结论

1. **H1 强制保留（P0），不为 JA4 让步。** 实测：强制 H1 后 JA4 的 ALPN 段由 `…h2` 变 `…h1`、JA3 也变；
   但「Chrome 只提供 http/1.1」在现实里存在（企业策略、中间盒剥 ALPN、部分代理），
   风控看到它更可能推断「公司网络」，**是弱信号**。为它牺牲连通性是拿最贵的换最便宜的。
2. **`proxy:true` / 非住宅 IP 这类信号权重低，不投入。**
   判据是**误伤率**：若这类信号足以判定，中文区正常用户自己就进不去了
   （用户 2026-11-09 原话：「这个如果是影响因素那我自己都上不去了」）。
   风控不会用误伤海量真实用户的规则做一票否决。
3. **Claude 那类「地区可用性 + ToS」不属于反爬**：机制上看 IP 归属与账号，不看行为/指纹。
   混进反爬判据会让整套判据走形 —— 单独归类，不必管。

### 9.3 挑战页（PoW / JS challenge）：**付账，不是绕过**（2026-11-24 落地）

Anubis（TecharoHQ/anubis）这类反爬不做指纹判定，只收**CPU 账**：
找一个串使 `sha256(串 + challenge)` 前缀为若干 0；challenge 绑 **IP + 当周 + 服务端 secret**，
过了发 cookie。git.kernel.org 上见过难度 220（约百万次哈希）。

**它不是伪装问题，是等待策略问题。** 旧实现 `wait_until=domcontentloaded` 后立刻 `page.content()`，
拿到的是「Making sure you're not a bot」的挑战页，看起来像被拦，其实是自己没等。

实现（`cloakbrowser_fetch.py`）：

- `--challenge-wait N`（默认 60；`0` = 旧行为）；
- 识别签名：`#anubis_challenge` / `script[src*=anubis]` / 标题 `Making sure you're not a bot`、
  Cloudflare 的 `#challenge-form` / `Just a moment`、通用 `form[action*=challenge]`；
- 命中后每秒轮询一次，直到挑战元素消失（导航中算通过），最多 N 秒，然后**重取正文**；
- 清单里显式写 `--challenge-wait 90`（留余量），日志会打「检测到 anubis 挑战页 → 已等待 Xs」。

**实测（2026-11-24，走 8999）**：

| 目标 | 结果 | 耗时 |
|---|---|---|
| `https://anubis.techaro.lol/` | 通过，拿到 Docusaurus 正文（4282 字符） | 1s 内通过，总 5.6s |
| `https://git.kernel.org/` | 通过，拿到完整 repo 列表（284KB） | 1s 内通过，总 4.6s |
| 普通页（example.com） | 不受影响 | 2–3s |

边界：难度高的站可能要几十秒；这是「付账」不是「绕过」——仍然低频、有礼、不并发打同一个站。

### 9.4 什么时候才需要动 P2

只有两种情形，且都不靠改浏览器参数解决：

- **高频打同一个高价值目标** ⟹ 限速/错峰，不是换指纹；
- **目标站是 L4 商业风控**（Cloudflare BM / Akamai / DataDome 全开）⟹ 换住宅出口或找官方 API。

低频、有礼地抓页面时，P2 基本无感 —— 这也是「大不了我自己拉链接存网页」这条兜底成立的原因。

### 9.5 持久 profile：把付账的成果留住（2026-11-24 落地）

Anubis 的 challenge 绑「**IP + 当周 + secret**」，所以通过的凭证（cookie）在一周内可复用。
把 cookie 落盘 ⟹ 同一周同一出口**不用重算**。

- 位置：**`~/.cloak-profiles/<名字>/`**（`CLOAK_PROFILE_ROOT` 可覆盖）。
  **不放 `~/.cloakbrowser/`**：那儿是 cloakbrowser 的二进制/geoip 缓存，升级或清理时可能被动；
  profile 是我们的数据，得能自己管。
- 开关：`--profile <名字>`（清单里已写 `--profile default`）；留空 = 不持久化。
- 并发：同一份 profile 只能一个 Chromium 实例 ⟹ 进程内加 `asyncio.Lock` 串行化，
  不会出现两条抓取抢同一份用户目录。

**实测（2026-11-24，走 8999，目标 `https://anubis.techaro.lol/`）**：

| 场景 | 耗时 | 是否撞挑战 |
|---|---|---|
| 无 profile（每次重算） | 5.6s | 是（等 1–2s 过） |
| 有 profile，cookie 已在 | **1.0s** | **否**（直接出正文） |

profile 体积：首轮 4.6M → 5.5M（缓存会慢慢长）。

**清理工具**：`tools/cloak-profile.py`

```bash
python3 tools/cloak-profile.py                    # 列全部（名字/体积/cookie 数/最后使用）
python3 tools/cloak-profile.py show default       # 细看：缓存各部分 + cookie 按站点
python3 tools/cloak-profile.py clean default      # **预览**（dry-run，默认不删）
python3 tools/cloak-profile.py clean default --yes
python3 tools/cloak-profile.py clean --all --yes  
python3 tools/cloak-profile.py prune --days 30 --yes
```

⚠️ 两个坑：① 换代理节点会换出口 IP ⟹ Anubis 的 challenge 重算（凭证按 IP 绑）；
② 删 profile = 丢登录态与挑战豁免，所以工具**默认 dry-run**，要删必须显式 `--yes`。

### 9.6 出口分流：国内直连 / 国外代理（2026-11-24 落地）

**为什么不能只看域名**：很多站是**双线路自适应**的（同一域名，国内/国外解析到不同边缘）。
所以顺序固定为：**先按直连路径解析 → 再看解析结果的归属 → 再决定走哪条路**。
反过来（走代理解析）拿到的是代理侧视角的地址，判据会错。

判据优先级（高 → 低，`cloakbrowser_fetch.py` 的 `route_for()`）：

```text
1) CLOAK_PROXY_REGEX 命中   ⟹ 代理（点名，压过一切）
2) CLOAK_DIRECT_REGEX 命中  ⟹ 直连（点名）
3) 域名 .cn / .中国         ⟹ 直连
4) 解析出的 IP 归属 = CN     ⟹ 直连（查本地 /usr/share/GeoIP/GeoIP.dat）
5) 其余                     ⟹ 代理
```

**geoip 零依赖实现**：`ctypes` 直接调系统 `libGeoIP.so.1`（`geoip-database` 已装），
实测 **0.02–0.37ms/次**；不装任何 Python 包（venv 里没有 `GeoIP` 模块也不影响）。
查不到国家（`None`）按「非 CN」处理。

**fake-ip 防护**：若解析落在 `198.18.0.0/15`（Clash 接管 DNS 的典型指纹），
说明这个地址不是真实边缘 ⟹ 不判归属，按默认走代理，并在日志里说明原因。

**双线路兜底**：选中的那条路失败一次（瞬时错误）就换另一条再试，
并把该 host 记入进程内「经验表」（`_route_learned`），后续直接走通的那条。

实测（2026-11-24，走 8999）：

| host | 判定 | 理由 | 抓取结果 |
|---|---|---|---|
| `www.taobao.com` | direct | geoip=CN 36.156.96.42 | — |
| `www.bing.com` | direct | geoip=CN 202.89.233.100 | 2.3s，233 字符（真页面） |
| `www.gov.cn` | direct | `.cn` 域名 | — |
| `github.com` | proxy | geoip 非CN 20.6.7.17 | — |
| `example.com` | proxy | geoip 非CN 104.20.23.154 | 3.5s，905 字符 |

### 9.6.1 环境事实（2026-11-24 实测，**以后不用再问、也别再防**）

用户的 Clash **只在 Windows 侧**，而且**不开 TUN、不开系统代理**，只管他显式指定的那些网站。
WSL 侧实测三条：

```text
1) ip -br link 里没有 tun/tap/utun/wg 接口   ⟹ 流量没被接管
2) taobao/bing/github/docs.python.org 解析到的都是真实公网 IP（36.156.96.42 / 202.89.233.100 /
   20.6.7.17 / 167.82.48.223），**没有 198.18.0.0/15** ⟹ 没有 fake-ip
3) WSL 自己的 http_proxy/https_proxy 为空   ⟹ 只有我们显式 -x 时才走代理
```

推论：**我们的 direct/proxy 判定就是唯一的路由决定**，不会出现「我们判直连、系统又偷偷走代理」的双重路由。
代码里那段 fake-ip 防护（`198.18.0.0/15` → 不判归属）留着但**当前永不触发**，
防的是「哪天他开了 TUN」——不是为了现在的场景。
我们只决定「交不交给代理端口」，不接管系统路由 —— 这样最不容易和 Clash 打架。

### 9.6.2 最终策略：**直连优先 + 回退**（用户 2026-11-24 定的口径）

用户的原话概括：*「除了点名的知名域名以外，都先一律直连解析；连不上或 GEOIP 明确报国外，
回退到代理；必要时走代理做解析。DNS 污染会让一开始截到错的，但有回退就不怕。」*

落地成这样（`route_for()`，全部实测过）：

| 顺序 | 判据 | 结果 |
|---|---|---|
| 1 | `CLOAK_PROXY_REGEX` 命中 | 代理（点名，跳过一切试探） |
| 2 | `CLOAK_DIRECT_REGEX` 命中 | 直连（点名） |
| 3 | `.cn` / `.中国` | 直连 |
| 4 | **直连路径解析**出的 IP geoip = CN | 直连 |
| 5 | geoip 明确非 CN | 代理（**不试直连**，省 15s） |
| 6 | 解析失败 / fake-ip / 查不到 | 代理（保守） |
| 7 | 判成直连的，**先 TCP 探一下 443/80（1.5s 上限）** | 探不通 ⟹ 回退代理 |
| 8 | 直连抓取时仍失败（瞬时） | 换代理重试一次，并记入经验表 |

**「失败」的定义（用户 2026-11-24 明确）**：

> 这里所有的失败，都指 **处理完抖动等情况之后剩下的失败**。

落到实现是三条硬规矩：

| 环节 | 规矩 | 代码 |
|---|---|---|
| 直连 TCP 探测 | 连试 **2 次**都不通，才算「这条路不通」 | `tcp_reachable(...) for _ in range(2)` |
| 直连解析 | 连解 **2 次**都失败，才判「解析失败」 | `_resolve_ips(host) or _resolve_ips(host)` |
| 抓取失败换路 | 同一路由**连续失败 `ROUTE_SWITCH_AFTER`（默认 2）次**才换；单次失败只在原路退避重试 | 循环里 `route_fails` 计数 |

**为什么不能一次失败就换路**：本链路 2 分钟抖一次，抖动换路救不回来；更糟的是会把错误的
「经验路由」写进表里，之后一直走错。所以：

- `_route_learned` **只在「换路后成功」时写入**（成功是唯一证据，不是「决定换路」）；
- 换路后 `route_fails` 清零，新路由有完整的失败预算；
- 全过程仍受 `RETRY_TIMES=5` 的总预算约束（比如 2 次原路 + 3 次换路）。

**为什么加第 7 条**：route=direct 的失败要等满 `PAGE_TIMEOUT_MS=15s` 才知道；
对「geoip 说是 CN、其实连不上」的站太贵。先摸一下端口，把换路的代价从 **15s 压到 1.5s**。

**DNS 污染怎么处理**（用户的担心）：污染的结果通常要么解析失败、要么返回非 CN 的假地址，
两种都落进第 5/6 条 ⟹ 直接走代理；若污染返回了「看着像 CN 但其实不通」的地址，第 7/8 条兜住。
也就是说 **污染不需要我们预判，回退链自己收敛**。

实测（2026-11-24，判定耗时含探测）：

```text
www.bing.com    -> direct    59ms  geoip=CN 202.89.233.100
www.taobao.com  -> direct    36ms  geoip=CN 36.156.96.42
github.com      -> proxy     23ms  geoip 非CN
example.com     -> proxy     18ms  geoip 非CN
www.gov.cn      -> direct    31ms  .cn 域名
```

在线复测（MCP 工具）：`www.taobao.com` 直连出正文（2137 字符）、`github.com` 代理出正文（518 字符）。

### 9.7 渲染等待：SPA 要等它水合（2026-11-24 落地）

**症状**：`careers.shopee.cn` 这类 SPA，返回的是 **511,367 字符的空壳 HTML**（`<div id=app>` 里没内容），
但浏览器里明明渲染完整。差别不在伪装，在**时机**：`domcontentloaded` 之后正文才由 JS 长出来。

**做法**（`settle_page()`，不用 networkidle）：

- 自己数「在飞请求」（`request` / `requestfinished` / `requestfailed`）；
- 每 0.4s 采一次：`document.readyState == complete` **且** 网络静默 >0.5s **且** 正文长度连续两次几乎不变，
  满足即提前收工；最多 `--render-wait` 秒（默认 8，清单里写 10）。
- 为什么不用 `wait_until=networkidle`：轮询/长连接会让它永不 idle，只能吃满超时。

**实测（走 8999 / 直连路由）**：

| 目标 | 不等 | 等（8s） |
|---|---|---|
| `careers.shopee.cn` | 4.0s，len=**511,367**（空壳 HTML） | 11.0s，len=**8,476**（真内容：`São Paulo / 530 positions / …`） |
| `example.com` | — | 3.4s，水合 0.8s 提前收工（无回归） |
| `www.taobao.com` | — | 6.2s，水合 3.7s（重页面，等网络静默的代价） |

**代价**：重页面多等几秒；换来的是**正文而不是空壳**。
空壳 HTML 喂给模型 = 让它读一堆 `<script>`，那才是真的浪费。

**参数**：`--render-wait N`（0 = 不等，回到旧行为）；默认值在脚本顶部 `RENDER_WAIT`。

## 十、可复用的判据

- **端口会变 ⟹ 端口不能写进代码**。写进代码的那一份，退役时没人会去改（8994 就是这么烂掉的）。
- **「设代理」和「划直连白名单」是同一件事的两半**，写一半等于没写。
- **「不挂代理」是配置结论，不是注释结论**；能不能保证不挂，取决于有没有人清理继承来的环境变量。
- **判端口死活靠拨号，不靠 `ss`**：mirrored 网络下 Windows 侧监听不可见。
