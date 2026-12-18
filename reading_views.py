"""Pure text builders for the result views used by the GUI."""

from typing import List

from liuyao_core import (
    get_changing_hexagram,
    get_hexagram_info,
    get_yao_name,
    hexagram_to_line_values,
)
from liuyao_data import get_hexagram_data


def _validate_inputs(hexagram_list: List[int], changing_lines: List[int]) -> None:
    """Validate both inputs using the core conversion contract."""
    hexagram_to_line_values(hexagram_list, changing_lines)


def build_overview(
    hexagram_list: List[int], changing_lines: List[int], question: str = ""
) -> str:
    """Build a compact summary while retaining initial-to-top line order."""
    _validate_inputs(hexagram_list, changing_lines)
    if not isinstance(question, str):
        raise ValueError("question 必须是字符串")

    info = get_hexagram_info(hexagram_list)
    values = hexagram_to_line_values(hexagram_list, changing_lines)
    output = [
        "【结果概要】",
        "=" * 40,
        f"占问：{question.strip() or '未填写'}",
        f"爻值（初至上）：{' '.join(map(str, values))}",
        f"本卦：{info['name']}卦",
    ]
    if changing_lines:
        changed = get_hexagram_info(
            get_changing_hexagram(hexagram_list, changing_lines)
        )
        positions = "、".join(str(position + 1) for position in changing_lines)
        output.extend([f"动爻：第 {positions} 爻", f"之卦：{changed['name']}卦"])
    else:
        output.extend(["动爻：无", "之卦：无动爻"])
    return "\n".join(output)


def build_hexagram_text(
    hexagram_list: List[int], changing_lines: List[int]
) -> str:
    """Build the original hexagram text and mark each changing line."""
    _validate_inputs(hexagram_list, changing_lines)
    info = get_hexagram_info(hexagram_list)
    data = get_hexagram_data(info["name"]) or {}
    output = [
        f"【{info['name']}卦】",
        "=" * 40,
        "",
        f"卦辞：{data.get('卦辞', '无')}",
        "",
        f"象辞：{data.get('象辞', '无')}",
        "",
        f"彖辞：{data.get('彖辞', '无')}",
        "",
        f"上下卦：{data.get('上下卦', '无')}",
        f"五行：{data.get('五行', '无')}",
        "",
        "【爻辞】",
    ]
    line_texts = data.get("爻辞", {})
    for position, value in enumerate(hexagram_list):
        name = get_yao_name(position, value)
        marker = " [动爻]" if position in changing_lines else ""
        output.append(f"{name}: {line_texts.get(name, '无')}{marker}")
    return "\n".join(output)


def build_changed_text(
    hexagram_list: List[int], changing_lines: List[int]
) -> str:
    """Build changed-hexagram text, or a stable no-change state."""
    _validate_inputs(hexagram_list, changing_lines)
    get_hexagram_info(hexagram_list)
    if not changing_lines:
        return "【变卦】\n\n本卦没有动爻，无变卦。"

    changed_hexagram = get_changing_hexagram(hexagram_list, changing_lines)
    changed = get_hexagram_info(changed_hexagram)
    data = get_hexagram_data(changed["name"]) or {}
    output = [
        f"【变卦：{changed['name']}卦】",
        "=" * 40,
        "",
        f"卦辞：{data.get('卦辞', '无')}",
        "",
        f"象辞：{data.get('象辞', '无')}",
        "",
        f"上下卦：{data.get('上下卦', '无')}",
        f"五行：{data.get('五行', '无')}",
        "",
        "【动爻】",
    ]
    for position in changing_lines:
        value = hexagram_list[position]
        name = get_yao_name(position, value)
        output.append(f"{name}: {'阳变阴' if value == 1 else '阴变阳'}")
    return "\n".join(output)
