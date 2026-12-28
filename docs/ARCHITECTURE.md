# 技术架构与核心算法说明 (Architecture)

> [English](ARCHITECTURE.en.md) | **简体中文**

![Ref Integrity Checker Architecture](./architecture.svg)

## 1. 模块分层与职责

| 模块路径 | 核心职责 |
|---|---|
| [check_refs.py](../check_refs.py) | 命令行入口（CLI）：参数解析、批量文件采集、缓存管理与多格式交付物生成 |
| [gui_app.py](../gui_app.py) | 桌面图形界面入口（Tkinter）：支持双击打开、拖拽文档/文件夹、实时 KPI 卡片与线程安全日志流，兼容 `--cli` 模式 |
| [refcheck/extractor.py](../refcheck/extractor.py) | 多格式文档提取器：PDF 单/双栏阅读序还原、页眉页脚与 Author Query 过滤、多引用体例字段切分、正文引文上下文回扫 |
| [refcheck/db_pubmed.py](../refcheck/db_pubmed.py) | **数据库 1 — PubMed**：双轮 `ecitmatch` 批量检索（含作者 + 无作者）+ `efetch` XML 批量元数据与官方撤稿标签解析 |
| [refcheck/db_crossref.py](../refcheck/db_crossref.py) | **数据库 2 — Crossref**：DOI 直查 `/works/{doi}`、`query.bibliographic` 综合查询、深度 `query.title` 复核及 `update-to`/`relation` 撤稿信号提取 |
| [refcheck/db_openalex.py](../refcheck/db_openalex.py) | **数据库 3 — OpenAlex**：40 DOI/批 极速扫描 `is_retracted` 布尔标志，以及对未确认文献执行全文标题检索兜底 |
| [refcheck/db_retraction_watch.py](../refcheck/db_retraction_watch.py) | **数据库 4 — Retraction Watch**：自动管理 Crossref 官方 CC0 CSV（支持 `.csv` 与内置 `.csv.gz`），构建 DOI / 规范标题 / 去符号 Alnum 三重内存索引 |
| [refcheck/pipeline.py](../refcheck/pipeline.py) | 四阶段联合核查编排引擎：并发调度、断点续传缓存、候选排序、多维相似度消歧与五级风险判定 |
| [refcheck/reporter.py](../refcheck/reporter.py) | 交付物渲染引擎：生成 4-Sheet 彩色 Excel 明细表（`.xlsx`）与结构化中文 Word 审阅报告（`.docx`） |
| [refcheck/utils.py](../refcheck/utils.py) | 基础设施：Unicode NFKD 变音符号归一化、DOI 清洗、Token F1 与字符相似度 `char_sim`、作者/年份比对、线程安全 `HttpClient` |

---

## 2. 四阶段递进核查流水线

```mermaid
flowchart TB
    Input["输入文档<br/>PDF（单/双栏）· DOCX · TXT/MD"] --> Ext["提取与结构化层<br/>extractor.py<br/>切分：作者 / 标题 / 期刊 / 年份 / 卷期页 / DOI"]

    Ext --> S1["Stage 1: PubMed 批量极速检索<br/>Pass 1: 含第一作者 ecitmatch<br/>Pass 2: 无作者 ecitmatch（抓卷页冲突）<br/>efetch XML 解析官方撤稿标签"]

    S1 -->|"高置信匹配<br/>(sim≥0.78 & 作者/年份一致)"| S3
    S1 -->|"未命中 / 非生物医学 / 存在卷页冲突"| S2["Stage 2: Crossref 并发核验<br/>1. 优先 DOI 直查 /works/{doi}<br/>2. 无 DOI 走 query.bibliographic<br/>支持 --resume JSON 缓存"]

    S2 --> S3["Stage 3: OpenAlex 批量扫描 + 深度复核<br/>1. 汇总全部 DOI，40/批 扫描 is_retracted<br/>2. 未确认条目并行走 Crossref query.title + OpenAlex search"]

    S3 --> S4["Stage 4: Retraction Watch 三重索引终判<br/>本地内存匹配：DOI · NormTitle · Alnum(抗断词)<br/>剔除纯 Correction/Erratum 干扰<br/>综合四库证据生成五级判定"]

    S4 -->|"非 VERIFIED 风险条目"| Ctx["正文引文上下文回扫<br/>定位页码 + [12]/[10-14] 引用原句"]
    S4 --> Out["多模态标准交付物<br/>4-Sheet Excel · Word 报告 · JSON · GUI 看板"]
    Ctx --> Out
```

---

## 3. 五级风险判定决策树

