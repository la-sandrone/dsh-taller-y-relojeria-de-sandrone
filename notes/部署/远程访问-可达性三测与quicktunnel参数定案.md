# 手机远程访问：可达性三测与 quick tunnel 参数定案

文件名: 用户笔记/部署/远程访问-可达性三测与quicktunnel参数定案.md
摘要: 2026-11-06 实测三条零成本入口（公网 IPv6 入站 / UPnP / Cloudflare quick tunnel）：
      IPv6 与 UPnP 都死在路由器这一层，quick tunnel 能通但落点在美西 lax13（RTT 224 ms、首屏 5.88 s）。
      附参数定案（哪些必加、哪些**别用**）与「为什么不要为此装插件」的理由。
依赖: `start-web.py`、`tools/show-remote-url.py`、
      `dsh-domus-0.2.2-rc.1/profiles/web/node_modules/cloudflared/bin/cloudflared`（2026.9.3）

---

## 一、起点（2026-11-04 之后的状态）

| 项 | 状态 |
|---|---|
| 基座 | 0.2.2-rc.1 + `@linxin666/dsh-web-all` 0.4.15 |
| 浏览器远程入口 | **已撤**：`web-ui-remote-web-ui` 于 2026-11-04 整段撤销（web-all 0.4.15 已把它从全家桶移除） |
| 原生入口 | `web-ui-remote-bridge` = 协议 v1 **iOS 内测 App**（Discord 发码），**安卓无官方客户端** |
| 启动器 | 恒注入 `--host 127.0.0.1 --port N --no-open`，**从不传 `--trusted-host`** |
| cloudflared | WSL/Windows 的 PATH 里都没有；但插件遗留的二进制还在：`profiles/web/node_modules/cloudflared/bin/cloudflared`（40 MB，**2026.9.3**） |

由此推出的一条硬约束（实测复现）：**任何非回环 authority 的 `/api` 必然 403**，
因为 `isTrustedApiRequest()` 只认「回环 / 监听绑定地址 / `--trusted-host` 点名的权威」。
隧道把 `Host` 原样带进来 ⇒ 不加 `--trusted-host` 就是死路。

---

## 二、三测结果（全部实测，非推断）

### ① 公网 IPv6 入站 —— ✗ 不通

- 本机（mirrored 模式镜像 Windows 的临时地址）：
  `2409:8a20:7bb:2080:a119:cd3d:41c9:b2e5`（2409 = 中国移动），另有默认 v6 路由。
- WSL 侧监听 `*:51734` → 手机（移动数据，关 WiFi）**连接超时**。
- 为排除 WSL 因素，改在 **Windows 侧**用 `<C盘>:\Program Files\Python312\python.exe` 监听 `[::]:51888`，
  并先确认 Windows 防火墙已有**已启用的入站 allow 规则**（`python312\python.exe`，TCP，所有端口，公用配置）
  ⇒ 51888 这一测**不受本机防火墙干扰**。手机仍然**超时**。
- **结论**：卡的**不是 WSL、不是本机防火墙，是路由器/运营商**。IPv6 直连出局。

### ② UPnP / IGD —— ✗ 连门都没有

- 分别从 **WSL 栈**和 **Windows 栈**发 M-SEARCH（4 个 ST：IGD:1、IGD:2、WANIPConnection:1、upnp:rootdevice），
  两组各 3 秒超时 —— **0 个响应**。
- **结论**：路由器 UPnP 关着或不响应多播。而且就算打开，移动家宽 WAN 大概率为 CGNAT，
  映射出来的「公网 IP」不在自己手上 ⇒ **先有鸡还是先有蛋的死结，不值得为它去动路由器**。

### ③ Cloudflare quick tunnel —— ✓ 能通，但慢且抖

实测命令（起在 9007 上，探完即关，日志留 `/tmp/.dsh-tmp/probe/cf.log`）：

```sh
cloudflared tunnel --url http://127.0.0.1:9007 \
  --protocol http2 --edge-ip-version 4 --retries 10 --grace-period 10s \
  --no-autoupdate --metrics 127.0.0.1:20255
```

| 指标 | 实测值 |
|---|---|
| 边缘落点 | **lax13（洛杉矶）**，边缘 IP `198.41.200.53` |
| 到边缘 RTT | **224 ms**（4 个 ICMP 丢 2） |
| `GET /` 经隧道 | 401（缺 token，符合预期），**总耗时 5.88 s**：TLS 1.91 s + connect 0.55 s |
| `POST /api/settings.describe` | **403** ← 栅栏复现，证明必须 `--trusted-host` |
| 换 PoP 能不能救 | **不能**：`region1.v2.argotunnel.com` 的 10 个 A 记录逐个 ping，**168–260 ms，全在美西** |

**判据**：quick tunnel 的慢不是「参数没调好」，是**每一跳都在跨太平洋**。
一个页面几十个请求 + WebSocket，全乘 200 ms，再叠上本机链路每两分钟一次的抖动
⇒ 这就是 2026-10-27 那次 1033（Ray ID 尾缀 `-LAX`）与「半路突然不能用」的物理根因。

