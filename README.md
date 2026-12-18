# 六爻算卦 v1.3

一个使用 Python 标准库与 Tkinter 编写的本地六爻工具，支持三枚硬币起卦、手动录入、本卦与变卦、基础纳甲、卦辞查询、解卦资料整理和可维护的历史记录。

本项目保持桌面应用结构，不依赖 Web 服务或第三方 GUI 框架。

## 功能

- 三枚硬币自动起卦：6 老阴、7 少阳、8 少阴、9 老阳
- 手动输入六个 `6/7/8/9` 爻值，顺序固定为初爻到上爻
- 本卦、动爻、变卦和六十四卦文本查询
- 基础纳甲：卦宫、宫五行、世应、纳支、爻五行和六亲
- 生成结构化 AI 解读提示词并复制到剪贴板，不自动发送数据
- 结果标签页：概要、卦辞、变卦、基础纳甲、解卦
- 最近五次会话内导航和永久 JSON 历史记录
- 历史记录搜索（问题、备注、本卦、变卦）和时间筛选
- 历史详情、恢复到主窗口、备注编辑和单条删除
- JSON 全量备份和选中记录 CSV 导出（`utf-8-sig`，可直接用 Excel 打开）
- 原子写入历史记录；损坏或非列表 JSON 不会在保存时被覆盖

基础纳甲目前不计算日辰、月建、六神、旬空、伏神和旺衰。这些项目需要可靠历法输入，不能由当前基础排盘推断。

## 领域约定

- 六爻列表顺序为初爻到上爻，索引 `0` 是初爻，索引 `5` 是上爻。
- `0` 表示阴爻，`1` 表示阳爻。
- 二进制字符串最左侧是初爻，即初爻作为最高位。
- 乾卦为 `111111`、索引 `63`；坤卦为 `000000`、索引 `0`。
- 动爻位置使用 `0-5`，变卦只翻转指定位置且不修改原始列表。
- 手动爻值中，6 和 9 是动爻；7 和 8 是静爻。

## 项目结构

```text
六爻算卦/
├── main.py                 # Tkinter GUI 入口
├── liuyao_core.py          # 起卦、变卦、纳甲、提示词和记录逻辑
├── liuyao_data.py          # 六十四卦名称与详细文本
├── reading_views.py        # 结果标签页的纯文本生成
├── history_window.py       # 历史搜索、恢复、编辑、删除、备份和导出
├── record_store.py         # JSON 原子读写与 CSV 导出
├── liuyao_records.json     # 默认历史记录
├── tests/
│   ├── test_liuyao.py      # unittest 单元与集成测试
│   ├── test_task5.py       # 解卦功能独立验收
│   ├── test_record_store.py
│   ├── test_reading_views.py
│   └── test_history_window.py
└── requirements.txt        # 环境说明，无第三方运行依赖
```

旧文档中的 `liuyao_gui.py` 已废弃，GUI 入口只有 `main.py`。

## 运行

要求 Python 3.8 或更高版本，并确保安装包含 Tkinter。

```powershell
py -B "E:\六爻算卦\main.py"
```

也可以使用项目中的 Windows 启动脚本。

## 验证

```powershell
py -B -m unittest discover -s "E:\六爻算卦\tests" -p "test*.py"
py -B -m compileall -q "E:\六爻算卦"
```

测试记录写入临时目录或测试目录，不会修改正式 `liuyao_records.json`。

## 历史记录

默认路径根据 `liuyao_core.py` 所在目录确定，与启动时的 PowerShell 工作目录无关。

现有 JSON 字段保持兼容：

- `timestamp`
- `question`
- `note`
- `original`
- `changed`

本次版本没有修改历史记录格式。

历史窗口中的编辑、删除和导出均针对原始记录索引，并在写入前校验完整快照；发生并发修改或文件损坏时会提示失败，不会按时间戳猜测目标。备份使用用户选择的 JSON 路径，导出使用用户选择的 CSV 路径。测试使用临时目录，不会污染项目目录下的正式历史文件。

## 参考项目

本次优化研究了此前检索结果中星标数最高的三个相关项目：

- [RealKai42/liu-yao-divining](https://github.com/RealKai42/liu-yao-divining)：参考将完整卦象事实整理后再交给 AI 解读的工作流。本项目只生成提示词，不内置云端调用。
- [kentang2017/ichingshifa](https://github.com/kentang2017/ichingshifa)：参考 `6/7/8/9` 手动起卦、初爻到上爻顺序和本卦到之卦的数据表达。
- [bopo/najia](https://github.com/bopo/najia)：交叉核对传统纳甲、卦宫、世应和六亲规则。本项目使用与现有 `0/1` 契约兼容的独立实现。

三个参考项目均采用 MIT 许可证。当前项目没有引入它们的运行依赖，也没有复制其 GUI 框架。

## 使用范围

本项目仅供周易文化研究和娱乐参考，不应作为医疗、法律、投资或其他重大决策的确定性依据。
