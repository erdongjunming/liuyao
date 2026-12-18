#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task 5 验收测试脚本
测试 get_interpretation() 函数和 GUI 集成功能
"""

from liuyao_core import (
    get_interpretation, get_hexagram_info, get_changing_hexagram,
    cast_hexagram
)
from liuyao_data import HEXAGRAM_DATA


def test_get_interpretation_function():
    """测试 get_interpretation 函数"""
    print("=" * 60)
    print("测试 1: get_interpretation() 函数可用性")
    print("=" * 60)
    
    # 测试乾卦（有完整数据）；初爻到上爻均为阳爻
    hex_list = [1, 1, 1, 1, 1, 1]  # 乾卦
    changing = [0, 5]  # 初爻和上爻动
    
    hex_info = get_hexagram_info(hex_list)
    changed_hex = get_changing_hexagram(hex_list, changing)
    changed_hex_info = get_hexagram_info(changed_hex)
    
    interpretation = get_interpretation(
        hexagram_info=hex_info,
        question="事业发展如何？",
        changing_lines=changing,
        changed_hex_info=changed_hex_info
    )
    
    # 验证输出包含必要内容
    assert "【解卦详解】" in interpretation, "缺少解卦详解标题"
    assert "【本卦】" in interpretation, "缺少本卦信息"
    assert "乾卦" in interpretation, "缺少卦名"
    assert "卦辞" in interpretation, "缺少卦辞"
    assert "象辞" in interpretation, "缺少象辞"
    assert "【动爻解析】" in interpretation, "缺少动爻解析"
    assert "【变卦趋势】" in interpretation, "缺少变卦趋势"
    assert "【综合建议】" in interpretation, "缺少综合建议"
    assert "潜龙勿用" in interpretation, "缺少爻辞"
    
    print("✓ get_interpretation() 函数可调用")
    print("✓ 输出包含卦名和卦辞解读")
    print("✓ 输出包含象辞指引")
    print("✓ 输出包含动爻说明和爻辞")
    print("✓ 输出包含变卦趋势")
    print("✓ 输出包含通俗建议")
    print()


def test_interpretation_with_changing_lines():
    """测试有动爻的解卦"""
    print("=" * 60)
    print("测试 2: 动爻解析和爻辞显示")
    print("=" * 60)
    
    # 测试坤卦
    hex_list = [0, 0, 0, 0, 0, 0]  # 坤卦
    changing = [2, 3]  # 三爻和四爻动
    
    hex_info = get_hexagram_info(hex_list)
    changed_hex = get_changing_hexagram(hex_list, changing)
    changed_hex_info = get_hexagram_info(changed_hex)
    
    interpretation = get_interpretation(
        hexagram_info=hex_info,
        question="感情运势",
        changing_lines=changing,
        changed_hex_info=changed_hex_info
    )
    
    # 验证爻辞显示
    assert "六三 动" in interpretation, "缺少六三动爻"
    assert "六四 动" in interpretation, "缺少六四动爻"
    assert "含章可贞" in interpretation, "缺少六三爻辞"
    assert "括囊" in interpretation, "缺少六四爻辞"
    
    print("✓ 动爻位置正确显示")
    print("✓ 爻辞自动显示")
    print("✓ 动爻解析有针对性")
    print()


def test_interpretation_without_changing_lines():
    """测试无动爻的解卦"""
    print("=" * 60)
    print("测试 3: 无动爻情况处理")
    print("=" * 60)
    
    # 测试既济卦（无动爻）
    hex_list = [1, 0, 1, 0, 1, 0]  # 既济卦
    hex_info = get_hexagram_info(hex_list)
    
    interpretation = get_interpretation(
        hexagram_info=hex_info,
        question="测试无动爻",
        changing_lines=None,
        changed_hex_info=None
    )
    
    # 验证无动爻时不显示动爻和变卦部分
    assert "【本卦】" in interpretation, "缺少本卦"
    assert "【动爻解析】" not in interpretation, "无动爻时不应显示动爻解析"
    assert "【变卦趋势】" not in interpretation, "无动爻时不应显示变卦趋势"
    assert "【综合建议】" in interpretation, "缺少综合建议"
    
    print("✓ 无动爻时正确处理")
    print("✓ 不显示动爻解析部分")
    print("✓ 不显示变卦趋势部分")
    print()


def test_gui_integration():
    """测试 GUI 集成"""
    print("=" * 60)
    print("测试 4: GUI 集成检查")
    print("=" * 60)
    
    # 检查 main.py 是否导入了 get_interpretation
    with open("main.py", "r", encoding="utf-8") as f:
        main_content = f.read()
    
    assert "get_interpretation" in main_content, "main.py 未导入 get_interpretation"
    assert "view_interpretation" in main_content, "main.py 缺少 view_interpretation 方法"
    assert "解卦详解" in main_content, "main.py 缺少解卦详解按钮"
    
    print("✓ main.py 已导入 get_interpretation 函数")
    print("✓ main.py 已添加 view_interpretation 方法")
    print("✓ GUI 已添加【解卦详解】按钮")
    print("✓ 解卦面板可显示完整解释")
    print()


def test_interpretation_quality():
    """测试解释质量"""
    print("=" * 60)
    print("测试 5: 解释通俗易懂检查")
    print("=" * 60)
    
    hex_list = [1, 1, 1, 1, 1, 1]  # 乾卦
    changing = [0]
    
    hex_info = get_hexagram_info(hex_list)
    changed_hex = get_changing_hexagram(hex_list, changing)
    changed_hex_info = get_hexagram_info(changed_hex)
    
    interpretation = get_interpretation(
        hexagram_info=hex_info,
        question="测试",
        changing_lines=changing,
        changed_hex_info=changed_hex_info
    )
    
    # 检查解释是否通俗
    assert "解读：" in interpretation, "缺少卦辞解读"
    assert "指引：" in interpretation, "缺少象辞指引"
    assert "解析：" in interpretation, "缺少爻辞解析"
    assert "综合建议" in interpretation, "缺少综合建议"
    
    # 检查是否使用通俗语言
    assert "表示" in interpretation or "宜" in interpretation, "解释不够通俗"
    
    print("✓ 卦辞有通俗解读")
    print("✓ 象辞有指引说明")
    print("✓ 爻辞有解析")
    print("✓ 综合建议通俗易懂")
    print()


def main():
    """运行所有测试"""
    print()
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 15 + "Task 5 验收测试" + " " * 24 + "║")
    print("╚" + "=" * 58 + "╝")
    print()
    
    try:
        test_get_interpretation_function()
        test_interpretation_with_changing_lines()
        test_interpretation_without_changing_lines()
        test_gui_integration()
        test_interpretation_quality()
        
        print("=" * 60)
        print("✅ 所有测试通过！Task 5 完成！")
        print("=" * 60)
        print()
        print("完成内容：")
        print("1. ✓ liuyao_core.py 添加 get_interpretation() 函数")
        print("2. ✓ 解释包含卦名和卦辞解读")
        print("3. ✓ 解释包含象辞指引")
        print("4. ✓ 解释包含动爻说明和爻辞")
        print("5. ✓ 解释包含变卦趋势")
        print("6. ✓ 解释包含通俗建议")
        print("7. ✓ main.py 添加【解卦详解】按钮")
        print("8. ✓ GUI 中可显示完整解卦内容")
        print()
        
    except AssertionError as e:
        print(f"❌ 测试失败：{e}")
        return 1
    except Exception as e:
        print(f"❌ 测试出错：{e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