```mermaid
flowchart TD
    Start["汇总四库候选记录与撤稿信号<br/>选取综合得分最高候选 best"] --> RCheck{"是否命中撤稿信号？<br/>(PubMed / Crossref / OpenAlex / RW<br/>已排除纯 Correction/Erratum)"}

    RCheck -->|"任一库命中 Retract / Withdraw"| V1["RETRACTED<br/>已撤稿（红标·高危）"]
    RCheck -->|"命中 Expression of Concern"| V2["EXPRESSION_OF_CONCERN<br/>关注声明（橙标·中危）"]
    RCheck -->|"无撤稿/关注信号"| SimCheck{"最高相似度<br/>best_sim = max(Token F1, char_sim)"}

    SimCheck -->|"best_sim ≥ 0.80 且作者未冲突且 |Δyear| ≤ 2<br/>或 char_sim ≥ 0.90 且无作者字段且 |Δyear| ≤ 2"| V5["VERIFIED<br/>真实有效（绿标）"]
    SimCheck -->|"0.65 ≤ best_sim < 0.80<br/>或 best_sim ≥ 0.80 但作者不符 / |Δyear| ≥ 3"| V4["SUSPICIOUS_MISMATCH<br/>疑似元数据不符/错引（黄标·中危）"]
    SimCheck -->|"best_sim < 0.65 或四库无记录"| V3["SUSPICIOUS_FABRICATED<br/>高危疑似虚假文献（深红标·高危）<br/>若存在 PubMed 卷页冲突则附实证"]
```

---

## 4. 核心防误报与防漏报机制

### 4.1 双栏 / 单栏 PDF 智能版式解析
- **行级版式判定**（`_detect_is_two_column`）：统计正文区域内严格位于左栏、右栏和跨栏行的比例，自动判断页面是双栏还是单栏，并按「左栏自上而下 → 右栏自上而下」还原真实阅读序。
- **噪声剥离**：自动剔除页眉/页脚区域、竖排侧边文本、边栏审稿行号、Author Query Form 审校问答页以及通用 Open Access 版权声明块，同时避免误删参考文献正文内折行的 DOI。
- **缺号预警**：解析完成后自动对比 `1..N` 编号连续性，报告提取过程中遗漏的文献编号（`missing_nums`）。

### 4.2 PubMed 无作者二轮检索：专抓 AI 拼凑假文献（Volume/Page Hijacking）
大语言模型（LLM）幻觉生成的虚假参考文献常呈现出「**真实期刊 + 真实年份 + 真实卷期页码，但作者和标题完全虚构**」的欺骗性特征。
- **Pass 1（带作者 `ecitmatch`）**：因为作者是虚构的，第一轮检索必然返回未命中。
- **Pass 2（去作者 `ecitmatch`）**：对第一轮未命中但具备完整 `Journal + Year + Volume + FirstPage` 的条目，去掉作者字段重新向 PubMed 查询。
- 如果 PubMed 返回了该卷期页码对应的**真实文章**，而该真实文章的标题与原稿引用标题相似度 `< 0.45`，系统立即生成确凿的 `vp_conflict`（卷期页码被他文占用）证据，直接指认该文献为 AI 拼凑假文献或严重错引。

### 4.3 `char_sim` 二次消歧与 Unicode NFKD 变音符号归一化
- **抗 PDF 断词误报**：PDF 双栏排版中常见连字符断开或异常空格（如 `genome engineer ing with CRIS PR-Cas9`），会导致传统的词级 `Token F1` 大幅跌落。工具引入基于纯字母数字串（`alnum_only`）的字符级相似度 `char_sim` 与子串包含检测（`title_contained_in_raw`），用 `max(f1, char_sim)` 作为综合匹配度，在几乎不增加漏报的前提下彻底消除断词误报。
- **西文变音符号归一化**：`norm_text()` 与 `alnum_only()` 均先执行 `unicodedata.normalize("NFKD")` 剥离组合重音符（如 `Schön` → `schon`、`Müller` → `muller`），避免欧洲/拉美姓氏因带重音符号而被误判为作者不符。
- **作者切分兜底**：当仅凭结构化切分的 `authors` 字段比对失败时，会用整条原始参考文献文本 `raw` 进行二次作者姓氏复核，防止特殊引用格式切分偏位导致的误判。

### 4.4 Retraction Watch 本地三重索引与纯勘误过滤
- 从 Crossref 官方 GitLab 拉取的 CC0 全量撤稿库（7 万+ 条记录）在启动时 1–2 秒内构建三重内存字典：
  1. `by_doi`（同时索引原文 DOI 与撤稿声明 DOI）
  2. `by_norm_title`（规范化标题精确匹配）
  3. `by_alnum_title`（去除所有标点与空格的纯字母数字串，免疫 PDF 断词与无 DOI 引用）
- `_classify_retraction_severity()` 严格区分真正的撤稿（`Retraction` / `Withdrawal`）、关注声明（`Expression of Concern`）与常规勘误（`Correction` / `Corrigendum` / `Erratum`），防止将普通勘误误报为撤稿。