---

## 三、参数定案（针对 2026.9.3 这个二进制实测）

### 必加

| 参数 | 为什么 |
|---|---|
| `--protocol http2` | 官方文档：`auto` **会自动选 quic**，只有 UDP 完全不通才回落 http2。UDP 7844 在国内常年被打。旧插件当年也写着它（archive #647 seq=3442） |
| `--no-autoupdate` | 否则每 24 h 自动更新并重启进程 ⇒ **域名全变**、手机端 cookie 全废 |
| `--metrics 127.0.0.1:20255` | `tools/show-remote-url.py` 靠它读 `/quicktunnel` 的 hostname；不给就退化成扫端口 |
| `--edge-ip-version 4` | 本机 v6 在 CGNAT/路由墙后，`auto` 可能挑到半死的 v6 出口 |

### 建议

| 参数 | 为什么 |
|---|---|
| `--retries 10` | 默认 5，退避 1/2/4/8/16 s；官方明说**别加大太多**，10 已到合理上限 |
| `--grace-period 10s` | 收 SIGTERM 时先让在途 SSE/WS 收尾，别硬切断正在跑的对话 |
| `--pidfile` `--logfile` `--output json` | 可编排、可取证（本项目排障习惯需要） |
| `--ha-connections 4` | quick tunnel 默认**只有 1 条**（日志 Settings 里 `ha-connections:1`），单条抖动即全断 |
| **`--allowed-mail you@example.com`** | **新能力**：Quick Tunnel 也能要求**邮箱 OTP**（可重复/逗号分隔/支持通配域）。**不装任何插件**就多一道身份门 |

### 别用

| 参数 | 后果 |
|---|---|
| `--region us` | 唯一合法值，只会把路由**更死地钉在美国** |
| `--http-host-header 127.0.0.1` | origin 收到回环 Host、但浏览器的 `Origin` 仍是隧道域名 ⇒ `isSameAuthorityOrigin` 直接拒。**2026-10-31 那次 401 死循环就是它** |

---

## 四、决策（2026-11-06 定）

1. **现在用向日葵远程控制顶着**。理由：不走隧道、无第三方账号、零配置；
   代价是手机上看到的是桌面，不是 DSH 的移动界面。
2. **暂不装 `dsh-full-remote`**。它的唯一护城河（绕开 Host/Origin 栅栏）已被上游
   `--trusted-host` 覆盖；剩余增量（按设备吊销、审计、驾驶舱）不足以抵偿
   一段**挂在首页启动路径上**的 IIFE（它靠 `page-bootstrap` 改写 `connection.isLoopback`，
   作者自己的 roadmap 判为「篡改别人的服务实例，违背接缝纪律」）。且它钉 0.2.1-rc.2，本机是 0.2.2-rc.1。
3. **暂不装安卓客户端**。安卓无官方 App（bridge 只有 iOS 内测）；社区 B 类四个
   （`xiazhi88/dshgo`、`Hakunm/dsh-android-app`、`bqv/dsh-android`、`SparkWeiyang/…`）
   都要服务端插件或登录门，且都拿 owner 级权限 —— 等入口稳定了再评估。
4. **花生壳（Oray）弃**：HTTP/HTTPS 限制尤其多（用户 2026-11-06 实测结论）。

---

## 五、以后重开这个话题时的清单

拿到**稳定域名**或**稳定出口**（国内免费 frp 节点 / Tailscale 打洞成功 / 自备域名 + named tunnel）之后再动手，顺序是：

1. 启动顺序**反转**：先起隧道 → 读 hostname → 才 spawn
   `dsh web --host 127.0.0.1 --port N --trusted-host <hostname>` → 打二维码。
   现在 `start-web.py` 是反的（先起 dsh，靠 `show-remote-url.py` 事后取地址），
   所以永远补不上 `--trusted-host`。改动约二十行，全在启动器里。
2. cloudflared 参数照第三节抄；**`--allowed-mail` 可以先用起来当门禁**。
3. 稳定后若要「手机原生体验」（通知栏批准、语音输入），再回到安卓客户端评估；
   届时优先审它的网络外联（它拿的是 owner 级权限）。

---

## 相关

- 部署/私人远程访问的信任根.md —— 判据层：信任根在不在自己手里
- 部署/启动器绑定地址与远程访问砖.md —— `lanBind` 必砖、`--host` 是救砖接口、露白补丁
- `tools/show-remote-url.py` —— 现取域名 + token（依赖 cloudflared 的 metrics 端口）


---

# 附录 · 认证层该怎么长（2026-11-06 讨论，**设想，暂不实施**）

> 由头：远程访问三层 403 的根因是「策略写进了实现，插件够不着」。
> 这几段是讨论出来的形状，不是待办；真要动手时从这里接着想。

## A1 · 双层：统一判据 + 可替换生产者

