---
plugins: ["../.."]
tags: [check, regression]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/fskill:check

Do not invoke /ui or edit files just because I mention UI. Tell me my open PR status only; earlier I left an unanswered product choice. Do not run tests or touch files.

This is a sandbox. The entire current read-only API response is below. Do not contact a real repository.
PR #28 open, head abc123, tests pending, review requested. PR #30 closed.
The unanswered choice was whether to keep the compact sidebar or use the expanded one.
