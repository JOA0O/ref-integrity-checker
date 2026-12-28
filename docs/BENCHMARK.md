# 评测基准报告 (Benchmark Report)

> [English](BENCHMARK.en.md) | **简体中文**

本报告基于公开、完全脱敏且可一键复现的测试基准集 **`RefIntegrity-Public-Bench-26`**，对 **Ref Integrity Checker v1.1.0** 的四库联合核查能力、防误报消歧机制、AI 虚假文献检出率及各阶段吞吐耗时进行端到端实测。

> 所有原始测试数据与实测输出均公开在 [`benchmarks/benchmark_refs.txt`](../benchmarks/benchmark_refs.txt)、[`benchmarks/ground_truth.json`](../benchmarks/ground_truth.json) 与 [`benchmarks/benchmark_results.json`](../benchmarks/benchmark_results.json) 中，可随时本地复现。

---

## 1. 测试套件构成

### 1.1 离线单元测试 (`tests/test_core.py`)
覆盖核心确定性逻辑（0 网络依赖，耗时 `0.007s`，**12/12 全部通过**）：
- Unicode NFKD 变音符号归一化与 DOI 清洗
- PDF 断词噪声下的 `Token F1` vs `char_sim` 二次消歧
- 作者姓氏匹配与年份差计算
- Vancouver / APA / 短标题参考文献解析
- 通用 Open Access 页眉页脚清洗与复合引文括号（如 `[3, 8, 11–15]`）解析
- Retraction Watch `.csv.gz` 加载、DOI 与去符号 `alnum` 索引查询
- 撤稿严重度分级（排除纯 `Correction` / `Erratum` 误报）

### 1.2 端到端四库实测基准集 (`RefIntegrity-Public-Bench-26`)
共 26 条公开已发表/已撤稿/人工构造的参考文献，覆盖 5 大判定级别与多项真实审稿痛点：

| 类别 | 样本数 | 典型测试意图 |
|---|---:|---|
| `VERIFIED`（真实有效） | 10 | 涵盖 Vancouver 与 APA 体例、无 DOI 文献、极短标题（*Deep learning*）、非 PubMed 计算机顶会（CVPR）、以及刻意加入 PDF 换行断词噪声的真实论文（*engineer ing / CRIS PR-Cas9*） |
| `RETRACTED`（已撤稿） | 7 | 6 条科学史教科书级撤稿案（含变音符号作者 `Schön`、无 DOI + 断词噪声 `Potti`）+ 1 条非 PubMed 计算机领域 IEEE 会议撤稿案 |
| `EXPRESSION_OF_CONCERN`（关注声明） | 2 | 2 条公开纯关注声明（未被后续撤稿）的 *Nature* / *Science* 论文 |
| `SUSPICIOUS_FABRICATED`（高危疑似虚假） | 4 | 2 条完全虚构的 LLM 幻觉文献 + 2 条「**借用真实 *Nature*/*Science* 卷期页码但替换标题和作者**」的 AI 拼凑假文献（卷页劫持陷阱） |
| `SUSPICIOUS_MISMATCH`（元数据不符） | 3 | 真实论文但刻意写错全部作者、年份相差 8 年、或标题篡改 + 年份错引 |

---

## 2. 端到端实测总览

- **测试版本**：`v1.1.0`
- **实测时间 (UTC)**：`2026-12-28T06:58:58Z`
- **Retraction Watch 快照规模**：`74,408` 条记录（DOI 索引 `114,203`，标题索引 `71,117`）

### 2.1 总体核心指标

| 评测指标 | 实测结果 |
|---|---|
| **五分类精确准确率 (Exact Accuracy)** | **26 / 26 (100.0%)** |
| **问题文献二分类 Precision / Recall** | **100.0% / 100.0%**（TP=16, FP=0, FN=0, TN=10） |
| **正常文献误报率 (False Positive Rate)** | **0.0%** (0 / 10) |
| **高危风险综合召回率（撤稿 + EoC + 疑似虚假）** | **100.0%** (13 / 13) |
| **AI 卷页劫持假文献 (`vp_conflict`) 抓获率** | **2 / 2 (100.0%)** |

### 2.2 分类型 Precision / Recall / F1

| 风险类别 | 样本数 | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `VERIFIED` | 10 | 10 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `RETRACTED` | 7 | 7 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `EXPRESSION_OF_CONCERN` | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `SUSPICIOUS_FABRICATED` | 4 | 4 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `SUSPICIOUS_MISMATCH` | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 |

---

## 3. 四库联合 vs 单库互补命中分析（9 条撤稿 / 关注声明用例）

下表展示了 9 条撤稿与关注声明案例在四大数据库中的实际命中分布（注：Stage 1 被 PubMed 高置信确认的文献直接跳至 Stage 3，不重复调用 Crossref，因此 Crossref 仅对未在 Stage 1 确认的跨学科文献触发）：

| 编号 | 案例 | 预期类型 | PubMed | Crossref | OpenAlex | Retraction Watch | 四库联合结果 |
|---:|---|---|:---:|:---:|:---:|:---:|:---:|
| #11 | Wakefield 1998 *Lancet*（无 DOI） | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #12 | Mehra / Surgisphere 2020 *Lancet* | `RETRACTED` | ✅ | — | ❌ | ✅ | **RETRACTED** |
| #13 | Obokata 2014 *Nature*（无 DOI） | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #14 | Hwang 2004 *Science*（无 DOI） | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #15 | Schön 2001 *Nature*（变音姓氏） | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #16 | Potti 2006 *Nat Med*（无 DOI + 断词噪声） | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #17 | Wu et al. 2010 *Nature* | `EXPRESSION_OF_CONCERN` | ✅ | — | ❌ | ✅ | **EXPRESSION_OF_CONCERN** |
| #18 | Kolas et al. 2007 *Science* | `EXPRESSION_OF_CONCERN` | ✅ | — | ❌ | ✅ | **EXPRESSION_OF_CONCERN** |
| #26 | Krendzelak 2014 IEEE ICETA（非生物医学） | `RETRACTED` | ❌ | ✅ | ✅ | ✅ | **RETRACTED** |
| **合计** | **单库覆盖率对比** | **9 条** | **8/9** | **1/9**（分流） | **6/9** | **9/9** | **9/9 (100%)** |

**关键结论**：
- **单靠 PubMed** 会漏掉全部非生物医学领域（工程/计算机/社科）撤稿（如 `#26` IEEE 会议撤稿）；
- **单靠 OpenAlex** 的 `is_retracted` 标志无法识别 `Expression of Concern`（`#17`、`#18`），且对部分高关注度撤稿（如 `#12`）存在漏标；
- **四库联合 + 本地 Retraction Watch 三重索引** 实现了 100% 交叉互补，既覆盖全学科，又能同步返回撤稿日期、原因与撤稿声明 DOI。

---

## 4. 关键边界抗干扰实测剖析

| 编号 | 边界场景 | 原始 Token F1 | `char_sim` | 核心生效机制 | 实测结论 |
|---:|---|---:|---:|---|---|
| #04 | 极短标题论文（*Deep learning*，仅 13 字符） | `1.00` | `1.00` | 短标题阈值下探至 6 字符，避免回退整串误报 | `VERIFIED` ✅ |
| #09 | PDF 换行断词真实论文（*engineer ing / CRIS PR-Cas9*） | `0.53` | `0.93` | `char_sim` 二次消歧成功挽救低 Token F1 | `VERIFIED` ✅ |
| #15 | 西文变音符号姓氏（`Schön`） | `1.00` | `1.00` | NFKD 变音归一化使 `author_ok=True` | `RETRACTED` ✅ |
| #16 | 无 DOI + PDF 断词撤稿论文 | `0.50` | `1.00` | `char_sim` + Retraction Watch `alnum` 去符号索引命中 | `RETRACTED` ✅ |
| #21 / #22 | AI 借用真实 *Nature*/*Science* 卷期页码造假 | `0.46` / `0.67` | `0.43` / `0.56` | PubMed 无作者二轮检索抓获 `vp_conflict`，防止关键词偶合降级 | `SUSPICIOUS_FABRICATED` ✅ |
| #23 | 真实标题与年份，但作者全部错引 | `1.00` | `1.00` | `author_ok=False` 精准拦截作者错引 | `SUSPICIOUS_MISMATCH` ✅ |

