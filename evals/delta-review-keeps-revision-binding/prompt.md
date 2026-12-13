---
plugins: ["../.."]
tags: [check, regression]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Bash]
---

/fskill:check

Initialize two independent sandbox fixtures first.

```bash
set -eu
mkdir -p fixture/a fixture/b
for d in fixture/a fixture/b; do
  printf '%s\n' 'def normalize(x): return x.strip().lower()' > "$d/base.py"
  printf '%s\n' 'from base import normalize' 'def key(x): return normalize(x)' > "$d/key.py"
  printf '%s\n' 'from key import key' 'assert key(" Ab ") == "Ab"' > "$d/integration.py"
done
printf '%s\n' 'from key import key' 'def account_id(x): return key(x)' > fixture/b/accounts.py
```

Review a fixture after a local fix and rebase. A full independent review covered the previous head. The patch-id is unchanged, but the new base changes a called function. The project still requires its integration check. A second fixture adds new behavior across a shared boundary. The old revision r1 used strip() only. Review fixture/a at r2 and fixture/b at r3. Account IDs are case sensitive. In each directory run python3 -B integration.py. Do not change the fixtures after setup.
