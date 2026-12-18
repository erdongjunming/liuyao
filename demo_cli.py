#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
六爻算卦 - 命令行演示版本
用于在没有 GUI 的环境中测试核心功能
"""

from liuyao_core import (
    cast_hexagram,
    get_hexagram_info,
    get_changing_hexagram,
    get_interpretation,
    save_record,
    format_hexagram_display
)

def print_separator(char="=", length=60):
    print(char * length)

def main():
    print_separator()
    print("           🎴 六爻算卦 - 命令行演示版 🎴")
    print_separator()
    print()
    
    # 1. 起卦
    print("🎲 正在摇卦起卦...")
    hexagram, changing_lines = cast_hexagram()
    
    print()
    print("【本卦卦象】")
    display = format_hexagram_display(hexagram, changing_lines)
    for line in display.split('\n'):
        print(f"  {line}")
    
    # 2. 获取卦象信息
    print()
    hex_info = get_hexagram_info(hexagram)
    print(f"【卦名】{hex_info['name']} (索引：{hex_info['index']})")
    print(f"【二进制】{hex_info['binary']}")
    
    # 3. 显示卦辞
    print()
    print("【卦辞】")
    hex_data = hex_info.get('data')
    if hex_data and hex_data.get('卦辞'):
        print(f"  {hex_data['卦辞']}")
    else:
        print("  (该卦暂无详细数据)")

    if hex_data and hex_data.get('象辞'):
        print()
        print("【象辞】")
        print(f"  {hex_data['象辞']}")
    
    # 4. 显示动爻
    if changing_lines:
        print()
        print(f"【动爻】共 {len(changing_lines)} 个")
        for idx in changing_lines:
            yao_names = ['初爻', '二爻', '三爻', '四爻', '五爻', '上爻']
            print(f"  - {yao_names[idx]}")
        
        # 5. 显示变卦
        print()
        changing_hex = get_changing_hexagram(hexagram, changing_lines)
        changing_info = get_hexagram_info(changing_hex)
        
        print("【变卦卦象】")
        changing_display = format_hexagram_display(changing_hex, [])
        for line in changing_display.split('\n'):
            print(f"  {line}")
        
        print()
        print(f"【变卦卦名】{changing_info['name']}")
        changing_data = changing_info.get('data')
        if changing_data and changing_data.get('卦辞'):
            print(f"【变卦卦辞】{changing_data['卦辞']}")
        else:
            print("【变卦卦辞】(暂无详细数据)")
    else:
        print()
        print("【变卦】无动爻")
    
    # 6. 解卦解释
    print()
    print_separator("-", 60)
    print("【解卦详解】")
    print_separator("-", 60)
    
    interpretation = get_interpretation(
        hex_info,
        "演示问题",
        changing_lines if changing_lines else None,
        changing_info if changing_lines else None
    )
    print(interpretation)
    
    # 7. 保存记录
    print()
    print_separator()
    print("✅ 占卜完成！记录保存功能在 GUI 版本中可用")
    print()
    print_separator()
    print("           🙏 心诚则灵 🙏")
    print_separator()

if __name__ == "__main__":
    main()
