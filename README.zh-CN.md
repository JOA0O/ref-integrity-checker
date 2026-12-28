<p align="center">
  <img src="assets/app-icon.png" width="96" height="96" alt="Ref Integrity Checker 应用图标" />
</p>

<h1 align="center">Ref Integrity Checker · 参考文献撤稿与真实性四库核查工具</h1>

<p align="center">
  <strong>整合 PubMed · Crossref · OpenAlex · Retraction Watch 的学术文献自动化核查工作台</strong><br/>
  <sub>Four-Database Academic Reference Integrity &amp; Retraction Checker · GUI · CLI · Windows EXE</sub>
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;|&nbsp; <strong>简体中文</strong>
</p>

<p align="center">
  <a href="https://github.com/JOA0O/ref-integrity-checker/releases"><img src="https://img.shields.io/badge/release-v2.0.2-0F2942?style=flat-square" alt="Release v2.0.2" /></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+" />
  <a href="docs/BENCHMARK.md"><img src="https://img.shields.io/badge/Bench--26_Accuracy-100%25_(26%2F26)-2E7D32?style=flat-square" alt="Benchmark 100%" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MITNC--1.1-475569?style=flat-square" alt="License: MITNC-1.1" /></a>
</p>

---

面向学术期刊编辑、审稿人与科研作者的自动化参考文献完整性核查工具。联合检索 **PubMed · Crossref · OpenAlex · Retraction Watch** 四大权威数据库，一次性筛查稿件中的 **已撤稿文献**、**关注声明 (Expression of Concern)**、**AI 编造/拼凑虚假文献** 以及 **作者/年份严重错引**，自动回扫正文引用上下文并交付彩色 Excel 明细表与结构化 Word 审阅报告。

---

## Windows 11 Fluent 桌面界面预览

![Ref Integrity Checker Win11 Fluent UI](.stitch/designs/batch-check.png)

> **v2.0.0 全新现代桌面端（`desktop_app.py` + React/TypeScript/Vite + pywebview）**：无边框 Windows 11 Fluent 美学，半透明 Mica 左侧导航、拖放导入 **PDF / DOCX / BibTeX / RIS / TXT**、DOI 快速核查、4 张语义 KPI 卡片、高密度可排序数据表、右侧固定 **证据审查抽屉**（原稿 vs 权威数据库逐项对照 + 撤稿/卷页冲突实证 + 正文引文上下文）、实时日志终端、明暗主题与中英一键切换——**100% 完整保留全部原有四库核查、断点续传、Excel/Word/JSON 导出及 `--cli` 命令行能力**。完整设计规范见 [DESIGN.md](DESIGN.md)。

---

## 系统架构

![Ref Integrity Checker Architecture](docs/architecture.svg)

<details>
<summary>查看 GitHub 原生 Mermaid 四库核查流水线图</summary>

```mermaid
flowchart LR
    A["多格式输入<br/>PDF(单/双栏) · DOCX · TXT/MD"] --> B["版式还原与字段解析<br/>extractor.py"]
    B --> C["Stage 1: PubMed<br/>双轮 ecitmatch + efetch<br/>抓卷页劫持假文献"]
    C -->|"高置信确认"| E["Stage 3: OpenAlex<br/>40 DOI/批 扫 is_retracted<br/>+ 未解条目双库深度复核"]
    C -->|"未命中/非生医/冲突"| D["Stage 2: Crossref<br/>DOI 直查 + bibliographic<br/>并发线程池 + 断点缓存"]
    D --> E
    E --> F["Stage 4: Retraction Watch<br/>7.4 万条三重内存索引<br/>DOI · NormTitle · Alnum"]
    F --> G["五级风险判定 + 正文引文回扫"]
    G --> H["4-Sheet Excel · Word 报告 · JSON · GUI"]
```

</details>

> 深入阅读五级判定决策树与防误报算法原理，请参阅 **[技术架构文档 (docs/ARCHITECTURE.md)](docs/ARCHITECTURE.md)**（[English](docs/ARCHITECTURE.en.md)）。

---

## 核心特性

