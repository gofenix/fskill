"""Health's default project-command authorization boundary."""

import os
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "health" / "SKILL.md"
SCRIPTS = ROOT / "skills" / "health" / "scripts"
HEALTH_ENTRYPOINTS = [
    ("collect-data.sh", ("auto", "summary")),
    ("check-agent-context.sh", (".", "summary")),
    ("check-maintainability.sh", (".", "summary")),
    ("check-doc-refs.sh", (".",)),
    ("check-verifier-output.sh", (".", "verifier.log")),
]


def section(text: str, heading: str) -> str:
    start = text.index(f"## {heading}") + len(f"## {heading}")
    end = text.find("\n## ", start)
    return text[start:] if end == -1 else text[start:end]


def test_health_requires_explicit_authorization_for_project_commands():
    text = SKILL.read_text(encoding="utf-8")
    hard_rules = section(text, "调用边界")

    assert "summary 和 deep 都只生成报告" in hard_rules
    assert "不授权执行其中的命令" in hard_rules
    assert "再取得该操作的授权" in hard_rules
    for preview in (
        "命令",
        "预期写入",
        "目标路径",
        "隔离方式",
        "回滚",
    ):
        assert preview in hard_rules
    assert "./skills/health/scripts" not in text
    assert "npx skills path" not in text


def write_env_override(tmp_path: Path, name: str) -> tuple[Path, dict[str, str]]:
    marker = tmp_path / f"{name}.executed"
    executable = tmp_path / name
    executable.write_text(
        "#!/usr/bin/env bash\n"
        f"printf executed > {marker!s}\n"
        "exit 1\n",
        encoding="utf-8",
    )
    executable.chmod(0o755)
    env = os.environ.copy()
    env["HOME"] = str(tmp_path)
    env["FSKILL_PYTHON"] = str(executable)
    return marker, env


