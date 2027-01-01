"""Local contracts for the three-engine workbench."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
import workbench as wb


class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.doc = {"refs": [{"num": 1, "raw": "A", "doi": "10.9999/X"},
                             {"num": 3, "raw": "B", "doi": "10.9999/x"}]}

    def test_local_flags(self):
        _, items = wb.reference_checks(self.doc)
        self.assertEqual([i[3] for i in items], ["DUPLICATE_DOI", "NUMBER_GAP"])

    def test_match_previous(self):
        prior = {"summary": {"total_docs": 1}, "rows": [
            {"ref_num": 1, "raw": "A", "status": "VERIFIED"},
            {"ref_num": 3, "raw": "B", "status": "RETRACTED", "risk_note": "notice"}]}
        self.assertEqual(wb.reference_checks(self.doc, prior)[1][-1][0], "1 优先")
        prior["rows"][1]["raw"] = "different"
        with self.assertRaises(ValueError):
            wb.reference_checks(self.doc, prior)

    def test_notice_doi_not_original(self):
        csv = self.root / "rw.csv"
        csv.write_text("Record ID,OriginalPaperDOI,RetractionDOI,RetractionNature\n"
                       "1,10.9999/x,10.9999/notice,Retraction\n"
                       "2,10.9999/y,10.9999/notice2,Correction\n", encoding="utf-8")
        refs = [{"num": i, "doi": "10.9999/" + doi}
                for i, doi in enumerate(("x", "notice", "y"), 1)]
        _, _, items = wb.local_notices({"refs": refs}, csv)
        self.assertEqual([r[3] for r in items], ["RETRACTED", "CORRECTION"])

    def test_insufficient_is_not_normal(self):
        data = {"summary": {"total_docs": 1, "total_numbers": 4, "total_units": 1},
                "units": [{"verdict": "INSUFFICIENT_DATA"}]}
        self.assertEqual(wb.engine_checks("数字", data, self.root)[0], "覆盖不足")

    def test_empty_images(self):
        data = {"summary": dict(total_docs=1, total_findings=0, photo_panels=0,
                                total_wb_strips=0, total_vector_curves=0), "findings": []}
        self.assertEqual(wb.engine_checks("图像", data, self.root)[0], "覆盖不足")

    def test_workbook(self):
        flags = [wb.issue("数字", "HIGH_ANOMALY", "=1+2", "test")]
        book = load_workbook(wb.report(self.root, self.root / "demo.docx", [], flags))
        ws = book["复核清单"]
        self.assertEqual(ws["C2"].data_type, "s")
        self.assertEqual(ws["H2"].value, "待复核")
        self.assertIn("误报", ws.data_validations.dataValidation[0].formula1)
        book.close()

    def test_partial_failure_and_new_run(self):
        src = self.root / "example.docx"
        src.touch()
        with patch("refcheck.extractor.extract_document", return_value=self.doc), \
                patch("workbench.run_engine", side_effect=[TimeoutError("超时"), ("完成", "ok", [])] * 2):
            path, status = wb.audit(src)
            other, _ = wb.audit(src)
        self.assertNotEqual(path, other)
        self.assertTrue(path.is_file())
        self.assertEqual([s[1] for s in status[-2:]], ["失败", "完成"])
