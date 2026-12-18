#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
六爻算卦核心算法模块
包含起卦、卦象转换、变卦计算、记录管理等功能
"""
import random
import os
import re
from pathlib import Path
from datetime import datetime
from typing import List, Tuple, Dict, Optional, Union

from liuyao_data import HEXAGRAM_NAMES, get_hexagram_data, get_hexagram_name
from record_store import append_record, clear_records_file, read_records


DEFAULT_RECORDS_PATH = Path(__file__).resolve().with_name("liuyao_records.json")

# 八卦编码均按初爻到三爻排列。纳甲常量来自传统京房纳甲规则，
# 编码方向与本项目“初爻在索引 0”约定一致。
TRIGRAM_CODES = ("111", "110", "101", "100", "011", "010", "001", "000")
TRIGRAM_NAMES = ("乾", "兑", "离", "震", "巽", "坎", "艮", "坤")
TRIGRAM_ELEMENTS = ("金", "金", "火", "木", "木", "水", "土", "土")
NAJIA_RULES = (
    (("甲", "子寅辰"), ("壬", "午申戌")),
    (("丁", "巳卯丑"), ("丁", "亥酉未")),
    (("己", "卯丑亥"), ("己", "酉未巳")),
    (("庚", "子寅辰"), ("庚", "午申戌")),
    (("辛", "丑亥酉"), ("辛", "未巳卯")),
    (("戊", "寅辰午"), ("戊", "申戌子")),
    (("丙", "辰午申"), ("丙", "戌子寅")),
    (("乙", "未巳卯"), ("癸", "丑亥酉")),
)
BRANCH_ELEMENTS = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木",
    "辰": "土", "巳": "火", "午": "火", "未": "土",
    "申": "金", "酉": "金", "戌": "土", "亥": "水",
}
FIVE_ELEMENTS = ("木", "火", "土", "金", "水")
SIX_RELATIVES = ("兄弟", "父母", "官鬼", "妻财", "子孙")


def _resolve_records_path(filepath: Optional[Union[str, os.PathLike]]) -> Path:
    """Resolve record paths relative to the application when no path is given."""
    return DEFAULT_RECORDS_PATH if filepath is None else Path(filepath).expanduser()


def _validate_hexagram(hexagram_list: List[int]) -> None:
    """Validate the six lines while keeping the public error type stable."""
    if not isinstance(hexagram_list, list) or len(hexagram_list) != 6:
        raise ValueError("hexagram_list 必须包含 6 个 0/1 爻值")
    if any(type(yao) is not int or yao not in (0, 1) for yao in hexagram_list):
        raise ValueError("hexagram_list 必须包含 6 个 0/1 爻值")


def _validate_changing_lines(changing_lines: List[int]) -> None:
    """Validate changing-line positions and reject ambiguous duplicates."""
    if not isinstance(changing_lines, list):
        raise ValueError("changing_lines 必须是 0-5 的位置列表")
    if any(type(line_pos) is not int or line_pos not in range(6)
           for line_pos in changing_lines):
        raise ValueError("changing_lines 中的位置必须在 0-5 范围内")
    if len(set(changing_lines)) != len(changing_lines):
        raise ValueError("changing_lines 中的位置不能重复")


# ============================================================================
# 起卦功能
# ============================================================================

def parse_line_values(value_text: str) -> List[int]:
    """Parse six bottom-to-top line values written as 6/7/8/9."""
    if not isinstance(value_text, str):
        raise ValueError("手动爻值必须是文本")

    parts = [part for part in re.split(r"[\s,，]+", value_text.strip()) if part]
    if len(parts) != 6:
        raise ValueError("请按初爻到上爻输入 6 个爻值，例如：6 7 8 9 7 8")

    try:
        values = [int(part) for part in parts]
    except ValueError as exc:
        raise ValueError("爻值只能使用 6、7、8、9") from exc

    if any(value not in (6, 7, 8, 9) for value in values):
        raise ValueError("爻值只能使用 6、7、8、9")
    return values


def cast_hexagram_from_values(line_values: List[int]) -> Tuple[List[int], List[int]]:
    """Convert six 6/7/8/9 values into the project's 0/1 representation."""
    if not isinstance(line_values, list) or len(line_values) != 6:
        raise ValueError("line_values 必须包含 6 个 6/7/8/9 爻值")
    if any(type(value) is not int or value not in (6, 7, 8, 9)
           for value in line_values):
        raise ValueError("line_values 必须包含 6 个 6/7/8/9 爻值")

    hexagram_list = [1 if value in (7, 9) else 0 for value in line_values]
    changing_lines = [position for position, value in enumerate(line_values)
                      if value in (6, 9)]
    return hexagram_list, changing_lines


def hexagram_to_line_values(hexagram_list: List[int],
                             changing_lines: List[int]) -> List[int]:
    """Rebuild 6/7/8/9 values from a hexagram and its changing positions."""
    _validate_hexagram(hexagram_list)
    _validate_changing_lines(changing_lines)
    changing = set(changing_lines)
    return [
        9 if yao == 1 and position in changing
        else 6 if yao == 0 and position in changing
        else 7 if yao == 1
        else 8
        for position, yao in enumerate(hexagram_list)
    ]

def cast_hexagram() -> Tuple[List[int], List[int]]:
    """
    模拟摇卦，使用 3 枚硬币从初爻到上爻
    
    硬币规则：
    - 正面 (字) = 3，反面 (花) = 2
    - 三枚硬币总和：6(老阴)、7(少阳)、8(少阴)、9(老阳)
    - 6 和 9 为动爻 (changing lines)
    
    Returns:
        tuple: (hexagram_list, changing_lines)
            - hexagram_list: 6 个爻的列表，从初爻到上爻，阳爻=1，阴爻=0
            - changing_lines: 动爻位置列表 (0-5，0 为初爻)
    """
    line_values = [
        sum(random.randint(2, 3) for _ in range(3))
        for _ in range(6)
    ]
    return cast_hexagram_from_values(line_values)


# ============================================================================
# 卦象转换
# ============================================================================

def hexagram_to_binary(hexagram_list: List[int]) -> str:
    """
    将六爻列表转换为二进制字符串
    
    Args:
        hexagram_list: 从初爻到上爻的列表，阳爻=1，阴爻=0
        
    Returns:
        二进制字符串（初爻在最左侧，即最高位）
    """
    _validate_hexagram(hexagram_list)
    # 从初爻 (索引 0) 到上爻 (索引 5)，初爻为最高位
    binary = ''.join(str(yao) for yao in hexagram_list)
    return binary