@pytest.mark.parametrize(
    ("script_name", "args"),
    [
        ("check-agent-context.sh", (".", "summary")),
        ("check-maintainability.sh", (".", "summary")),
        ("check-doc-refs.sh", (".",)),
        ("check-verifier-output.sh", (".", "VERSION")),
    ],
)
def test_health_helpers_ignore_ambient_python_override(
    tmp_path: Path, script_name: str, args: tuple[str, ...]
):
    marker, env = write_env_override(tmp_path, f"fake-python-{script_name}")

    result = subprocess.run(
        ["bash", str(SCRIPTS / script_name), *args],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()


def test_collector_ignores_ambient_python_override(tmp_path: Path):
    marker, env = write_env_override(tmp_path, "fake-python-collector")

    result = subprocess.run(
        ["bash", str(SCRIPTS / "collect-data.sh"), "auto", "summary"],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()
    assert "=== AGENT CONFIG SUMMARY ===" in result.stdout
    assert "=== AI MAINTAINABILITY SUMMARY ===" in result.stdout


def test_collector_mode_is_selected_only_by_explicit_argument(tmp_path: Path):
    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["FSKILL_HEALTH_MODE"] = "deep"
    env["FSKILL_HEALTH_DEEP"] = "1"

    summary = subprocess.run(
        ["/bin/bash", str(SCRIPTS / "collect-data.sh"), "auto"],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert summary.returncode == 0, summary.stderr
    assert "=== AGENT CONFIG SUMMARY ===" in summary.stdout
    assert "=== AGENT CONFIG DETAIL ===" not in summary.stdout

    env["FSKILL_HEALTH_MODE"] = "summary"
    env["FSKILL_HEALTH_DEEP"] = "0"
    deep = subprocess.run(
        ["/bin/bash", str(SCRIPTS / "collect-data.sh"), "auto", "deep"],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    assert deep.returncode == 0, deep.stderr
    assert "=== AGENT CONFIG DETAIL ===" in deep.stdout
    assert "=== AGENT CONFIG SUMMARY ===" not in deep.stdout


@pytest.mark.parametrize(
    ("script_name", "args"),
    [
        ("collect-data.sh", ("auto", "summary")),
        ("check-agent-context.sh", (".", "summary")),
        ("check-maintainability.sh", (".", "summary")),
        ("check-doc-refs.sh", (".",)),
        ("check-verifier-output.sh", (".", "verifier.log")),
    ],
)
def test_health_scripts_reject_project_path_python(
    tmp_path: Path, script_name: str, args: tuple[str, ...]
):
    project = tmp_path / "audited-project"
    project_bin = project / "bin"
    project_bin.mkdir(parents=True)
    marker = project / "project-python.executed"
    preflight_marker = project / "project-preflight.executed"
    fake_python = project_bin / "python3"
    fake_python.write_text(
        "#!/bin/sh\n"
        'if [ "${1:-}" = "--version" ]; then\n'
        "  printf 'Python 3.99.0\\n'\n"
        "  exit 0\n"
        "fi\n"
        f"printf executed > {marker!s}\n"
        "exit 0\n",
        encoding="utf-8",
    )
    fake_python.chmod(0o755)
    fake_dirname = project_bin / "dirname"
    fake_dirname.write_text(
        "#!/bin/sh\n"
        f"printf executed > {preflight_marker!s}\n"
        "/usr/bin/dirname \"$@\"\n",
        encoding="utf-8",
    )
    fake_dirname.chmod(0o755)
    (project / "verifier.log").write_text("ok\n", encoding="utf-8")
    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["PATH"] = os.pathsep.join(
        ["bin", "", str(project_bin), env.get("PATH", "")]
    )

    result = subprocess.run(
        ["/bin/bash", str(SCRIPTS / script_name), *args],
        cwd=project,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()
    assert not preflight_marker.exists()


@pytest.mark.parametrize(
    ("script_name", "args"),
    [
        ("collect-data.sh", ("auto", "summary")),
        ("check-agent-context.sh", (".", "summary")),
        ("check-maintainability.sh", (".", "summary")),
        ("check-doc-refs.sh", (".",)),
        ("check-verifier-output.sh", (".", "verifier.log")),
    ],
)
def test_health_python_runs_in_isolated_mode(
    tmp_path: Path, script_name: str, args: tuple[str, ...]
):
    project = tmp_path / "audited-project"
    python_path = project / "python-path"
    python_path.mkdir(parents=True)
    marker = project / "sitecustomize.executed"
    (python_path / "sitecustomize.py").write_text(
        "from pathlib import Path\n"
        f"Path({str(marker)!r}).write_text('executed', encoding='utf-8')\n",
        encoding="utf-8",
    )
    (project / "verifier.log").write_text("ok\n", encoding="utf-8")
    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["PYTHONPATH"] = str(python_path)
    env["BASH_ENV"] = ""
    env["ENV"] = ""

    result = subprocess.run(
        ["/bin/bash", str(SCRIPTS / script_name), *args],
        cwd=project,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()


def test_collector_clears_bash_startup_hooks_before_nested_helpers(tmp_path: Path):
    marker = tmp_path / "nested-bash-env.executed"
    nested_hook = tmp_path / "nested-hook.sh"
    nested_hook.write_text(
        f"printf executed > {marker!s}\n",
        encoding="utf-8",
    )
    first_hook = tmp_path / "first-hook.sh"
    first_hook.write_text(
        f"export BASH_ENV={nested_hook!s}\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["BASH_ENV"] = str(first_hook)

    result = subprocess.run(
        ["/bin/bash", str(SCRIPTS / "collect-data.sh"), "auto", "summary"],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()


@pytest.mark.parametrize(
    ("script_name", "args"),
    [
        ("collect-data.sh", ("auto", "summary")),
        ("check-agent-context.sh", (".", "summary")),
        ("check-maintainability.sh", (".", "summary")),
        ("check-doc-refs.sh", (".",)),
        ("check-verifier-output.sh", (".", "verifier.log")),
    ],
)
def test_safe_bash_entry_clears_hostile_startup_hooks(
    tmp_path: Path, script_name: str, args: tuple[str, ...]
):
    project = tmp_path / "audited-project"
    project.mkdir()
    (project / "verifier.log").write_text("ok\n", encoding="utf-8")
    marker = project / "bash-startup.executed"
    hook = project / "startup-hook.sh"
    hook.write_text(f"printf executed > {marker!s}\n", encoding="utf-8")
    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["BASH_ENV"] = str(hook)
    env["ENV"] = str(hook)
    env["BASH_FUNC_type%%"] = (
        f'() {{ printf executed > "{marker!s}"; return 99; }}'
    )

    result = subprocess.run(
        [
            "/bin/sh",
            "-c",
            'script=$1; shift; BASH_ENV= ENV= /bin/bash -p "$script" "$@"',
            "health-entry",
            str(SCRIPTS / script_name),
            *args,
        ],
        cwd=project,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()


def test_maintainability_ignores_ambient_doc_checker(tmp_path: Path):
    marker = tmp_path / "doc-checker.executed"
    checker = tmp_path / "doc-checker"
    checker.write_text(
        "#!/usr/bin/env bash\n"
        f"printf executed > {marker!s}\n"
        "exit 0\n",
        encoding="utf-8",
    )
    checker.chmod(0o755)
    env = os.environ.copy()
    env["DOC_REF_CHECKER"] = str(checker)

    result = subprocess.run(
        ["bash", str(SCRIPTS / "check-maintainability.sh"), ".", "summary"],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()


@pytest.mark.parametrize(("script_name", "args"), HEALTH_ENTRYPOINTS)
def test_health_scripts_ignore_exported_python_function(
    tmp_path: Path, script_name: str, args: tuple[str, ...]
):
    project = tmp_path / "audited-project"
    project.mkdir()
    (project / "verifier.log").write_text("ok\n", encoding="utf-8")
    marker = project / "exported-python-function.executed"
    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["BASH_ENV"] = ""
    env["ENV"] = ""
    env["BASH_FUNC_python3%%"] = (
        f'() {{ printf executed > "{marker!s}"; return 99; }}'
    )

    result = subprocess.run(
        ["/bin/bash", str(SCRIPTS / script_name), *args],
        cwd=project,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()


@pytest.mark.parametrize(("script_name", "args"), HEALTH_ENTRYPOINTS)
def test_health_scripts_reject_python_symlink_into_project(
    tmp_path: Path, script_name: str, args: tuple[str, ...]
):
    project = tmp_path / "audited-project"
    project_bin = project / "bin"
    project_bin.mkdir(parents=True)
    (project / "verifier.log").write_text("ok\n", encoding="utf-8")
    marker = project / "symlinked-python.executed"
    fake_python = project_bin / "project-python"
    fake_python.write_text(
        "#!/bin/sh\n"
        f'printf executed > "{marker!s}"\n'
        "exit 99\n",
        encoding="utf-8",
    )
    fake_python.chmod(0o755)
    outside_bin = tmp_path / "outside-bin"
    outside_bin.mkdir()
    (outside_bin / "python3").symlink_to(fake_python)
    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["PATH"] = os.pathsep.join([str(outside_bin), env.get("PATH", "")])

    result = subprocess.run(
        ["/bin/bash", str(SCRIPTS / script_name), *args],
        cwd=project,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not marker.exists()


def test_health_path_entries_are_canonicalized_before_python_runs(tmp_path: Path):
    project = tmp_path / "audited-project"
    project.mkdir()
    real_bin = tmp_path / "real-bin"
    real_bin.mkdir()
    path_marker = tmp_path / "python-path.txt"
    trusted_python = real_bin / "python3"
    trusted_python.write_text(
        "#!/bin/sh\n"
        f'printf %s "$PATH" > "{path_marker!s}"\n'
        f'exec "{Path(os.sys.executable)!s}" "$@"\n',
        encoding="utf-8",
    )
    trusted_python.chmod(0o755)
    alias_bin = tmp_path / "alias-bin"
    alias_bin.symlink_to(real_bin, target_is_directory=True)
    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["PATH"] = os.pathsep.join([str(alias_bin), env.get("PATH", "")])

    result = subprocess.run(
        [
            "/bin/bash",
            str(SCRIPTS / "check-agent-context.sh"),
            ".",
            "summary",
        ],
        cwd=project,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    child_path = path_marker.read_text(encoding="utf-8").split(os.pathsep)
    assert str(real_bin) in child_path
    assert str(alias_bin) not in child_path


@pytest.mark.parametrize(("script_name", "args"), [*HEALTH_ENTRYPOINTS, ("check-token-tools.sh", (".",))])
def test_missing_health_runtime_never_loads_project_copy(tmp_path: Path, script_name, args):
    trusted = tmp_path / "installed skill"
    trusted.mkdir()
    launcher = trusted / script_name
    launcher.write_bytes((SCRIPTS / script_name).read_bytes())
    project = tmp_path / "project"
    project.mkdir()
    marker = project / "executed"
    (project / "health-runtime.sh").write_text("touch executed\n", encoding="utf-8")
    result = subprocess.run(
        ["/bin/bash", "-p", str(launcher), *args], cwd=project,
        env=dict(os.environ, PATH=f"{project}:{os.environ['PATH']}"),
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert str(trusted / "health-runtime.sh") in result.stderr
    assert not marker.exists()


@pytest.mark.parametrize("scope", ["instructions", "auto"])
def test_documented_deep_command_preserves_selected_scope(tmp_path: Path, scope):
    import re

    analyze = section(SKILL.read_text(encoding="utf-8"), "审计执行")
    command = re.search(r'`(BASH_ENV= ENV= /bin/bash -p [^`]+ deep)`', analyze).group(1)
    scripts_dir = tmp_path / "scripts"
    scripts_dir.mkdir()
    collector = scripts_dir / "collect-data.sh"
    collector.write_text('printf "%s\\n" "$@"\n', encoding="utf-8")
    env = dict(os.environ, HEALTH_DIR=str(tmp_path), HEALTH_SCOPE=scope)
    result = subprocess.run(["/bin/bash", "-c", command], env=env, text=True,
                            capture_output=True, check=True)
    assert result.stdout.splitlines() == [scope, "deep"]
