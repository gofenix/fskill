#!/usr/bin/env python3
"""Audit Chinese prose for common AI-flavor structure shells.

This is a review aid, not a rewriting tool. It skips fenced code, inline code,
URLs, and Markdown blockquotes, then reports high-signal patterns that often
make Chinese prose look assembled by a model.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path

CJK = r"\u3400-\u4dbf\u4e00-\u9fff"
CODE_SPAN_RE = re.compile(r"`[^`]*`")
URL_RE = re.compile(r"https?://\S+|www\.\S+")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


@dataclass(frozen=True)
class Rule:
    rule_id: str
    label: str
    severity: int
    pattern: re.Pattern[str]


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    column: int
    rule_id: str
    severity: int
    message: str
    match: str

    def render(self) -> str:
        return (
            f"{self.path}:{self.line}:{self.column}: "
            f"[S{self.severity}] {self.message} ({self.rule_id}: {self.match})"
        )


RULES = [
    Rule(
        "binary_contrast",
        "二分对照壳。不是所有对照都要删，但空转的“不是 A，而是 B”要改成具体关系。",
        3,
        re.compile(r"(?:不是|并非|不在于).{0,32}(?:而是|而在于)|与其说.{0,32}不如说"),
    ),
    Rule(
        "staged_sequence",
        "机械先后顺序。只有真实顺序会改变结果时才保留。",
        2,
        re.compile(r"先.{0,24}(?:再|然后|后面|随后)|第一步.{0,60}第二步|从.{1,24}到.{1,24}"),
    ),
    Rule(
        "essence_claim",
        "本质拔高壳。直接说事实、动作或结果。",
        3,
        re.compile(r"真正.{0,24}(?:的是|在于|决定|重要|打动|改变)|本质上|核心在于|底层逻辑"),
    ),
    Rule(
        "route_marker",
        "助手路标词。进入内容本身，不要解释接下来怎么组织。",
        3,
        re.compile(r"下面我们来|接下来我会|我们可以看到|希望这能帮到你|作为AI|截至我的知识"),
    ),
    Rule(
        "lecture_marker",
        "讲义腔或总结腔。没有新信息时删掉。",
        2,
        re.compile(r"总的来说|值得注意的是|不可否认的是|不难看出|由此可见|在这个过程中|这背后其实|说白了|划重点|捋一捋|盘一盘|拆一拆|聊一聊"),
    ),
    Rule(
        "meta_structure",
        "元叙事。讨论写法时可以用，正文里直接写内容。",
        2,
        re.compile(r"按三段拆|压成一张表|从三个维度展开|从.+?维度来看|可以分成.{0,12}类|可以归纳为"),
    ),
    Rule(
        "easy_answer_colon",
        "很简单冒号模板。删掉铺垫，直接说条件、证据或决定。",
        2,
        re.compile(r"[^。！？\n]{1,18}很简单[：:]"),
    ),
    Rule(
        "principle_poster",
        "原则句或伪口语。点名具体对象、文件、动作和结果。",
        2,
        re.compile(r"把.{1,16}链路跑稳|写到下次会读到的地方|别让.{1,16}互相抢活|少踩雷|把坑填平"),
    ),
]

ENDING_QUESTION_RE = re.compile(r"(你觉得呢|是不是很有启发|你有没有类似经历|你现在卡在哪一步|大家怎么看)[？?]?$")
HEN_SENTENCE_RE = re.compile(r"^[^，,；;：:\n]{1,18}很[^，,；;：:\n]{1,12}$")
TEMPLATE_PREFIX_RE = re.compile(r"^(?:概念|问题|原因|结论|答案|核心|本质|关键|目标|方法|步骤|第一步|第二步|第三步|SOP)[：:]")


def mask_ignored_spans(line: str) -> str:
    def spaces(match: re.Match[str]) -> str:
        return " " * (match.end() - match.start())

    return URL_RE.sub(spaces, CODE_SPAN_RE.sub(spaces, line))


def prose_lines(text: str):
    in_fence = False
    for number, raw in enumerate(text.splitlines(), start=1):
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence or raw.startswith("    ") or raw.lstrip().startswith(">"):
            continue
        yield number, mask_ignored_spans(raw)


def detect_language(text: str) -> str:
    return "zh" if re.search(f"[{CJK}]", text) else "other"


def column_of(text: str, needle: str) -> int:
    idx = text.find(needle)
    return idx + 1 if idx >= 0 else 1


def add_rule_findings(path: str, text: str, findings: list[Finding]) -> None:
    for line_no, line in prose_lines(text):
        for rule in RULES:
            for match in rule.pattern.finditer(line):
                findings.append(
                    Finding(
                        path,
                        line_no,
                        match.start() + 1,
                        rule.rule_id,
                        rule.severity,
                        rule.label,
                        match.group(0),
                    )
                )
        stripped = line.strip()
        if ENDING_QUESTION_RE.search(stripped):
            findings.append(
                Finding(path, line_no, column_of(line, stripped), "ending_question", 3, "结尾泛互动问题。只有明确要 CTA 或评论引导时才保留。", stripped)
            )


def split_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_separator(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def title_case_formal_name(cell: str, category: str) -> bool:
    words = cell.split()
    if len(words) < 2 or words[-1].lower() != category:
        return False
    return all(word[:1].isupper() for word in words if word)


def add_table_findings(path: str, text: str, findings: list[Finding]) -> None:
    lines = list(prose_lines(text))
    for index, (line_no, line) in enumerate(lines[:-2]):
        if "|" not in line:
            continue
        header = split_cells(line)
        separator = split_cells(lines[index + 1][1])
        if not is_separator(separator):
            continue
        categories: dict[int, str] = {}
        for col, cell in enumerate(header):
            lowered = cell.lower()
            if lowered in {"tool", "tools"}:
                categories[col] = "tool"
            elif lowered in {"skill", "skills"}:
                categories[col] = "skill"
            elif lowered in {"agent", "agents"}:
                categories[col] = "agent"
        if not categories:
            continue
        for row_no, row_line in lines[index + 2 :]:
            if "|" not in row_line:
                break
            cells = split_cells(row_line)
            for col, category in categories.items():
                if col >= len(cells):
                    continue
                cell = mask_ignored_spans(cells[col]).strip()
                if not cell:
                    continue
                if title_case_formal_name(cell, category):
                    continue
                if re.search(rf"(?i)(?:^|[\s_/.-]){category}s?$", cell):
                    findings.append(
                        Finding(
                            path,
                            row_no,
                            column_of(row_line, cells[col]),
                            "table_category_echo",
                            2,
                            f"表格内容复读表头。{category.title()} 列里通常不要写 'xxx {category}'。",
                            cell,
                        )
                    )


HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)")
ITEM_RE = re.compile(r"^(?:[-+*]|\d+[.)、])\s+(.+)")
LABEL_RE = re.compile(r"^\*\*([^*]{1,40})(?:\*\*\s*[：:]|[：:]\*\*)")
PAIRED_TEXT_RE = re.compile(r"[^与和，。！？：:]{1,16}[与和][^与和，。！？：:]{1,16}")
PAIRED_COMPARE_RE = re.compile(r"(?:对比|差异|区别|对照|关系)$")
COLON_TITLE_RE = re.compile(r"([^：:，。！？]{1,16})[：:]([^：:]{2,30})")
ENUM_TITLE_PREFIX_RE = re.compile(
    r"^(?:步骤|阶段|场景|案例|示例|项目|方向|部分|第[一二三四五六七八九十\d]+|(?:Phase|Step|Case)\b)|"
    r"(?:第?[一二三四五六七八九十\d]+|\d+)$",
    re.IGNORECASE,
)
ARROW_RE = re.compile(r"→|-->|->")
ABSTRACT_COUNT_RE = re.compile(
    r"[一二三四五六七八九十两\d]+\s*(?:个|项|类|条|块|道|点|大)"
    r"(?:关键|核心|主要|重要|设计|工程|业务|技术|基础|基本)?(?:细节|边界|维度|抓手|原则|机制|挑战|防线|支柱|层面|模块|要点|能力)"
)
TRADEOFF_RE = re.compile(
    r"^(?:\*\*)?(?:取舍|代价|权衡|成本|风险|约束|边界)(?:与(?:代价|取舍|约束|风险|收益|边界))?"
    r"(?:\*\*)?\s*[：:]"
)


@dataclass
class Section:
    line: int
    frame: str
    intro_lines: int = 0
    indent: int = 4
    items: int = 0
    labels: int = 0
    tail: int = 0


def title_frame(title: str) -> str:
    title = re.sub(r"^[\d.、]+\s*", "", title).strip()
    if not re.search(f"[{CJK}]", title):
        return ""
    if re.fullmatch(r"[^与和，。！？：:]{1,20}[与和][^与和，。！？：:]{1,20}", title):
        return "X 与/和 Y"
    colon = COLON_TITLE_RE.fullmatch(title)
    if colon and not ENUM_TITLE_PREFIX_RE.search(colon[1].strip()):
        return "甲：乙"
    match = re.match(r"^(如何|为什么|怎样|什么是)", title)
    return match[1] if match else ""


def add_section_findings(path: str, text: str, findings: list[Finding]) -> None:
    """Compare adjacent siblings only. A single glossary or checklist is not a pattern."""
    stack: list[tuple[int, int]] = []
    siblings: dict[tuple[int, int], list[Section]] = {}
    section = Section(0, "")
    packed = []
    paired_labels = []
    arrow_chains = []
    abstract_counts = []
    for number, raw in prose_lines(text):
        line = raw.strip()
        if raw.startswith("\t") or not line or "|" in line or re.fullmatch(r"[-*_]{3,}", line):
            continue
        heading = HEADING_RE.match(line)
        if heading:
            level = len(heading[1])
            while stack and stack[-1][0] >= level:
                stack.pop()
            parent = stack[-1][1] if stack else 0
            stack.append((level, number))
            section = Section(number, title_frame(heading[2]))
            siblings.setdefault((parent, level), []).append(section)
            if ABSTRACT_COUNT_RE.search(heading[2]):
                abstract_counts.append(number)
            continue

        item = ITEM_RE.match(line)
        body = item[1] if item else line
        section.tail = number if TRADEOFF_RE.match(body) else 0
        if ABSTRACT_COUNT_RE.search(body):
            abstract_counts.append(number)
        arrows = len(ARROW_RE.findall(body))
        compact_body = re.sub(r"\s+", "", body)
        if arrows >= 3 or (arrows >= 2 and len(compact_body) >= 45):
            arrow_chains.append(number)
        if not item:
            if not section.items:
                section.intro_lines += bool(re.search(f"[{CJK}]", line))
            continue
        if not re.search(f"[{CJK}]", body):
            continue
        indent = len(raw) - len(raw.lstrip())
        if indent < section.indent:
            section.indent = indent
            section.items = section.labels = 0
        label_match = LABEL_RE.match(body)
        if indent == section.indent:
            section.items += 1
            section.labels += bool(label_match)
        if label_match:
            label_text = label_match[1].strip()
            if PAIRED_TEXT_RE.fullmatch(label_text) and not PAIRED_COMPARE_RE.search(label_text):
                paired_labels.append(number)
        for sentence in re.split(r"[。！？]", compact_body):
            if len(sentence) >= 48 and len(re.findall("[；;]", sentence)) >= 3:
                packed.append(number)
                break

    def report(lines: list[int], rule: str, message: str) -> None:
        span = f"L{lines[0]}" if len(lines) == 1 else f"L{lines[0]} 至 L{lines[-1]}"
        findings.append(Finding(path, lines[0], 1, rule, 1, message, f"{span}，共 {len(lines)} 处"))

    if packed:
        report(packed, "packed_list_item", "单条列表用多个分号串起长句。核对各分句是否属于同一件事。")
    if len(paired_labels) >= 2:
        report(paired_labels, "paired_label", "列表加粗前缀反复使用“甲与乙 / 甲和乙”。核对两者是否真为并列，否则改写具体关系或拆开。")
    if arrow_chains:
        report(arrow_chains, "arrow_chain", "行内连续箭头串烧。有先后顺序时拆成有序列表，无顺序时拆成无序列表。")
    if len(abstract_counts) >= 2:
        report(abstract_counts, "abstract_count", "抽象报数壳（如“三个关键细节”“五个设计边界”）。直接陈述具体内容，少提前报数。")

    for group in siblings.values():
        for frame, run in groupby(group, key=lambda s: s.frame):
            lines = [s.line for s in run]
            if frame and len(lines) >= 3:
                report(lines, "heading_frame", f"同级标题连续套用“{frame}”。核对各节是否各有一个明确主题。")
        reported = set()
        for labeled, run in groupby(group, key=lambda s: s.labels >= 2 and s.labels * 5 >= s.items * 4):
            sections = list(run)
            if labeled and len(sections) >= 3:
                count = sum(s.labels for s in sections)
                reported.update(s.line for s in sections)
                lead = "总起句和" if sum(s.intro_lines == 1 for s in sections) >= 3 else ""
                report([s.line for s in sections], "labeled_sections",
                       f"相邻小节反复使用{lead}加粗标签列表，共 {count} 个标签。核对标签能否帮助定位信息。")
        for intro, run in groupby(group, key=lambda s: s.intro_lines == 1 and s.items >= 2):
            lines = [s.line for s in run]
            if intro and len(lines) >= 3 and reported.isdisjoint(lines):
                report(lines, "intro_lists", "相邻小节都用一句话引出列表。核对总起句是否只复述了条目。")
        for tagged, run in groupby(group, key=lambda s: bool(s.tail)):
            lines = [s.tail for s in run]
            if tagged and len(lines) >= 3:
                report(lines, "tradeoff_tail", "多节以取舍类标签收尾。核对是否有具体代价，保留真实约束。")


def add_shape_findings(path: str, text: str, findings: list[Finding]) -> None:
    template_lines: list[tuple[int, str]] = []
    hen_sentences: list[str] = []
    paragraph_lengths: list[int] = []

    for line_no, line in prose_lines(text):
        stripped = line.strip()
        if TEMPLATE_PREFIX_RE.match(stripped):
            template_lines.append((line_no, stripped))
    if len(template_lines) >= 3:
        findings.append(
            Finding(
                path,
                template_lines[0][0],
                1,
                "template_colon",
                2,
                "冒号模板重复。不要把普通段落拆成一串“概念：解释”。",
                f"{len(template_lines)} lines",
            )
        )

    for _, line in prose_lines(text):
        for sentence in re.split(r"[。！？!?]\s*", line):
            sentence = sentence.strip()
            if sentence and not sentence.startswith("#") and HEN_SENTENCE_RE.match(sentence):
                hen_sentences.append(sentence)
    if len(hen_sentences) >= 3:
        findings.append(
            Finding(
                path,
                1,
                1,
                "dense_hen_judgments",
                2,
                "过密 `X 很 X` 判断句。合并、缩短或改成具体细节。",
                f"{len(hen_sentences)} sentences",
            )
        )

    un_fenced_lines: list[str] = []
    in_fence = False
    for raw in text.splitlines():
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            un_fenced_lines.append("")
            continue
        un_fenced_lines.append("" if in_fence else raw)
    for paragraph in "\n".join(un_fenced_lines).split("\n\n"):
        stripped = paragraph.strip()
        if (
            not stripped
            or stripped.startswith("#")
            or stripped.startswith(">")
            or stripped.startswith("    ")
        ):
            continue
        compact = re.sub(r"\s+", "", stripped)
        if 24 <= len(compact) <= 90:
            paragraph_lengths.append(len(compact))
    if len(paragraph_lengths) >= 5 and max(paragraph_lengths) - min(paragraph_lengths) <= 12:
        findings.append(
            Finding(
                path,
                1,
                1,
                "over_even_paragraphs",
                1,
                "段落长度过于均匀。必要时打散段落重量。",
                str(paragraph_lengths[:8]),
            )
        )


def audit_text(path: str, text: str, lang: str) -> list[Finding]:
    active = detect_language(text) if lang == "auto" else lang
    if active != "zh":
        return []
    findings: list[Finding] = []
    add_rule_findings(path, text, findings)
    add_table_findings(path, text, findings)
    add_shape_findings(path, text, findings)
    add_section_findings(path, text, findings)
    findings.sort(key=lambda item: (item.line, -item.severity, item.rule_id))
    return findings


def read_inputs(paths: list[str]) -> list[tuple[str, str]]:
    if not paths:
        return [("<stdin>", sys.stdin.read())]
    inputs = []
    for raw in paths:
        inputs.append((raw, Path(raw).read_text()))
    return inputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="Files to audit. Reads stdin when omitted.")
    parser.add_argument("--lang", choices=("auto", "zh"), default="auto")
    parser.add_argument("--fail-on-review", action="store_true", help="Exit 1 when a high-severity finding is present.")
    args = parser.parse_args()

    all_findings: list[Finding] = []
    for path, text in read_inputs(args.paths):
        all_findings.extend(audit_text(path, text, args.lang))

    if all_findings:
        for finding in all_findings:
            print(finding.render())
    else:
        print("ai flavor check: ok")

    has_high_severity = any(finding.severity >= 3 for finding in all_findings)
    return 1 if args.fail_on_review and has_high_severity else 0


if __name__ == "__main__":
    raise SystemExit(main())