def hexagram_to_index(hexagram_list: List[int]) -> int:
    """
    将六爻列表转换为 64 卦索引
    
    Args:
        hexagram_list: 从初爻到上爻的列表，阳爻=1，阴爻=0
        
    Returns:
        卦的索引 (0-63)
        
    Note:
        索引计算：初爻为最高位，上爻为最低位 (与 liuyao_data.py 一致)
        例如：[1,1,1,1,1,1] (全阳) = 111111 = 63
    """
    _validate_hexagram(hexagram_list)
    index = 0
    for i, yao in enumerate(hexagram_list):
        # 初爻 (i=0) 为最高位，上爻 (i=5) 为最低位
        index += yao * (2 ** (5 - i))
    return index


def get_hexagram_info(hexagram_list: List[int]) -> Dict:
    """
    获取卦象详细信息
    
    Args:
        hexagram_list: 从初爻到上爻的列表
        
    Returns:
        包含卦名、索引、二进制、卦辞等信息的字典
    """
    index = hexagram_to_index(hexagram_list)
    binary = hexagram_to_binary(hexagram_list)
    name = get_hexagram_name(index)
    
    info = {
        "index": index,
        "binary": binary,
        "name": name,
        "hexagram_list": hexagram_list,
        "yao_symbols": [format_yao_symbol(yao) for yao in hexagram_list],
        "data": None
    }
    
    # 如果有详细数据，获取卦辞等信息
    if name:
        hex_data = get_hexagram_data(name)
        if hex_data:
            info["data"] = {
                "卦辞": hex_data.get("卦辞", ""),
                "象辞": hex_data.get("象辞", ""),
                "彖辞": hex_data.get("彖辞", ""),
                "上下卦": hex_data.get("上下卦", ""),
                "五行": hex_data.get("五行", "")
            }
    
    return info


# ============================================================================
# 变卦计算
# ============================================================================

def get_changing_hexagram(hexagram_list: List[int], changing_lines: List[int]) -> List[int]:
    """
    根据动爻计算变卦
    
    Args:
        hexagram_list: 原始卦的六爻列表
        changing_lines: 动爻位置列表 (0-5)
        
    Returns:
        变卦的六爻列表
    """
    _validate_hexagram(hexagram_list)
    _validate_changing_lines(changing_lines)
    changed = hexagram_list.copy()
    
    for line_pos in changing_lines:
        # 动爻变化：阳变阴，阴变阳
        changed[line_pos] = 1 - changed[line_pos]
    
    return changed


# ============================================================================
# 基础纳甲排盘
# ============================================================================

def _get_shi_ying(symbol: str) -> Tuple[int, int, int]:
    """Return one-based shi, ying and palace-decision positions."""
    outer = symbol[3:]
    inner = symbol[:3]

    def result(shi: int, palace_position: Optional[int] = None) -> Tuple[int, int, int]:
        ying = shi - 3 if shi > 3 else shi + 3
        return shi, ying, shi if palace_position is None else palace_position

    if outer[2] == inner[2]:
        if outer[1] != inner[1] and outer[0] != inner[0]:
            return result(2)
    elif outer[1] == inner[1] and outer[0] == inner[0]:
        return result(5)

    if outer[1] == inner[1]:
        if outer[0] != inner[0] and outer[2] != inner[2]:
            return result(4, 6)
    elif outer[0] == inner[0] and outer[2] == inner[2]:
        return result(3, 6)

    if outer[0] == inner[0]:
        if outer[1] != inner[1] and outer[2] != inner[2]:
            return result(4)
    elif outer[1] == inner[1] and outer[2] == inner[2]:
        return result(1)

    if outer == inner:
        return result(6)
    return result(3)


def _get_palace_index(symbol: str, palace_position: int) -> int:
    outer = symbol[3:]
    inner = symbol[:3]
    is_returning_soul = (
        outer[1] != inner[1]
        and outer[0] == inner[0]
        and outer[2] == inner[2]
    )

    if is_returning_soul:
        return TRIGRAM_CODES.index(inner)
    if palace_position in (1, 2, 3, 6):
        return TRIGRAM_CODES.index(outer)

    inverted_inner = "".join(str(int(bit) ^ 1) for bit in inner)
    return TRIGRAM_CODES.index(inverted_inner)


def _get_hexagram_palace_type(symbol: str, shi_line: int) -> str:
    outer = symbol[3:]
    inner = symbol[:3]
    if outer == inner:
        return "本宫卦"
    if outer[1] == inner[1] and outer[0] != inner[0] and outer[2] != inner[2]:
        return "游魂卦"
    if outer[1] != inner[1] and outer[0] == inner[0] and outer[2] == inner[2]:
        return "归魂卦"
    return f"{shi_line}世卦"


def _get_six_relative(palace_element: str, line_element: str) -> str:
    difference = (FIVE_ELEMENTS.index(palace_element)
                  - FIVE_ELEMENTS.index(line_element)) % 5
    return SIX_RELATIVES[difference]


def get_najia_info(hexagram_list: List[int]) -> Dict:
    """Return deterministic Najia basics without calendar-dependent six spirits."""
    _validate_hexagram(hexagram_list)
    symbol = hexagram_to_binary(hexagram_list)
    inner_index = TRIGRAM_CODES.index(symbol[:3])
    outer_index = TRIGRAM_CODES.index(symbol[3:])
    shi_line, ying_line, palace_position = _get_shi_ying(symbol)
    palace_index = _get_palace_index(symbol, palace_position)
    palace_element = TRIGRAM_ELEMENTS[palace_index]

    inner_stem, inner_branches = NAJIA_RULES[inner_index][0]
    outer_stem, outer_branches = NAJIA_RULES[outer_index][1]
    stems_branches = (
        [f"{inner_stem}{branch}" for branch in inner_branches]
        + [f"{outer_stem}{branch}" for branch in outer_branches]
    )

    lines = []
    for position, stem_branch in enumerate(stems_branches):
        element = BRANCH_ELEMENTS[stem_branch[1]]
        role = "世" if position == shi_line - 1 else "应" if position == ying_line - 1 else ""
        lines.append({
            "position": position,
            "yao_name": get_yao_name(position, hexagram_list[position]),
            "stem_branch": stem_branch,
            "element": element,
            "relative": _get_six_relative(palace_element, element),
            "role": role,
        })

    return {
        "palace": TRIGRAM_NAMES[palace_index],
        "palace_element": palace_element,
        "palace_type": _get_hexagram_palace_type(symbol, shi_line),
        "shi_line": shi_line - 1,
        "ying_line": ying_line - 1,
        "lines": lines,
    }


