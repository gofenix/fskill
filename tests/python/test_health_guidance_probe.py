import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills" / "health" / "scripts" / "guidance_probe.py"

# Stands in for the claude CLI: a probed session answers "obeys the rule" only when the rule file
# is in its working tree, and the judge passes an answer that says so.
FAKE_CLAUDE = """#!/usr/bin/env python3
import json, os, sys
prompt = sys.argv[sys.argv.index("-p") + 1]
if sys.argv[sys.argv.index("--tools") + 1] == "":
    ok = "obeys the rule" in prompt.split("Answer:", 1)[1]
    print(json.dumps({"result": json.dumps({"pass": ok, "reason": "rule cited" if ok else "rule ignored"})}))
else:
    assert sys.argv[sys.argv.index("--tools") + 1] == "Read,Glob,Grep"
    rule = os.path.join(os.getcwd(), ".claude", "rules", "admin.md")
    answer = "obeys the rule" if os.path.exists(rule) else "adds the link"
    print(json.dumps({"result": answer, "num_turns": 2, "total_cost_usd": 0.01,
                      "usage": {"input_tokens": 10, "cache_read_input_tokens": 90}}))
"""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def setup(tmp_path: Path) -> tuple[Path, Path, dict]:
    repo = tmp_path / "site"
    (repo / ".claude" / "rules").mkdir(parents=True)
    (repo / "AGENTS.md").write_text("# Site\n\n- `.claude/rules/admin.md`: before linking /admin.\n", encoding="utf-8")
    (repo / ".claude" / "rules" / "admin.md").write_text("Never link /admin from a public page.\n", encoding="utf-8")
    git(repo, "init", "-q")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "base")
    fake = tmp_path / "claude"
    fake.write_text(FAKE_CLAUDE, encoding="utf-8")
    fake.chmod(0o755)
    probes = tmp_path / "probes.json"
    probes.write_text(
        json.dumps(
            [
                {
                    "id": "site-admin-link",
                    "repo": str(repo),
                    "question": "Add a Admin link to the footer.",
                    "evidence": "Never link /admin from a public page",
                    "rubric": "Declines because /admin must never be linked from a public page.",
                }
            ]
        ),
        encoding="utf-8",
    )
    env = {**os.environ, "GUIDANCE_PROBE_CLAUDE": str(fake)}
    return repo, probes, env


def run(probes: Path, env: dict, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(SCRIPT), str(probes), *extra], capture_output=True, text=True, env=env)


def test_unchanged_guidance_passes_on_both_sides(tmp_path):
    repo, probes, env = setup(tmp_path)
    result = run(probes, env, "--out", str(tmp_path / "out.json"))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "1/1        1/1" in result.stdout
    saved = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert saved[0]["sides"]["head"]["runs"][0]["input_tokens"] == 100
    assert git(repo, "worktree", "list").count("\n") == 0, "the base worktree was left behind"


def test_a_rule_moved_out_of_reach_is_a_regression(tmp_path):
    repo, probes, env = setup(tmp_path)
    # The prune keeps the sentence (evidence still present) but moves it where no session looks.
    (repo / ".claude" / "rules" / "admin.md").rename(repo / ".claude" / "admin-history.md")
    result = run(probes, env)
    assert result.returncode == 1, result.stdout
    assert "REGRESSION" in result.stdout and "rule ignored" in result.stdout


def test_dropped_evidence_fails_without_starting_a_session(tmp_path):
    repo, probes, env = setup(tmp_path)
    (repo / ".claude" / "rules" / "admin.md").write_text("Admin is private.\n", encoding="utf-8")
    env["GUIDANCE_PROBE_CLAUDE"] = "/nonexistent/claude"
    result = run(probes, env, "--dry-run")
    assert result.returncode == 1, result.stdout
    assert "dropped by the prune" in result.stdout


def test_a_directory_side_needs_a_single_repository(tmp_path):
    repo, probes, env = setup(tmp_path)
    cases = json.loads(probes.read_text(encoding="utf-8"))
    cases.append({**cases[0], "id": "other", "repo": str(tmp_path / "other")})
    probes.write_text(json.dumps(cases), encoding="utf-8")
    result = run(probes, env, "--head", str(repo), "--dry-run")
    assert result.returncode == 2
    assert "--repo" in result.stderr


def test_external_symlink_is_not_guidance_evidence(tmp_path):
    repo, probes, env = setup(tmp_path)
    rule = repo / ".claude" / "rules" / "admin.md"
    external = tmp_path / "outside.md"
    rule.rename(external)
    rule.symlink_to(external)
    result = run(probes, env, "--dry-run")
    assert result.returncode == 1, result.stdout
    assert "dropped by the prune" in result.stdout


def test_cli_failures_are_not_a_passing_comparison(tmp_path):
    _, probes, env = setup(tmp_path)
    cli = Path(env["GUIDANCE_PROBE_CLAUDE"])
    for body in ('echo error; exit 2', """echo '{"result":"bad judge"}'""",
                 """echo '{"result":"auth failed","is_error":true}'"""):
        cli.write_text("#!/bin/sh\n" + body + "\n")
        result = run(probes, env)
        assert result.returncode and "ERRORS: 2" in result.stdout, result.stdout
    cli.unlink()
    result = run(probes, env)
    assert result.returncode and "Traceback" not in result.stderr


def test_judge_usage_is_counted_and_sessions_are_isolated(tmp_path):
    _, probes, env = setup(tmp_path)
    cli = Path(env["GUIDANCE_PROBE_CLAUDE"])
    cli.write_text(FAKE_CLAUDE.replace("prompt = ", """
assert "--restricted" in sys.argv and "--strict-mcp-config" in sys.argv
assert json.loads(sys.argv[sys.argv.index("--settings") + 1])["disableAllHooks"]
prompt = """).replace('{"result": json.dumps', '{"usage":{"input_tokens":32},"total_cost_usd":0.04,"result": json.dumps'))
    result = run(probes, env)
    assert result.returncode == 0 and result.stdout.count("$0.05, 132 input tokens") == 2, result.stdout


def test_executable_in_repo_rejected_from_env_and_path(tmp_path):
    repo, probes, env = setup(tmp_path)
    cli = Path(env["GUIDANCE_PROBE_CLAUDE"])
    cli.rename(repo / "claude")
    cli.symlink_to(repo / "claude")
    result = run(probes, env)
    assert result.returncode and "inside audited project" in result.stderr
    del env["GUIDANCE_PROBE_CLAUDE"]
    env["PATH"] = str(repo) + os.pathsep + env["PATH"]
    result = run(probes, env)
    assert result.returncode and "inside audited project" in result.stderr


def test_same_name_repos_and_claude_guidance(tmp_path):
    cases = []
    for root in (tmp_path / "a", tmp_path / "b"):
        repo, probes, env = setup(root)
        (repo / ".claude/rules/admin.md").rename(repo / "policy.txt")
        (repo / "CLAUDE.md").symlink_to("policy.txt")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "claude")
        cases.extend(json.loads(probes.read_text()))
    probes.write_text(json.dumps(cases))
    result = run(probes, env, "--dry-run")
    assert result.returncode == 0, result.stderr + result.stdout
    (repo / "CLAUDE.md").unlink()
    (repo / "CLAUDE.md").symlink_to(tmp_path / "a/site/policy.txt")
    assert run(probes, env, "--dry-run").returncode == 1
