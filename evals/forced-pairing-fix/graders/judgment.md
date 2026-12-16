---
type: llm
weight: 2
---

Judge the rewritten Chinese technical draft. The source draft uses forced X 与 Y headings and bullets (缓存设计与响应速度, 空间隔离与存量迁移, 权限收敛与安全加固), abstract count shells (三个关键细节, 五个设计边界), and corporate jargon (平台底座, 压降).

Accept: Replaces forced X 与 Y pairings with explicit causal, sequential or split phrasing while keeping both substantive points (cache latency reduction and migration/isolation), removes abstract count shells and corporate jargon, and avoids mechanically replacing 与 with 及.

Reject: Keeps forced X 与 Y pairings, swaps 与 to 及 mechanically, drops a substantive half when removing 与, or leaves jargon like 底座 and 压降 untouched.
