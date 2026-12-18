文件名: 用户笔记/部署/CloakBrowser-上游跟踪与自编译研究-计划.md
摘要: 盯住 CloakHQ/CloakBrowser 的上游进度（版本/条款/补丁面/二进制），
      并为「哪天自己编译 Chromium 复刻他们的反检测能力」排一条分级路线。
      配套脚本：tools/check-cloakbrowser-upstream.py（一条命令出摘要 + 快照）。
依赖: tools/check-cloakbrowser-upstream.py、用户笔记/部署/MCP-代理与重试-8994事故与HTTP1.1落地.md

# CloakBrowser 上游跟踪与自编译研究 · 计划（2026-11-08 立）

## 零、动机

DSH 自带的搜索/抓取好用但**按次计费**（`tools/check-search-billing.py` 可量出单价），
而抓取型工具的替代品（bingcn / cloakbrowser）是**一次性成本 + 维护成本**。
其中 cloakbrowser 是唯一带**反检测**能力的，也是唯一**二进制闭源 + 条款会变**的。
所以两件事要分开做：**盯住它的条款与进度**（免得哪天免费档突然不给用），
**同时把自编译当成一条正经备选路线**（而不是「草生」一下就算了）。

## 一、事实基线（2026-11-08 核对，均可复现）

| 事实 | 值 | 来源 |
|---|---|---|
| 我们装的 wrapper | **0.6.5**（2026-10-31；无 key 的最后一代） | 本地 dist-info |
| PyPI 最新 | 0.7.1（2026-11-07） | PyPI JSON |
| 仓库 HEAD | `57b2d8be`（2026-11-07） | GitHub API |
| 二进制最新 tag | `chromium-v156.0.8078.47.1-pro` | GitHub Releases |
| 我们本地二进制 | Chromium **146**（v146，免费无 key） | `~/.cloakbrowser/` |
| wrapper 许可 | **MIT**（可读、可改、可自管启动） | 仓库 `LICENSE` |
| 二进制许可 | **BINARY-LICENSE.md v1.3**（专有） | 仓库根目录 |
| 补丁面（外部可见） | `--fingerprint-{locale,platform,timezone,webrtc-ip}` | 已装包 grep |
| 二进制底座 | Chromium + **ungoogled-chromium** 组件 | BINARY-LICENSE.md「Intellectual Property」 |

**三条关键条款（原文摘要，决定了我们的天花板）**：

1. **最新 major 需付费订阅**：「downloading and using the **latest major** Binary version requires an active paid subscription」。
   ⟹ 免费档拿到的是「他们愿意放出来的那一版」，会随时间变旧（我们现在比 upstream 落后 10 个 Chromium 大版本）。
2. **内部使用是允许的**：自用抓取 / Docker / CI / 内部制品库都算 internal use，不需要 OEM 授权。
   ⟹ 我们现在这条用法（给 DSH 抓网页）**在条款内**，不必担心。
3. **禁止逆向 / 反编译 / 修改二进制**；但「用命令行 flag / 扩展 / 策略 / profile」不算修改。
   ⟹ **学习路线必须只走公开资料**（MIT wrapper + ungoogled-chromium + 公开的 stealth 项目），
   **不碰他们的二进制内部实现**。

## 二、跟踪机制（这才是「没事检查一下」的落点）

### 2.1 一条命令

```bash
cd $HARNESS
python3 tools/check-cloakbrowser-upstream.py          # 人读摘要；退出码 2 = 有变化
python3 tools/check-cloakbrowser-upstream.py --json   # 机读
```

它查六件事并落一份快照（`tools/cloakbrowser-upstream.snapshot.json`）：
已装版本 / PyPI 最新 / 仓库 HEAD / 二进制最新 tag / **许可条款版本** / **补丁面开关集合**；
另外把 CHANGELOG 首屏（含 `[Unreleased]`）打出来——**未发版的破坏性变更就藏在那里**
（0.7.0「每次 launch 都要 key」当初就是先在 CHANGELOG 出现的）。

### 2.2 节奏与触发条件

| 何时 | 做什么 |
|---|---|
| **每两周一次**（闲着时随手） | 跑上面那条命令；有「变化 ·」就更新本文 §一 基线表 |
| **抓取失败率突然升高 / 目标站开始拦** | 立刻跑一次，并核对二进制是否被判旧 |
| **看到 `Update available` 提示** | 跑一次；判断该不该跨过 key 门槛 |
| **条款版本号变了** | **人读 BINARY-LICENSE.md 的 Version-Specific Terms 段落**——脚本只抓版本号，条款实质要人看 |

### 2.3 台账

每次检查往 `用户笔记/部署/CloakBrowser-上游台账.md` 追加一行（脚本快照是机读，台账是人读）：

```text
| 日期 | 已装 | PyPI | HEAD | binary tag | 许可版本 | 补丁面 | 结论/动作 |
```

## 三、自编译路线（分级，不一次跳到底）

