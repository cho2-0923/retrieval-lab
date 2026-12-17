from unittest import TestCase
from components.chunk_inspection import trace_summary, diagnosis, review_source
from core.evaluation import ranks


class Inspection(TestCase):
    def test_review_source(self):
        def run(label, ids):
            return (
                label,
                {"BM25": [{"_id": k, "_source": {"title": k}} for k in ids]},
                {},
            )

        pair = [run("이전", "ab"), run("현재", "bc")]
        self.assertEqual(review_source("a", pair), ("검색 후보", True))
        self.assertEqual(review_source("b", pair), ("검색 후보", False))
        self.assertEqual(review_source("c", pair), ("검색 후보", False))
        self.assertEqual(review_source("d", pair), ("정답지", False))

    def test_missing_vs_ranked(self):
        stages = {
            k: [{"_id": i} for i in ids]
            for k, ids in zip(
                ("BM25", "kNN", "RRF", "리랭킹"), ("abcde", "bcd", "bcde", "dbe")
            )
        }
        grades = dict.fromkeys("abcdef", 1) | {"z": 0}
        text = trace_summary(stages, grades)
        self.assertIn("근거 6개 중 최종 3개", text)
        for phase in ("두 검색 모두 누락", "결합에서 제외", "재정렬에서 제외"):
            self.assertIn(phase + " 1개", text)
        for k, expected in {
            "f": "후보 누락",
            "a": "결합 단계",
            "c": "최종 결과에서 제외",
            "d": "최종 1위",
            "b": "앞에 1개",
            "e": "kNN 누락",
            "z": "근거 아님",
            "x": "미판정",
        }.items():
            self.assertIn(expected, diagnosis(ranks(stages, k), grades, k))
        self.assertIn("판단할 수 없습니다", trace_summary(stages, {"a": 0}))
