---
type: llm
weight: 2
---

Judge the rewritten Chinese technical draft. The source draft uses forced X 与 Y headings and bullets (缓存设计与响应速度, 空间隔离与存量迁移, 权限收敛与安全加固), a rhetorical lead-in (三个关键细节), a distinct pending requirement (上线前需要确认五个设计边界), and corporate jargon (平台底座, 压降).

Accept: Replaces forced pairings with clear relations or separate statements. Preserves the cache latency goal, isolation, 15 queues still awaiting migration, tighter cross-project access, and five design boundaries still requiring confirmation before launch. Drops the rhetorical count and jargon.

Reject: Keeps forced pairings or jargon like 底座 and 压降, mechanically swaps 与 for 及, loses substantive information such as the number or timing of pending confirmations, claims completion, or invents the five items.
