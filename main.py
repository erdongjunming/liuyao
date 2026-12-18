#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
六爻算卦 GUI 主程序
使用 Tkinter 框架创建图形用户界面
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from copy import deepcopy
from datetime import datetime
from pathlib import Path

from liuyao_core import (
    cast_hexagram, cast_hexagram_from_values, parse_line_values,
    hexagram_to_line_values, get_hexagram_info, get_changing_hexagram,
    save_record, load_records, format_yao_symbol, get_yao_name,
    get_interpretation, format_najia_display, build_ai_interpretation_prompt
)
from liuyao_data import get_hexagram_data, HEXAGRAM_NAMES
from history_window import HistoryWindow, find_record_reference
from reading_views import build_overview, build_hexagram_text, build_changed_text
from record_store import RecordConflictError, update_record_note


def yao_position_to_display_index(position):
    """Map 0=初爻..5=上爻 to labels displayed from top to bottom."""
    if type(position) is not int or position not in range(6):
        raise ValueError("position 必须在 0-5 范围内")
    return 5 - position


class LiuyaoGUI:
    """六爻算卦 GUI 主界面"""
    
    def __init__(self, root, records_path=None):
        self.root = root
        self.root.title("六爻算卦 v1.3")
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = min(860, max(700, screen_width - 80))
        window_height = min(900, max(680, screen_height - 100))
        self.root.geometry(f"{window_width}x{window_height}")
        self.root.minsize(min(720, screen_width - 40), min(680, screen_height - 80))
        self.root.resizable(True, True)
        
        # 当前卦象数据
        self.current_hexagram = None
        self.current_changing_lines = None
        self.current_question = ""
        self.records_path = Path(records_path) if records_path else Path(__file__).resolve().with_name("liuyao_records.json")
        self.current_record_index = None
        self.current_record_snapshot = None
        self.cast_mode_var = tk.StringVar(value="coin")
        
        # 摇卦历史（最近 5 次）
        self.hexagram_history = []
        self.history_index = -1

        # 创建界面
        self._create_widgets()
        
        # 更新状态栏
        self._update_status("就绪")
    
    def _create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # ===== 标题栏 =====
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 6))
        
        title_label = ttk.Label(
            title_frame, 
            text="六爻算卦 v1.3", 
            font=("Microsoft YaHei", 16, "bold")
        )
        title_label.pack()
        
        subtitle_label = ttk.Label(
            title_frame,
            text="传统周易占卜系统",
            font=("Microsoft YaHei", 10)
        )
        subtitle_label.pack()

        body_frame = ttk.Frame(main_frame)
        body_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        body_frame.columnconfigure(0, weight=2, uniform="body")
        body_frame.columnconfigure(1, weight=3, uniform="body")
        body_frame.rowconfigure(0, weight=1)

        workspace_frame = ttk.Frame(body_frame)
        workspace_frame.grid(row=0, column=0, sticky=tk.NSEW, padx=(0, 8))
        workspace_frame.columnconfigure(0, weight=2, uniform="workspace")
        workspace_frame.columnconfigure(1, weight=3, uniform="workspace")
        workspace_frame.rowconfigure(0, weight=1)

        controls_frame = ttk.Frame(workspace_frame)
        controls_frame.grid(row=0, column=1, sticky=tk.NSEW, padx=(8, 0))
        
        # ===== 卦象显示区 =====
        hexagram_frame = ttk.LabelFrame(workspace_frame, text="卦象显示", padding="8")
        hexagram_frame.grid(row=0, column=0, sticky=tk.NSEW)
        
        # 卦象符号显示（从上爻到初爻）
        self.yao_labels = []
        yao_container = ttk.Frame(hexagram_frame)
        yao_container.pack()
        
        # 创建 6 个爻的显示标签（从上到下：上爻到初爻）
        for i in range(5, -1, -1):
            yao_name = ["上", "五", "四", "三", "二", "初"][5-i]
            frame = ttk.Frame(yao_container)
            frame.pack(fill=tk.X, pady=1)
            
            name_label = ttk.Label(frame, text=f"{yao_name}爻:", width=6, anchor=tk.E)
            name_label.pack(side=tk.LEFT)
            
            symbol_label = ttk.Label(frame, text="—", font=("Segoe UI Symbol", 14), width=9, anchor=tk.W)
            symbol_label.pack(side=tk.LEFT, padx=5)
            
            self.yao_labels.append(symbol_label)  # 标签顺序固定为上爻到初爻
        
        # 卦名标签
        name_frame = ttk.Frame(hexagram_frame)
        name_frame.pack(fill=tk.X, pady=(6, 0))
        
        ttk.Label(name_frame, text="本卦:", font=("Microsoft YaHei", 10, "bold")).pack(side=tk.LEFT, padx=5)
        self.original_name_label = ttk.Label(name_frame, text="—", font=("Microsoft YaHei", 12, "bold"), foreground="blue")
        self.original_name_label.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(name_frame, text="变卦:", font=("Microsoft YaHei", 10, "bold")).pack(side=tk.LEFT, padx=(20, 5))
        self.changed_name_label = ttk.Label(name_frame, text="—", font=("Microsoft YaHei", 12, "bold"), foreground="red")
        self.changed_name_label.pack(side=tk.LEFT, padx=5)
        
        # ===== 问题输入区 =====
        question_frame = ttk.LabelFrame(controls_frame, text="占问问题", padding="8")
        question_frame.pack(fill=tk.X, pady=(0, 6))
        
        ttk.Label(question_frame, text="请输入您要占卜的问题:").pack(anchor=tk.W)
        
        self.question_entry = ttk.Entry(question_frame, width=60)
        self.question_entry.pack(fill=tk.X, pady=5)

        # ===== 起卦方式 =====
        cast_frame = ttk.LabelFrame(controls_frame, text="起卦方式", padding="8")
        cast_frame.pack(fill=tk.X, pady=(0, 6))

        mode_frame = ttk.Frame(cast_frame)
        mode_frame.pack(fill=tk.X)
        ttk.Radiobutton(
            mode_frame, text="三枚硬币自动摇卦", value="coin",
            variable=self.cast_mode_var, command=self._update_manual_entry_state
        ).pack(side=tk.LEFT, padx=(0, 16))
        ttk.Radiobutton(
            mode_frame, text="手动输入 6/7/8/9", value="manual",
            variable=self.cast_mode_var, command=self._update_manual_entry_state
        ).pack(side=tk.LEFT)

        manual_frame = ttk.Frame(cast_frame)
        manual_frame.pack(fill=tk.X, pady=(7, 0))
        manual_frame.columnconfigure(1, weight=1)
        ttk.Label(manual_frame, text="初爻 → 上爻：").grid(row=0, column=0, sticky=tk.W)
        self.manual_values_entry = ttk.Entry(manual_frame)
        self.manual_values_entry.grid(row=0, column=1, sticky=tk.EW)
        self.manual_values_entry.insert(0, "6 7 8 9 7 8")
        ttk.Label(
            manual_frame, text="6老阴  7少阳  8少阴  9老阳",
            foreground="#666666"
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(3, 0))
        self._update_manual_entry_state()
        
        # ===== 控制按钮区 =====
        button_frame = ttk.Frame(controls_frame)
        button_frame.pack(fill=tk.X, pady=(0, 6))

        for column in range(2):
            button_frame.columnconfigure(column, weight=1, uniform="actions")

        actions = (
            ("🎲 生成卦象", self.cast_hexagram_action),
            ("📖 查看卦辞", self.view_hexagram_text),
            ("🔄 查看变卦", self.view_changed_hexagram),
            ("☷ 基础纳甲", self.view_najia),
            ("📜 解卦详解", self.view_interpretation),
            ("⧉ AI 提示词", self.copy_ai_prompt),
            ("📚 历史记录", self.show_history),
        )
        for index, (text, command) in enumerate(actions):
            ttk.Button(button_frame, text=text, command=command).grid(
                row=index // 2, column=index % 2,
                sticky=tk.EW, padx=3, pady=3
            )
        
        # 历史导航按钮
        nav_frame = ttk.Frame(controls_frame)
        nav_frame.pack(fill=tk.X, pady=(0, 5))
        
        self.history_label = ttk.Label(nav_frame, text="无历史记录", foreground="gray")
        self.history_label.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(nav_frame, text="◀ 上一次", command=self.show_previous_hexagram, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(nav_frame, text="下一次 ▶", command=self.show_next_hexagram, width=10).pack(side=tk.LEFT, padx=2)
        
        # ===== 结果标签页 =====
        result_frame = ttk.LabelFrame(body_frame, text="结果面板", padding="6")
        result_frame.grid(row=0, column=1, sticky=tk.NSEW)
        self.result_notebook = ttk.Notebook(result_frame)
        self.result_notebook.pack(fill=tk.BOTH, expand=True)
        self.result_texts = {}
        self.result_page_keys = (("overview", "概要"), ("hexagram", "卦辞"),
                                 ("changed", "变卦"), ("najia", "基础纳甲"),
                                 ("interpretation", "解卦"))
        for key, title in self.result_page_keys:
            page = ttk.Frame(self.result_notebook, padding="6")
            self.result_notebook.add(page, text=title)
            text = scrolledtext.ScrolledText(page, wrap=tk.WORD, font=("Microsoft YaHei", 10))
            text.pack(fill=tk.BOTH, expand=True)
            text.config(state=tk.DISABLED)
            self.result_texts[key] = text
        note_bar = ttk.Frame(self.result_texts["overview"].master)
        note_bar.pack(fill=tk.X, pady=(6, 0))
        ttk.Label(note_bar, text="备注").pack(side=tk.LEFT)
        self.note_entry = tk.Text(note_bar, height=3, wrap=tk.WORD, font=("Microsoft YaHei", 10))
        self.note_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)
        self.save_note_button = ttk.Button(note_bar, text="保存备注", command=self._save_current_note, state=tk.DISABLED)
        self.save_note_button.pack(side=tk.RIGHT)
        self.reading_text = self.result_texts["overview"]
        
        # ===== 状态栏 =====
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(
            main_frame, 
            textvariable=self.status_var, 
            relief=tk.SUNKEN, 
            anchor=tk.W,
            padding=(5, 2)
        )
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)
    
    def _update_manual_entry_state(self):
        """仅在手动模式下允许编辑爻值。"""
        state = tk.NORMAL if self.cast_mode_var.get() == "manual" else tk.DISABLED
        self.manual_values_entry.config(state=state)

    def _update_status(self, message):
        """更新状态栏"""
        self.status_var.set(f"{datetime.now().strftime('%H:%M:%S')} - {message}")
        self.root.update_idletasks()

    def _set_reading(self, content, disable=True):
        """写入解卦面板内容

        先将文本框恢复为可写状态再更新，避免此前设为 DISABLED 后
        delete/insert 被静默忽略导致面板不再刷新。

        Args:
            content: 要显示的文本
            disable: 写入后是否重新设为只读（默认只读展示）
        """
        self.reading_text.config(state=tk.NORMAL)
        self.reading_text.delete(1.0, tk.END)
        self.reading_text.insert(tk.END, content)
        if disable:
            self.reading_text.config(state=tk.DISABLED)

    def _set_page_text(self, page, content):
        widget = self.result_texts[page]
        widget.config(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert(tk.END, content)
        widget.config(state=tk.DISABLED)

    def _select_page(self, page):
        self.result_notebook.select(self.result_texts[page].master)

    def _set_current_record_reference(self, reference):
        if reference is None:
            self.current_record_index = None
            self.current_record_snapshot = None
        else:
            self.current_record_index = reference[0]
            self.current_record_snapshot = deepcopy(reference[1])
        if hasattr(self, "note_entry"):
            self.note_entry.delete("1.0", tk.END)
            self.note_entry.insert(
                "1.0", str((self.current_record_snapshot or {}).get("note", ""))
            )
        if hasattr(self, "save_note_button"):
            self.save_note_button.config(
                state=tk.NORMAL if self.current_record_snapshot is not None else tk.DISABLED
            )

    def _refresh_result_pages(self):
        if self.current_hexagram is None:
            return
        changing = self.current_changing_lines or []
        info = get_hexagram_info(self.current_hexagram)
        changed_info = None
        if changing:
            changed_info = get_hexagram_info(get_changing_hexagram(self.current_hexagram, changing))
        self._set_page_text("overview", build_overview(self.current_hexagram, changing, self.current_question))
        self._set_page_text("hexagram", build_hexagram_text(self.current_hexagram, changing))
        self._set_page_text("changed", build_changed_text(self.current_hexagram, changing))
        self._set_page_text("najia", format_najia_display(self.current_hexagram, changing))
        self._set_page_text("interpretation", get_interpretation(info, self.current_question, changing, changed_info))
        self.note_entry.delete("1.0", tk.END)
        self.note_entry.insert("1.0", str((self.current_record_snapshot or {}).get("note", "")))
        self.save_note_button.config(state=tk.NORMAL if self.current_record_snapshot is not None else tk.DISABLED)

    def _save_current_note(self):
        if self.current_record_index is None or self.current_record_snapshot is None:
            messagebox.showinfo("提示", "当前卦象未绑定永久历史记录")
            return
        try:
            updated = update_record_note(self.records_path, self.current_record_index,
                                         self.current_record_snapshot, self.note_entry.get("1.0", tk.END).rstrip("\n"))
        except (RecordConflictError, ValueError, OSError) as exc:
            messagebox.showerror("备注保存失败", str(exc))
            return
        self._set_current_record_reference((self.current_record_index, updated))
        if 0 <= self.history_index < len(self.hexagram_history):
            item = self.hexagram_history[self.history_index]
            if item.get("record_index") == self.current_record_index:
                item["record_snapshot"] = deepcopy(updated)
        self._update_status("备注已保存")
    
    def _clear_yao_display(self):
        """清空卦象显示"""
        for label in self.yao_labels:
            label.config(text="—")
        self.original_name_label.config(text="—")
        self.changed_name_label.config(text="—")
    
    def _display_hexagram(self, hexagram_list, changing_lines=None):
        """显示卦象"""
        self._clear_yao_display()
        
        # 从上爻到初爻显示
        for i in range(5, -1, -1):
            yao = hexagram_list[i]
            is_changing = changing_lines and i in changing_lines
            symbol = format_yao_symbol(yao, is_changing)
            
            # 计算索引获取卦名
            label_index = yao_position_to_display_index(i)
            self.yao_labels[label_index].config(text=symbol)
        
        # 显示本卦名称
        hex_info = get_hexagram_info(hexagram_list)
        if hex_info["name"]:
            self.original_name_label.config(text=hex_info["name"])
        
        # 显示变卦名称
        if changing_lines:
            changed_hex = get_changing_hexagram(hexagram_list, changing_lines)
            changed_info = get_hexagram_info(changed_hex)
            if changed_info["name"]:
                self.changed_name_label.config(text=changed_info["name"])
        else:
            self.changed_name_label.config(text="无动爻")
    
    def cast_hexagram_action(self):
        """按当前模式生成卦象。"""
        mode = self.cast_mode_var.get()
        self._update_status("正在生成卦象...")
        
        # 获取问题
        question = self.question_entry.get().strip()
        self.current_question = question
        self._set_current_record_reference(None)
        
        if mode == "manual":
            try:
                values = parse_line_values(self.manual_values_entry.get())
                hexagram_list, changing_lines = cast_hexagram_from_values(values)
            except ValueError as exc:
                messagebox.showerror("输入错误", str(exc))
                self._update_status("手动爻值输入有误")
                self.manual_values_entry.focus_set()
                return
            method_name = "手动起卦"
        else:
            hexagram_list, changing_lines = cast_hexagram()
            method_name = "硬币起卦"
        
        # 保存当前卦象
        self.current_hexagram = hexagram_list
        self.current_changing_lines = changing_lines
        
        # 显示卦象
        self._display_hexagram(hexagram_list, changing_lines)
        
        # 保存记录；记录损坏或磁盘异常时保留原文件并明确告知用户
        reference = None
        try:
            saved_record = save_record(hexagram_list, changing_lines, question=question,
                                       filepath=self.records_path)
            records = load_records(self.records_path, strict=True)
            reference = find_record_reference(records, saved_record)
            if reference is None:
                raise ValueError("无法定位刚保存的历史记录")
            self._set_current_record_reference(reference)
        except (OSError, ValueError) as exc:
            messagebox.showerror(
                "保存失败",
                f"本次卦象未写入历史记录。\n{exc}"
            )
            self._update_status(
                f"{method_name}完成 - {len(changing_lines)}个动爻，历史记录保存失败"
            )
        else:
            self._update_status(
                f"{method_name}完成 - {len(changing_lines)}个动爻，记录已保存"
            )

        self._add_to_history(hexagram_list, changing_lines, question,
                             record_reference=reference)
        
        # 清空解卦面板
        self._set_reading(
            "卦象已生成，可查看卦辞、变卦、基础纳甲或解卦详解。\n"
            "需要外部 AI 辅助时，可点击【AI 提示词】生成并复制结构化资料。",
            disable=False
        )
        self._refresh_result_pages()
    
    def view_hexagram_text(self):
        """查看卦辞"""
        if self.current_hexagram is None:
            messagebox.showinfo("提示", "请先摇卦起卦！")
            self._update_status("提示：请先摇卦起卦")
            return
        
        self._update_status(f"正在获取卦辞... (卦象索引：{get_hexagram_info(self.current_hexagram)['index']})")
        
        # 获取卦象信息
        hex_info = get_hexagram_info(self.current_hexagram)
        name = hex_info["name"]
        
        if not name:
            self._set_reading(f"无法获取卦名信息 (索引：{hex_info['index']})", disable=False)
            return

        # 获取详细数据
        hex_data = get_hexagram_data(name)

        # 组装卦辞内容
        result = f"【{name}卦】\n"
        result += "=" * 40 + "\n\n"
        
        if hex_data:
            result += f"卦辞：{hex_data.get('卦辞', '无')}\n\n"
            result += f"象辞：{hex_data.get('象辞', '无')}\n\n"
            result += f"彖辞：{hex_data.get('彖辞', '无')}\n\n"
            result += f"上下卦：{hex_data.get('上下卦', '无')}\n"
            result += f"五行：{hex_data.get('五行', '无')}\n\n"
            
            # 显示爻辞
            result += "【爻辞】\n"
            for yao_pos in range(6):
                yao_value = self.current_hexagram[yao_pos]
                yao_name = get_yao_name(yao_pos, yao_value)
                yao_text = hex_data.get("爻辞", {}).get(yao_name, "无")
                is_changing = self.current_changing_lines and yao_pos in self.current_changing_lines
                marker = " [动爻]" if is_changing else ""
                result += f"{yao_name}: {yao_text}{marker}\n"
        else:
            result += "该卦暂无详细数据\n"
            result += f"卦象索引：{hex_info['index']}\n"
            result += f"二进制：{hex_info['binary']}\n"

        self._set_page_text("hexagram", result)
        self._select_page("hexagram")

        self._update_status(f"已显示{name}卦卦辞")
    
    def view_changed_hexagram(self):
        """查看变卦"""
        if self.current_hexagram is None:
            messagebox.showinfo("提示", "请先摇卦起卦！")
            self._update_status("提示：请先摇卦起卦")
            return
        
        if not self.current_changing_lines:
            messagebox.showinfo("提示", "本卦没有动爻，无变卦！")
            self._update_status("提示：无动爻，无变卦")
            return
        
        self._update_status("正在计算变卦...")
        
        # 计算变卦
        changed_hex = get_changing_hexagram(self.current_hexagram, self.current_changing_lines)
        changed_info = get_hexagram_info(changed_hex)
        changed_name = changed_info["name"]
        
        # 获取详细数据
        changed_data = get_hexagram_data(changed_name) if changed_name else None

        # 组装变卦信息
        result = f"【变卦：{changed_name}卦】\n" if changed_name else "【变卦】\n"
        result += "=" * 40 + "\n\n"
        
        # 显示变卦卦象
        result += "变卦爻象:\n"
        for i in range(5, -1, -1):
            yao = changed_hex[i]
            symbol = "⚊" if yao == 1 else "⚋"
            yao_names = ["上", "五", "四", "三", "二", "初"]
            yao_type = "九" if yao == 1 else "六"
            result += f"  {yao_names[5-i]}{yao_type}: {symbol}\n"
        
        result += "\n"
        
        if changed_data:
            result += f"卦辞：{changed_data.get('卦辞', '无')}\n\n"
            result += f"象辞：{changed_data.get('象辞', '无')}\n\n"
            result += f"上下卦：{changed_data.get('上下卦', '无')}\n"
            result += f"五行：{changed_data.get('五行', '无')}\n"
        else:
            result += "该卦暂无详细数据\n"
            result += f"卦象索引：{changed_info['index']}\n"
            result += f"二进制：{changed_info['binary']}\n"
        
        # 显示动爻信息
        result += "\n【动爻】\n"
        for pos in self.current_changing_lines:
            yao_value = self.current_hexagram[pos]
            yao_name = get_yao_name(pos, yao_value)
            change_desc = "阳变阴" if yao_value == 1 else "阴变阳"
            result += f"{yao_name}: {change_desc}\n"

        self._set_page_text("changed", result)
        self._select_page("changed")

        self._update_status(f"已显示变卦：{changed_name}")

    def view_najia(self):
        """显示不依赖历法的基础纳甲排盘。"""
        if self.current_hexagram is None:
            messagebox.showinfo("提示", "请先生成卦象！")
            self._update_status("提示：请先生成卦象")
            return

        display = format_najia_display(
            self.current_hexagram, self.current_changing_lines or []
        )
        self._set_page_text("najia", display)
        self._select_page("najia")
        self._update_status("已显示基础纳甲排盘")

    def copy_ai_prompt(self):
        """生成结构化提示词并复制，不向任何网络服务发送数据。"""
        if self.current_hexagram is None:
            messagebox.showinfo("提示", "请先生成卦象！")
            self._update_status("提示：请先生成卦象")
            return

        prompt = build_ai_interpretation_prompt(
            self.current_hexagram,
            self.current_changing_lines or [],
            self.current_question,
        )
        self.root.clipboard_clear()
        self.root.clipboard_append(prompt)
        self.root.update_idletasks()
        self._set_page_text("overview", prompt)
        self._select_page("overview")
        self._update_status("AI 解读提示词已复制到剪贴板")
        messagebox.showinfo("已复制", "结构化解读提示词已复制到剪贴板。")
    
    def view_interpretation(self):
        """查看解卦详解"""
        if self.current_hexagram is None:
            messagebox.showinfo("提示", "请先摇卦起卦！")
            self._update_status("提示：请先摇卦起卦")
            return
        
        self._update_status("正在生成解卦解释...")
        
        # 获取本卦信息
        hex_info = get_hexagram_info(self.current_hexagram)
        name = hex_info["name"]
        
        if not name:
            self._set_reading("无法获取卦名信息", disable=False)
            return
        
        # 获取变卦信息（如果有动爻）
        changed_hex_info = None
        if self.current_changing_lines:
            changed_hex = get_changing_hexagram(self.current_hexagram, self.current_changing_lines)
            changed_hex_info = get_hexagram_info(changed_hex)
        
        # 调用解卦解释函数
        interpretation = get_interpretation(
            hexagram_info=hex_info,
            question=self.current_question,
            changing_lines=self.current_changing_lines,
            changed_hex_info=changed_hex_info
        )
        
        # 显示解卦内容
        self._set_page_text("interpretation", interpretation)
        self._select_page("interpretation")

        self._update_status(f"已显示{name}卦解卦详解")
    
    def show_history(self):
        """显示历史记录"""
        self._update_status("正在加载历史记录...")
        
        try:
            records = load_records(self.records_path, strict=True)
        except (OSError, ValueError) as exc:
            messagebox.showerror("历史记录读取失败", str(exc))
            self._update_status("历史记录读取失败")
            return
        
        if not records:
            messagebox.showinfo("提示", "暂无历史记录！")
            self._update_status("无历史记录")
            return
        
        # 打开历史记录窗口
        history_window = HistoryWindow(
            self.root, records_path=self.records_path,
            on_restore=self._restore_persistent_record,
        )
        
        self._update_status(f"已加载{len(records)}条历史记录")

    def _restore_persistent_record(self, hexagram, changing_lines, question,
                                   record_index=None, record_snapshot=None):
        """由历史窗口回调，恢复一条可继续编辑的持久化记录。"""
        self.current_hexagram = list(hexagram)
        self.current_changing_lines = list(changing_lines)
        self.current_question = question or ""
        self._set_current_record_reference(
            (record_index, record_snapshot) if record_index is not None and record_snapshot is not None else None
        )
        self._add_to_history(
            self.current_hexagram,
            self.current_changing_lines,
            self.current_question,
            record_reference=(record_index, record_snapshot)
            if record_index is not None and record_snapshot is not None else None,
        )
        self.question_entry.delete(0, tk.END)
        self.question_entry.insert(0, self.current_question)
        self._display_hexagram(self.current_hexagram, self.current_changing_lines)
        self._refresh_result_pages()
        self._select_page("overview")
        self._update_status("已从历史记录恢复")
    
    def _add_to_history(self, hexagram_list, changing_lines, question="", record_reference=None):
        """添加到摇卦历史"""
        hex_info = get_hexagram_info(hexagram_list)
        
        self.hexagram_history.append({
            'hexagram': hexagram_list.copy(),
            'changing_lines': changing_lines.copy(),
            'name': hex_info['name'],
            'question': question
        })
        if record_reference is not None:
            self.hexagram_history[-1]['record_index'] = record_reference[0]
            self.hexagram_history[-1]['record_snapshot'] = deepcopy(record_reference[1])
        
        # 只保留最近 5 次
        if len(self.hexagram_history) > 5:
            self.hexagram_history.pop(0)
        
        self.history_index = len(self.hexagram_history) - 1
        self._update_history_display()
    
    def _update_history_display(self):
        """更新历史显示"""
        if self.history_index >= 0 and self.history_index < len(self.hexagram_history):
            current = self.hexagram_history[self.history_index]
            self.history_label.config(
                text=f"历史记录：{self.history_index + 1}/{len(self.hexagram_history)} - {current['name']}",
                foreground="black"
            )
        else:
            self.history_label.config(text="无历史记录", foreground="gray")
    
    def show_previous_hexagram(self):
        """显示上一次卦象"""
        if self.history_index > 0:
            self.history_index -= 1
            self._display_current_history_item()
        else:
            messagebox.showinfo("提示", "已经是第一次摇卦了！")
    
    def show_next_hexagram(self):
        """显示下一次卦象"""
        if self.history_index < len(self.hexagram_history) - 1:
            self.history_index += 1
            self._display_current_history_item()
        else:
            messagebox.showinfo("提示", "已经是最后一次摇卦了！")
    
    def _display_current_history_item(self):
        """显示当前历史项"""
        if 0 <= self.history_index < len(self.hexagram_history):
            item = self.hexagram_history[self.history_index]
            
            # 更新当前卦象
            self.current_hexagram = item['hexagram']
            self.current_changing_lines = item['changing_lines']
            self.current_question = item['question']
            if item.get('record_index') is not None and item.get('record_snapshot') is not None:
                self._set_current_record_reference(
                    (item['record_index'], item['record_snapshot'])
                )
            else:
                self._set_current_record_reference(None)
            self.question_entry.delete(0, tk.END)
            self.question_entry.insert(0, self.current_question)
            
            # 显示卦象
            self._display_hexagram(item['hexagram'], item['changing_lines'])
            
            # 清空解卦面板
            self._set_reading(
                f"已恢复到：{item['name']}卦\n\n"
                "可继续查看卦辞、变卦、基础纳甲或生成 AI 提示词。",
                disable=False
            )
            self._refresh_result_pages()

            self._update_history_display()
            self._update_status(f"已显示第{self.history_index + 1}次摇卦：{item['name']}卦")


def main():
    """主函数"""
    root = tk.Tk()
    
    # 设置窗口图标（如果有的话）
    try:
        root.iconbitmap(Path(__file__).resolve().with_name("icon.ico"))
    except tk.TclError:
        pass
    
    # 创建 GUI
    app = LiuyaoGUI(root)
    
    # 运行主循环
    root.mainloop()


if __name__ == "__main__":
    main()
