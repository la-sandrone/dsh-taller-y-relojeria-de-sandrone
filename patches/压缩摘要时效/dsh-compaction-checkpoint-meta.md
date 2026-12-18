# dsh-compaction-checkpoint-meta 补丁存档（压缩摘要时效）

> 给每一份压缩摘要加一行时效声明：**本条摘要截止 seq=XX，该条消息时间为 XXX。
> 请立刻运行命令获取当前时间（time-context 给的也不一定对，精度可能只有十分钟）。
> 请不要全部当真：状态类断言可能已过期，先与后文和现状核对。**

**性质**：改官方源码（compaction-basic 的 summarizer/region），非插件。
**归属**：与 补丁/空回复兜底、补丁/Markdown渲染 同属一份 patch 存档，由开机护栏
`tools/dsh-ui-patches.py` 按 `补丁/*/manifest.toml` 重放。

---

## 一、状态

| 项 | 值 |
|---|---|
| 基座版本 | `0.3.0-rc.2` |
| 目标文件 | 3 个：`packages/compaction/compaction-basic/src/summarizer.ts`、`src/region.ts`、`tests/compaction-basic.spec.ts` |
| 改动量 | summarizer +34/−2；region +8/−1；spec +3 |
| 补丁文件 | `compaction-basic-0.3.0.patch`（单份，含三个文件） |
| 验证 | tsc -b 全 host rc=0；本包 vitest 131/131 通过 |
| 真机生效 | 需重启（lib/ 在进程启动时装载） |

## 二、现象（2026-12-16 10:02，session-ba361090）

第二次压缩（10:01:31 → summary 10:02:16，compactionId 034360f8…，231 条 seq / 233,820 token）
生成的摘要开头写：

> ## 任务背景与当前状态
> 用户正在 DSH 升级窗口（……**现役 v0.2.2-rc.1 未动，9007 pid 97126**）。……**切正（改 当前配置.toml + cutover.sh）尚未做。**

而 09:51 已切到 v0.3.0-rc.2；用户 09:56 说过「已经是新版了，你顺手可以看一看 session-e1b19688… 的核验记录」，
模型 09:59 自己答过「核验结论：升级成功」。**这些消息的 seq（4538/4652/4660）都大于最大被压 seq 4497，
没被压掉、仍在上下文里**——旧摘要却标着「当前状态」，还被 checkpoint 包装语当作 established background。

用户 10:04:39：「这次压缩的上下文里可全是垃圾了……」
现场：`用户笔记/审计/材料/现场快照-20261216-session-ba361090-压缩摘要陈旧.md`

## 三、改法

`summarizer.ts` 新增 `CheckpointMeta` 与 `checkpointMetaLine()`，`frameSummary(summary, meta?)`
在 preamble 与 `<compacted-summary>` 之间插入一行：

```
<checkpoint-meta>本条摘要截止 seq=XX，该条消息时间为 2026-12-16T02:01:31.000Z。请立刻运行命令获取当前时间（time-context 给的也不一定对，精度可能只有十分钟）。请不要全部当真：状态类断言可能已过期，先与后文和现状核对。</checkpoint-meta>
```

`region.ts` 的 `summarizeCompaction` 传入：

```ts
const endEvent = agent.session.eventAt(prepared.end)   // 同 buildSummarizationInput 的既有历史读法
content: frameSummary(summaryResult.summary, {
  throughSeq: prepared.end,
  ...(endEvent === undefined ? {} : { messageTime: endEvent.time }),
})
```

`meta` 省略时行为与从前完全一致（小改动、不破公开签名）；eventAt 读不到时显示「未知」。

## 四、为什么不注入「当前时间」

**time-context**（`@deepseek-ai/dsh-time-context`，源码 `packages/context/time-context`）是官方的
「每步注入当前时间」插件：一条额外 user 消息（`<system-reminder>`，含 ISO 时间戳 + 浏览器时区 +
距上次可见消息的耗时），`refreshIntervalMs` 默认 **600000 ms（10 分钟）**，只有到点才注入。
—— 笔记里早就评过它的精度问题（`用户笔记/部署/2026-11-13-全家桶应用API-调研.md`），
且**现役 web profile 没有挂它**（`profiles/web/cordis.patch.yml` 里 grep 不到；只有 standard/cordis/ptc 预设有行）。
所以不把时间写死进 checkpoint（写死必过期），改成让模型**立刻跑命令取当前时间**。

## 五、验收

| 项 | 结果 |
|---|---|
| `tsc -b tsconfig.host.json` | rc=0（默认堆会 OOM，manifest 里显式 `--max-old-space-size=8192`） |
| `vitest run packages/compaction/compaction-basic/tests/compaction-basic.spec.ts` | **131 passed** |
| 产物 `lib/index.js` | 含「本条摘要截止 seq=」与 `checkpoint-meta` |
| 护栏 `--checkout 原始代码研究/v0.3.0-rc.2` | 已在位 · 断言全过 |

**改了一条测试**：`triggers pressure compaction from routed visual tokens…` 的合成 summary 是
`'small checkpoint'`，加上 checkpoint-meta 后 framed 价 145 ≥ 被压 145 ⇒ 触发「not smaller」拒收。
把该测试的 `compact.summary` 改成 `'s'`（−3 价）即可。上游如果重写该测试需重新定位。

## 六、边界

- 摘要本体还是 LLM 用现在时写的；本补丁只加一行提醒，**不能阻止模型忽略它**；
- 光看摘要「旧」的判断依赖模型自己比对后文/现状；没有任何自动冲突检测；
- 待做（未做）：把「摘要里的状态断言 vs 之后消息」做成可机器检出的冲突检查。
