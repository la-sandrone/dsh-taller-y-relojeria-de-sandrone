文件名: 用户笔记/部署/CloakBrowser-上游台账.md
摘要: CloakBrowser 上游的一次一行的进度台账（人读）。机读快照在
      tools/cloakbrowser-upstream.snapshot.json，由 tools/check-cloakbrowser-upstream.py 维护。
依赖: tools/check-cloakbrowser-upstream.py、CloakBrowser-上游跟踪与自编译研究-计划.md

# CloakBrowser 上游台账

规矩：每次跑完 `python3 tools/check-cloakbrowser-upstream.py` 就在这里追加一行。
「变化 ·」出现在输出里 ⟹ 这一行必须写清「动了什么 + 我们做什么」。

| 日期 | 已装 | PyPI | 仓库 HEAD | binary tag | 许可版本 | 补丁面 | 结论/动作 |
|---|---|---|---|---|---|---|---|
| 2026-11-08 | 0.6.5 | 0.7.1 | 57b2d8be | chromium-v156.0.8078.47.1-pro | 1.3 | locale / platform / timezone / webrtc-ip | 基线。0.7.x 需 key，暂停在 0.6.5；本地二进制仍是 v146，比上游落后 10 个大版本 |
