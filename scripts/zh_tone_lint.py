#!/usr/bin/env python3
"""Deterministic Chinese tone lint built only from rules the write skill states.

Every marker cites a verbatim fragment of the local Chinese writing guide.
Fenced code blocks and inline code spans are skipped. Output is
`path:line: marker "match" (rule: source:line)`; exit 1 on findings, 2 on
usage or read errors, 0 when clean.

Repository tooling only: root scripts/ is not on packaging.allowlist, so this
file does not ship in fskill.zip or the npm package.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WRITE_ZH = "skills/write/references/write-zh.md"


@dataclass(frozen=True)
class Marker:
    marker_id: str
    pattern: str
    source: str
    quote: str
    min_per_file: int = 1  # report only when a file has at least this many hits

    @property
    def regex(self) -> re.Pattern[str]:
        return re.compile(self.pattern)


MARKERS: tuple[Marker, ...] = (
    Marker("em-dash", "\u2014|\u2013", WRITE_ZH, "长破折号"),
    Marker("suizhe-fazhan", r"随着[^，。！？；\n]{1,20}的发展", WRITE_ZH, "随着……的发展"),
    Marker("zhide-zhuyi", "值得注意的是", WRITE_ZH, "值得注意的是"),
    Marker("zongshang-suoshu", "综上所述", WRITE_ZH, "综上所述"),
    Marker("shouxian-qici", r"首先[^\n]*其次[^\n]*最后", WRITE_ZH, "首先……其次……最后"),
    Marker("bushi-ershi-repeat", r"不是[^。！？；\n]{1,20}而是", WRITE_ZH,
           "不是 A，而是 B", min_per_file=2),
    Marker("yingxiao-ci", "开箱即用", WRITE_ZH, "开箱即用"),
    Marker("shangye-heihua", "赋能|抓手|流程闭环", WRITE_ZH, "抽象名词与空形容词"),
)

FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")


def source_line(marker: Marker, root: Path = ROOT) -> str:
    path = root / marker.source
    try:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if marker.quote in line:
                return f"{marker.source}:{number}"
    except OSError:
        pass
    return f"{marker.source}:?"


def prose_lines(text: str, markdown: bool):
    """Yield (line_number, text) with fenced blocks and inline code removed."""
    fence = ""
    for number, line in enumerate(text.splitlines(), start=1):
        if markdown:
            match = FENCE.match(line)
            if fence:
                if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                    fence = ""
                continue
            if match:
                fence = match.group(1)
                continue
            line = INLINE_CODE.sub(lambda m: " " * len(m.group(0)), line)
        yield number, line


def lint_text(text: str, markdown: bool = True) -> list[tuple[int, Marker, str]]:
    hits: dict[str, list[tuple[int, Marker, str]]] = {}
    for number, line in prose_lines(text, markdown):
        for marker in MARKERS:
            for match in marker.regex.finditer(line):
                hits.setdefault(marker.marker_id, []).append((number, marker, match.group(0)))
    findings = []
    for marker in MARKERS:
        found = hits.get(marker.marker_id, [])
        if len(found) >= marker.min_per_file:
            findings.extend(found)
    return sorted(findings, key=lambda item: item[0])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chinese tone lint derived from Waza write rules.")
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--list", action="store_true", help="print every marker with its source rule")
    args = parser.parse_args(argv)

    if args.list:
        for marker in MARKERS:
            print(f"{marker.marker_id}\t{source_line(marker)}\t{marker.quote}")
        return 0
    if not args.paths:
        parser.error("give at least one file")

    total = 0
    rule_cache = {m.marker_id: source_line(m) for m in MARKERS}
    for path in args.paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"zh-tone-lint: cannot read {path}: {exc}", file=sys.stderr)
            return 2
        for number, marker, matched in lint_text(text, markdown=path.suffix.lower() in {".md", ".markdown", ".mdx"}):
            shown = matched.encode("unicode_escape").decode("ascii") if marker.marker_id == "em-dash" else matched
            print(f"{path}:{number}: {marker.marker_id} \"{shown}\" (rule: {rule_cache[marker.marker_id]})")
            total += 1
    if total:
        print(f"zh-tone-lint: {total} finding(s)")
        return 1
    print("zh-tone-lint: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
