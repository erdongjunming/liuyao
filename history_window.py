"""History filtering helpers and the Tkinter history window."""

from copy import deepcopy
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from liuyao_core import (
    DEFAULT_RECORDS_PATH,
    get_changing_hexagram,
    get_hexagram_info,
    hexagram_to_line_values,
    load_records,
)
from record_store import (
    RecordConflictError,
    backup_records,
    delete_record,
    export_csv,
    update_record_note,
)


CSV_FIELDS = (
    "时间", "问题", "备注", "本卦", "变卦", "爻值（初至上）", "动爻"
)


def _local_naive(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value


def _parse_timestamp(record: Dict) -> Optional[datetime]:
    value = record.get("timestamp")
    if not isinstance(value, str):
        return None
    try:
        return _local_naive(datetime.fromisoformat(value))
    except ValueError:
        return None


def filter_records(records: List[Dict], query: str = "", period: str = "all",
                   now: Optional[datetime] = None) -> List[Tuple[int, Dict]]:
    if period not in ("all", "7_days", "30_days", "year"):
        raise ValueError("未知的时间筛选条件")
    normalized = query.strip().casefold()
    current = _local_naive(now or datetime.now())
    result = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            continue
        original = record.get("original")
        changed = record.get("changed")
        original = original if isinstance(original, dict) else {}
        changed = changed if isinstance(changed, dict) else {}
        searchable = " ".join(str(value) for value in (
            record.get("question", ""), record.get("note", ""),
            original.get("name", ""), changed.get("name", ""),
        )).casefold()
        if normalized and normalized not in searchable:
            continue
        timestamp = _parse_timestamp(record)
        if period != "all" and timestamp is None:
            continue
        if period == "7_days" and timestamp < current - timedelta(days=7):
            continue
        if period == "30_days" and timestamp < current - timedelta(days=30):
            continue
        if period == "year" and timestamp.year != current.year:
            continue
        result.append((index, record))
    return result


def find_record_reference(records: List[Dict], snapshot: Dict):
    for index in range(len(records) - 1, -1, -1):
        if records[index] == snapshot:
            return index, deepcopy(records[index])
    return None


def validate_record_for_restore(record: Dict):
    if not isinstance(record, dict):
        raise ValueError("历史记录必须是对象")
    original = record.get("original")
    if not isinstance(original, dict):
        raise ValueError("历史记录缺少本卦数据")
    hexagram = original.get("hexagram_list")
    changing = original.get("changing_lines", [])
    get_hexagram_info(hexagram)
    get_changing_hexagram(hexagram, changing)
    question = record.get("question", "")
    return hexagram.copy(), changing.copy(), question if isinstance(question, str) else ""


def record_to_csv_row(record: Dict) -> List[str]:
    if not isinstance(record, dict):
        record = {}
    original = record.get("original", {})
    changed = record.get("changed", {})
    original = original if isinstance(original, dict) else {}
    changed = changed if isinstance(changed, dict) else {}
    try:
        values = " ".join(map(str, hexagram_to_line_values(
            original.get("hexagram_list"), original.get("changing_lines", [])
        )))
        positions = " ".join(
            str(position + 1) for position in original.get("changing_lines", [])
        )
    except ValueError:
        values = ""
        positions = ""
    return [
        str(record.get("timestamp", "")), str(record.get("question", "")),
        str(record.get("note", "")), str(original.get("name", "")),
        str(changed.get("name", "")), values, positions,
    ]


def format_record_detail(record: Dict) -> str:
    if not isinstance(record, dict):
        record = {}
    original = record.get("original", {})
    changed = record.get("changed", {})
    original = original if isinstance(original, dict) else {}
    changed = changed if isinstance(changed, dict) else {}
    output = [
        f"时间：{record.get('timestamp', '')}",
        f"问题：{record.get('question', '') or '无'}",
        f"备注：{record.get('note', '') or '无'}",
        "",
        f"【本卦】{original.get('name', '未知')}卦",
        f"本卦：{original.get('name', '未知')}",
        f"二进制：{original.get('binary', '')}",
    ]
    try:
        changing = original.get("changing_lines", [])
        values = hexagram_to_line_values(original.get("hexagram_list"), changing)
        positions = "、".join(str(position + 1) for position in changing) or "无"
        output.extend([
            f"爻值（初至上）：{' '.join(map(str, values))}",
            f"动爻：{positions}",
        ])
    except ValueError:
        output.append("爻值：旧记录数据不完整")
    output.extend([
        "",
        f"【变卦】{changed.get('name', '未知')}卦",
        f"二进制：{changed.get('binary', '')}",
    ])
    return "\n".join(output)


PERIOD_VALUES = {"全部": "all", "最近 7 天": "7_days", "最近 30 天": "30_days", "今年": "year"}


class HistoryWindow(tk.Toplevel):
    """搜索、查看、恢复和维护持久化历史记录的窗口。"""

    def __init__(self, parent, records_path=None, on_restore=None):
        super().__init__(parent)
        self.title("历史记录")
        self.geometry("900x560")
        self.minsize(640, 400)
        self.records_path = records_path or DEFAULT_RECORDS_PATH
        self.on_restore = on_restore
        self.records = []
        self.visible_records = []
        self.query_var = tk.StringVar()
        self.period_var = tk.StringVar(value="全部")
        self.result_status_var = tk.StringVar(value="暂无历史记录")
        self._build_widgets()
        self._reload_records()

    def _build_widgets(self):
        main = ttk.Frame(self, padding=10)
        main.pack(fill=tk.BOTH, expand=True)
        filter_frame = ttk.Frame(main)
        filter_frame.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(filter_frame, text="搜索").pack(side=tk.LEFT)
        search = ttk.Entry(filter_frame, textvariable=self.query_var)
        search.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        periods = ttk.Combobox(filter_frame, state="readonly", width=12,
                               textvariable=self.period_var,
                               values=tuple(PERIOD_VALUES))
        periods.pack(side=tk.LEFT)
        periods.bind("<<ComboboxSelected>>", self._on_filter_change)
        self.query_var.trace_add("write", self._on_filter_change)
        table_frame = ttk.Frame(main)
        table_frame.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(table_frame, columns=("时间", "问题", "本卦", "变卦", "备注"), show="headings")
        for column, width in (("时间", 155), ("问题", 250), ("本卦", 90), ("变卦", 90), ("备注", 220)):
            self.tree.heading(column, text=column)
            self.tree.column(column, width=width, minwidth=70)
        scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Double-1>", lambda event: self.view_detail())
        ttk.Label(main, textvariable=self.result_status_var).pack(anchor=tk.W, pady=(5, 4))
        buttons = ttk.Frame(main)
        buttons.pack(fill=tk.X)
        for column in range(4):
            buttons.columnconfigure(column, weight=1, uniform="history-actions")
        actions = (("恢复到主窗口", self.restore_selected), ("查看详情", self.view_detail),
                   ("编辑备注", self.edit_note), ("导出选中", self.export_selected),
                   ("备份全部", self.backup_all), ("删除", self.delete_selected),
                   ("关闭", self.destroy))
        for index, (label, command) in enumerate(actions):
            ttk.Button(buttons, text=label, command=command).grid(
                row=index // 4, column=index % 4, sticky=tk.EW, padx=2, pady=2
            )

    def _on_filter_change(self, *args):
        self._refresh_tree()

    def _reload_records(self):
        try:
            self.records = load_records(self.records_path, strict=True)
        except (ValueError, OSError) as exc:
            messagebox.showerror("历史记录读取失败", str(exc), parent=self)
            self.records = []
        self._refresh_tree()

    def _refresh_tree(self):
        self.visible_records = filter_records(
            self.records, self.query_var.get(), PERIOD_VALUES[self.period_var.get()]
        )
        self.tree.delete(*self.tree.get_children())
        for row, (_, record) in enumerate(self.visible_records):
            original = record.get("original", {}) if isinstance(record, dict) else {}
            changed = record.get("changed", {}) if isinstance(record, dict) else {}
            self.tree.insert("", tk.END, iid=str(row), values=(
                str(record.get("timestamp", ""))[:19], record.get("question", "") or "无问题",
                original.get("name", "未知"), changed.get("name", "未知"),
                str(record.get("note", ""))[:60]))
        if self.visible_records:
            self.result_status_var.set(f"共 {len(self.visible_records)} 条记录")
        elif self.records:
            self.result_status_var.set("没有符合筛选条件的记录")
        else:
            self.result_status_var.set("暂无历史记录")

    def _selected_reference(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一条记录", parent=self)
            return None
        return self.visible_records[int(selection[0])]

    def view_detail(self):
        reference = self._selected_reference()
        if reference is None:
            return
        detail = tk.Toplevel(self)
        detail.title("记录详情")
        detail.geometry("640x520")
        text = scrolledtext.ScrolledText(detail, wrap=tk.WORD, font=("Microsoft YaHei", 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text.insert(tk.END, format_record_detail(reference[1]))
        text.config(state=tk.DISABLED)

    def restore_selected(self):
        reference = self._selected_reference()
        if reference is None or self.on_restore is None:
            return
        try:
            hexagram, changing, question = validate_record_for_restore(reference[1])
        except ValueError as exc:
            messagebox.showerror("无法恢复", str(exc), parent=self)
            return
        self.on_restore(hexagram, changing, question, reference[0], deepcopy(reference[1]))

    def _ask_note(self, current):
        dialog = tk.Toplevel(self)
        dialog.title("编辑备注")
        dialog.geometry("460x260")
        dialog.minsize(360, 220)
        dialog.transient(self)
        ttk.Label(dialog, text="备注：").pack(anchor=tk.W, padx=10, pady=(10, 4))
        editor = tk.Text(dialog, height=7, wrap=tk.WORD, font=("Microsoft YaHei", 10))
        editor.pack(fill=tk.BOTH, expand=True, padx=10)
        editor.insert("1.0", current)
        result = {"value": None}

        def accept():
            result["value"] = editor.get("1.0", tk.END).rstrip("\n")
            dialog.destroy()

        buttons = ttk.Frame(dialog)
        buttons.pack(fill=tk.X, padx=10, pady=10)
        ttk.Button(buttons, text="保存", command=accept).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(buttons, text="取消", command=dialog.destroy).pack(side=tk.RIGHT)
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.grab_set()
        editor.focus_set()
        self.wait_window(dialog)
        return result["value"]

    def edit_note(self):
        reference = self._selected_reference()
        if reference is None:
            return
        current = str(reference[1].get("note", ""))
        note = self._ask_note(current)
        if note is None:
            return
        try:
            update_record_note(self.records_path, reference[0], reference[1], note)
        except (RecordConflictError, ValueError, OSError) as exc:
            messagebox.showerror("备注保存失败", str(exc), parent=self)
            return
        self._reload_records()

    def delete_selected(self):
        reference = self._selected_reference()
        if reference is None:
            return
        record = reference[1]
        original = record.get("original", {})
        summary = f"时间：{record.get('timestamp', '')}\n问题：{record.get('question', '') or '无'}\n本卦：{original.get('name', '未知')}"
        if not messagebox.askyesno("确认删除", f"确定删除这条记录吗？\n\n{summary}", parent=self):
            return
        try:
            delete_record(self.records_path, reference[0], reference[1])
        except (RecordConflictError, ValueError, OSError) as exc:
            messagebox.showerror("删除失败", str(exc), parent=self)
            return
        self._reload_records()

    def backup_all(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".json", filetypes=(("JSON", "*.json"),))
        if path:
            try:
                backup_records(self.records_path, path)
            except (ValueError, OSError) as exc:
                messagebox.showerror("备份失败", str(exc), parent=self)

    def export_selected(self):
        reference = self._selected_reference()
        if reference is None:
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", filetypes=(("CSV", "*.csv"),))
        if path:
            try:
                export_csv(path, CSV_FIELDS, [record_to_csv_row(reference[1])])
            except (ValueError, OSError) as exc:
                messagebox.showerror("导出失败", str(exc), parent=self)
