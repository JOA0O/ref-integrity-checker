"""Generate Excel (.xlsx) and Word (.docx) audit deliverables."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
from typing import Any

ILLEGAL_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _clean_cell(val: Any) -> Any:
    if isinstance(val, str):
        return ILLEGAL_XML_RE.sub("", val)
    return val


def _append_safe(ws: Any, values: list[Any]) -> None:
    ws.append([_clean_cell(v) for v in values])

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

STATUS_STYLE = {
    "RETRACTED": ("FFC7CE", "9C0006"),              # Red fill, dark red text
    "EXPRESSION_OF_CONCERN": ("FFE699", "806000"),  # Amber fill, dark amber text
    "SUSPICIOUS_FABRICATED": ("F4CCCC", "990000"),  # Deep pink/red fill
    "SUSPICIOUS_MISMATCH": ("FFF2CC", "7F6000"),    # Light yellow fill
    "VERIFIED": ("E2EFDA", "375623"),               # Soft green fill
}

HEADER_FILL = PatternFill("solid", fgColor="1F4E3D")  # Deep forest green
HEADER_FONT = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Microsoft YaHei", size=9.5, color="1F1F1F")
BOLD_FONT = Font(name="Microsoft YaHei", size=9.5, bold=True, color="1F1F1F")
THIN_SIDE = Side(style="thin", color="D9D9D9")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)


def _format_contexts(contexts: list[dict[str, Any]]) -> str:
    if not contexts:
        return ""
    lines = []
    for c in contexts:
        pg = f"P{c['page']} " if c.get("page") else ""
        lines.append(f"[{pg}{c.get('marker', '')}] ...{c.get('snippet', '')}...")
    return "\n".join(lines)


def _style_sheet(ws: Any, col_widths: list[int]) -> None:
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for idx, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(idx)].width = w
    for row_idx, row in enumerate(ws.iter_rows(min_row=1, max_row=ws.max_row), 1):
        if row_idx == 1:
            ws.row_dimensions[row_idx].height = 26
            for cell in row:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = CELL_BORDER
        else:
            for cell in row:
                cell.font = BODY_FONT
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                cell.border = CELL_BORDER


def build_excel_report(result: dict[str, Any], out_path: Path) -> Path:
    wb = openpyxl.Workbook()
    summary = result.get("summary") or {}
    docs = result.get("documents") or []
    rows = result.get("rows") or []

    # ------------------------------------------------------------------
    # Sheet 1: 核查总览
    # ------------------------------------------------------------------
    ws_sum = wb.active
    ws_sum.title = "核查总览"
    ws_sum.append(["核查指标", "数值", "说明"])
    ws_sum.append(["核查时间", datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "四库联合核查：PubMed + Crossref + OpenAlex + Retraction Watch"])
    ws_sum.append(["核查文档数", summary.get("total_docs", 0), "支持 PDF / DOCX / TXT / MD"])
    ws_sum.append(["参考文献总数", summary.get("total_refs", 0), ""])
    ws_sum.append(["已撤稿 (RETRACTED)", summary.get("RETRACTED", 0), "高危：任一数据库确认为撤稿，必须处理"])
    ws_sum.append(["关注声明 (EoC)", summary.get("EXPRESSION_OF_CONCERN", 0), "中危：存在 Expression of Concern，建议编辑评估"])
    ws_sum.append(["高危疑似虚假 (FABRICATED)", summary.get("SUSPICIOUS_FABRICATED", 0), "高危：四库均无可靠匹配或存在卷页冲突，需作者提供原件"])
    ws_sum.append(["疑似元数据不符 (MISMATCH)", summary.get("SUSPICIOUS_MISMATCH", 0), "中危：标题部分相似但作者/年份冲突，需人工复核"])
    ws_sum.append(["真实有效 (VERIFIED)", summary.get("VERIFIED", 0), "核验真实且四库均无撤稿信号"])
    ws_sum.append(["总耗时 (秒)", summary.get("elapsed_sec", 0), ""])

    ws_sum.append([])
    ws_sum.append(["文档编号", "文档标题", "文献总数", "已撤稿", "关注声明", "疑似虚假", "元数据不符", "真实有效", "缺号提醒"])
    doc_header_row = ws_sum.max_row
    for d in docs:
        did = d["doc_id"]
        d_rows = [r for r in rows if r["doc_id"] == did]
        _append_safe(ws_sum, [
            did,
            d.get("title", ""),
            len(d_rows),
            sum(1 for r in d_rows if r["status"] == "RETRACTED"),
            sum(1 for r in d_rows if r["status"] == "EXPRESSION_OF_CONCERN"),
            sum(1 for r in d_rows if r["status"] == "SUSPICIOUS_FABRICATED"),
            sum(1 for r in d_rows if r["status"] == "SUSPICIOUS_MISMATCH"),
            sum(1 for r in d_rows if r["status"] == "VERIFIED"),
            ",".join(str(x) for x in d.get("missing_nums", [])),
        ])

    _style_sheet(ws_sum, [28, 48, 42, 12, 12, 12, 14, 12, 18])
    # Style second table header row
    for cell in ws_sum[doc_header_row]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Highlight key count rows
    for row_idx, st_key in ((5, "RETRACTED"), (6, "EXPRESSION_OF_CONCERN"), (7, "SUSPICIOUS_FABRICATED"), (8, "SUSPICIOUS_MISMATCH"), (9, "VERIFIED")):
        bg, fg = STATUS_STYLE[st_key]
        ws_sum.cell(row=row_idx, column=2).fill = PatternFill("solid", fgColor=bg)
        ws_sum.cell(row=row_idx, column=2).font = Font(name="Microsoft YaHei", size=10, bold=True, color=fg)

    # ------------------------------------------------------------------
    # Sheet 2: 撤稿与关注声明明细
    # ------------------------------------------------------------------
    ws_ret = wb.create_sheet("撤稿与关注声明")
    ret_headers = [
        "文档", "文献编号", "判定结论", "命中数据库", "撤稿/关注日期", "撤稿性质",
        "撤稿原因 (RW)", "匹配 DOI", "撤稿声明 DOI", "PMID",
        "原文参考文献条目", "数据库匹配标题", "四库撤稿信号详情", "正文引用上下文",
    ]
    ws_ret.append(ret_headers)
    ret_rows = [r for r in rows if r["status"] in ("RETRACTED", "EXPRESSION_OF_CONCERN")]
    for r in ret_rows:
        hits = ", ".join(k for k, v in (r.get("db_retraction_hits") or {}).items() if v)
        _append_safe(ws_ret, [
            r["doc_id"],
            r["ref_num"],
            r["verdict_cn"],
            hits,
            r.get("rw_date", ""),
            r.get("rw_nature", ""),
            r.get("rw_reason", ""),
            r.get("best_doi", ""),
            r.get("rw_retraction_doi", ""),
            r.get("best_pmid", ""),
            r["raw"],
            r.get("best_title", ""),
            "\n".join(r.get("retraction_signals") or []),
            _format_contexts(r.get("in_text_contexts") or []),
        ])
        bg, fg = STATUS_STYLE[r["status"]]
        c = ws_ret.cell(row=ws_ret.max_row, column=3)
        c.fill = PatternFill("solid", fgColor=bg)
        c.font = Font(name="Microsoft YaHei", size=9.5, bold=True, color=fg)
    _style_sheet(ws_ret, [18, 10, 16, 24, 16, 16, 32, 24, 24, 12, 45, 36, 36, 46])

    # ------------------------------------------------------------------
    # Sheet 3: 疑似虚假与元数据冲突
    # ------------------------------------------------------------------
    ws_sus = wb.create_sheet("疑似虚假与冲突")
    sus_headers = [
        "文档", "文献编号", "判定结论", "风险诊断", "最高匹配库",
        "标题 F1", "字符相似度", "作者吻合", "年份差",
        "卷页冲突证据 (PubMed)", "原文参考文献条目", "数据库最接近匹配", "匹配 DOI", "正文引用上下文",
    ]
    ws_sus.append(sus_headers)
    sus_rows = [r for r in rows if r["status"] in ("SUSPICIOUS_FABRICATED", "SUSPICIOUS_MISMATCH")]
    for r in sus_rows:
        match_desc = ""
        if r.get("best_title"):
            match_desc = f"({r.get('best_year', '')}) {', '.join((r.get('best_authors') or [])[:3])} | {r.get('best_journal', '')} | {r['best_title']}"
        _append_safe(ws_sus, [
            r["doc_id"],
            r["ref_num"],
            r["verdict_cn"],
            r.get("risk_note", ""),
            r.get("best_source", ""),
            r.get("best_f1", 0),
            r.get("best_char_sim", 0),
            str(r.get("best_author_ok")),
            "" if r.get("best_year_diff") is None else r["best_year_diff"],
            r.get("vp_conflict", ""),
            r["raw"],
            match_desc,
            r.get("best_doi", ""),
            _format_contexts(r.get("in_text_contexts") or []),
        ])
        bg, fg = STATUS_STYLE[r["status"]]
        c = ws_sus.cell(row=ws_sus.max_row, column=3)
        c.fill = PatternFill("solid", fgColor=bg)
        c.font = Font(name="Microsoft YaHei", size=9.5, bold=True, color=fg)
    _style_sheet(ws_sus, [18, 10, 18, 34, 14, 10, 11, 10, 9, 36, 45, 38, 24, 42])

    # ------------------------------------------------------------------
    # Sheet 4: 全量参考文献核查明细
    # ------------------------------------------------------------------
    ws_all = wb.create_sheet("全量参考文献明细")
    all_headers = [
        "文档", "编号", "状态", "判定结论", "风险说明",
        "匹配库", "标题F1", "字符相似度", "作者吻合", "年份差",
        "匹配DOI", "PMID", "原文参考文献", "数据库匹配标题", "匹配年份", "匹配期刊",
    ]
    ws_all.append(all_headers)
    for r in rows:
        _append_safe(ws_all, [
            r["doc_id"],
            r["ref_num"],
            r["status"],
            r["verdict_cn"],
            r.get("risk_note", ""),
            r.get("best_source", ""),
            r.get("best_f1", 0),
            r.get("best_char_sim", 0),
            str(r.get("best_author_ok")),
            "" if r.get("best_year_diff") is None else r["best_year_diff"],
            r.get("best_doi", ""),
            r.get("best_pmid", ""),
            r["raw"],
            r.get("best_title", ""),
            r.get("best_year", ""),
            r.get("best_journal", ""),
        ])
        bg, fg = STATUS_STYLE.get(r["status"], ("FFFFFF", "000000"))
        c = ws_all.cell(row=ws_all.max_row, column=4)
        c.fill = PatternFill("solid", fgColor=bg)
        c.font = Font(name="Microsoft YaHei", size=9.5, bold=True, color=fg)
    _style_sheet(ws_all, [18, 7, 22, 16, 30, 13, 9, 10, 9, 8, 24, 12, 46, 38, 9, 24])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    return out_path


def _set_cell_shading(cell: Any, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_table_borders(table: Any) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "D0D7DE")
        borders.append(el)
    tbl_pr.append(borders)


def build_word_report(result: dict[str, Any], out_path: Path) -> Path:
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)

    # Set default font
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    summary = result.get("summary") or {}
    rows = result.get("rows") or []

    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("参考文献撤稿与真实性四库联合核查报告")
    r_title.bold = True
    r_title.font.size = Pt(16)
    r_title.font.color.rgb = RGBColor(0x1F, 0x4E, 0x3D)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run(
        f"核查日期：{datetime.now().strftime('%Y-%m-%d %H:%M')}  |  "
        "核查数据库：PubMed · Crossref · OpenAlex · Retraction Watch"
    )
    r_sub.font.size = Pt(9.5)
    r_sub.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    # Section 1: Overview
    h1 = doc.add_heading("一、核查总体结论", level=1)
    for r in h1.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x3D)

    doc.add_paragraph(
        f"本次共核查 {summary.get('total_docs', 0)} 篇文档、计 {summary.get('total_refs', 0)} 条参考文献，"
        f"耗时 {summary.get('elapsed_sec', 0)} 秒。核查结果分级统计如下："
    )

    tbl = doc.add_table(rows=1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)
    hdr = tbl.rows[0].cells
    for i, text in enumerate(("风险等级 / 分类", "数量", "处理建议")):
        hdr[i].text = text
        _set_cell_shading(hdr[i], "1F4E3D")
        for p in hdr[i].paragraphs:
            for run in p.runs:
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                run.font.size = Pt(9.5)

    summary_items = [
        ("已撤稿 (RETRACTED)", summary.get("RETRACTED", 0), "高危：必须退修删除或替换，评估正文结论是否受影响", "FFC7CE"),
        ("关注声明 (Expression of Concern)", summary.get("EXPRESSION_OF_CONCERN", 0), "中危：编辑部核查关注原因，建议审慎引用或替换", "FFE699"),
        ("高危疑似虚假 (SUSPICIOUS_FABRICATED)", summary.get("SUSPICIOUS_FABRICATED", 0), "高危：四库无可靠记录或卷页被他文占用，要求作者提供原件/DOI", "F4CCCC"),
        ("疑似元数据不符 (SUSPICIOUS_MISMATCH)", summary.get("SUSPICIOUS_MISMATCH", 0), "中危：作者或年份与数据库明显冲突，需人工核对是否错引", "FFF2CC"),
        ("真实有效 (VERIFIED)", summary.get("VERIFIED", 0), "通过核验，无需处理", "E2EFDA"),
    ]
    for label, cnt, advice, hex_bg in summary_items:
        row_cells = tbl.add_row().cells
        row_cells[0].text = label
        row_cells[1].text = str(cnt)
        row_cells[2].text = advice
        _set_cell_shading(row_cells[1], hex_bg)

    # Section 2: Retracted & EoC
    ret_rows = [r for r in rows if r["status"] in ("RETRACTED", "EXPRESSION_OF_CONCERN")]
    h2 = doc.add_heading(f"二、已撤稿与关注声明文献明细（共 {len(ret_rows)} 条）", level=1)
    for r in h2.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x3D)

    if not ret_rows:
        doc.add_paragraph("本次核查未检出已撤稿或存在关注声明（Expression of Concern）的参考文献。")
    else:
        for idx, r in enumerate(ret_rows, 1):
            p = doc.add_paragraph()
            run_hd = p.add_run(f"{idx}. [{r['doc_id']} 文献 #{r['ref_num']}] {r['verdict_cn']}")
            run_hd.bold = True
            run_hd.font.color.rgb = RGBColor(0x9C, 0x00, 0x06) if r["status"] == "RETRACTED" else RGBColor(0x80, 0x60, 0x00)

            hits = ", ".join(k for k, v in (r.get("db_retraction_hits") or {}).items() if v)
            lines = [
                f"原文条目：{r['raw']}",
                f"匹配文献：{r.get('best_title', '')} | DOI: {r.get('best_doi', '无')} | PMID: {r.get('best_pmid', '无')}",
                f"命中数据库：{hits}",
            ]
            if r.get("rw_date") or r.get("rw_reason"):
                lines.append(f"Retraction Watch 详情：日期 {r.get('rw_date', '未知')} | 性质 {r.get('rw_nature', '')} | 原因 {r.get('rw_reason', '')}")
            if r.get("rw_retraction_doi"):
                lines.append(f"撤稿声明 DOI：{r['rw_retraction_doi']}")
            if r.get("retraction_signals"):
                lines.append(f"信号明细：{' ; '.join(r['retraction_signals'])}")
            ctx_txt = _format_contexts(r.get("in_text_contexts") or [])
            if ctx_txt:
                lines.append(f"正文引用上下文：\n{ctx_txt}")

            for ln in lines:
                pl = doc.add_paragraph(_clean_cell(ln))
                pl.paragraph_format.left_indent = Cm(0.6)
                pl.paragraph_format.space_after = Pt(2)

    # Section 3: Suspicious / Fabricated
    sus_rows = [r for r in rows if r["status"] in ("SUSPICIOUS_FABRICATED", "SUSPICIOUS_MISMATCH")]
    h3 = doc.add_heading(f"三、疑似虚假与元数据严重冲突文献（共 {len(sus_rows)} 条）", level=1)
    for r in h3.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x3D)

    if not sus_rows:
        doc.add_paragraph("本次核查未检出疑似虚假或元数据严重冲突的参考文献。")
    else:
        for idx, r in enumerate(sus_rows, 1):
            p = doc.add_paragraph()
            run_hd = p.add_run(f"{idx}. [{r['doc_id']} 文献 #{r['ref_num']}] {r['verdict_cn']}")
            run_hd.bold = True
            run_hd.font.color.rgb = RGBColor(0x99, 0x00, 0x00) if r["status"] == "SUSPICIOUS_FABRICATED" else RGBColor(0x7F, 0x60, 0x00)

            lines = [
                f"原文条目：{r['raw']}",
                f"风险诊断：{r.get('risk_note', '')}",
            ]
            if r.get("best_title"):
                lines.append(
                    f"最接近记录 ({r.get('best_source', '')}, F1={r.get('best_f1', 0)}, CharSim={r.get('best_char_sim', 0)}): "
                    f"({r.get('best_year', '')}) {r.get('best_title', '')} | DOI: {r.get('best_doi', '无')}"
                )
            ctx_txt = _format_contexts(r.get("in_text_contexts") or [])
            if ctx_txt:
                lines.append(f"正文引用上下文：\n{ctx_txt}")

            for ln in lines:
                pl = doc.add_paragraph(_clean_cell(ln))
                pl.paragraph_format.left_indent = Cm(0.6)
                pl.paragraph_format.space_after = Pt(2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path
