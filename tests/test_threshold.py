from unittest import TestCase
from unittest.mock import MagicMock, patch

from core.pipeline import run
from core.threshold import analyze, cosine, detail_rows
from core.workspace import capture
from core.report import build_report
from core.pdf_report import build_pdf


class Threshold(TestCase):
    def setUp(self):
        self.h = {"_id": "64649#3", "_score": 0.75}
        self.g = {"64649#3": 3}
        self.a = self.record(None, [self.h])
        self.b = self.record(0.7, [])

    def record(self, threshold, hits):
        stages = {"BM25": [self.h], "kNN": hits, "RRF": [self.h], "리랭킹": [self.h]}
        return dict(
            capture("1192", {"similarity": threshold, "wb": 1}, stages, self.g),
            name="검증",
        )

    @patch("core.pipeline.rerank", side_effect=lambda text, hits: hits)
    @patch("core.knn.embed", return_value=[[1] * 1024])
    def test_identical_requests_except_for_threshold(self, embed, rerank):
        es = MagicMock()
        es.search.side_effect = [
            {"hits": {"hits": h}} for h in ([self.h], [self.h], [])
        ]
        a, b = run(es, "질문", similarity=0.0, topic="역사", compare_threshold=True)
        embed.assert_called_once()
        self.assertEqual(rerank.call_count, 2)
        first, second = [c.kwargs["body"]["knn"] for c in es.search.call_args_list[1:]]
        self.assertNotIn("similarity", first)
        self.assertEqual(second, dict(first, similarity=0.0))
        self.assertEqual(a["BM25"], b["BM25"])
        self.assertEqual(b["kNN"], [])
        self.assertEqual(b["리랭킹"][0]["_id"], self.h["_id"])

    def test_origin_and_reverse(self):
        self.assertEqual(cosine(self.h), 0.5)
        note = analyze(self.a, self.b, self.g)
        self.assertIn("BM25를 통해", note)
        self.assertIn("진입 1개", analyze(self.b, self.a, self.g))
        rows = detail_rows(self.a["stages"], self.b["stages"], self.g, self.g)
        self.assertEqual(rows[0]["코사인 A"], "0.50000")
        self.assertEqual(rows[0]["최종 순위"], "1 → 1")
        self.assertIsNone(analyze(self.a, self.a, self.g))

    def test_confounded(self):
        self.b["grades"] = {}
        self.assertIn("임계값만의 효과", analyze(self.a, self.b, None))
        self.b["settings"]["wb"] = 0
        self.assertIn("임계값만의 효과", analyze(self.a, self.b, self.g))

    def test_reports(self):
        md, csv, _ = build_report(self.a, self.b, "질문", self.g)
        for text in (md, csv.decode("utf-8-sig")):
            self.assertIn("kNN 1개 → 0개", text)
        self.assertTrue(build_pdf(self.a, self.b, "질문", self.g).startswith(b"%PDF"))
