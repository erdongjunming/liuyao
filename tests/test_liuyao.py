#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
六爻核心算法单元测试
"""
import unittest
import os
import sys
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

# 添加项目路径（可移植：指向本文件的上级目录）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liuyao_core import (
    cast_hexagram,
    cast_hexagram_from_values,
    parse_line_values,
    hexagram_to_line_values,
    hexagram_to_binary,
    hexagram_to_index,
    get_hexagram_info,
    get_changing_hexagram,
    get_najia_info,
    save_record,
    load_records,
    clear_records,
    format_yao_symbol,
    format_hexagram_display,
    format_najia_display,
    format_full_reading,
    build_ai_interpretation_prompt,
    get_yao_name,
    binary_to_hexagram,
    index_to_hexagram
)
from liuyao_data import HEXAGRAM_NAMES, get_hexagram_name
from main import yao_position_to_display_index


class TestCastHexagram(unittest.TestCase):
    """测试起卦功能"""
    
    def test_cast_hexagram_returns_tuple(self):
        """测试 cast_hexagram 返回元组"""
        result = cast_hexagram()
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)
    
    def test_cast_hexagram_returns_six_yao(self):
        """测试 cast_hexagram 返回 6 个爻"""
        hex_list, changing = cast_hexagram()
        self.assertEqual(len(hex_list), 6)
    
    def test_cast_hexagram_yao_values(self):
        """测试爻值只能是 0 或 1"""
        hex_list, changing = cast_hexagram()
        for yao in hex_list:
            self.assertIn(yao, [0, 1])
    
    def test_cast_hexagram_changing_lines_valid(self):
        """测试动爻位置有效"""
        hex_list, changing = cast_hexagram()
        for line_pos in changing:
            self.assertIn(line_pos, range(6))
    
    def test_cast_hexagram_multiple_calls(self):
        """测试多次调用结果不同 (随机性)"""
        results = [cast_hexagram() for _ in range(10)]
        # 至少应该有部分结果不同
        unique_results = set(str(r) for r in results)
        self.assertGreater(len(unique_results), 1)

    def test_cast_hexagram_coin_totals(self):
        """6/7/8/9 应分别得到老阴、少阳、少阴、老阳"""
        coin_values = [
            2, 2, 2,  # 6: 老阴，动爻
            3, 2, 2,  # 7: 少阳
            3, 3, 2,  # 8: 少阴
            3, 3, 3,  # 9: 老阳，动爻
            3, 2, 2,  # 7: 少阳
            3, 3, 2,  # 8: 少阴
        ]
        with patch("liuyao_core.random.randint", side_effect=coin_values):
            hex_list, changing = cast_hexagram()

        self.assertEqual(hex_list, [0, 1, 0, 1, 1, 0])
        self.assertEqual(changing, [0, 3])

    def test_manual_line_values(self):
        """手动输入应使用初爻到上爻的 6/7/8/9 规则"""
        values = [6, 7, 8, 9, 7, 8]
        original = values.copy()
        hex_list, changing = cast_hexagram_from_values(values)
        self.assertEqual(hex_list, [0, 1, 0, 1, 1, 0])
        self.assertEqual(changing, [0, 3])
        self.assertEqual(values, original)
        self.assertEqual(hexagram_to_line_values(hex_list, changing), values)

    def test_parse_manual_line_values(self):
        """手动输入支持空格和中英文逗号"""
        self.assertEqual(parse_line_values("6 7,8，9 7 8"), [6, 7, 8, 9, 7, 8])

    def test_manual_line_values_invalid(self):
        """手动输入必须恰好包含六个 6/7/8/9"""
        for value in (None, "", "6 7 8 9 7", "6 7 8 9 7 5", "6 7 a 9 7 8"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_line_values(value)

        for values in (None, (), [6, 7, 8], [6, 7, 8, 9, 7, 5],
                       [6, 7, 8, 9, 7, True]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    cast_hexagram_from_values(values)


class TestHexagramConversion(unittest.TestCase):
    """测试卦象转换功能"""
    
    def test_hexagram_to_binary_all_yang(self):
        """测试全阳爻转二进制 (乾卦)"""
        hex_list = [1, 1, 1, 1, 1, 1]
        binary = hexagram_to_binary(hex_list)
        self.assertEqual(binary, "111111")
    
    def test_hexagram_to_binary_all_yin(self):
        """测试全阴爻转二进制 (坤卦)"""
        hex_list = [0, 0, 0, 0, 0, 0]
        binary = hexagram_to_binary(hex_list)
        self.assertEqual(binary, "000000")
    
    def test_hexagram_to_binary_mixed(self):
        """测试混合爻转二进制"""
        hex_list = [1, 0, 1, 0, 1, 0]
        binary = hexagram_to_binary(hex_list)
        self.assertEqual(binary, "101010")
    
    def test_hexagram_to_index_qian(self):
        """测试乾卦索引 (63)"""
        # 索引规则：初爻为最高位，全阳 [1,1,1,1,1,1] = 111111 = 63
        hex_list = [1, 1, 1, 1, 1, 1]
        index = hexagram_to_index(hex_list)
        self.assertEqual(index, 63)
        self.assertEqual(get_hexagram_name(index), "乾")
    
    def test_hexagram_to_index_kun(self):
        """测试坤卦索引 (0)"""
        hex_list = [0, 0, 0, 0, 0, 0]
        index = hexagram_to_index(hex_list)
        self.assertEqual(index, 0)
        self.assertEqual(get_hexagram_name(index), "坤")
    
    def test_hexagram_to_index_jiji(self):
        """测试既济卦索引 (42)"""
        # 既济为水火既济，下离上坎：初二三=101(离)，四五上=010(坎)
        # 42 = 101010, 所以 [初=1, 二=0, 三=1, 四=0, 五=1, 上=0]
        hex_list = [1, 0, 1, 0, 1, 0]
        index = hexagram_to_index(hex_list)
        self.assertEqual(index, 42)
        self.assertEqual(get_hexagram_name(index), "既济")
    
    def test_binary_to_hexagram(self):
        """测试二进制转六爻"""
        binary = "111111"
        hex_list = binary_to_hexagram(binary)
        self.assertEqual(hex_list, [1, 1, 1, 1, 1, 1])
    
    def test_index_to_hexagram_qian(self):
        """测试索引转六爻 (乾卦)"""
        hex_list = index_to_hexagram(63)
        self.assertEqual(hex_list, [1, 1, 1, 1, 1, 1])
    
    def test_index_to_hexagram_kun(self):
        """测试索引转六爻 (坤卦)"""
        hex_list = index_to_hexagram(0)
        self.assertEqual(hex_list, [0, 0, 0, 0, 0, 0])
    
    def test_index_to_hexagram_invalid(self):
        """测试无效索引"""
        with self.assertRaises(ValueError):
            index_to_hexagram(64)
        with self.assertRaises(ValueError):
            index_to_hexagram(-1)

    def test_binary_to_hexagram_invalid(self):
        """二进制输入必须恰好是六个 0/1 字符"""
        for value in (None, "", "10101", "1010101", "10a010"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    binary_to_hexagram(value)

    def test_index_to_hexagram_invalid_type(self):
        """索引类型错误也应报告为 ValueError"""
        for value in (None, "63", True, 1.0):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    index_to_hexagram(value)


class TestHexagramInfo(unittest.TestCase):
    """测试卦象信息获取"""
    
    def test_get_hexagram_info_returns_dict(self):
        """测试 get_hexagram_info 返回字典"""
        hex_list = [1, 1, 1, 1, 1, 1]
        info = get_hexagram_info(hex_list)
        self.assertIsInstance(info, dict)
    
    def test_get_hexagram_info_qian(self):
        """测试乾卦信息"""
        # 乾卦为全阳，索引 63 (111111)
        hex_list = [1, 1, 1, 1, 1, 1]
        info = get_hexagram_info(hex_list)
        self.assertEqual(info["name"], "乾")
        self.assertEqual(info["index"], 63)
        self.assertEqual(info["binary"], "111111")
    
    def test_get_hexagram_info_kun(self):
        """测试坤卦信息"""
        hex_list = [0, 0, 0, 0, 0, 0]
        info = get_hexagram_info(hex_list)
        self.assertEqual(info["name"], "坤")
        self.assertEqual(info["index"], 0)
        self.assertEqual(info["binary"], "000000")
    
    def test_get_hexagram_info_has_yao_symbols(self):
        """测试卦象信息包含爻符号"""
        hex_list = [1, 0, 1, 0, 1, 0]
        info = get_hexagram_info(hex_list)
        self.assertEqual(len(info["yao_symbols"]), 6)
    
    def test_get_hexagram_info_qian_has_data(self):
        """测试乾卦有详细数据"""
        # 乾卦为全阳，索引 63 (111111)
        hex_list = [1, 1, 1, 1, 1, 1]
        info = get_hexagram_info(hex_list)
        self.assertIsNotNone(info["data"])
        self.assertIn("卦辞", info["data"])


class TestChangingHexagram(unittest.TestCase):
    """测试变卦计算"""
    
    def test_get_changing_hexagram_no_changing(self):
        """测试无动爻时变卦等于本卦"""
        hex_list = [1, 0, 1, 0, 1, 0]
        changed = get_changing_hexagram(hex_list, [])
        self.assertEqual(changed, hex_list)
    
    def test_get_changing_hexagram_one_changing(self):
        """测试一个动爻的变卦"""
        hex_list = [1, 1, 1, 1, 1, 1]  # 乾卦
        changed = get_changing_hexagram(hex_list, [0])  # 初爻动
        self.assertEqual(changed, [0, 1, 1, 1, 1, 1])  # 初爻阳变阴
    
    def test_get_changing_hexagram_all_changing(self):
        """测试全动的变卦 (乾变坤)"""
        hex_list = [1, 1, 1, 1, 1, 1]  # 乾卦
        changed = get_changing_hexagram(hex_list, [0, 1, 2, 3, 4, 5])
        self.assertEqual(changed, [0, 0, 0, 0, 0, 0])  # 坤卦
    
    def test_get_changing_hexagram_yin_to_yang(self):
        """测试阴爻变阳爻"""
        hex_list = [0, 0, 0, 0, 0, 0]  # 坤卦
        changed = get_changing_hexagram(hex_list, [2])  # 三爻动
        self.assertEqual(changed, [0, 0, 1, 0, 0, 0])
    
    def test_get_changing_hexagram_does_not_modify_original(self):
        """测试变卦计算不修改原始列表"""
        hex_list = [1, 1, 1, 1, 1, 1]
        original = hex_list.copy()
        get_changing_hexagram(hex_list, [0])
        self.assertEqual(hex_list, original)

    def test_get_changing_hexagram_invalid_inputs(self):
        """六爻和动爻输入的边界错误应统一抛出 ValueError"""
        invalid_hexagrams = (None, (), [], [0, 1, 0, 1, 0],
                             [0, 1, 0, 1, 0, 2],
                             [0, 1, 0, 1, 0, True])
        for value in invalid_hexagrams:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    get_changing_hexagram(value, [])

        for value in (None, (), [-1], [6], [0, 0],
                      [0, 0, 1, 1, 2, 2], [True]):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    get_changing_hexagram([0, 0, 0, 0, 0, 0], value)


class TestNajia(unittest.TestCase):
    """测试不依赖历法的基础纳甲排盘"""

    def test_qian_najia(self):
        info = get_najia_info([1, 1, 1, 1, 1, 1])
        self.assertEqual(info["palace"], "乾")
        self.assertEqual(info["palace_element"], "金")
        self.assertEqual(info["palace_type"], "本宫卦")
        self.assertEqual(info["shi_line"], 5)
        self.assertEqual(info["ying_line"], 2)
        self.assertEqual(
            [line["stem_branch"] for line in info["lines"]],
            ["甲子", "甲寅", "甲辰", "壬午", "壬申", "壬戌"],
        )
        self.assertEqual(
            [line["relative"] for line in info["lines"]],
            ["子孙", "妻财", "父母", "官鬼", "兄弟", "父母"],
        )

    def test_kun_najia(self):
        info = get_najia_info([0, 0, 0, 0, 0, 0])
        self.assertEqual(info["palace"], "坤")
        self.assertEqual(info["palace_element"], "土")
        self.assertEqual(
            [line["stem_branch"] for line in info["lines"]],
            ["乙未", "乙巳", "乙卯", "癸丑", "癸亥", "癸酉"],
        )

    def test_tianfeng_gou_palace(self):
        info = get_najia_info([0, 1, 1, 1, 1, 1])
        self.assertEqual(info["palace"], "乾")
        self.assertEqual(info["shi_line"], 0)
        self.assertEqual(info["ying_line"], 3)

    def test_all_64_hexagrams_have_complete_najia(self):
        for index in range(64):
            with self.subTest(index=index):
                hexagram = index_to_hexagram(index)
                info = get_najia_info(hexagram)
                self.assertEqual(len(info["lines"]), 6)
                self.assertEqual({line["position"] for line in info["lines"]}, set(range(6)))
                self.assertEqual(sum(line["role"] == "世" for line in info["lines"]), 1)
                self.assertEqual(sum(line["role"] == "应" for line in info["lines"]), 1)

    def test_format_najia_display(self):
        display = format_najia_display([1, 1, 1, 1, 1, 1], [0])
        self.assertIn("乾卦 · 基础纳甲", display)
        self.assertIn("乾宫（金）", display)
        self.assertIn("甲子", display)
        self.assertIn("之卦：姤卦", display)


class TestAIPrompt(unittest.TestCase):
    """测试 AI 提示词只使用已验证的卦象事实"""

    def test_prompt_with_changing_line(self):
        prompt = build_ai_interpretation_prompt(
            [1, 1, 1, 1, 1, 1], [0], "事业发展如何？"
        )
        self.assertIn("问题：事业发展如何？", prompt)
        self.assertIn("爻值：9 7 7 7 7 7", prompt)
        self.assertIn("卦名：乾卦", prompt)
        self.assertIn("初九：潜龙勿用。", prompt)
        self.assertIn("卦名：姤卦", prompt)
        self.assertIn("不得作出医疗、法律、投资", prompt)

    def test_prompt_without_changing_lines(self):
        prompt = build_ai_interpretation_prompt([0, 0, 0, 0, 0, 0], [])
        self.assertIn("爻值：8 8 8 8 8 8", prompt)
        self.assertIn("本卦无动爻", prompt)


class TestRecordManagement(unittest.TestCase):
    """测试记录管理功能"""
    
    def setUp(self):
        """设置测试文件"""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_file = os.path.join(self.temp_dir.name, "test_records.json")
    
    def tearDown(self):
        """清理测试文件"""
        self.temp_dir.cleanup()
    
    def test_save_record_returns_dict(self):
        """测试 save_record 返回字典"""
        hex_list = [1, 1, 1, 1, 1, 1]
        changing = [0]
        record = save_record(hex_list, changing, "测试问题", "测试备注", self.test_file)
        self.assertIsInstance(record, dict)
    
    def test_save_record_creates_file(self):
        """测试 save_record 创建文件"""
        hex_list = [1, 1, 1, 1, 1, 1]
        changing = []
        save_record(hex_list, changing, "", "", self.test_file)
        self.assertTrue(os.path.exists(self.test_file))
    
    def test_load_records_empty(self):
        """测试加载不存在的文件返回空列表"""
        records = load_records(self.test_file)
        self.assertEqual(records, [])
    
    def test_save_and_load_record(self):
        """测试保存和加载记录"""
        # 乾卦为全阳，索引 63 (111111)
        hex_list = [1, 1, 1, 1, 1, 1]
        changing = [0]
        save_record(hex_list, changing, "问题 1", "备注 1", self.test_file)
        
        records = load_records(self.test_file)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["question"], "问题 1")
        self.assertEqual(records[0]["original"]["name"], "乾")
    
    def test_save_multiple_records(self):
        """测试保存多条记录"""
        for i in range(3):
            hex_list = [1, 1, 1, 1, 1, 1]
            save_record(hex_list, [], f"问题{i}", "", self.test_file)
        
        records = load_records(self.test_file)
        self.assertEqual(len(records), 3)
    
    def test_clear_records(self):
        """测试清空记录"""
        hex_list = [1, 1, 1, 1, 1, 1]
        save_record(hex_list, [], "", "", self.test_file)
        
        result = clear_records(self.test_file)
        self.assertTrue(result)
        self.assertFalse(os.path.exists(self.test_file))
    
    def test_record_has_timestamp(self):
        """测试记录包含时间戳"""
        hex_list = [1, 1, 1, 1, 1, 1]
        record = save_record(hex_list, [], "", "", self.test_file)
        self.assertIn("timestamp", record)
    
    def test_record_has_original_and_changed(self):
        """测试记录包含本卦和变卦"""
        hex_list = [1, 1, 1, 1, 1, 1]
        changing = [0]
        record = save_record(hex_list, changing, "", "", self.test_file)
        self.assertIn("original", record)
        self.assertIn("changed", record)

    def test_save_record_copies_original_inputs(self):
        """返回记录不应与调用方传入的列表共享引用。"""
        hex_list = [1, 1, 1, 1, 1, 1]
        changing = [0]

        record = save_record(hex_list, changing, filepath=self.test_file)
        hex_list[0] = 0
        changing.append(1)

        self.assertEqual(record["original"]["hexagram_list"], [1, 1, 1, 1, 1, 1])
        self.assertEqual(record["original"]["changing_lines"], [0])

    def test_load_corrupt_or_non_list_json_returns_empty(self):
        """损坏 JSON 和非列表 JSON 不应覆盖或伪造历史记录"""
        for content in ("{broken", '{"records": []}'):
            with self.subTest(content=content):
                with open(self.test_file, "w", encoding="utf-8") as handle:
                    handle.write(content)
                self.assertEqual(load_records(self.test_file), [])
                self.assertTrue(os.path.exists(self.test_file))

    def test_load_records_strict_reports_invalid_json(self):
        """严格加载应报告损坏的 JSON。"""
        with open(self.test_file, "w", encoding="utf-8") as handle:
            handle.write("{broken")

        with self.assertRaises(ValueError):
            load_records(self.test_file, strict=True)

    def test_save_does_not_overwrite_invalid_json(self):
        """新增记录时不得静默覆盖损坏或非列表的历史文件"""
        for content in ("{broken", '{"records": []}'):
            with self.subTest(content=content):
                with open(self.test_file, "w", encoding="utf-8") as handle:
                    handle.write(content)
                with self.assertRaises(ValueError):
                    save_record([1, 1, 1, 1, 1, 1], [], filepath=self.test_file)
                with open(self.test_file, "r", encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), content)

    def test_default_records_path_is_module_relative(self):
        """默认记录路径应位于核心模块所在目录"""
        import liuyao_core
        self.assertEqual(liuyao_core.DEFAULT_RECORDS_PATH.name, "liuyao_records.json")
        self.assertEqual(liuyao_core.DEFAULT_RECORDS_PATH.parent,
                         Path(liuyao_core.__file__).resolve().parent)

    def test_atomic_replace_failure_preserves_existing_records(self):
        """原子替换失败时应保留旧文件并清理临时文件"""
        original = '[{"question": "existing"}]'
        with open(self.test_file, "w", encoding="utf-8") as handle:
            handle.write(original)

        with patch("record_store.os.replace", side_effect=OSError("replace failed")):
            with self.assertRaises(OSError):
                save_record([1, 1, 1, 1, 1, 1], [], filepath=self.test_file)

        with open(self.test_file, "r", encoding="utf-8") as handle:
            self.assertEqual(handle.read(), original)
        self.assertEqual(list(Path(self.temp_dir.name).glob(".liuyao_records_*.tmp")), [])


class TestDisplayFormatting(unittest.TestCase):
    """测试显示格式化"""
    
    def test_format_yao_symbol_yang(self):
        """测试阳爻符号"""
        self.assertEqual(format_yao_symbol(1), "⚊")
    
    def test_format_yao_symbol_yin(self):
        """测试阴爻符号"""
        self.assertEqual(format_yao_symbol(0), "⚋")
    
    def test_format_yao_symbol_yang_changing(self):
        """测试阳动爻符号"""
        self.assertEqual(format_yao_symbol(1, is_changing=True), "⚊○")
    
    def test_format_yao_symbol_yin_changing(self):
        """测试阴动爻符号"""
        self.assertEqual(format_yao_symbol(0, is_changing=True), "⚋×")
    
    def test_format_hexagram_display_contains_name(self):
        """测试卦象显示包含卦名"""
        # 使用坤卦 (000000)
        hex_list = [0, 0, 0, 0, 0, 0]
        display = format_hexagram_display(hex_list)
        self.assertIn("坤", display)

    def test_gui_label_order_is_top_to_bottom(self):
        """初爻写入最下方标签，上爻写入最上方标签"""
        self.assertEqual(
            [yao_position_to_display_index(position) for position in range(6)],
            [5, 4, 3, 2, 1, 0],
        )
        with self.assertRaises(ValueError):
            yao_position_to_display_index(6)
    
    def test_format_hexagram_display_six_lines(self):
        """测试卦象显示有六行"""
        hex_list = [1, 1, 1, 1, 1, 1]
        display = format_hexagram_display(hex_list)
        lines = [l for l in display.split('\n') if l.strip() and not l.startswith('【')]
        self.assertEqual(len(lines), 6)
    
    def test_format_hexagram_display_shows_changing(self):
        """测试卦象显示显示动爻"""
        hex_list = [1, 1, 1, 1, 1, 1]
        changing = [0]
        display = format_hexagram_display(hex_list, changing)
        self.assertIn("○", display)  # 阳动爻标记

    def test_format_hexagram_display_validates_hidden_name_input(self):
        """隐藏卦名时也不能绕过六爻和动爻校验"""
        with self.assertRaises(ValueError):
            format_hexagram_display([0, 1], show_name=False)
        with self.assertRaises(ValueError):
            format_hexagram_display([0, 0, 0, 0, 0, 0], [6], show_name=False)
    
    def test_format_full_reading_returns_string(self):
        """测试完整解读返回字符串"""
        hex_list = [1, 1, 1, 1, 1, 1]
        reading = format_full_reading(hex_list, [], "测试")
        self.assertIsInstance(reading, str)
        self.assertIn("六爻占卜结果", reading)
    
    def test_format_full_reading_contains_question(self):
        """测试完整解读包含问题"""
        hex_list = [1, 1, 1, 1, 1, 1]
        reading = format_full_reading(hex_list, [], "我的问题")
        self.assertIn("我的问题", reading)


class TestYaoName(unittest.TestCase):
    """测试爻名获取"""
    
    def test_get_yao_name_first_yang(self):
        """测试初九"""
        self.assertEqual(get_yao_name(0, 1), "初九")
    
    def test_get_yao_name_first_yin(self):
        """测试初六"""
        self.assertEqual(get_yao_name(0, 0), "初六")
    
    def test_get_yao_name_top_yang(self):
        """测试上九"""
        self.assertEqual(get_yao_name(5, 1), "上九")
    
    def test_get_yao_name_top_yin(self):
        """测试上六"""
        self.assertEqual(get_yao_name(5, 0), "上六")
    
    def test_get_yao_name_fifth_yang(self):
        """测试九五"""
        self.assertEqual(get_yao_name(4, 1), "九五")

    def test_get_yao_name_invalid(self):
        """爻位和爻值必须符合领域约定"""
        for position, value in ((-1, 1), (6, 1), (True, 1), (0, -1),
                                (0, 2), (0, True)):
            with self.subTest(position=position, value=value):
                with self.assertRaises(ValueError):
                    get_yao_name(position, value)


class TestIntegration(unittest.TestCase):
    """集成测试"""
    
    def test_full_divination_workflow(self):
        """测试完整的占卜流程"""
        # 1. 起卦
        hex_list, changing = cast_hexagram()
        self.assertEqual(len(hex_list), 6)
        
        # 2. 获取卦象信息
        info = get_hexagram_info(hex_list)
        self.assertIsNotNone(info["name"])
        
        # 3. 计算变卦
        changed_hex = get_changing_hexagram(hex_list, changing)
        self.assertEqual(len(changed_hex), 6)
        
        # 4. 格式化显示
        display = format_hexagram_display(hex_list, changing)
        self.assertIsInstance(display, str)
        
        # 5. 保存记录
        test_file = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "integration_test.json")
        try:
            record = save_record(hex_list, changing, "集成测试", "", test_file)
            self.assertIn("original", record)
            self.assertIn("changed", record)
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)
    
    def test_qian_kun_transformation(self):
        """测试乾坤互变"""
        # 乾卦全动变坤卦
        qian = [1, 1, 1, 1, 1, 1]
        changed = get_changing_hexagram(qian, [0, 1, 2, 3, 4, 5])
        self.assertEqual(changed, [0, 0, 0, 0, 0, 0])
        
        # 坤卦全动变乾卦
        kun = [0, 0, 0, 0, 0, 0]
        changed = get_changing_hexagram(kun, [0, 1, 2, 3, 4, 5])
        self.assertEqual(changed, [1, 1, 1, 1, 1, 1])
    
    def test_all_64_hexagrams_index(self):
        """测试所有 64 卦的索引转换"""
        for index in range(64):
            hex_list = index_to_hexagram(index)
            calculated_index = hexagram_to_index(hex_list)
            self.assertEqual(calculated_index, index, f"索引 {index} 转换失败")
            
            # 验证卦名存在
            name = get_hexagram_name(index)
            self.assertIsNotNone(name, f"索引 {index} 没有卦名")


if __name__ == "__main__":
    # 运行测试
    unittest.main(verbosity=2)
