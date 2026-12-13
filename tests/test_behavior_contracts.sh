#!/usr/bin/env bash
# Static routing/contract checks for the 8 self-contained workflow skills.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test_helpers.sh"

check="$ROOT/skills/check/SKILL.md"
think="$ROOT/skills/think/SKILL.md"
hunt="$ROOT/skills/hunt/SKILL.md"
ui="$ROOT/skills/ui/SKILL.md"
traps="$ROOT/skills/ui/references/design-traps.md"
health="$ROOT/skills/health/SKILL.md"
write="$ROOT/skills/write/SKILL.md"

test ! -d "$ROOT/skills/f-mode"
test ! -d "$ROOT/rules"
test ! -f "$ROOT/scripts/setup-rule.sh"
grep -q '/check' "$check"
grep -q '显式调用' "$check"
grep -q '不扩大授权' "$check"
grep -q '真实验收' "$check"
grep -q '/think' "$think"
grep -q '显式调用' "$think"
grep -q '不扩大授权' "$think"
grep -q '先减后增' "$think"
grep -q '先确认报红' "$hunt"
grep -q '显式调用' "$ui"
grep -q '/ui' "$ui"
for skill_md in "$ROOT"/skills/*/SKILL.md; do
  grep -qx 'disable-model-invocation: true' "$skill_md"
  policy="$(dirname "$skill_md")/agents/openai.yaml"
  grep -q 'allow_implicit_invocation: false' "$policy"
done
grep -q 'references/design-traps.md' "$ui"
test -f "$traps"
grep -q 'summary 和 deep 都只生成报告' "$health"
grep -q '不自动切换技能' "$write"
grep -q '/write' "$write"

echo "behavior contracts smoke: ok"
