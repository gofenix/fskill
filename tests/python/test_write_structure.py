"""Exercise the installed script's stdin contract and advisory threshold."""

from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "skills/write/scripts/check_ai_flavor.py"
LABELS = "- **入口**：先上传。\n- **出口**：下载结果。\n"
PACKED = "队列收到消息后检查参数是否合法；检查文件是否已上传；缺少文件时返回文件名；文件齐全时将消息送进任务池。"


def audit(text, expected=0):
    result = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(SCRIPT), "--fail-on-review"],
        input=text, encoding="utf-8", capture_output=True,
    )
    assert result.returncode == expected, result.stderr or result.stdout
    return result.stdout


def test_sibling_titles_are_one_advisory():
    titles = "接入与调度 状态与执行 记忆与检索 安全与治理 能力与扩展".split()
    output = audit("".join(f"### {title}\n" for title in titles))
    assert output.count("[S1]") == 1
    assert "heading_frame: L1 至 L5，共 5 处" in output


def test_numbered_titles_with_children_and_high_severity():
    text = "".join(f"## {i}. 如何处理{topic}\n### 示例\n" for i, topic in enumerate("甲乙丙"))
    output = audit(text + "下面我们来介绍错误处理。", expected=1)
    assert "heading_frame: L1 至 L5" in output
    assert "[S3]" in output


@pytest.mark.parametrize("intro", [True, False])
def test_dense_labels_with_or_without_leads(intro):
    text = ""
    for heading, lead in zip("甲乙丙", ["请求从这里进入。", "排队之后呢？", "最后一步："]):
        text += f"## {heading}\n"
        if intro:
            text += lead + "\n"
        text += LABELS + "  - 嵌套说明。\n"
    output = audit(text)
    assert output.count("labeled_sections") == 1
    assert "共 6 个标签" in output
    assert ("总起句" in output) == intro


def test_plain_lists_with_a_lead_in():
    text = "".join(f"## {heading}\n可选操作如下：\n- 暂停\n- 继续\n" for heading in "甲乙丙")
    assert "intro_lists: L1 至 L9" in audit(text)


def test_repeated_tradeoff_tail_needs_no_list():
    text = "".join(f"## {heading}\n说明。\n**取舍与代价**：多等两秒。\n" for heading in "甲乙丙")
    assert "tradeoff_tail: L3 至 L9，共 3 处" in audit(text)


def test_packed_items_aggregate_and_ignore_short_enumerations():
    output = audit(f"- 甲；乙；丙；丁。\n1. {PACKED}\n2. {PACKED}\n{PACKED}")
    assert "packed_list_item: L2 至 L3，共 2 处" in output


def test_isolated_lists_different_parents_and_nonprose():
    sample = "## 方法与步骤\n" + LABELS + "- " + PACKED
    hidden = "\n".join(prefix + sample.replace("\n", "\n" + prefix)
                       for prefix in ["> ", "    ", "\t", "| "])
    text = f"~~~md\n{sample}\n~~~\n{hidden}\n- `{PACKED}`\n"
    for chapter in "甲乙丙":
        text += f"# {chapter}\n## 上传与下载\n{LABELS}"
    assert audit(text).strip() == "ai flavor check: ok"


def test_mixed_document_does_not_flag_english_lists():
    text = "简短前言。\n" + "## Jobs\n- **Name**: a\n- **ID**: b\n" * 3
    assert audit(text).strip() == "ai flavor check: ok"


def test_mixed_yu_he_and_colon_titles_flag_while_enumerated_titles_pass():
    mixed = "### 接入与调度\n### 状态和执行\n### 记忆与检索\n"
    assert "heading_frame: L1 至 L3，共 3 处" in audit(mixed)

    colon = "### 背景：为什么要做\n### 方案：怎么落地\n### 风险：如何控制\n"
    assert "heading_frame: L1 至 L3，共 3 处" in audit(colon)

    enumerated = "### 场景 1：新场景接入\n### 场景 2：日常巡检\n### 场景 3：数据回流\n"
    assert audit(enumerated).strip() == "ai flavor check: ok"


def test_paired_labels_flag_and_skip_comparisons_or_single_hit():
    text = (
        "- **任务级授权与凭据托管**：每次任务单独签发。\n"
        "- **按需加载和脚本分工**：批处理交由脚本执行。\n"
    )
    assert "paired_label: L1 至 L2，共 2 处" in audit(text)

    comparisons = (
        "- **客户端与服务端差异**：校验时机不同。\n"
        "- **同步和异步对比**：吞吐与延迟取舍不同。\n"
    )
    assert audit(comparisons).strip() == "ai flavor check: ok"

    single = "- **授权与凭据**：每次任务单独签发。\n- **超时重查**：重试前核查外部状态。\n"
    assert audit(single).strip() == "ai flavor check: ok"


def test_arrow_chains_flag_long_or_three_arrows_and_allow_short_flows():
    long_two = (
        "- 渠道规范（各平台版规和反风控常识，由平台维护）→ "
        "租户知识（品牌卖点、目标客户和禁用词）→ "
        "账号人设（不同账号的口吻和背景说明）。\n"
    )
    assert "arrow_chain: L1，共 1 处" in audit(long_two)

    four_hop = "请求进入 → 鉴权 → 路由 → 落盘。\n"
    assert "arrow_chain: L1，共 1 处" in audit(four_hop)

    short_ok = "流程：送标 → 标注 → 质检。\n改前 → 改后。\n"
    assert audit(short_ok).strip() == "ai flavor check: ok"


def test_abstract_count_flags_repeated_shells_only():
    repeated = "本节补齐三个关键细节。\n上线前确认五个设计边界。\n"
    assert "abstract_count: L1 至 L2，共 2 处" in audit(repeated)

    single = "本节只讨论三个核心机制。\n"
    assert audit(single).strip() == "ai flavor check: ok"