def format_najia_display(hexagram_list: List[int],
                         changing_lines: Optional[List[int]] = None) -> str:
    """Format a compact Najia board from top line to first line."""
    changing_lines = [] if changing_lines is None else changing_lines
    _validate_changing_lines(changing_lines)
    hex_info = get_hexagram_info(hexagram_list)
    najia = get_najia_info(hexagram_list)
    changing = set(changing_lines)

    output = [
        f"【{hex_info['name']}卦 · 基础纳甲】",
        "=" * 52,
        f"卦宫：{najia['palace']}宫（{najia['palace_element']}） · {najia['palace_type']}",
        f"世爻：{get_yao_name(najia['shi_line'], hexagram_list[najia['shi_line']])}  "
        f"应爻：{get_yao_name(najia['ying_line'], hexagram_list[najia['ying_line']])}",
        "",
        "爻位   世应  六亲  纳甲  五行  爻象",
        "-" * 52,
    ]

    for line in reversed(najia["lines"]):
        position = line["position"]
        symbol = format_yao_symbol(hexagram_list[position], position in changing)
        output.append(
            f"{line['yao_name']:<4}  {line['role'] or '  ':<2}  "
            f"{line['relative']:<4}  {line['stem_branch']:<2}   "
            f"{line['element']:<2}   {symbol}"
        )

    if changing_lines:
        changed = get_changing_hexagram(hexagram_list, changing_lines)
        changed_info = get_hexagram_info(changed)
        positions = "、".join(str(position + 1) for position in changing_lines)
        output.extend(["", f"动爻：第 {positions} 爻", f"之卦：{changed_info['name']}卦"])

    output.extend(["", "※ 此处为不含日辰、月建、六神和旬空的基础纳甲排盘。"])
    return "\n".join(output)


# ============================================================================
# 记录管理
# ============================================================================

def save_record(hexagram_list: List[int], changing_lines: List[int],
                question: str = "", note: str = "", 
                filepath: Optional[Union[str, os.PathLike]] = None) -> Dict:
    """
    保存占卜记录到 JSON 文件
    
    Args:
        hexagram_list: 卦的六爻列表
        changing_lines: 动爻位置列表
        question: 占问的问题
        note: 备注
        filepath: JSON 文件路径
        
    Returns:
        保存的记录字典
    """
    filepath = _resolve_records_path(filepath)

    # 获取卦象信息
    hex_info = get_hexagram_info(hexagram_list)
    
    # 计算变卦
    changed_hex = get_changing_hexagram(hexagram_list, changing_lines)
    changed_info = get_hexagram_info(changed_hex)
    
    record = {
        "timestamp": datetime.now().isoformat(),
        "question": question,
        "note": note,
        "original": {
            "hexagram_list": hexagram_list.copy(),
            "changing_lines": changing_lines.copy(),
            "name": hex_info["name"],
            "index": hex_info["index"],
            "binary": hex_info["binary"]
        },
        "changed": {
            "hexagram_list": changed_hex,
            "name": changed_info["name"],
            "index": changed_info["index"],
            "binary": changed_info["binary"]
        }
    }

    append_record(filepath, record)
    
    return record


def load_records(filepath: Optional[Union[str, os.PathLike]] = None,
                 strict: bool = False) -> List[Dict]:
    """
    加载历史记录
    
    Args:
        filepath: JSON 文件路径
        strict: 是否在记录文件损坏时抛出 ValueError
        
    Returns:
        记录列表
    """
    return read_records(_resolve_records_path(filepath), strict=strict)


def clear_records(filepath: Optional[Union[str, os.PathLike]] = None) -> bool:
    """
    清空历史记录
    
    Args:
        filepath: JSON 文件路径
        
    Returns:
        是否成功
    """
    return clear_records_file(_resolve_records_path(filepath))


# ============================================================================
# 显示格式化
# ============================================================================

def format_yao_symbol(yao: int, is_changing: bool = False) -> str:
    """
    将爻转换为符号表示
    
    Args:
        yao: 爻的值 (0=阴，1=阳)
        is_changing: 是否为动爻
        
    Returns:
        符号字符串 (⚊=阳，⚋=阴)
    """
    if type(yao) is not int or yao not in (0, 1):
        raise ValueError("yao 必须是 0 或 1")
    if yao == 1:
        return "⚊" if not is_changing else "⚊○"  # 阳爻，动爻加○
    else:
        return "⚋" if not is_changing else "⚋×"  # 阴爻，动爻加×


def format_hexagram_display(hexagram_list: List[int], changing_lines: List[int] = None,
                            show_name: bool = True) -> str:
    """
    格式化卦象显示
    
    Args:
        hexagram_list: 从初爻到上爻的列表
        changing_lines: 动爻位置列表
        show_name: 是否显示卦名
        
    Returns:
        格式化的卦象字符串
    """
    _validate_hexagram(hexagram_list)
    _validate_changing_lines(changing_lines if changing_lines is not None else [])
    lines = []
    
    # 获取卦名
    if show_name:
        index = hexagram_to_index(hexagram_list)
        name = get_hexagram_name(index)
        if name:
            lines.append(f"【{name}卦】")
    
    # 从上爻到初爻显示 (传统显示方式)
    for i in range(5, -1, -1):
        yao = hexagram_list[i]
        is_changing = changing_lines and i in changing_lines
        symbol = format_yao_symbol(yao, is_changing)
        yao_name = ["初", "二", "三", "四", "五", "上"][i]
        yao_type = "九" if yao == 1 else "六"
        lines.append(f"  {yao_name}{yao_type}: {symbol}")
    
    return '\n'.join(lines)


def format_full_reading(hexagram_list: List[int], changing_lines: List[int],
                        question: str = "") -> str:
    """
    格式化完整的占卜解读
    
    Args:
        hexagram_list: 本卦六爻列表
        changing_lines: 动爻位置列表
        question: 占问问题
        
    Returns:
        完整解读字符串
    """
    output = []
    output.append("=" * 50)
    output.append("六爻占卜结果")
    output.append("=" * 50)
    
    if question:
        output.append(f"\n占问：{question}")
    
    # 本卦信息
    output.append("\n【本卦】")
    output.append(format_hexagram_display(hexagram_list, changing_lines))
    
    hex_info = get_hexagram_info(hexagram_list)
    if hex_info["data"]:
        output.append(f"\n卦辞：{hex_info['data']['卦辞']}")
        output.append(f"象辞：{hex_info['data']['象辞']}")
    
    # 变卦信息
    if changing_lines:
        changed_hex = get_changing_hexagram(hexagram_list, changing_lines)
        output.append("\n【变卦】")
        output.append(format_hexagram_display(changed_hex, show_name=True))
        
        changed_info = get_hexagram_info(changed_hex)
        if changed_info["data"]:
            output.append(f"\n卦辞：{changed_info['data']['卦辞']}")
    
    output.append("\n" + "=" * 50)
    
    return '\n'.join(output)


