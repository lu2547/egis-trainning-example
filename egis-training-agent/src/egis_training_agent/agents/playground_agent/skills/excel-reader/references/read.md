# 读 — read_excel.py 明细

脚本：`scripts/read_excel.py`。两个命令：

| 命令   | 用途                             | 示例                                                                     |
| ------ | -------------------------------- | ------------------------------------------------------------------------ |
| `info` | 概览：工作表列表、行列规模、表头 | `python scripts/read_excel.py data.xlsx info`                            |
| `read` | 按行/列范围读取                  | `... data.xlsx read --sheet 员工 --rows 1-20 --cols A,C-D --format json` |

`read` 参数：
- `--sheet 名称`：缺省第一个工作表
- `--rows`：`1-20`（范围）或 `5`（单行），1-based，行号含表头
- `--cols`：列字母过滤，如 `A,C-D`
- `--max-rows`：输出行数上限，默认 20
- `--format`：`table`（默认）/ `csv` / `json`

## 工作流

1. 先 `info` 摸清结构：有几个 sheet、表头是什么。
2. 再 `read --rows 1-5` 抽几行看真实数据，理解字段含义。
3. 超过 20 行的需求用 `--rows` 分批读（如 21-50、51-80），绝不加大 `--max-rows` 整表倾倒。

## 数据陷阱

- **合并单元格**：`read_only` 模式下只有左上角有值，其余读出为空。统计/过滤出现异常空值先怀疑它。确认方式：

  ```python
  import openpyxl
  wb = openpyxl.load_workbook("data.xlsx")  # 非 read_only，仅小文件
  for rng in wb.active.merged_cells.ranges:
      print(rng, "->", wb.active.cell(rng.min_row, rng.min_col).value)
  ```

- **公式列**：`data_only=True` 读的是公式缓存结果；程序生成、未在 Excel 中保存过的文件，公式列可能全空——不是数据丢失。
- **日期**：输出为 ISO 格式；看到 `45000.0` 这类数字是日期序列号，可用 `datetime(1899,12,30) + timedelta(days=45000)` 换算。

## 大文件

行数超过 1 万时，脚本仍是流式读取（`read_only=True`），内存安全；但要严格分批，只取需要的行和列。需要分组/透视等全量聚合时脚本不适合，改用 pandas：`pd.read_excel(..., engine="openpyxl")` 后 `groupby`。

## .xls 旧格式

脚本遇到 `.xls` 会直接报错。两种处理：

1. 转换（推荐）：`libreoffice --headless --convert-to xlsx legacy.xls --outdir ./converted`（macOS 路径 `/Applications/LibreOffice.app/Contents/MacOS/soffice`）
2. 直接读：`pip install xlrd` 后用 `xlrd.open_workbook`，日期需用 `xlrd.xldate_as_datetime(v, wb.datemode)` 转换。注意 xlrd 2.0+ 只支持 .xls。

扩展名可能骗人：报 `File is not a zip file` 时用 `file 文件名` 确认真实格式（Zip archive = 真 xlsx；Composite Document File = 实为 xls）。

## 常见错误

| 错误                            | 解决                                      |
| ------------------------------- | ----------------------------------------- |
| `工作表 'X' 不存在`             | 先 `info` 看准确的 sheet 名（大小写敏感） |
| `非法列名 'XX'`                 | `--cols` 用字母（A、AA），不是数字        |
| `ModuleNotFoundError: openpyxl` | `pip install openpyxl`                    |
