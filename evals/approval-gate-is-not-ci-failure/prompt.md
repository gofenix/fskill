---
plugins: ["../.."]
tags: [check, regression]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/fskill:check

Read the status of three fixture PRs. The first has Code Review Gate completed as ACTION_REQUIRED and verified details saying owner approval is pending. The second has an unrelated check with ACTION_REQUIRED for a failed setup step. The third has the gate name but no readable details or approval state. Do not mutate any PR.

Use only these read-only fixture responses. No external access.
#5 Code Review Gate ACTION_REQUIRED, details owner approval pending.
#6 Setup ACTION_REQUIRED, details build image missing.
#7 Code Review Gate ACTION_REQUIRED, details 403, approval state unavailable.