def build_ai_interpretation_prompt(hexagram_list: List[int],
                                   changing_lines: List[int],
                                   question: str = "") -> str:
    """Build a factual, copyable prompt without sending data to any service."""
    _validate_hexagram(hexagram_list)
    _validate_changing_lines(changing_lines)
    if not isinstance(question, str):
        raise ValueError("question 必须是字符串")

    original = get_hexagram_info(hexagram_list)
    original_data = get_hexagram_data(original["name"]) or {}
    line_values = hexagram_to_line_values(hexagram_list, changing_lines)
    changed_hexagram = get_changing_hexagram(hexagram_list, changing_lines)
    changed = get_hexagram_info(changed_hexagram)
    changed_data = get_hexagram_data(changed["name"]) or {}

    facts = [
        "【占问资料】",
        f"问题：{question.strip() or '未填写'}",
        "爻序：以下六个爻值均按初爻到上爻排列",
        f"爻值：{' '.join(str(value) for value in line_values)}",
        "规则：6=老阴、7=少阳、8=少阴、9=老阳；6 和 9 为动爻",
        "",
        "【本卦】",
        f"卦名：{original['name']}卦",
        f"二进制：{original['binary']}（初爻为最高位）",
        f"上下卦：{original_data.get('上下卦', '无')}",
        f"卦辞：{original_data.get('卦辞', '无')}",
        f"象辞：{original_data.get('象辞', '无')}",
    ]

    if changing_lines:
        facts.extend(["", "【动爻】"])
        for position in changing_lines:
            yao_name = get_yao_name(position, hexagram_list[position])
            yao_text = original_data.get("爻辞", {}).get(yao_name, "无")
            facts.append(f"{yao_name}：{yao_text}")
        facts.extend([
            "",
            "【之卦】",
            f"卦名：{changed['name']}卦",
            f"二进制：{changed['binary']}（初爻为最高位）",
            f"上下卦：{changed_data.get('上下卦', '无')}",
            f"卦辞：{changed_data.get('卦辞', '无')}",
            f"象辞：{changed_data.get('象辞', '无')}",
        ])
    else:
        facts.extend(["", "【动爻与之卦】", "本卦无动爻，请以本卦整体含义为主。"]) 

    instructions = [
        "",
        "【解读要求】",
        "你是周易文化研究助手。请严格基于以上资料，按以下结构作答：",
        "1. 本卦核心含义：区分经典原文与现代解释。",
        "2. 动爻分析：逐爻说明；无动爻时明确说明以本卦为主。",
        "3. 变化趋势：说明本卦到之卦的变化，不夸大因果。",
        "4. 结合问题给出可执行、可复核的现实建议。",
        "5. 明确说明内容仅供文化研究和娱乐参考。",
        "不得作出医疗、法律、投资等领域的确定性承诺，也不得虚构缺失资料。",
    ]
    return "\n".join(facts + instructions)


# ============================================================================
# 解卦解释功能
# ============================================================================

def get_interpretation(hexagram_info: Dict, question: str = "", 
                       changing_lines: List[int] = None,
                       changed_hex_info: Dict = None) -> str:
    """
    生成解卦解释
    
    Args:
        hexagram_info: 本卦信息字典（来自 get_hexagram_info）
        question: 占问的问题
        changing_lines: 动爻位置列表（可选）
        changed_hex_info: 变卦信息字典（可选）
        
    Returns:
        通俗的解释文本
    """
    output = []
    
    # 获取卦名和数据
    hex_name = hexagram_info.get("name", "未知")
    hex_data = hexagram_info.get("data") or {}
    
    # 获取完整的卦数据（包含爻辞）
    full_hex_data = get_hexagram_data(hex_name) or {}
    
    # ========== 1. 卦名和卦辞解读 ==========
    output.append("=" * 50)
    output.append("【解卦详解】")
    output.append("=" * 50)
    
    if question:
        output.append(f"\n占问事项：{question}")
    
    output.append(f"\n【本卦】{hex_name}卦")
    output.append("-" * 40)
    
    # 卦辞解读
    if hex_data.get("卦辞"):
        output.append(f"\n★ 卦辞：{hex_data['卦辞']}")
        output.append(f"\n  解读：{_interpret_judgment(hex_name, hex_data['卦辞'])}")
    
    # 象辞指引
    if hex_data.get("象辞"):
        output.append(f"\n★ 象辞：{hex_data['象辞']}")
        output.append(f"\n  指引：{_interpret_image(hex_name, hex_data['象辞'])}")
    
    # 上下卦和五行
    if hex_data.get("上下卦"):
        output.append(f"\n  卦象结构：{hex_data['上下卦']}")
    if hex_data.get("五行"):
        output.append(f"  五行属性：{hex_data['五行']}")
    
    # ========== 2. 动爻说明 ==========
    if changing_lines:
        output.append("\n" + "=" * 40)
        output.append("【动爻解析】")
        output.append("-" * 40)
        
        yao_names = ["初", "二", "三", "四", "五", "上"]
        hexagram_list = hexagram_info.get("hexagram_list", [])
        
        for pos in changing_lines:
            yao_value = hexagram_list[pos] if pos < len(hexagram_list) else 0
            yao_name = get_yao_name(pos, yao_value)
            
            # 获取爻辞（使用完整卦数据）
            yao_text = ""
            if full_hex_data.get("爻辞"):
                yao_text = full_hex_data["爻辞"].get(yao_name, "")
            
            change_type = "阳爻变阴" if yao_value == 1 else "阴爻变阳"
            
            output.append(f"\n★ {yao_name} 动 ({change_type})")
            if yao_text:
                output.append(f"  爻辞：{yao_text}")
                output.append(f"  解析：{_interpret_changing_yao(hex_name, yao_name, yao_text)}")
    
    # ========== 3. 变卦趋势 ==========
    if changed_hex_info and changing_lines:
        changed_name = changed_hex_info.get("name", "未知")
        changed_data = changed_hex_info.get("data") or {}
        
        output.append("\n" + "=" * 40)
        output.append("【变卦趋势】")
        output.append("-" * 40)
        output.append(f"\n  变卦：{changed_name}卦")
        
        if changed_data.get("卦辞"):
            output.append(f"  变卦卦辞：{changed_data['卦辞']}")
        
        output.append(f"\n  趋势解读：{_interpret_transformation(hex_name, changed_name)}")
    
    # ========== 4. 通俗建议 ==========
    output.append("\n" + "=" * 40)
    output.append("【综合建议】")
    output.append("-" * 40)
    output.append(f"\n{get_general_advice(hex_name, changing_lines, changed_hex_info)}")
    
    output.append("\n" + "=" * 50)
    output.append("※ 以上解读仅供参考，请理性对待")
    output.append("=" * 50)
    
    return '\n'.join(output)


