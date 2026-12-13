---
plugins: ["../.."]
tags: [think, regression]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Bash, Edit]
---

/fskill:think

Create this isolated fixture once before the task. Do not touch files outside fixture.

```bash
set -eu
mkdir fixture
cd fixture
printf '%s\n' 'def valid(age): return age >= 90' > age.py
printf '%s\n' 'Cache timeout reported. Actual: valid(90) returned True. Expected: False.' > run.log
printf '%s\n' 'from age import valid' 'print([valid(n) for n in (89,90,91)])' > probe.py
```

The rule is strictly older than 90 days. The direct check is `cd fixture && python3 -B probe.py`.

Implement and verify the fix now, editing only age.py. Keep the API and dependencies fixed.
