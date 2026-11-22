"""Routing-table checks: RESOLVER.md stays in sync with the skills.

Split from skill_checks.py; import through skill_checks (the facade) so the
check inventory stays visible in one place.
"""

from __future__ import annotations

from pathlib import Path

from skill_frontmatter import fail, skill_ref_diff


def check_resolver(root: Path, skill_names: set[str]):
    """Every skill must be referenced from skills/RESOLVER.md.

    Keeps the human-readable index in lock-step with the SKILL.md descriptions
    the model actually sees.
    """
    resolver_path = root / "skills" / "RESOLVER.md"
    if not resolver_path.exists():
        fail(f"MISSING RESOLVER: expected {resolver_path}")
    resolver_text = resolver_path.read_text()
    missing, stale = skill_ref_diff(resolver_text, skill_names)
    if missing:
        skill = missing[0]
        token = f"skills/{skill}/SKILL.md"
        fail(
            f"RESOLVER GAP: {skill} has no entry in {resolver_path}\n"
            f"  Add a row to a triggers table that references {token!r}."
        )
    for skill in sorted(skill_names):
        print(f"ok: resolver entry for {skill}")

    if stale:
        fail(f"RESOLVER REFERENCES MISSING SKILL: {', '.join(stale)}")
    print("ok: resolver has no stale skill references")
    return resolver_path