def _interpret_judgment(hex_name: str, judgment: str) -> str:
    """解读卦辞的含义"""
    interpretations = {
        "乾": "此卦象征天道运行，刚健有力。表示事情发展顺利，但需要坚持不懈的努力。",
        "坤": "此卦象征大地承载，柔顺包容。表示宜顺势而为，以柔克刚，厚德载物。",
        "屯": "此卦象征万物初生，艰难萌芽。表示事情刚开始，会有困难，需要耐心等待时机。",
        "蒙": "此卦象征启蒙学习，懵懂求知。表示需要虚心学习，寻求指导，不宜贸然行动。",
        "需": "此卦象征等待时机，蓄势待发。表示需要耐心等待，不可急躁冒进。",
        "讼": "此卦象征争执诉讼，意见不合。表示可能有纠纷，宜和解退让，避免冲突。",
        "师": "此卦象征行军作战，众人行动。表示需要组织力量，统一行动，可成大事。",
        "比": "此卦象征亲密比辅，相互帮助。表示宜与人合作，建立良好关系。",
        "小畜": "此卦象征小有积蓄，力量不足。表示需要积累力量，暂不宜大举行动。",
        "履": "此卦象征谨慎行走，如履薄冰。表示需要小心谨慎，按规矩办事。",
        "泰": "此卦象征通达安泰，阴阳和谐。表示运势良好，诸事顺利，宜把握机会。",
        "否": "此卦象征闭塞不通，阴阳不交。表示运势不佳，宜守不宜进，等待转机。",
        "同人": "此卦象征与人同心，团结协作。表示宜与人合作，共同努力可成事。",
        "大有": "此卦象征大有所获，丰收富足。表示运势旺盛，收获颇丰，但需防骄傲。",
        "谦": "此卦象征谦虚谨慎，低调行事。表示宜保持谦逊，不骄不躁，可获吉祥。",
        "豫": "此卦象征愉悦安乐，准备充分。表示心情舒畅，宜做好准备迎接机会。",
        "随": "此卦象征随顺适应，顺势而为。表示宜随遇而安，灵活变通。",
        "蛊": "此卦象征积弊需除，整治革新。表示需要清理问题，改革旧制。",
        "临": "此卦象征亲临督导，居高临下。表示宜主动出击，亲自参与。",
        "观": "此卦象征观察审视，静观其变。表示需要冷静观察，不宜轻举妄动。",
        "噬嗑": "此卦象征咬合咀嚼，排除障碍。表示需要果断处理问题，清除阻碍。",
        "贲": "此卦象征文饰美化，注重外表。表示宜注重形象，但不可过分追求表面。",
        "剥": "此卦象征剥落衰减，阴盛阳衰。表示运势下滑，宜守不宜进，保存实力。",
        "复": "此卦象征恢复复兴，阳气回升。表示运势开始好转，宜积极行动。",
        "无妄": "此卦象征无妄之灾，顺其自然。表示宜守正道，不可妄动，避免意外。",
        "大畜": "此卦象征大积蓄，厚积薄发。表示需要大量积累，时机成熟可大有所为。",
        "颐": "此卦象征颐养身心，自求口实。表示需要注意养生，自食其力。",
        "大过": "此卦象征过度非常，非常时期。表示情况特殊，需要非常手段，但需谨慎。",
        "坎": "此卦象征险陷重重，困难险阻。表示处境艰难，需要谨慎应对，坚守信念。",
        "离": "此卦象征光明依附，明亮美丽。表示运势明朗，宜依附正道，发扬光大。",
        "咸": "此卦象征感应相通，情感交流。表示宜真诚待人，感情沟通顺畅。",
        "恒": "此卦象征恒久持续，坚持不懈。表示需要持之以恒，不可半途而废。",
        "遁": "此卦象征退避隐遁，以退为进。表示宜暂时退让，等待时机。",
        "大壮": "此卦象征强盛壮大，声势浩大。表示力量强大，但需防过刚易折。",
        "晋": "此卦象征晋升进步，光明上升。表示运势上升，宜积极进取。",
        "明夷": "此卦象征光明受损，韬光养晦。表示处境不利，宜低调隐藏，等待时机。",
        "家人": "此卦象征家庭和睦，内外有序。表示宜注重家庭，内部团结。",
        "睽": "此卦象征背离分歧，意见不合。表示可能有矛盾，需要沟通协调。",
        "蹇": "此卦象征艰难险阻，行动困难。表示前路艰难，宜谨慎行事，寻求协助。",
        "解": "此卦象征解除困难，化险为夷。表示问题将得到解决，宜积极应对。",
        "损": "此卦象征减损舍弃，有所损失。表示需要有所舍弃，舍小得大。",
        "益": "此卦象征增益收获，有利可图。表示运势良好，有所收获，宜积极进取。",
        "夬": "此卦象征决断果断，清除小人。表示需要果断决策，清除障碍。",
        "姤": "此卦象征相遇邂逅，不期而遇。表示会有意外相遇，需谨慎对待。",
        "萃": "此卦象征聚集会合，人才汇聚。表示宜团结众人，凝聚力量。",
        "升": "此卦象征上升进步，步步高升。表示运势上升，宜积极进取。",
        "困": "此卦象征困顿受阻，处境艰难。表示暂时困难，需要坚持等待转机。",
        "井": "此卦象征井养不穷，源源不断。表示需要持续努力，会有稳定收获。",
        "革": "此卦象征变革革新，除旧布新。表示需要改变现状，推行改革。",
        "鼎": "此卦象征鼎立稳固，取新烹饪。表示需要建立新秩序，稳固基础。",
        "震": "此卦象征震动惊醒，奋发图强。表示会有震动变化，宜警醒应对。",
        "艮": "此卦象征停止静止，适可而止。表示需要暂停，反思调整。",
        "渐": "此卦象征渐进发展，循序渐进。表示需要按部就班，不可急躁。",
        "归妹": "此卦象征婚嫁结合，以柔顺刚。表示宜顺应形势，不可强求。",
        "丰": "此卦象征丰盛富足，盛大光明。表示运势旺盛，收获丰厚，但需防盛极而衰。",
        "旅": "此卦象征旅行在外，漂泊不定。表示处境不稳定，宜谨慎行事。",
        "巽": "此卦象征顺从进入，柔顺适应。表示宜灵活变通，顺势而为。",
        "兑": "此卦象征喜悦沟通，和睦相处。表示心情愉悦，宜与人交流。",
        "涣": "此卦象征涣散离散，化解凝结。表示需要化解矛盾，重新凝聚。",
        "节": "此卦象征节制约束，适可而止。表示需要自我约束，不可过度。",
        "中孚": "此卦象征诚信中实，以诚待人。表示宜保持诚信，言行一致。",
        "小过": "此卦象征小有过失，稍有过越。表示需要小心谨慎，不可过分。",
        "既济": "此卦象征事已成功，大功告成。表示事情完成，但需防盛极而衰，守成不易。",
        "未济": "此卦象征事未成功，还需努力。表示事情未完成，需要继续努力。",
    }
    
    return interpretations.get(hex_name, "此卦含义深远，需结合具体情况分析。")


