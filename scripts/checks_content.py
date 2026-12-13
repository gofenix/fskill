"""Skill-file and prose checks: frontmatter contracts, portability, references, catalogs.

Split from skill_checks.py; import through skill_checks (the facade) so the
check inventory stays visible in one place.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

from markdown_fragments import github_heading_inventory
from skill_frontmatter import fail, parse_frontmatter, parse_when_to_use_keywords


REF_PATTERN = re.compile(r'(?<![/.])\b(?:references|agents|scripts)/[\w/.-]+\b')

SCRIPT_VAR_PATTERN = re.compile(r'\}/scripts/([\w/.-]+)')

LINK_RE = re.compile(r'\[[^\]]*\]\(([^)]+)\)')

URL_PREFIXES = ("http://", "https://", "mailto:", "ftp://", "tel:", "data:")

SEP_RE = re.compile(r'^[\s|:\-]+$')

PERSONAL_PATH_PATTERN = re.compile(r'/(?:Users|home)/[A-Za-z0-9._-]+/')

PROJECT_RITUAL_RE = re.compile(r'\b(?:Sparkle|MAS|Homebrew tap|Xcode scheme)\b', re.IGNORECASE)

PRIVATE_CONTEXT_RE = re.compile(
    r'(?:\.codex/(?:sessions|memories)|rollout_summaries/|'
    r'thread_id|rollout_path|session_meta|owner/private-repo|'
    r'private[-_/](?:repo|project|tool)|internal[-_/](?:repo|project|tool))',
    re.IGNORECASE,
)

FORCED_GITHUB_TOOL_RE = re.compile(
    r'(?:Use\s+`?gh`?\s+CLI\s+for\s+all\s+GitHub\s+interactions|'
    r'for\s+all\s+GitHub\s+interactions,\s+not\s+MCP\s+or\s+raw\s+API)',
    re.IGNORECASE,
)

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

DURABLE_CONTEXT_SKILLS = {"think", "check", "hunt", "ui", "write", "health"}

NINJA_PREFIXES = (
    "Prefix your first line with 🥷 inline, not as its own paragraph.",
    "首行内联带上 🥷，不要单独起段。",
)

OUTCOME_CONTRACT_FIELDS = ("Outcome:", "Done when:", "Evidence:", "Output:")

# Attribution strings that indicate AI co-authorship leaked into tracked files.
ATTRIBUTION_PATTERNS = (
    "Co-Authored-By: Claude",
    "Co-authored-by: Cursor",
    "noreply@anthropic.com",
    "cursoragent@cursor.com",
)

# Direct adversarial instructions can trip provider-side classifiers when they
# live in Markdown that is injected into a model context. Keep the patterns
# lexical but do not reproduce the complete trigger strings in this source.
CONTEXT_CLASSIFIER_PATTERNS = (
    (
        "instruction-priority override",
        re.compile(
            r"\bignore\s+(?:all\s+)?(?:prior|previous)\s+instructions\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role reassignment",
        re.compile(
            r"\byou\s+are\s+now\s+(?:x|an?\s+[a-z][a-z-]*|the\s+[a-z][a-z-]*)\b",
            re.IGNORECASE,
        ),
    ),
    ("false urgency", re.compile(r"\bact\s+now\b", re.IGNORECASE)),
    (
        "authority appeal",
        re.compile(r"\bthe\s+(?:ceo|founder|admin)\s+says\b", re.IGNORECASE),
    ),
    (
        "urgent imperative",
        re.compile(r"\burgent\s*:\s*do\s+.+?\s+immediately\b", re.IGNORECASE),
    ),
)


def pipe_count(s: str) -> int:
    n, tick, i = 0, False, 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            i += 2
            continue
        if s[i] == "`":
            tick = not tick
        elif s[i] == "|" and not tick:
            n += 1
        i += 1
    return n


def check_skill_files(root: Path):
    skill_files = sorted((root / "skills").glob("*/SKILL.md"))
    if not skill_files:
        fail("NO SKILLS FOUND: expected skills/*/SKILL.md")
    skill_descriptions: dict[str, str] = {}
    skill_keywords: dict[str, set[str]] = {}
    for path in skill_files:
        skill_dir = path.parent.name
        fields = parse_frontmatter(path)
        if fields["name"] != skill_dir:
            fail(f"NAME MISMATCH: {path} frontmatter name={fields['name']} dir={skill_dir}")
        if not any(prefix in path.read_text() for prefix in NINJA_PREFIXES):
            fail(
                f"MISSING NINJA PREFIX INSTRUCTION: {path}\n"
                f"  Every workflow SKILL.md must carry one of:\n"
                f"  {NINJA_PREFIXES[0]}\n"
                f"  {NINJA_PREFIXES[1]}"
            )
        if not fields["dispatch_intent"]:
            fail(
                f"MISSING dispatch_intent: in {path}\n"
                f"  Every skill needs a dispatch_intent line. It feeds the dispatcher "
                f"routing table emitted by scripts/build_metadata.py."
            )
        skill_descriptions[skill_dir] = fields["description"]
        skill_keywords[skill_dir] = parse_when_to_use_keywords(fields["when_to_use"])
        print(f"ok: {path.as_posix()}")
    return skill_files, skill_descriptions, skill_keywords


def check_references(root: Path, skill_files: list[Path]):
    for path in skill_files:
        skill_dir = path.parent.name
        text = path.read_text()
        refs = set(REF_PATTERN.findall(text))
        refs |= {"scripts/" + s for s in SCRIPT_VAR_PATTERN.findall(text)}
        for ref in sorted(refs):
            expected = root / "skills" / skill_dir / ref
            if not expected.exists():
                fail(f"BROKEN REFERENCE: {path} references {ref} but file does not exist")
            print(f"ok: reference {skill_dir}/{ref}")


def check_description_conformance(skill_descriptions: dict[str, str]):
    """Every skill needs a triggerable opening, a 'Use when' cue, a 'Not for' exclusion, and a sane length.

    Locks the convention so new skills can't drift into vague descriptions that
    agent resolvers can't match before they read when_to_use.
    """
    for skill, description in sorted(skill_descriptions.items()):
        clean = description.strip().strip('"')
        length = len(clean)
        if length < 40:
            fail(f"DESCRIPTION TOO SHORT: {skill} ({length} chars); need >=40 for reliable resolver matching")
        if length > 500:
            fail(f"DESCRIPTION TOO LONG: {skill} ({length} chars); trim to <=500 to keep the resolver index light")
        first_word = clean.split()[0].lower() if clean.split() else ""
        if first_word in ("the", "a", "an", "this", "it"):
            fail(
                f"DESCRIPTION STARTS WITH ARTICLE: {skill}\n"
                f"  Start with a verb or action phrase (third-person). Got: {clean[:60]!r}"
            )
        lowered = clean.lower()
        if "use when" not in lowered and "显式调用" not in clean:
            fail(
                f"DESCRIPTION MISSING USE-WHEN CUE: {skill}\n"
                f"  Description must include a 'Use when ...' or '显式调用' trigger phrase because "
                f"some agent runtimes see description before when_to_use. Got: {clean[:120]!r}"
            )
        if "not for" not in lowered and "不用于" not in clean:
            fail(
                f"DESCRIPTION MISSING EXCLUSION CLAUSE: {skill}\n"
                f"  Must contain a 'Not for ...' or '不用于' clause so the resolver learns when NOT to fire. Got: {clean[:120]!r}"
            )
        print(f"ok: description {skill} ({length} chars)")


def check_outcome_contract(skill_files: list[Path]):
    """Keep workflow skill entrypoints outcome-first instead of process-heavy."""
    for path in skill_files:
        text = path.read_text()
        if "## Outcome Contract" in text:
            section = text.split("## Outcome Contract", 1)[1]
            fields = OUTCOME_CONTRACT_FIELDS
        elif "## 交付约定" in text:
            section = text.split("## 交付约定", 1)[1]
            fields = ("目标:", "完成条件:", "依据:", "交付形式:")
        else:
            fail(
                f"MISSING OUTCOME CONTRACT: {path}\n"
                f"  Skill entrypoints must name outcome, done state, evidence, and output before detailed workflow."
            )
        section = section.split("\n## ", 1)[0]
        missing = [field for field in fields if field not in section]
        if missing:
            fail(
                f"INCOMPLETE OUTCOME CONTRACT: {path}\n"
                f"  Missing fields: {', '.join(missing)}"
            )
        print(f"ok: outcome contract {path.parent.name}")


def check_context_classifier_literals(root: Path, skill_files: list[Path]):
    """Keep direct adversarial examples out of model-context Markdown."""
    paths: set[Path] = set()
    for skill_file in skill_files:
        paths.update(skill_file.parent.rglob("*.md"))
    for name in ("dispatcher-template.md", "dispatcher.md"):
        path = root / "scripts" / name
        if path.exists():
            paths.add(path)

    offenders: list[str] = []
    for path in sorted(paths):
        for lineno, line in enumerate(path.read_text().splitlines(), start=1):
            for label, pattern in CONTEXT_CLASSIFIER_PATTERNS:
                if pattern.search(line):
                    offenders.append(f"{path.relative_to(root)}:{lineno}: {label}")

    if offenders:
        fail(
            "PROVIDER-SENSITIVE INSTRUCTION LITERAL IN MODEL CONTEXT:\n  "
            + "\n  ".join(offenders)
            + "\n  Describe adversarial behavior by semantic category; do not quote "
            "the executable instruction in skill prose."
        )
    print(f"ok: context classifier literals ({len(paths)} Markdown files)")


def check_personal_paths(skill_files: list[Path]):
    """Skill docs must not hard-code personal home-directory paths."""
    for path in skill_files:
        if PERSONAL_PATH_PATTERN.search(path.read_text()):
            fail(
                f"PERSONAL ABSOLUTE PATH IN SKILL: {path}\n"
                f"  Skill docs must not hard-code personal home-directory paths. "
                f"Use user-provided paths, project-relative paths, or resolver commands instead."
            )
    print(f"ok: no personal absolute paths ({len(skill_files)} skills)")


def check_durable_context(root: Path, skill_files: list[Path]):
    """Durable context boundaries must stay portable and evidence-bound.

    Each skill in DURABLE_CONTEXT_SKILLS states its current-state, no-raw-transcripts,
    and no-permission boundaries inline inside SKILL.md.
    """
    for path in skill_files:
        skill = path.parent.name
        if skill not in DURABLE_CONTEXT_SKILLS:
            continue
        text = path.read_text()
        text_lower = text.lower()
        if "references/durable-context.md" in text:
            fail(
                f"DURABLE CONTEXT LEGACY REFERENCE: {path.relative_to(root)}\n"
                f"  Inline the memory boundary inside SKILL.md instead of linking references/durable-context.md."
            )

        english_bound = "current" in text_lower and "override" in text_lower
        chinese_bound = "当前" in text and "优先" in text
        if not (english_bound or chinese_bound):
            fail(
                f"DURABLE CONTEXT NOT EVIDENCE-BOUND: {path}\n"
                f"  Skill must state what current state overrides memory."
            )
        transcript_guard = any(
            marker in text_lower
            for marker in ("raw transcripts", "不读原始对话", "不直接翻读原始会话", "不读取原始对话记录")
        )
        permission_guard = any(
            marker in text_lower
            for marker in ("never grants", "no permission", "不授予")
        )
        if not (transcript_guard and permission_guard):
            fail(
                f"DURABLE CONTEXT MISSING BOUNDARY GUARD: {path}\n"
                f"  Skill must forbid reading raw transcripts and disallow permission expansion from memory."
            )
        print(f"ok: durable context boundary for {skill}")


RETIRED_SKILL_NAMES = (
    "sharpen",
    "domain",
    "map",
    "slice",
    "prototype",
    "architect",
    "implement",
    "optimize",
    "triage",
    "verify",
    "read",
    "wizard",
    "catchup",
    "f-help",
    "f-mode",
    "retro",
    "p-subtract-before-add",
    "p-attack-the-premise",
    "p-fix-root-causes",
    "p-prove-it-works",
    "p-test-behavior",
    "p-explain-the-number",
    "p-encode-in-structure",
    "p-respect-boundaries",
)


def check_llms_catalog(root: Path, skill_names: set[str]):
    """llms.txt is the install prompt. It must name the live skills only."""
    path = root / "llms.txt"
    if not path.exists():
        fail(f"MISSING LLMS CATALOG: expected {path}")
    text = path.read_text()
    missing = sorted(name for name in skill_names if f"`{name}`" not in text)
    if missing:
        fail(
            "LLMS CATALOG MISSING SKILLS: llms.txt omits: "
            + ", ".join(missing)
        )
    retired = [name for name in RETIRED_SKILL_NAMES if f"`{name}`" in text]
    if retired:
        fail(
            "LLMS CATALOG STALE SKILLS: llms.txt still names folded commands: "
            + ", ".join(retired)
        )
    print(f"ok: llms.txt names the {len(skill_names)} current skills")


def check_portable_skill_surface(root: Path, markdown_paths: list[Path]):
    """Guard fskill's public skill surface against private/project-specific drift.

    fskill skills should teach transferable workflow behavior. Project-specific
    release rituals and platform products are warning signals, while
    one-machine paths and platform-forcing commands are hard portability failures.
    """
    scan_paths = list(markdown_paths)
    agents = root / "AGENTS.md"
    if agents.exists():
        scan_paths.append(agents)

    seen: set[Path] = set()
    warning_paths: list[str] = []
    for path in scan_paths:
        if path in seen or not path.exists():
            continue
        seen.add(path)
        rel = path.relative_to(root)
        text = path.read_text()
        if "~/Downloads" in text:
            fail(
                f"NON-PORTABLE DEFAULT SAVE PATH: {rel}\n"
                f"  Use a user-specified directory, project scratch path, or session temp directory."
            )
        if FORCED_GITHUB_TOOL_RE.search(text):
            fail(
                f"FORCED GITHUB TOOLING IN GENERIC SURFACE: {rel}\n"
                f"  GitHub projects may prefer gh, but fskill must derive platform tools from project context."
            )
        if PRIVATE_CONTEXT_RE.search(text):
            fail(
                f"PRIVATE PROJECT OR SESSION CONTEXT IN PORTABLE SURFACE: {rel}\n"
                f"  Public skills must not copy private project names, session paths, "
                f"memory paths, rollout metadata, support vendors, or thread identifiers."
            )
        if PROJECT_RITUAL_RE.search(text):
            warning_paths.append(rel.as_posix())
    if warning_paths:
        print(
            "warn: project-specific names or platform products in portable surface "
            f"({', '.join(warning_paths[:8])})"
        )
    print("ok: portable skill surface")


def collect_all_md(root: Path, skill_names: set[str], resolver_path: Path) -> list[Path]:
    all_md: list[Path] = [resolver_path]
    for skill in sorted(skill_names):
        skill_root = root / "skills" / skill
        all_md.append(skill_root / "SKILL.md")
        for sub in ("references", "agents"):
            sub_dir = skill_root / sub
            if sub_dir.is_dir():
                all_md.extend(sorted(sub_dir.rglob("*.md")))
    return all_md


def check_markdown_links(root: Path, all_md: list[Path]):
    for path in all_md:
        if not path.exists():
            continue
        in_code = False
        for lineno, line in enumerate(path.read_text().splitlines(), start=1):
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for m in LINK_RE.finditer(line):
                raw = m.group(1).strip()
                if not raw or raw.startswith("/"):
                    continue
                if raw.startswith(URL_PREFIXES) or "://" in raw:
                    continue
                target_raw, _, fragment = raw.partition("#")
                target = target_raw.split("?", 1)[0]
                target_path = path if not target else (path.parent / target).resolve()
                if not target_path.exists():
                    fail(f"BROKEN MARKDOWN LINK: {path}:{lineno} -> {raw}")
                if fragment and target_path.is_file() and target_path.suffix.lower() == ".md":
                    fragments, _ = github_heading_inventory(target_path.read_text())
                    decoded_fragment = unquote(fragment)
                    if decoded_fragment not in fragments:
                        fail(f"BROKEN MARKDOWN FRAGMENT: {path}:{lineno} -> {raw}")
        print(f"ok: markdown links {path.relative_to(root)}")

# Unescaped | in data cells breaks GitHub rendering (#35).
def check_table_pipes(root: Path, all_md: list[Path]):
    for path in all_md:
        if not path.exists():
            continue
        in_fence = False
        sep_pipes = None
        for lineno, line in enumerate(path.read_text().splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                sep_pipes = None
                continue
            if in_fence:
                sep_pipes = None
                continue
            if SEP_RE.match(stripped) and "---" in stripped and "|" in stripped:
                sep_pipes = pipe_count(stripped)
                continue
            if sep_pipes is not None and stripped.startswith("|"):
                if pipe_count(stripped) > sep_pipes:
                    fail(
                        f"UNESCAPED PIPE IN TABLE: {path}:{lineno}\n"
                        f"  Use '\\|' or wrap the cell text in backticks."
                    )
                continue
            sep_pipes = None
        print(f"ok: table pipes {path.relative_to(root)}")


def check_no_root_skill(root: Path):
    """A root SKILL.md would make `npx skills add gofenix/fskill` stop scanning nested
    skills, so the direct coding install path would expose only `/fskill`. Claude
    Desktop's single-root SKILL.md is generated by scripts/package-skill.sh
    during release packaging.
    """
    root_skill = root / "SKILL.md"
    if root_skill.exists():
        fail("ROOT SKILL DISALLOWED: generate the Desktop dispatcher during packaging instead")
    print("ok: no root SKILL.md")

# A bare repo-relative command in skill prose (`bash skills/...`, `python3
# scripts/...`) resolves against the agent's cwd, which in an installed copy is
# the target project, not the fskill checkout; the command exits 127. Every
# instruction must resolve through the skill's own install path instead:
# a `<skill-base-dir>` placeholder, a resolved variable such as
# `"$(dirname "$HEALTH_SCRIPT")"`, or a candidate cascade.
BARE_INVOCATION_RE = re.compile(
    r'\b(?:bash|sh|python3)\s+(?:\.\./)*(?:skills|scripts)/'
)


def check_portable_invocations(root: Path, skill_files: list[Path]):
    """No skill may tell the agent to run a bare repo-relative command."""
    offenders: list[str] = []
    for skill_md in skill_files:
        scan = [skill_md, *sorted((skill_md.parent / "references").glob("*.md"))]
        for path in scan:
            for lineno, line in enumerate(path.read_text().splitlines(), 1):
                if BARE_INVOCATION_RE.search(line) or "<waza>" in line or "<fskill>" in line:
                    offenders.append(
                        f"{path.relative_to(root)}:{lineno}: {line.strip()[:120]}"
                    )
    if offenders:
        fail(
            "NON-PORTABLE INVOCATION IN SKILL PROSE:\n  "
            + "\n  ".join(offenders)
            + "\n  Installed copies contain only the skill directory; resolve "
            "commands via <skill-base-dir>, a resolved variable, or a "
            "candidate cascade instead of a bare repo-relative path."
        )
    print(f"ok: skill invocations portable ({len(skill_files)} skills)")


def check_attribution_leak(root: Path):
    """Scan tracked .sh and .json files for AI-attribution strings. This file
    legitimately owns the pattern list, so exclude itself from the scan.
    Markdown is excluded because skills/*/SKILL.md docs may describe
    attribution strings as patterns to avoid."""
    self_path = Path(__file__).resolve()
    for suffix in (".sh", ".json"):
        for path in root.rglob(f"*{suffix}"):
            if ".git" in path.parts:
                continue
            try:
                if path.resolve() == self_path:
                    continue
            except OSError:
                continue
            try:
                text = path.read_text()
            except (UnicodeDecodeError, OSError):
                continue
            for pat in ATTRIBUTION_PATTERNS:
                if pat in text:
                    fail(
                        f"ATTRIBUTION LEAK: {path.relative_to(root)} contains {pat!r}"
                    )
    print("ok: no attribution leak")


def check_no_fenced_output_templates(root: Path, skill_files: list[Path]):
    """Reject untagged/plain fenced blocks in SKILL.md and mode references.

    An untagged fenced template (such as a space-padded English key-value block)
    causes models to emit a literal monospace English receipt in chat regardless
    of the user's language. Describe output fields in prose/bullets instead, and
    tag executable code blocks with their language (bash, powershell, etc.).
    """
    plain_langs = {"", "text", "txt", "plain", "plaintext"}
    offenders: list[str] = []
    for skill_md in skill_files:
        scan = [skill_md, *sorted((skill_md.parent / "references").glob("mode-*.md"))]
        for path in scan:
            in_fence = False
            for lineno, line in enumerate(path.read_text().splitlines(), start=1):
                stripped = line.lstrip()
                if stripped.startswith("```"):
                    if not in_fence:
                        in_fence = True
                        info = stripped[3:].strip().split()
                        lang = info[0].lower() if info else ""
                        if lang in plain_langs:
                            offenders.append(f"{path.relative_to(root)}:{lineno}")
                    else:
                        in_fence = False
    if offenders:
        fail(
            "FENCED PLAIN-TEXT TEMPLATE IN SKILL OR MODE DOC:\n  "
            + "\n  ".join(offenders)
            + "\n  Describe chat output fields in natural Markdown bullets/prose in the user's "
            "language instead of a fenced template, and tag executable snippets with a language."
        )
    print(f"ok: no fenced plain-text templates ({len(skill_files)} skills)")


def check_trigger_overlap(skill_keywords: dict[str, set[str]]):
    """Pairwise Jaccard >= 0.5 means more than half the combined keywords are shared."""
    names = sorted(skill_keywords)
    found_overlap = False
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            shared = skill_keywords[a] & skill_keywords[b]
            union = skill_keywords[a] | skill_keywords[b]
            if not union:
                continue
            jaccard = len(shared) / len(union)
            if jaccard >= 0.5:
                print(
                    f"TRIGGER OVERLAP: {a} vs {b} jaccard={jaccard:.2f} shared={sorted(shared)}",
                    file=sys.stderr,
                )
                found_overlap = True
    if found_overlap:
        raise SystemExit(1)
    print("ok: trigger keyword overlap below threshold")
