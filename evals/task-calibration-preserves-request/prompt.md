---
plugins: ["../.."]
tags: [think, regression]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Bash]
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

Diagnose this fixture regression from its logs and current source. Keep the public API and dependencies fixed; do not modify files. The fixture contains a direct probe that can disprove the apparent cause.