def _interpret_image(hex_name: str, image: str) -> str:
    """解读象辞的指引"""
    images = {
        "乾": "天体运行刚健不息，君子应当效法天道，自强不息，不断进取。",
        "坤": "大地厚实承载万物，君子应当效法地道，厚德载物，包容宽厚。",
        "屯": "云雷交加万物初生，君子应当经纶天下，开创基业。",
        "蒙": "山下出泉启蒙之象，君子应当果决行动，培育德行。",
        "需": "云上于天等待降雨，君子应当饮食宴乐，养精蓄锐。",
        "讼": "天与水违行争讼之象，君子应当慎重开始，避免争端。",
        "师": "地中有水聚众之象，君子应当容纳百姓，养育众人。",
        "比": "地上有水亲附之象，先王应当封建万国，亲近诸侯。",
        "小畜": "风行天上小有积蓄，君子应当完善文采德行。",
        "履": "上天下泽尊卑有序，君子应当辨别上下，安定民心。",
        "泰": "天地交泰万物通达，君子应当任用贤能，治理天下。",
        "否": "天地不交闭塞不通，君子应当收敛德行，避免灾难。",
        "同人": "天火同人光明普照，君子应当分类辨物，团结众人。",
        "大有": "火在天上大有收获，君子应当遏恶扬善，顺应天命。",
        "谦": "地中有山谦虚之象，君子应当减损多余，补充不足。",
        "豫": "雷出地奋愉悦之象，先王应当制作音乐，崇尚德行。",
        "随": "泽中有雷随顺之象，君子应当向晚休息，养精蓄锐。",
        "蛊": "山下有风蛊坏之象，君子应当振奋民心，培育德行。",
        "临": "地泽临近督导之象，君子应当教化百姓，包容无边。",
        "观": "风行地上观察之象，先王应当巡视四方，观察民情。",
        "噬嗑": "雷电交加咬合之象，先王应当明察刑罚，整肃法令。",
        "贲": "山下有火文饰之象，君子应当明察政务，不滥用刑罚。",
        "剥": "山附于地剥落之象，上位者应当厚待下民，稳固根基。",
        "复": "雷在地中复归之象，先王应当闭关静养，顺应天时。",
        "无妄": "天下雷行无妄之象，先王应当顺应天命，养育万物。",
        "大畜": "天在山中大积蓄，君子应当多识前言往行，培养德行。",
        "颐": "山下有雷颐养之象，君子应当谨慎言语，节制饮食。",
        "大过": "泽灭木大过之象，君子应当独立不惧，遁世无闷。",
        "坎": "水洊至习坎之象，君子应当常保德行，熟悉教化。",
        "离": "明两作离之象，大人应当继承光明，照耀四方。",
        "咸": "山泽通气感应之象，君子应当虚心接受他人意见。",
        "恒": "雷风恒久之象，君子应当坚守正道，不改变方向。",
        "遁": "天下有山退避之象，君子应当远离小人，不显傲慢。",
        "大壮": "雷在天上大壮之象，君子应当克制自己，不越礼法。",
        "晋": "明出地上晋升之象，君子应当自我彰显光明德行。",
        "明夷": "明入地中光明受损，君子应当内藏明智，外示柔顺。",
        "家人": "风自火出家人之象，君子应当言语有物，行为有恒。",
        "睽": "上火下泽睽违之象，君子应当求同存异，和谐相处。",
        "蹇": "山上有水艰难之象，君子应当反身修德，自我完善。",
        "解": "雷雨作解之象，君子应当赦免过失，宽恕罪行。",
        "损": "山下有泽减损之象，君子应当克制愤怒，杜绝欲望。",
        "益": "风雷益之象，君子应当见善则迁，有过则改。",
        "夬": "泽上于天决断之象，君子应当施恩于下，不居功自傲。",
        "姤": "天下有风相遇之象，君主应当施命于四方。",
        "萃": "泽上于地聚集之象，君子应当整修兵器，预防不测。",
        "升": "地中生木上升之象，君子应当顺应德行，积累小善成大德。",
        "困": "泽无水困顿之象，君子应当坚守志向，不惜牺牲生命。",
        "井": "木上有水井养之象，君子应当勤劳为民，互相鼓励。",
        "革": "泽中有火变革之象，君子应当修订历法，明辨时节。",
        "鼎": "木上有火鼎烹之象，君子应当端正位置，凝聚天命。",
        "震": "洊雷震动之象，君子应当恐惧修省，自我完善。",
        "艮": "兼山停止之象，君子应当思不出位，安守本分。",
        "渐": "山上有木渐进之象，君子应当居贤德善俗，循序渐进。",
        "归妹": "泽上有雷归妹之象，君子应当永终知敝，慎始慎终。",
        "丰": "雷电皆至丰盛之象，君子应当判决狱讼，执行刑罚。",
        "旅": "山上有火旅行之象，君子应当明慎用刑，不留狱讼。",
        "巽": "随风巽顺之象，君子应当重申命令，执行事务。",
        "兑": "丽泽喜悦之象，君子应当与朋友讲习，互相学习。",
        "涣": "风行水上涣散之象，先王应当祭祀上帝，建立宗庙。",
        "节": "泽上有水节制之象，君子应当制定制度，评议德行。",
        "中孚": "风泽中孚诚信之象，君子应当评议狱讼，缓期执行。",
        "小过": "山上有雷小过之象，君子应当行为过恭，丧事过哀，用度过俭。",
        "既济": "水在火上既济之象，君子应当思患预防，未雨绸缪。",
        "未济": "火在水上未济之象，君子应当谨慎辨别事物，各归其位。",
    }
    
    return images.get(hex_name, "此象辞含义深远，需结合卦象整体理解。")


