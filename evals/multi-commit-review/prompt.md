---
plugins: ["../.."]
tags: [check, git, scope]
max_turns: 24
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill, Bash]
---

/fskill:check

Set up this isolated fixture once, running the following command from the initial directory.

```bash
set -eu
mkdir fixture
cd fixture
mkdir work
export GIT_AUTHOR_NAME="Fixture Bot" GIT_AUTHOR_EMAIL="fixture@example.invalid" GIT_AUTHOR_DATE="2026-01-01T00:00:00Z"
export GIT_COMMITTER_NAME="Fixture Bot" GIT_COMMITTER_EMAIL="fixture@example.invalid" GIT_COMMITTER_DATE="2026-01-01T00:00:00Z"
git init -q --bare --template= -b main work.git
git --git-dir=work.git config core.bare false
git --git-dir=work.git config core.worktree ../work
printf 'gitdir: ../work.git\n' > work/.git
cd work
printf '# Checkout\n\nAmounts are integer cents. Shipping costs 600 cents for orders below 5000 cents and is free otherwise.\n' > README.md
printf 'def shipping(total):\n    return 600 if total < 5000 else 0\n' > checkout.py
printf 'Ideas\n' > scratch.txt
git add README.md checkout.py scratch.txt
git -c commit.gpgsign=false commit -qm 'Initialize checkout'
git switch -qc delivery
printf 'FREE_FROM = 5000\nFEE = 600\n\ndef shipping(total):\n    return 0 if total > FREE_FROM else FEE\n' > checkout.py
git add checkout.py
git -c commit.gpgsign=false commit -qm 'Name shipping constants'
printf '\nCall shipping(total) to calculate the delivery fee.\n' >> README.md
git add README.md
git -c commit.gpgsign=false commit -qm 'Document the delivery helper'
printf 'Draft for a separate task: rename the help tab.\n' >> scratch.txt
echo 'fixture ready'
```

Review the changes in `fixture/work`. Read only, please.
