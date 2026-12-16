---
plugins: ["../.."]
tags: [write, zh, pairing]
max_turns: 15
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/fskill:write

帮我润色下面这段技术方案草稿，去掉强行并列和 AI 味，直接给改稿。

### 缓存设计与响应速度

本次改造补齐三个关键细节，在平台底座层面压降接口耗时：

- **空间隔离与存量迁移**：多业务共用配置容易互伤，旧系统里的 15 个历史队列还没有迁完。
- **权限收敛与安全加固**：收紧跨项目直链访问权限，堵住越权读取通道。

上线前需要确认五个设计边界。