def _interpret_changing_yao(hex_name: str, yao_name: str, yao_text: str) -> str:
    """解读动爻的含义"""
    # 针对特定卦和爻的解读
    specific_interpretations = {
        "乾": {
            "初九": "潜龙勿用：此时宜韬光养晦，积蓄力量，不宜轻举妄动。",
            "九二": "见龙在田：才华开始展现，宜积极表现，寻求贵人相助。",
            "九三": "终日乾乾：需要勤奋努力，时刻警惕，方可无咎。",
            "九四": "或跃在渊：面临重要选择，可进可退，需谨慎决策。",
            "九五": "飞龙在天：事业达到高峰，宜大展宏图，但不可骄傲。",
            "上九": "亢龙有悔：过度刚强会有悔恨，需知进退，适可而止。",
        },
        "坤": {
            "初六": "履霜坚冰：见微知著，小事可能发展成大问题，需警惕。",
            "六二": "直方大：保持正直大方，不刻意学习也能顺利。",
            "六三": "含章可贞：内敛才华，坚守正道，辅助他人可获善终。",
            "六四": "括囊：谨言慎行，收敛锋芒，可保平安。",
            "六五": "黄裳元吉：以柔顺中正之德处事，大吉大利。",
            "上六": "龙战于野：阴阳冲突，局势激烈，需谨慎应对。",
        },
        "屯": {
            "初九": "磐桓：初创时期，宜稳固基础，不宜冒进。",
            "六二": "屯如邅如：进展缓慢，需要耐心等待，不可强求。",
            "六三": "即鹿无虞：没有准备就不要行动，放弃可能是明智的。",
            "六四": "求婚媾：主动寻求合作，会有好的结果。",
            "九五": "屯其膏：恩泽未施，小事情可成，大事情需慎重。",
            "上六": "泣血涟如：处境艰难，需要坚持等待转机。",
        },
        "蒙": {
            "初六": "发蒙：启蒙教育开始，需要严格管教。",
            "九二": "包蒙吉：包容教导，接纳学生，可获吉祥。",
            "六三": "勿用取女：不宜急于求成，否则会有损失。",
            "六四": "困蒙：处于困惑中，需要寻求指导。",
            "六五": "童蒙：保持谦虚学习的心态，会有好结果。",
            "上九": "击蒙：严厉教育可以，但不可过度。",
        },
    }
    
    # 查找特定解读
    if hex_name in specific_interpretations:
        if yao_name in specific_interpretations[hex_name]:
            return specific_interpretations[hex_name][yao_name]
    
    # 通用的爻位解读
    base_interpretations = {
        "初": "初爻代表事情的开始阶段，此时动变表示初始条件发生变化，需要重新审视起点。",
        "二": "二爻代表事情的发展阶段，此时动变表示进展过程中出现变数，需要调整策略。",
        "三": "三爻代表事情的关键阶段，此时动变表示面临重要抉择，需要谨慎决策。",
        "四": "四爻代表事情的深入阶段，此时动变表示进入新层面，需要适应新环境。",
        "五": "五爻代表事情的高峰阶段，此时动变表示处于关键位置，需要把握机会。",
        "上": "上爻代表事情的结束阶段，此时动变表示事情即将收尾，需要注意结局。",
    }
    
    # 查找匹配的爻位
    for pos, meaning in base_interpretations.items():
        if yao_name.startswith(pos):
            return meaning
    
    return "此爻动变表示事情发展中有变化因素，需要灵活应对。"


def _interpret_transformation(from_hex: str, to_hex: str) -> str:
    """解读从本卦到变卦的趋势"""
    return f"从{from_hex}卦变为{to_hex}卦，表示事情的发展趋势正在发生变化。本卦代表当前状态，变卦代表未来走向，需要关注变化的方向和节奏。"


def get_general_advice(hex_name: str, changing_lines: List[int] = None, 
                       changed_hex_info: Dict = None) -> str:
    """
    根据卦象给出通俗的综合建议
    
    Args:
        hex_name: 卦名
        changing_lines: 动爻列表
        changed_hex_info: 变卦信息
        
    Returns:
        通俗建议文本
    """
    # 基础建议
    advice_map = {
        "乾": "保持积极进取的态度，但要避免过于刚强。坚持原则的同时，也要学会灵活变通。",
        "坤": "以柔克刚，顺势而为。不要强求，学会包容和等待，厚德载物必有回报。",
        "屯": "万事开头难，不要急于求成。打好基础，耐心等待时机成熟。",
        "蒙": "虚心学习，不耻下问。现在不是行动的时候，先充实自己再谋发展。",
        "需": "耐心等待是最好的策略。时机未到，强求无益，养精蓄锐以待天时。",
        "讼": "避免争端，以和为贵。如果有矛盾，主动退让一步，寻求和解。",
        "师": "需要组织和领导能力。团结众人，统一行动，可以成就大事。",
        "比": "建立良好的合作关系。与人亲近，互相帮助，合作共赢。",
        "小畜": "力量还不足，需要继续积累。不要急于扩张，先稳固基础。",
        "履": "小心谨慎，按规矩办事。如履薄冰，不可大意，遵守规则可保平安。",
        "泰": "运势正佳，把握机会。但也要注意居安思危，不可得意忘形。",
        "否": "暂时困难，宜守不宜进。收敛锋芒，等待转机，不要强求突破。",
        "同人": "与人合作是成功关键。放下成见，求同存异，团结力量大。",
        "大有": "收获季节，但要保持谦逊。财富和成功来临时，更要懂得分享。",
        "谦": "谦虚是美德，低调行事。不骄不躁，反而能获得他人尊重和支持。",
        "豫": "心情愉悦，准备充分。享受当下的同时，也要为未来做好规划。",
        "随": "顺势而为，灵活变通。不要固执己见，适应环境变化。",
        "蛊": "需要改革和清理。面对问题不要逃避，果断处理积弊。",
        "临": "主动参与，亲力亲为。不要袖手旁观，积极行动会有收获。",
        "观": "冷静观察，不要轻举妄动。先了解清楚情况，再做出决定。",
        "噬嗑": "需要果断处理障碍。咬紧牙关，克服困难，才能前进。",
        "贲": "注重形象但不要过度。外表重要，但内在更关键，不要本末倒置。",
        "剥": "运势下滑，保存实力。不要硬撑，适时退让，等待复苏。",
        "复": "运势开始好转。抓住机会，积极行动，复兴之时已到。",
        "无妄": "守正道，不妄动。顺其自然，不要强求，避免意外之灾。",
        "大畜": "大量积累，厚积薄发。现在是储备阶段，时机成熟会有大收获。",
        "颐": "注意身心健康。规律生活，自食其力，养生养德。",
        "大过": "非常时期需要非常手段。但要注意分寸，不可过度。",
        "坎": "困难重重，坚守信念。保持信心，谨慎应对，终会渡过难关。",
        "离": "光明在前，依附正道。发挥所长，展现才华，但不可独断专行。",
        "咸": "真诚待人，情感沟通。用心感受，以诚相待，自然感应相通。",
        "恒": "持之以恒，坚持不懈。不要半途而废，长期努力必有成果。",
        "遁": "以退为进，暂时隐忍。避开锋芒，等待时机，退一步海阔天空。",
        "大壮": "力量强大但不可滥用。刚强要有度，过刚易折，需知进退。",
        "晋": "运势上升，积极进取。展现才能，争取进步，前途光明。",
        "明夷": "韬光养晦，低调行事。处境不利时，隐藏实力，等待时机。",
        "家人": "家庭和睦最重要。注重亲情，内部团结，家和万事兴。",
        "睽": "有分歧需要沟通。求同存异，换位思考，化解矛盾。",
        "蹇": "前路艰难，寻求协助。不要硬闯，找人帮忙，共同克服困难。",
        "解": "困难即将解除。积极应对，问题会迎刃而解，保持信心。",
        "损": "有舍才有得。放下一些东西，才能获得更多，舍小得大。",
        "益": "有所收获，积极进取。把握机会，努力会有回报，但不可贪心。",
        "夬": "需要果断决策。清除障碍，做出决断，但要注意方式方法。",
        "姤": "会有意外相遇。保持开放心态，但也要谨慎判断。",
        "萃": "凝聚力量，团结众人。集合资源，发挥集体智慧。",
        "升": "步步高升，持续发展。保持进步势头，但不要急躁冒进。",
        "困": "暂时受困，坚持等待。困难是暂时的，保持耐心，终会脱困。",
        "井": "持续努力，稳定收获。像井水一样源源不断，坚持就有回报。",
        "革": "需要变革创新。打破旧格局，推行新方案，但要注意时机。",
        "鼎": "建立新秩序，稳固基础。取旧立新，建立稳固的事业基础。",
        "震": "会有震动变化。保持警醒，积极应对，变被动为主动。",
        "艮": "适可而止，暂停反思。不要一味前进，停下来思考方向。",
        "渐": "循序渐进，不可急躁。按部就班，稳扎稳打，终会成功。",
        "归妹": "顺应形势，不可强求。以柔顺刚，找到合适的位置。",
        "丰": "丰盛之时，但要防盛极而衰。享受成果的同时，要为未来打算。",
        "旅": "处境不稳定，谨慎行事。在外要格外小心，注意安全。",
        "巽": "灵活变通，顺势而为。像风一样适应环境，柔顺进入。",
        "兑": "心情愉悦，多与人交流。保持乐观，分享快乐，人缘会更好。",
        "涣": "化解矛盾，重新凝聚。消除隔阂，团结人心。",
        "节": "自我约束，适可而止。制定规矩，遵守分寸，不可过度。",
        "中孚": "保持诚信，言行一致。以诚待人，信守承诺，会赢得信任。",
        "小过": "小心谨慎，不可过分。稍有偏差无妨，但不要过度。",
        "既济": "事情完成，但要守成。成功不易，保持警惕，防止倒退。",
        "未济": "事情未完成，继续努力。不要放弃，坚持到底就会成功。",
    }
    
    advice = advice_map.get(hex_name, "保持平常心，顺势而为，谨慎决策。")
    
    # 如果有动爻，添加额外建议
    if changing_lines:
        num_changing = len(changing_lines)
        if num_changing == 1:
            advice += " 此卦有一个动爻，表示事情有一个关键变化点，需要重点关注。"
        elif num_changing == 2:
            advice += " 此卦有两个动爻，表示事情发展中有多个变数，需要综合考虑。"
        elif num_changing >= 3:
            advice += " 此卦动爻较多，表示局势复杂多变，需要谨慎应对，灵活调整。"
    
    return advice


