# fskill Skill Resolver

9 个精简工作流技能，并按技能内嵌 `pstack` 风格工程原则。每条技能都能用 `/name` 或 `$name` 调用；`think`、`hunt`、`check` 在任务匹配时也可由模型自动选用，其余 6 条只在显式调用或开启 `/f-mode` 后进入。`/f-mode` 控制当前会话路由，`/f-mode off` 退出；直接命令优先且不关闭它。

## 路由与模式

| 触发 | 技能 |
|---|---|
| 用户显式进入 `/f-mode`，按目标选工作流与工程原则 | `skills/f-mode/SKILL.md` |
| 交出当前会话供接手，或接入历史现场并核对现状 | `skills/handoff/SKILL.md` |

## 核心工作流

| 触发 | 技能 |
|---|---|
| 定方案、价值判断（值不值得）、需求范围分类或 `grill me` 追问 | `skills/think/SKILL.md` |
| 报错、崩溃、回归先证根因，或已定指标单假设验证 | `skills/hunt/SKILL.md` |
| 审 diff/PR、发版价值判断、发布产物门禁、项目审计或事故重放 | `skills/check/SKILL.md` |
| 构建可交互前端界面、视觉打磨与按截图修细节 | `skills/ui/SKILL.md` |
| 抓取并核对 URL / PDF，或综合多一手来源研究系统历史 | `skills/learn/SKILL.md` |
| 润色中英文文案、发布说明或本地化文案并去 AI 味 | `skills/write/SKILL.md` |
| 审计 Agent 配置、hooks/MCP、省 token 工具、可维护性与规则瘦身 | `skills/health/SKILL.md` |

## 边界与原则

- 没开 `/f-mode` 时，只有 `think`、`hunt`、`check` 可按任务选用；`ui`、`write`、`learn`、`health`、`handoff`、`f-mode` 必须显式调用。
- 8 条通用工程原则（先减后增、质疑前提、先证根因、真实验收、行为测试、解释数字、结构防复发、边界与单向门）集中在 [skills/f-mode/references/principles.md](f-mode/references/principles.md)（按技能加载，不再平铺占目录或复制进全局规则）；只在真正改变具体决定时顺带点名依据，平时保持安静且绝不扩大授权。
