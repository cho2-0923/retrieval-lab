import csv
import io
from unittest import TestCase

from core.report import build_report
from core.pdf_report import build_pdf
from core.workspace import capture


class Reports(TestCase):
    def setUp(self):
        def record(ids, syn):
            hits = [{"_id": k, "_score": 1} for k in ids]
            return dict(
                capture("1192", {"synonyms": syn, "wa": 1}, {"BM25": hits}, {"a": 3}),
                name="=SUM(1,2) | [링크](url) <img>",
                memo="개인정보",
            )

        self.a = record("ba", False)
        self.b = record("ab", True)

    def test_results_and_safety(self):
        md, data, name = build_report(self.a, self.b, "한글 질문", {"a": 3})
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
        self.assertEqual(len(rows), 3)
        self.assertTrue(rows[0]["A 실험명"].startswith("'="))
        self.assertEqual(rows[1]["질문"], "한글 질문")
        self.assertEqual(float(rows[1]["B-A"]), 0.5)
        self.assertIn("2위에서 1위", md)
        self.assertIn("2 → 1", md)
        self.assertNotIn("[링크](url)", md)
        self.assertNotIn("<img>", md)
        self.assertNotIn("개인정보", md + data.decode())
        self.assertIn("latest", name)
        self.assertIn("악화", build_report(self.b, self.a, "질문")[0])

    def test_snapshot_and_missing_grades(self):
        b = dict(self.b, grades={"a": 2}, settings={"synonyms": True, "wa": 0})
        md, _, name = build_report(self.a, b, "질문")
        self.assertIn("saved", name)
        self.assertIn("정답지가 다릅니다", md)
        self.assertIn("여러 설정", md)
        md, data, _ = build_report(self.a, b, "질문", {})
        self.assertNotIn("정답지가 다릅니다", md)
        self.assertNotIn("개선", md)
        self.assertIn("판단 보류", data.decode())
        self.assertIn("1위에서 2위", build_report(self.a, b, "질문", {"b": 1})[0])

    def test_pdf_export(self):
        for grades in (None, {}, {str(k): 1 for k in range(100)}):
            output = build_pdf(self.a, self.b, "한글 & 특수문자 <질문>", grades)
            self.assertTrue(output.startswith(b"%PDF-"))
            self.assertIn(b"/FontFile2", output)
            self.assertTrue(output.rstrip().endswith(b"%%EOF"))
        with self.assertRaises(ValueError):
            build_pdf(self.a, self.a, "질문")

    def test_invalid_pair(self):
        for other in (self.a, dict(self.b, q="947")):
            with self.assertRaises(ValueError):
                build_report(self.a, other, "질문")