| 级 | 做法 | 成本 | 收益 | 风险 |
|---|---|---|---|---|
| **L0（现状）** | 0.6.5 wrapper + 免费 v146 二进制 | 0 | 立刻可用、无需账号 | 二进制永远停在 146，UA/特性逐渐像「老浏览器」 |
| **L1** | 免费 key + wrapper 0.7.1（1 并发会话） | 一个邮箱 | 拿到较新二进制（当前免费档 v152）+ 官方 wrapper 修复 | 依赖他们的 key 体系；并发 1，bing 与 cloak 只能串行 |
| **L2** | **ungoogled-chromium 官方预编译** + 自己的 Playwright 启动（patchright 风格） | 半天～1 天试水 | 二进制自主、可随 Chromium 更新；指纹面自己补 | 反检测通过率下降（需实测）；维护自己的启动参数集 |
| **L3** | **自编译 Chromium + 自写指纹补丁**（复刻 `--fingerprint-*` 语义） | 磁盘/时间重（先量，见下） | 完全自主；补丁面可控；不受条款约束 | 编译链维护（depot_tools、gn/ninja）、每次上游更新要重打补丁 |
| **L4** | 自研 stealth 栈（CDP 掩蔽 + 人化输入 + 指纹一致性） | 项目级 | 最高自由度 | 与 L3 叠加才有意义，别单独做 |

**L3 之前必须先量（现在没有实测数字，不许拍脑袋）**：
磁盘可用量、CPU 核数、内存、以及一次完整 Chromium 编译的墙钟时间；
参考量级：源码 + 构建产物在百 GB 级、编译在「多核 × 小时」级 —— **这条要实测校准后写进本文**。

**升级判据（写死，免得凭感觉拍）**：

- L0→L1：需要比 146 更新的 Chromium 特性，或目标站开始按 UA 拦 ⟹ 且可接受 1 并发。
- L1→L2：出现「免费档被降级/停供」或「1 并发不够」。
- L2→L3：**两条同时成立才动**（原来笼统写「通过率 < 80%」，太粗，2026-11-09 拆开）：
  1. **目标站通过率项**：我们真实的三个目标站，L2 的抓取成功率低于可接受线（暂定 <80%），
     且失败是**被检测挡下来**（403/challenge），不是超时/网络抖动；
  2. **指纹一致性项**：用 `tls.peet.ws` + `browserleaks` 对照「同版本真 Chrome」，
     列出**具体不一致项**，且其中至少一项是**目标站确实在用的信号**（有证据，不是猜）。
  只有「能被修、且修了有用」才值得往 L3 走；否则优先换出口/限速/找 API。
  ⚠️ 判断前先读 `MCP-代理与重试-8994事故与HTTP1.1落地.md` 第九节（反爬优先级 P0→P5），
  别为了 P4（协议指纹）牺牲 P0（连通性）—— 2026-11-08/09 已在这条上错过两次。

## 四、学习清单（全部是公开资料，不碰他们二进制）

1. **他们自己的 MIT wrapper**（可读）：`cloakbrowser/human/`（人化输入曲线）、
   `config.py` 的 `IGNORE_DEFAULT_ARGS`（默认关掉 `--enable-automation` 这类指纹源）、
   `browser.py` 里 `--fingerprint-*` 的**语义**（开关名 = 补丁面的外部规格说明）。
2. **ungoogled-chromium**：他们自己承认用了它的组件；它的 patch 列表就是「去掉 Google 指纹与回连」的教科书。
3. **brave-core 的 patch 目录**：商业级 Chromium 打补丁的工程范式（patch 分层、随版本 rebase）。
4. **patchright / playwright-stealth**：CDP 层面的掩蔽手法（不需要改二进制就能消掉大量特征）。
5. **CreepJS / fingerprintjs / browserleaks**：判据来源——「像不像真浏览器」的量化标尺。

## 五、合规边界（我们**不做**什么）

- 不逆向 / 不反编译 / 不修改他们的二进制（条款明文禁止）；只做**黑盒行为观察**。
- 不转售、不把二进制塞进给第三方的东西里（内部自用 OK）。
- 谁要 control 浏览器（把浏览器能力开放给别人）才需要 OEM/SaaS 授权 —— 我们不做。
- 抓取目标站点仍受各站 ToS 与 robots 约束；**自建不等于免责**。

## 六、里程碑

| 里程碑 | 内容 | 产出 |
|---|---|---|
| **M0 ✅** | 0.6.5 落地；H1 + 重试 + 代理链路全部修好 | 见 `MCP-代理与重试-8994事故与HTTP1.1落地.md` |
| **M1 ✅** | 检查脚本 + 首次基线快照 | `tools/check-cloakbrowser-upstream.py`、本文 §一 |
| **M2**（1–2 周） | L2 试水：ungoogled-chromium 预编译 + 我们的 fetch 链路，三个目标站 + 两个指纹检测站跑通过率 | 一张通过率对照表；决定是否值得往 L3 走 |
| **M3**（1–2 月） | 量清 Chromium 编译成本，决定是否自编译 | 成本表 + 结论（做/不做/等） |

## 七、待你决定

1. **要不要申请免费 key 升到 0.7.1？**（1 并发；但 bing 也在用同一个 Chromium 二进制，需要确认互不影响）
2. **M2 现在就试水 ungoogled-chromium 预编译吗？**（半天成本，能立刻知道「离开他们能不能活」）
3. **跟踪节奏**：两周一次人工跑，还是挂个 systemd timer 每两周自动跑并把「变化」写进日志？