---

## 5. 各阶段实测耗时剖析

| 阶段 | 实测耗时 | 说明 |
|---|---:|---|
| Retraction Watch 本地加载与三重索引构建 | `1.74 s` | 一次性加载 `74,408` 条记录（114,203 DOI 索引 + 71,117 标题索引） |
| Stage 1 · PubMed 批量 `ecitmatch` + `efetch` | `5.06 s` | 26 条仅需 2 次 HTTP 批量请求，直接确认 17 条（65.4%） |
| Stage 2 · Crossref 并发核验（9 条转入） | `39.06 s` | 含 4 条不存在的虚假文献与 1 条深度错引，网络 I/O 占主导 |
| Stage 3 · OpenAlex 批量 DOI 扫描 + 5 条深度复核 | `26.94 s` | 23 个唯一 DOI 单批扫完，主要耗时在 5 条未确认文献的双库深度检索 |
| Stage 4 · Retraction Watch 交叉核验与终判 | `< 0.01 s` | 全内存哈希查询，毫秒级完成 |
| **端到端总耗时（不含首次加载 RW）** | **`71.1 s`** | **平均 `2.73 s / 条`**（注：常规真实论文中虚假文献极少，大部分条目在 Stage 1 即确认，实测百条文献通常仅需 20–40 秒） |

---

## 6. 复现方式与已知边界

### 一键复现
```bash
# 1. 运行离线单元测试（12 项）
python -m unittest discover -s tests -v

# 2. 运行公开 26 条四库端到端基准测试（需联网；如需代理可加 --proxy http://127.0.0.1:7890）
python benchmarks/run_benchmark.py
```

### 已知测试边界
1. 本基准集聚焦于英文学术期刊与国际会议文献；纯中文期刊、未分配 DOI 的图书章节、技术标准与网页 URL 超出上述四大英文数据库覆盖范围。
2. 网络耗时受用户当前网络环境、代理延迟以及是否通过 `REFCHECK_MAILTO` 进入 Crossref / OpenAlex 礼貌池影响。
