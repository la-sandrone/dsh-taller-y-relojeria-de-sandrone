# notes/检索 —— 索引

本目录 22 份笔记的索引。条目由脚本从各文件的第一个一级标题生成，未改写正文。

> **证据条目**｜位置：`la-sandrone/dsh-taller-y-relojeria-de-sandrone` → `notes/检索/`｜性质：研究笔记（索引）｜归属：自己写的｜状态：在跑
> **证明什么**：检索链路上逐段的实测与判据，可逐份打开核对
> **怎么验**：任取一行，按文件名打开；首段是问题，末段是判据

**不列文件大小**：导出流程会改写文件（路径脱敏），公开件与工作区原件的字节数不一致，列了就不可核。
**不列时间戳**：同一原因，文件系统时间被导出覆盖；文件名里的日期是写作日期。

| 文件 | 标题 |
|---|---|
| `2026-10-25-检索系统现代化-阶段总结.md` | 2026-10-25 检索系统现代化 · 阶段总结 |
| `2026-11-07-dsh_message重建与垂直分表.md` | dsh_message 重建与垂直分表 |
| `2026-11-07-自造词检索-短语约束与稀有词实测.md` | 自造词检索：短语约束、稀有词必选与重排 |
| `2026-11-10-压缩找回-段边界失效与在窗口污染.md` | 压缩找回失效：段边界 + 在窗口污染（案例分析） |
| `2026-11-14-书内检索book_guid与离线换源.md` | 书内检索（book_guid）与离线换源 —— 2026-11-14 |
| `2026-11-20-server_bge-Windows转发器设计规范.md` | server_bge Windows 转发器：设计规范（只做远程转发） |
| `2026-11-28-引文查询-覆盖率与限定漂移.md` | 引文查询失效：覆盖率不披露 + 限定只加在第一条路上（案例分析） |
| `2026-12-16-sessionQuery-MariaDB后端接管-研究笔记.md` | T19 研究笔记：MariaDB 后端接管 DSH sessionQuery |
| `DSH015-压缩与recall-勘察报告.md` | DSH 0.1.5 自动压缩 / 会话存储 / recall 通路 —— 源码勘察报告 |
| `DSH015-压缩与recall-定案报告.md` | DSH015 压缩 / 回忆 —— 定案报告 |
| `HTTP桥与DSH统一检索插件-落地.md` | HTTP 桥与 DSH 统一检索插件 —— 落地记录（2026-10-25） |
| `MariaDB-CJK全文检索-落地.md` | MariaDB 中文全文检索落地：unigram + bigram |
| `TXX-压缩找回测试prompt集.md` | TXX 测试 prompt 集 —— 「压缩 → 找回」验收 |
| `context-compaction-survey.md` | Practitioner survey: context compaction & recovering what it ate |
| `server_bge-v2-公平限流队列设计.md` | server_bge v2 设计：公平限流队列（IRP 队列式） |
| `server_bge-超窗处理与分块加权平均.md` | server_bge 超窗处理：拒绝 / 分块加权平均 / 截断 |
| `会话总结-2026-10-25.md` | 会话总结 · 2026-10-25 |
| `契约-mcp-pergaminos-v0.1.md` | mcp-pergaminos 接口契约 v0.1 |
| `嵌入能力边界-bge-m3跨域同构实测.md` | 嵌入能力边界：双塔与交叉编码器都抓不到「跨域同构」 |
| `庙算-PaperSearchMCP替代品-v0.1.md` | 庙算：PaperSearchMCP 替代品 v0.1 |
| `等待归因实验-dsh_message嵌入写回.md` | 等待归因实验：一次「猜错的瓶颈」与 188 倍提速 |
| `速查-omnia_search与message_context.md` | 速查：omnia_search 与 message_context |

---

## 阅读顺序建议

1. `2026-10-25-检索系统现代化-阶段总结.md` —— 起点与总图
2. `嵌入能力边界-bge-m3跨域同构实测.md` —— 模型能力的边界在哪
3. `2026-11-28-引文查询-覆盖率与限定漂移.md` —— 一次失败的判据（覆盖率不披露）
4. `2026-11-10-压缩找回-段边界失效与在窗口污染.md` —— 与审计线的交界：压缩后还能不能找回原文