1. **四库互补，覆盖全学科无盲区**

   | 数据库 | 查询机制 | 核心作用 |
   |---|---|---|
   | **PubMed** (NCBI E-utilities) | 双轮 `ecitmatch`（含作者 + 无作者）+ `efetch` XML | 极速定位生物医学文献；解析官方 `Retracted Publication` / `Expression of Concern` 标签；**无作者二轮检索专抓「借用真文章卷期页码」的 AI 拼凑假文献** |
   | **Crossref** (REST API) | DOI 直查 + `query.bibliographic` + 深度 `query.title` | 覆盖理工、计算机、社科与国际会议全学科 DOI 文献；提取 `update-to`、`relation` 与标题前缀撤稿信号 |
   | **OpenAlex** (REST API) | 批量 DOI 过滤（40 DOI/批）+ 标题检索兜底 | 极速扫描全量 DOI 的 `is_retracted` 布尔标志，并对 PubMed/Crossref 漏检条目兜底复核 |
   | **Retraction Watch** (Crossref CC0 CSV) | 本地三重内存索引（`DOI` + `NormTitle` + `Alnum`） | 7.4 万+ 条撤稿全库本地毫秒级比对，提供撤稿日期、性质、原因与撤稿声明 DOI；即使无 DOI 或 PDF 断词也能精准命中 |

2. **真实审稿防误报 / 防漏报设计**
   - **双栏/单栏 PDF 智能还原**：自动识别页面栏数，过滤页眉页脚、边栏行号、Author Query Form 与通用 Open Access 版权声明，自动检测参考文献缺号。
   - **`char_sim` 二次消歧 + NFKD 变音归一化**：免疫 PDF 换行断词空格（如 `CRIS PR-Cas9`）及欧洲姓氏重音符（如 `Schön`）导致的误报；兼容极短标题经典文献（如 *Deep learning*）。
   - **纯勘误隔离**：自动区分真正撤稿/关注声明与常规 `Correction` / `Corrigendum` / `Erratum`，杜绝勘误误报。
   - **正文引文上下文自动回扫**：对每一条标红/标黄的问题文献，自动回扫原稿正文，定位页码与 `[12]` / `[10-14]` / `[11, 13]` 引用原句。

3. **五级清晰风险判定与多模态交付**
   - 五级判定：`RETRACTED`（已撤稿） · `EXPRESSION_OF_CONCERN`（关注声明） · `SUSPICIOUS_FABRICATED`（高危疑似虚假） · `SUSPICIOUS_MISMATCH`（元数据不符/错引） · `VERIFIED`（真实有效）
   - 自动输出：**4-Sheet 彩色 Excel 明细表 (`.xlsx`)** + **中文结构化 Word 审阅报告 (`.docx`)** + **全字段 JSON (`.json`)**
   - 同时提供 **桌面图形界面 GUI**、**Windows 免安装单文件 EXE** 与 **自动化命令行 CLI**（支持 `--resume` 断点续传）

---

## 评测基准实测 (Benchmark)

我们在完全公开、可一键复现的 26 条基准集 **`RefIntegrity-Public-Bench-26`**（覆盖 5 类判定、Vancouver/APA 格式、短标题、PDF 断词噪声、非 PubMed IEEE 撤稿、纯 EoC、AI 卷页劫持假文献及作者/年份错引）上完成了端到端实测：

| 指标 | 实测表现 |
|---|---|
| **离线核心单元测试** (`tests/test_core.py`) | **12 / 12 通过** (`0.007 s`) |
| **五分类精确准确率 (Exact Accuracy)** | **26 / 26 (100.0%)** |
| **问题文献检出 Precision / Recall / 误报率 (FPR)** | **100.0% / 100.0% / 0.0%** |
| **高危风险综合召回率（撤稿 + EoC + 疑似虚假）** | **100.0%** (13 / 13) |
| **AI 卷页劫持假文献 (`vp_conflict`) 抓获率** | **2 / 2 (100.0%)** |
| **撤稿 / EoC 四库互补覆盖率** | PubMed `8/9` · OpenAlex `6/9` · Crossref 分流补全 `1/9` · Retraction Watch `9/9` → **四库联合 `9/9 (100%)`** |

> 查看完整混淆矩阵、四库逐条命中对比、耗时剖析与复现命令，请参阅 **[评测基准报告 (docs/BENCHMARK.md)](docs/BENCHMARK.md)**（[English](docs/BENCHMARK.en.md)）。

---

## 快速开始

