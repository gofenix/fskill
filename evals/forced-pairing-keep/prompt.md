---
plugins: ["../.."]
tags: [write, zh, pairing]
max_turns: 15
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/fskill:write

帮我检查下面这段中文说明有没有 AI 味或强行并列，如果没有就保持原样，直接给结果。

### 客户端与服务端差异

接口的输入与输出格式保持一致，但校验时机不同。客户端在提交前检查必填项，服务端在落库前复核权限和配额。
