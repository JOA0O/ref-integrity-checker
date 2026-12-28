"""Offline unit tests for core parsing, similarity, retraction classification, and RW indexing."""

from __future__ import annotations

import gzip
import tempfile
import unittest
from pathlib import Path

from refcheck.db_retraction_watch import RetractionWatchDB
from refcheck.extractor import (
    _citation_bracket_contains,
    clean_footer_noise,
    extract_document,
    parse_single_reference,
)
from refcheck.pipeline import _classify_retraction_severity
from refcheck.utils import (
    HttpClient,
    alnum_only,
    author_match,
    char_similarity,
    clean_doi,
    norm_text,
    token_scores,
    year_diff,
)


class TestUtils(unittest.TestCase):
    def test_norm_text_and_diacritics(self) -> None:
        self.assertEqual(norm_text("Schön, Müller & García—2024"), "schon muller garcia 2024")
        self.assertEqual(alnum_only("CRIS PR-Cas9 (Schön)"), "crisprcas9schon")

    def test_clean_doi(self) -> None:
        self.assertEqual(clean_doi("https://doi.org/10.1038/S41586-021-03819-2."), "10.1038/s41586-021-03819-2")
        self.assertEqual(clean_doi("DOI: 10.1126/science.1225829;"), "10.1126/science.1225829")
        self.assertEqual(clean_doi("http://dx.doi.org/10.1016/j.cell.2011.02.013)"), "10.1016/j.cell.2011.02.013")

    def test_char_similarity_handles_pdf_split_words(self) -> None:
        broken = "The new frontier of genome engineer ing with CRIS PR-Cas9"
        clean = "The new frontier of genome engineering with CRISPR-Cas9"
        _, f1 = token_scores(broken, clean)
        cs = char_similarity(broken, clean)
        self.assertLess(f1, 0.80)
        self.assertGreaterEqual(cs, 0.99)

    def test_author_match_and_year_diff(self) -> None:
        self.assertTrue(author_match("Schön JH, Meng H, Bao Z", ["Schon", "Meng", "Bao"]))
        self.assertFalse(author_match("Smith AB, Johnson CD", ["Jumper", "Evans", "Pritzel"]))
        self.assertIsNone(author_match("", ["Jumper"]))
        self.assertEqual(year_diff("2021", "2019"), 2)
        self.assertIsNone(year_diff("", "2021"))

    def test_http_client_mailto_behavior(self) -> None:
        c_empty = HttpClient(mailto="")
        self.assertNotIn("mailto=", c_empty._append_mailto("https://api.crossref.org/works?rows=1"))
        c_mail = HttpClient(mailto="user@example.org")
        self.assertIn("mailto=user%40example.org", c_mail._append_mailto("https://api.crossref.org/works?rows=1"))
        self.assertNotIn("mailto=", c_mail._append_mailto("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"))