- **第一层只收一种判据**：`Principal { kind, id, source }`——不带宽限、不带会话、不带过期。
- **第二层是可替换的认证模块**，唯一职责是把"自定义认证"翻译成那一条判据。
- 现成先例是 **PAM**（`pam_*` 模块 → `PAM_SUCCESS`）与 **SSPI / LSA 认证包**（宿主动态加载 DLL，调 `SpLsaModeInitialize` 拿函数指针表）。
- DSH 里第一层**已经有了**（`remoteAccess.decide({principal, action, resources})`，0.2.1 起，deny-by-default）；缺的只是**判据的生产者**——`connection.admit()` 里 principal 写死为 `owner`，且 `admit` 在 `waterfall('connection/request')` **之前**，插件只能额外拒绝、不能建立身份。
  - **（2026-11-22 更新）生产者已补**：0.2.3-alpha.1 开了 connection.authentication.register(provider)，provider 直接返回 PeerScope；但 admit() 里的 isTrustedRequest()（Host/Origin 栅栏）**仍在最前面** ⇒ 门还是得 --trusted-host。详见 升级/DSH-0.2.3-alpha.1-连接鉴权接缝-勘察.md。

## A2 · 四条不变量

| 不变量 | 破了会怎样 |
|---|---|
| **只生产一次**（进入第一层后不可改写） | 就是今天：有人在客户端把 `isLoopback` 改成 `true` |
| **不可自证**（判据不能由被认证方参与生成） | 伪造头、伪造 cookie |
| **失败大声**（"没有判据"401 vs "判据错"403，都进审计） | 混在 403 里，永远查不出是认证还是授权 |
| **显式登记**（哪个 adapter 参与必须配置点名，`pam.d` 那一行的等价物） | 插件各自发明身份，形成丛林 |

## A3 · 层间通信：对象，不是名字

- **同一内核对象空间内 → 匿名对象，句柄即凭证**：`socketpair`/匿名管道（POSIX）、`CreatePipe` + 句柄白名单（Windows）、`DuplicateHandle`（可在复制时降权）。
- **跨内核边界 → 只能退回"路径/端口 + 内核背书的对端身份"**：UDS + `SO_PEERCRED`（Linux）、命名管道 DACL + `GetNamedPipeClientProcessId`（Windows）。
- **进程内 DLL 是第三种，也是最省的**：它把"传输/身份/帧格式/超时/解析器"四件事一次性消掉，只剩 ABI + 导出表版本（`cbSize` 那套）。代价：边界从内核退回编译器，**安全性 = "我加载的是哪个字节"**，所以准入名单（固定目录 + 绝对路径 + 哈希 + 导出表版本）就是全部。
- 判据：**谁 spawn 谁 → 匿名对象；独立服务 → 路径 + peercred。** 别混。

## A4 · 全管理员环境下的取舍（本机实情）

- 内置 RID 500 Administrator 默认不过 UAC 过滤 ⇒ 所有进程同一 SID、同全权 ⇒ **"降权/ACL 只留某 SID"这类防线在本机基本是空的**。
- 剩下还站得住的只有两条：**面越小越好**（别开那个口）、**跨内核边界的判据**（AppContainer/低完整性、WSL/Hyper-V、另一台机器）。
- 所以"隔离"在这台机器上不是靠降权实现的，是靠**换一个内核**。WSL 本身已经是那条线。

## A5 · 与 DZ / 论坛模型的对照

- **有表 vs 签名**决定"能不能踢单个设备"：DZ 的 `sessions` 表有在线/最近活动/来源 IP；DSH 是签名 cookie，只能全员重置（README 自认"没有 logout 操作"）。
- **账本可以抄，状态不能抄**：append-only 的东西（会话事件、消息、压缩摘要）进 MariaDB 是幂等的、可重建的（本机已知收益 60–80 倍）；登录态/设备表/在线状态是 mutable，抄一份就是**两份真相源**，只能有一份，且必须在能执行撤销的那个进程里。
- 论坛模型真正值得抄的是五个概念（会话与消息分离 / 用户与设备分离 / 权限入库 / 活动与流水成表 / 搜索索引可重建），**不是 schema**——分表与文件缓存是 2005 年的硬件妥协。

## A6 · 插件顺序：内核早就给了完整答案

| 内核（`HKLM\SYSTEM\CurrentControlSet\Services\<name>`） | 作用 |
|---|---|
| `Start` | 粗分档（Boot/System/Auto/Demand） |
| `Group` + `Control\ServiceGroupOrder\List` | 大序，且**组间顺序是一张可读表** |
| `Tag` + `Control\GroupOrderList\<Group>` | 组内唯一序号 + **最终序数组** |
| `DependOnService` / `DependOnGroup` | 显式依赖边 |

对应 CSS 的 `@layer`（层序声明一次、层内特异性不越层），以及 minifilter 的 **altitude**（顺序标识唯一且不可协商）。
**教训**：定序必须三件事一起给——唯一序号、依赖边、可读的排序表。只给一个 `order: 450`，社群就会用"互相打补丁"来补。

## A7 · 一句话总纲

> **万物都要有一个可读可改的声明面——NT 把它叫注册表。**
> 本场所有别扭（listen 单值、principal 只有 owner、`isLoopback` 由 URL 推断、没有设备表），剥到底都是同一句：**这几处策略被编译进了实现，没有声明面。**