### 方式一：Windows 独立 EXE（免装 Python，推荐）
1. 前往 **[GitHub Releases](https://github.com/JOA0O/ref-integrity-checker/releases)** 下载 `RefIntegrityChecker-v2.0.2-win64.exe`（内置全新 Win11 Fluent 桌面界面与离线 Retraction Watch 撤稿库）。
2. 双击启动现代图形界面，支持拖拽 PDF / DOCX / BibTeX / RIS / TXT 文件或文件夹直接核查，亦兼容 `--cli` 自动化模式。

### 方式二：Python 源码运行（Windows / macOS / Linux）
```bash
git clone https://github.com/JOA0O/ref-integrity-checker.git
cd ref-integrity-checker
pip install -r requirements.txt

# 构建 React 前端（首次）并启动全新 Win11 Fluent 桌面端
cd frontend && npm install && npm run build && cd ..
python desktop_app.py

# 或启动经典轻量 Tkinter 界面（无需 Node.js）
python gui_app.py

# 命令行核查单篇论文（支持 PDF / DOCX / BibTeX / RIS / TXT / MD）
python check_refs.py "path/to/paper.pdf"

# 批量核查整个文件夹（开启断点续传）
python check_refs.py "path/to/manuscripts" -o "./audit_out" --resume

# 如需通过代理联网（默认跟随系统网络设置）
python check_refs.py "paper.pdf" --proxy http://127.0.0.1:7890

# 强制更新最新 Retraction Watch 撤稿库
python check_refs.py "paper.pdf" --update-rw
```

> 完整参数说明、环境变量 `REFCHECK_MAILTO` 礼貌池配置、输出表格解读与自行打包 EXE 教程，请参阅 **[详细使用指南 (docs/USAGE.md)](docs/USAGE.md)**（[English](docs/USAGE.en.md)）。

---

## 项目结构

```text
ref-integrity-checker/
├── README.md / README.zh-CN.md   # 中英双语主页说明
├── check_refs.py                 # CLI 命令行入口
├── gui_app.py                    # Tkinter 桌面图形界面入口（支持拖拽与 --cli）
├── RefIntegrityChecker.spec      # PyInstaller 单文件 EXE 打包配置
├── build_exe.bat / run_check.bat # Windows 一键打包与拖拽快速核查脚本
├── requirements.txt              # Python 依赖清单（仅 3 个包）
├── refcheck/                     # 核心核查引擎包
│   ├── __init__.py               # 版本定义 (v1.1.0)
│   ├── extractor.py              # PDF(单/双栏)/DOCX/TXT 解析与正文引文回扫
│   ├── db_pubmed.py              # PubMed 双轮 ecitmatch + efetch XML
│   ├── db_crossref.py            # Crossref DOI / bibliographic / title 检索
│   ├── db_openalex.py            # OpenAlex 批量 DOI 扫描 + 标题检索兜底
│   ├── db_retraction_watch.py    # Retraction Watch CSV/GZ 自动更新与三重索引
│   ├── pipeline.py               # 四库联合流水线编排与五级风险判定
│   ├── reporter.py               # 4-Sheet 彩色 Excel 与结构化 Word 报告生成
│   └── utils.py                  # NFKD 归一化、相似度计算、线程安全 HttpClient
├── tests/test_core.py            # 12 项离线单元测试
├── benchmarks/                   # 26 条公开基准测试集、评测脚本与实测 JSON 结果
└── docs/                         # 中英双语架构图、架构文档、Benchmark 报告与使用指南
```

---

## 数据来源与致谢

本工具检索的四大开放学术数据源均归属其各自官方机构：
- **NCBI PubMed** — [E-utilities API](https://www.ncbi.nlm.nih.gov/books/NBK25501/)
- **Crossref** — [REST API](https://api.crossref.org/)
- **OpenAlex** — [OpenAlex API](https://docs.openalex.org/)
- **Retraction Watch Database** — 由 [Crossref](https://www.crossref.org/) 与 [The Center for Scientific Integrity (Retraction Watch)](https://retractionwatch.com/) 基于 **CC0 1.0 Public Domain** 开放维护（[`crossref/retraction-watch-data`](https://gitlab.com/crossref/retraction-watch-data)）

> **免责声明**：自动化核查结果仅供审稿与自查辅助参考，最终学术判定（特别是冷门书籍、网页链接或非英文文献）仍应结合原文与官方撤稿声明进行人工复核。

## 许可协议

本项目采用 **[MIT + No Capture License (MITNC-1.1)](LICENSE)** 协议发布（Copyright © 2026 JOA0O）。
