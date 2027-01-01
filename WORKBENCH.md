# 学术诚信核查工作台 · 本地版

一次选择一份 DOCX 或 PDF，依次核查参考文献、数字和图像。输出的是人工复核线索，不给稿件打“造假概率”分。

## Windows 快速开始

1. 使用包含 Tk 的 Python 3.11 或 3.12。整包用户先解压，可直接打开 sample 中的综合核查表查看合成样例。使用 Git 仓库时，请将 ref-integrity-checker、num-integrity-checker、fig-clone-checker 三个源码目录并排放在同一父目录中，目录名不要带 -main。
2. 进入 ref-integrity-checker，双击 setup-workbench.cmd。它在本目录建立 .venv 并通过 pip 安装依赖，只有安装依赖需要网络。离线机器可提前准备相同环境。
3. 双击 start-workbench.cmd，选择一份稿件。输出位置留空时在稿件旁新建独立 audit_ 目录。请使用受控的本地目录，避免云同步目录。
4. 在“核查概览”查看每项覆盖情况。进入“复核清单”，按优先级检查位置、依据、建议和证据图。在绿色列选择处理状态、填写复核人和理由，保存 Excel。误报只在表中记录，不自动调整引擎。每次重跑都会新建目录，旧表保留。
5. 结果含可能敏感的本地路径、文献原文、数据片段和图像。保留整个目录以维持相对证据链接，不要直接对外发送。

## 核查边界

- 文献默认检测重复 DOI、重复编号及缺号。自动编号、跨栏、无明确参考文献标题或扫描件都可能导致提取偏差。请对照 references.json 及原稿核实。不会自动访问外部文献服务。
- 本地 RW 可指定 Retraction Watch 的 CSV 或 CSV.GZ（未附带）。只对照原文 DOI，不比较标题。公告 DOI 不当作原文，Correction 单独列示。数据库时效以所选文件为准。
- 四库 JSON 可选用原 Ref 工具已生成的单稿 ref_audit_result.json。要求文献编号、原文和顺序全部相同。只复用既有结果，不会更新数据库。文献表一致不保证正文版本一致。若两种来源都启用，相关记录可能分别列出。
- 数字分析保留原工具的统计结果，检查小样本、测量精度、组间独立性与舍入。图像分析使用原工具默认阈值和豁免项，复核放大图、共享对照及多通道实验。单稿模式不做跨稿比对。
- 优先级 1 为撤稿、关注声明、高数字异常或高图像相似；2 为其余待查线索；3 为舍入提示。顺序不表示证据已确证。零线索不等于通过，覆盖不足或失败需另行复核。
- 数字和图像子进程各限时 60 分钟。一项失败时其他项继续，查看对应子目录 run.log。review.json 保存初筛快照，不随 Excel 复核意见变化。

## 命令行

在 ref-integrity-checker 下使用已装依赖的 Python：

    python workbench.py "paper.docx" -o "local-audits"
    python workbench.py "paper.pdf" --rw "retraction_watch.csv" --references "ref_audit_result.json"
    python -m unittest discover -s tests -p test_workbench.py

无参数打开图形界面。退出码 2 表示有项目失败，仍请查看已生成的报告。样例中的论文、文献和图像为人工合成，仅用于流程验证。
