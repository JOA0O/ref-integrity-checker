# 使用指南 (Usage Guide)

> [English](USAGE.en.md) | **简体中文**

本文档覆盖 **Windows 独立 EXE 图形界面**、**Python 源码命令行 (CLI)**、**输出报告解读**、**网络与礼貌池配置** 以及 **自行打包 EXE** 的完整流程。

---

## 1. 方式一：Windows 独立 EXE（免安装 Python，开箱即用）

前往本仓库的 [GitHub Releases](https://github.com/JOA0O/ref-integrity-checker/releases) 页面下载 `RefIntegrityChecker-v1.1.0-win64.exe`。

### 两种启动方式
1. **双击启动图形界面**：
   - 点击「选文件」选择单篇论文（`.pdf` / `.docx` / `.txt` / `.md`），或点击「选文件夹」批量核查整个目录下的多篇论文。
   - 勾选所需选项（递归扫描子文件夹 / 断点续传缓存 / 跳过正文引文回扫）。
   - 如需通过本地代理访问外网，可在代理框填入如 `http://127.0.0.1:7890`；国内直连可访问时留空即可。
   - 点击 **「▶ 开始四库联合核查」**，下方实时显示核查日志与六项 KPI 计数卡片。
   - 核查完成后，点击底部按钮直接打开 **结果文件夹 / Excel 明细表 / Word 审阅报告**。
2. **直接拖拽文档到 EXE 图标**：
   - 将 PDF/Word/TXT 文件或整个文件夹拖放到 EXE 图标上，界面会自动填入待核查路径。
3. **在命令行以 CLI 模式调用 EXE**：
   ```powershell
   .\RefIntegrityChecker-v1.1.0-win64.exe --cli "paper.pdf" -o ".\audit_out"
   ```

### 在线更新 Retraction Watch 撤稿库
- Release 版 EXE 已内置压缩版 Retraction Watch 撤稿库（CC0 公共领域数据），首次打开即可离线查撤稿。
- 随时点击界面上的 **「↻ 在线更新撤稿库」**，程序会从 Crossref 官方 GitLab 拉取最新全量 CSV 并保存至 EXE 同级 `data/retraction_watch.csv`，后续核查将自动优先加载新版数据。

---

## 2. 方式二：Python 源码运行（Windows / macOS / Linux）

### 环境准备
需要 **Python 3.10+**，安装 3 个轻量依赖：

```bash
git clone https://github.com/JOA0O/ref-integrity-checker.git
cd ref-integrity-checker
pip install -r requirements.txt
```

### 启动图形界面
```bash
python gui_app.py
```

### 命令行运行（CLI）
```bash
# 核查单篇 PDF / DOCX / TXT 论文
python check_refs.py "path/to/paper.pdf"

# 批量核查整个文件夹，指定输出目录并开启断点续传
python check_refs.py "path/to/manuscripts" -o "./audit_out" --resume

# 递归扫描所有子文件夹
python check_refs.py "path/to/manuscripts" -r -o "./audit_out"

# 指定代理服务器
python check_refs.py "paper.pdf" --proxy http://127.0.0.1:7890

# 强制直连（忽略系统代理环境变量）
python check_refs.py "paper.pdf" --no-proxy

# 强制从 Crossref GitLab 下载最新版 Retraction Watch 数据库
python check_refs.py "paper.pdf" --update-rw

# 仅核查纯参考文献清单，跳过正文引文上下文回扫
python check_refs.py "refs.txt" --skip-context
```

### Windows 快捷拖拽脚本
源码根目录下提供 `run_check.bat`，直接将文件或文件夹拖拽到 `run_check.bat` 图标上即可启动 CLI 核查。

### CLI 参数一览

| 参数 | 默认值 | 说明 |
|---|---|---|
| `input` | （必填） | 待核查的单个文件（`.pdf`/`.docx`/`.txt`/`.md`）或目录 |
| `-o, --output` | 同级目录 `ref_audit_<时间>` | 结果输出目录 |
| `-r, --recursive` | `False` | 当输入为目录时，递归扫描子目录 |
| `--proxy` | 空（跟随系统网络） | 指定 HTTP/HTTPS 代理，如 `http://127.0.0.1:7890` |
| `--no-proxy` | `False` | 强制直连，忽略系统代理环境变量 |
| `--mailto` | 读取 `REFCHECK_MAILTO` | 可选：提供联系邮箱以进入 Crossref / OpenAlex Polite Pool（礼貌池，限流更宽松） |
| `--workers` | `8` | Crossref / OpenAlex 并发查询线程数 |
| `--rw-csv` | 自动查找/下载 | 手动指定本地 `retraction_watch.csv` 或 `.csv.gz` 路径 |
| `--update-rw` | `False` | 强制从 Crossref GitLab 更新最新撤稿库 |
| `--resume` | `False` | 启用输出目录内 `_cache/` 断点续传，适合大批量（数百篇）核查 |
| `--skip-context` | `False` | 跳过正文引文上下文回扫 |

---

## 3. 礼貌池邮箱配置（推荐大批量核查时设置）

Crossref 与 OpenAlex 均提供免费的 **Polite Pool（礼貌池）**：请求中携带联系邮箱可获得更稳定的响应速率。本工具不硬编码任何邮箱，你可通过环境变量或 CLI 参数自行配置：

```powershell
# PowerShell（当前会话生效）
$env:REFCHECK_MAILTO = "your_email@example.org"
python check_refs.py "paper.pdf"
```

```bash
# macOS / Linux
export REFCHECK_MAILTO="your_email@example.org"
python check_refs.py "paper.pdf"
```

---

## 4. 输出交付物解读

每次核查会在输出目录生成 3 份完整交付文件：

1. **`参考文献撤稿与真实性核查明细表.xlsx`（4-Sheet 彩色工作簿）**
   - **Sheet 1 `核查总览`**：整体核查时间、文档数、文献总数、五级状态分布及逐篇文档汇总（含缺号提醒）。
   - **Sheet 2 `撤稿与关注声明`**：全部 `RETRACTED` 与 `EXPRESSION_OF_CONCERN` 条目，含命中数据库、撤稿日期、撤稿性质、Retraction Watch 原因、原论文 DOI、撤稿声明 DOI、PMID 及正文引用原句。
   - **Sheet 3 `疑似虚假与冲突`**：全部 `SUSPICIOUS_FABRICATED` 与 `SUSPICIOUS_MISMATCH` 条目，含风险诊断说明、Token F1、字符相似度、作者/年份比对、PubMed 卷页冲突实证及正文引用原句。
   - **Sheet 4 `全量参考文献明细`**：所有文献的逐条完整核验记录，便于审校归档与二次筛选。
2. **`参考文献撤稿与真实性核查报告.docx`（结构化中文 Word 报告）**
   - 自动排版的一页式总览表 + 撤稿/关注声明逐条清单 + 疑似虚假与冲突逐条清单（附正文引用上下文），可直接用于退修函附件或审稿归档。
3. **`ref_audit_result.json`**
   - 完整机器可读的结构化 JSON，方便接入期刊投审稿系统或二次分析脚本。

---

## 5. 从源码自行打包 Windows 单文件 EXE

如需自行修改代码后重新打包 Windows 单文件可执行程序：

```bash
pip install -r requirements.txt pyinstaller
```

若希望 EXE 内置离线 Retraction Watch 撤稿库，请先运行一次核查（或下载 `data/retraction_watch.csv`），并将其 gzip 压缩为 `data/retraction_watch.csv.gz`：

```python
import gzip, shutil
with open("data/retraction_watch.csv", "rb") as f_in, gzip.open("data/retraction_watch.csv.gz", "wb") as f_out:
    shutil.copyfileobj(f_in, f_out)
```

随后双击 `build_exe.bat` 或执行：

```bash
python -m PyInstaller --noconfirm --clean --workpath build --distpath dist RefIntegrityChecker.spec
```

打包结果将输出到 `dist/RefIntegrityChecker-v1.1.0-win64.exe`。

---

## 6. 常见问题排查 (FAQ)

- **Q1：为什么扫描版 PDF 提取不到参考文献？**
  本工具基于 PyMuPDF 直接读取 PDF 文本层。如果是纯图片扫描版 PDF，请先使用 OCR 工具生成带文本层的双层 PDF，或复制参考文献列表为 `.txt` 后核查。
- **Q2：部分国内网络直连 Crossref / GitLab 较慢或超时怎么办？**
  在 GUI 代理框或 CLI `--proxy` 参数中填入本地代理地址（如 `http://127.0.0.1:7890`），并开启 `--resume` 断点续传缓存。
- **Q3：为什么某些冷门书籍章节、网页链接或中文期刊文献会被标为 `SUSPICIOUS_FABRICATED`？**
  四大国际学术数据库主要覆盖具备 DOI 或被 PubMed/Crossref/OpenAlex 索引的英文期刊、会议与预印本。网页 URL、未分配 DOI 的书籍章节、标准规范或纯中文期刊可能无法在四库命中，属于工具已知边界，需人工快速确认。
- **Q4：如何处理标注为 `SUSPICIOUS_MISMATCH` 的文献？**
  通常意味着论文真实存在，但作者姓氏拼写错误、年份误写（差 ≥ 3 年）或标题与目标论文存在偏差；可在 Excel 表中直接对照「原文参考文献」与「数据库最接近匹配」快速修正。