class TestExtractor(unittest.TestCase):
    def test_parse_vancouver_style(self) -> None:
        raw = (
            "Jumper J, Evans R, Pritzel A, et al. Highly accurate protein structure prediction "
            "with AlphaFold. Nature 2021;596(7873):583-589. doi:10.1038/s41586-021-03819-2."
        )
        r = parse_single_reference(raw, num=3, page=10)
        self.assertEqual(r["num"], 3)
        self.assertEqual(r["first_author"], "Jumper")
        self.assertEqual(r["journal"], "Nature")
        self.assertEqual(r["year"], "2021")
        self.assertEqual(r["volume"], "596")
        self.assertEqual(r["fpage"], "583")
        self.assertEqual(r["doi"], "10.1038/s41586-021-03819-2")

    def test_parse_apa_style(self) -> None:
        raw = "Hanahan, D., & Weinberg, R. A. (2011). Hallmarks of cancer: the next generation. Cell, 144(5), 646-674."
        r = parse_single_reference(raw, num=10)
        self.assertEqual(r["year"], "2011")
        self.assertEqual(r["first_author"], "Hanahan")
        self.assertIn("Hallmarks of cancer", r["title"])
        self.assertEqual(r["journal"], "Cell")
        self.assertEqual(r["volume"], "144")
        self.assertEqual(r["fpage"], "646")

    def test_parse_short_title_vancouver(self) -> None:
        raw = "LeCun Y, Bengio Y, Hinton G. Deep learning. Nature 2015;521(7553):436-444."
        r = parse_single_reference(raw, num=4)
        self.assertEqual(r["title"], "Deep learning")
        self.assertEqual(r["first_author"], "LeCun")
        self.assertEqual(r["year"], "2015")
        self.assertEqual(r["journal"], "Nature")

    def test_clean_generic_oa_footer_noise(self) -> None:
        noisy = (
            "Watson JD, Crick FH. Molecular structure of nucleic acids. "
            "Journal of Example Science, 2024, 11, 1–12 https://doi.org/10.1234/jes.001 Research Article "
            "Nature 1953;171:737-738."
        )
        cleaned = clean_footer_noise(noisy)
        self.assertNotIn("Journal of Example Science", cleaned)
        self.assertIn("Watson JD, Crick FH", cleaned)

    def test_citation_bracket_contains(self) -> None:
        self.assertTrue(_citation_bracket_contains("12", 12))
        self.assertTrue(_citation_bracket_contains("10-14", 12))
        self.assertTrue(_citation_bracket_contains("3, 8, 11–15", 14))
        self.assertFalse(_citation_bracket_contains("1-5, 8", 7))

    def test_extract_bibtex_and_ris(self) -> None:
        bib_content = (
            "@article{jumper2021,\n"
            "  author = {Jumper, John and Evans, Richard},\n"
            "  title = {Highly accurate protein structure prediction with {AlphaFold}},\n"
            "  journal = {Nature},\n"
            "  year = {2021},\n"
            "  volume = {596},\n"
            "  pages = {583--589},\n"
            "  doi = {10.1038/s41586-021-03819-2}\n"
            "}\n"
        )
        ris_content = (
            "TY  - JOUR\n"
            "AU  - Wakefield, AJ\n"
            "TI  - Ileal-lymphoid-nodular hyperplasia in children\n"
            "JO  - Lancet\n"
            "PY  - 1998\n"
            "VL  - 351\n"
            "SP  - 637\n"
            "EP  - 641\n"
            "DO  - 10.1016/S0140-6736(97)11096-0\n"
            "ER  -\n"
        )
        with tempfile.TemporaryDirectory() as td:
            bib_p = Path(td) / "sample.bib"
            ris_p = Path(td) / "sample.ris"
            bib_p.write_text(bib_content, encoding="utf-8")
            ris_p.write_text(ris_content, encoding="utf-8")

            b_doc = extract_document(bib_p)
            self.assertEqual(b_doc["ref_count"], 1)
            self.assertEqual(b_doc["refs"][0]["first_author"], "Jumper")
            self.assertEqual(b_doc["refs"][0]["doi"], "10.1038/s41586-021-03819-2")
            self.assertEqual(b_doc["refs"][0]["fpage"], "583")

            r_doc = extract_document(ris_p)
            self.assertEqual(r_doc["ref_count"], 1)
            self.assertEqual(r_doc["refs"][0]["first_author"], "Wakefield")
            self.assertEqual(r_doc["refs"][0]["year"], "1998")
            self.assertEqual(r_doc["refs"][0]["fpage"], "637")


class TestRetractionLogic(unittest.TestCase):
    def test_severity_classification(self) -> None:
        # Pure correction should not trigger retraction
        self.assertEqual(
            _classify_retraction_severity([], [{"nature": "Correction"}]),
            "",
        )
        # Expression of concern
        self.assertEqual(
            _classify_retraction_severity([], [{"nature": "Expression of Concern"}]),
            "EXPRESSION_OF_CONCERN",
        )
        # Retraction dominates EoC
        self.assertEqual(
            _classify_retraction_severity(
                ["PubMed_PubType:Retracted Publication"],
                [{"nature": "Expression of Concern"}],
            ),
            "RETRACTED",
        )

    def test_retraction_watch_gzip_and_alnum_lookup(self) -> None:
        csv_body = (
            "Record ID,Title,Journal,Publisher,Author,RetractionDate,OriginalPaperDate,"
            "RetractionDOI,OriginalPaperDOI,RetractionPubMedID,OriginalPaperPubMedID,RetractionNature,Reason\n"
            '99901,"Genomic signatures to guide the use of chemotherapeutics",Nat Med,Nature,Potti A,'
            '1/1/2011,11/1/2006,10.1038/nm0111-135,10.1038/nm1491,21217672,17057710,Retraction,+Falsification/Fabrication\n'
        )
        with tempfile.TemporaryDirectory() as td:
            gz_path = Path(td) / "rw.csv.gz"
            with gzip.open(gz_path, "wt", encoding="utf-8") as f:
                f.write(csv_body)
            db = RetractionWatchDB(gz_path)
            db.load()
            self.assertEqual(db.record_count, 1)
            # Lookup by DOI
            hits_doi = db.lookup(doi="https://doi.org/10.1038/NM1491")
            self.assertEqual(len(hits_doi), 1)
            self.assertEqual(hits_doi[0]["match_via"], "RW_DOI")
            # Lookup by PDF split-word title (alnum)
            hits_alnum = db.lookup(titles=["Genomic signa tures to guide the use of chemo therapeutics"])
            self.assertEqual(len(hits_alnum), 1)
            self.assertEqual(hits_alnum[0]["match_via"], "RW_ALNUM")


if __name__ == "__main__":
    unittest.main()