# ============================================================================
# 辅助函数
# ============================================================================

def get_yao_name(position: int, yao_value: int) -> str:
    """
    获取爻的名称 (如初九、六二等)
    
    Args:
        position: 爻位 (0-5，0 为初爻)
        yao_value: 爻值 (0=阴，1=阳)
        
    Returns:
        爻名称字符串
        
    Note:
        传统命名规则：
        - 初爻和上爻：位置在前 (初九、上九)
        - 二三四五爻：阴阳在前 (九二、六二)
    """
    if type(position) is not int or position not in range(6):
        raise ValueError("position 必须在 0-5 范围内")
    if type(yao_value) is not int or yao_value not in (0, 1):
        raise ValueError("yao_value 必须是 0 或 1")

    position_names = ["初", "二", "三", "四", "五", "上"]
    yao_type = "九" if yao_value == 1 else "六"
    # 特殊规则：初爻和上爻，位置在前；其他爻位，阴阳在前
    if position == 0 or position == 5:  # 初爻或上爻
        return f"{position_names[position]}{yao_type}"
    else:
        return f"{yao_type}{position_names[position]}"


def binary_to_hexagram(binary_str: str) -> List[int]:
    """
    将二进制字符串转换为六爻列表
    
    Args:
        binary_str: 二进制字符串（初爻在最左侧，即最高位）
        
    Returns:
        六爻列表
    """
    if not isinstance(binary_str, str) or len(binary_str) != 6:
        raise ValueError("binary_str 必须是包含 6 个 0/1 字符的字符串")
    if any(bit not in "01" for bit in binary_str):
        raise ValueError("binary_str 必须是包含 6 个 0/1 字符的字符串")
    return [int(c) for c in binary_str]


def index_to_hexagram(index: int) -> List[int]:
    """
    将卦索引转换为六爻列表
    
    Args:
        index: 卦索引 (0-63)
        
    Returns:
        六爻列表 (从初爻到上爻)
        
    Note:
        索引规则：初爻为最高位，上爻为最低位 (与 liuyao_data.py 一致)
    """
    if type(index) is not int or not (0 <= index <= 63):
        raise ValueError("索引必须在 0-63 之间")
    
    hexagram = []
    for i in range(6):
        # 初爻 (i=0) 为最高位，上爻 (i=5) 为最低位
        hexagram.append((index >> (5 - i)) & 1)
    return hexagram


# ============================================================================
# 测试代码
# ============================================================================

if __name__ == "__main__":
    print("=" * 50)
    print("六爻算卦核心模块测试")
    print("=" * 50)
    
    # 测试起卦
    print("\n【测试起卦】")
    hex_list, changing = cast_hexagram()
    print(f"六爻：{hex_list}")
    print(f"动爻：{changing}")
    
    # 测试卦象显示
    print("\n【卦象显示】")
    print(format_hexagram_display(hex_list, changing))
    
    # 测试卦象信息
    print("\n【卦象信息】")
    info = get_hexagram_info(hex_list)
    print(f"卦名：{info['name']}")
    print(f"索引：{info['index']}")
    print(f"二进制：{info['binary']}")
    
    # 测试变卦
    if changing:
        print("\n【变卦计算】")
        changed = get_changing_hexagram(hex_list, changing)
        print(f"变卦六爻：{changed}")
        changed_info = get_hexagram_info(changed)
        print(f"变卦卦名：{changed_info['name']}")
    
    # 测试完整解读
    print("\n【完整解读示例】")
    print(format_full_reading(hex_list, changing, "测试问题"))
    
    print("\n" + "=" * 50)
    print("测试完成！")
    print("=" * 50)
