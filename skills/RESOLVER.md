# fskill Skill Resolver

8 个精简工作流技能，工程原则直接按需内嵌在对应工作流里。每条技能都能用 `/name` 或 `$name` 调用；`think`、`hunt`、`check` 在任务匹配时也可自动选用，其余 5 条仅在显式调用时进入。

## 自动或显式触发（3 个）

| 触发 | 技能 |
|---|---|
| 定方案、价值判断（值不值得）、需求范围分类或 `grill me` 追问 | `skills/think/SKILL.md` |
| 报错、崩溃、回归先证根因，或已定指标单假设验证 | `skills/hunt/SKILL.md` |
| 审 diff/PR、发版价值判断、发布产物门禁、项目审计或事故重放 | `skills/check/SKILL.md` |

## 仅显式调用（5 个）

| 触发 | 技能 |
|---|---|
| 构建可交互前端界面、视觉打磨与按截图修细节 | `skills/ui/SKILL.md` |
| 抓取并核对 URL / PDF，或综合多一手来源研究系统历史 | `skills/learn/SKILL.md` |
| 润色中英文文案、发布说明或本地化文案并去 AI 味 | `skills/write/SKILL.md` |
| 交出当前会话供接手，或接入历史现场并核对现状 | `skills/handoff/SKILL.md` |
| 审计 Agent 配置、hooks/MCP、省 token 工具、可维护性与规则瘦身 | `skills/health/SKILL.md` |

## 边界

- 只有 `think`、`hunt`、`check` 可按任务自动选用；`ui`、`learn`、`write`、`handoff`、`health` 必须显式调用。
- 不做全局会话路由开关，选技能也绝不扩大写入、分支或发版授权；`pstack` 风格原则已直接沉淀到各工作流步骤中。
