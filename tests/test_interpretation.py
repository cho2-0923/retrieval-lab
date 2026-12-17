from unittest import TestCase
from core.interpretation import (
    explain_change,
    comparison_rows,
    explain_rank,
    explain_stage,
)


def ranks(a, b, c, d):
    return dict(zip(["BM25", "kNN", "RRF", "리랭킹"], [a, b, c, d]))


def sample(rank):
    return {
        "stages": {
            "BM25": [{"_id": str(i)} for i in range(1, rank)] + [{"_id": "answer"}]
        }
    }


class Interpretation(TestCase):
    def test_miss_or_rank(self):
        self.assertEqual(explain_rank(ranks(None, None, None, None))[0], "후보 누락")
        self.assertIn("결합 단계", explain_rank(ranks(5, None, None, None))[0])
        head, desc = explain_rank(ranks(5, 1, 2, 1))
        self.assertIn("최종 1위", head)
        self.assertIn("BM25 5위", desc)
        self.assertIn("내려갔습니다", explain_rank(ranks(1, 2, 1, 3))[1])

    def test_multiple(self):
        self.assertIn("판단할 수 없", explain_stage([], {}))
        self.assertIn("찾은 문단이 없", explain_stage([], {"k": 1}))
        self.assertIn(
            "0.8333", explain_stage([{"_id": "1"}], {str(i): 1 for i in range(12)})
        )

    def test_comparison(self):
        for a, b, direction in [(5, 4, "개선"), (4, 5, "악화"), (4, 4, "동일")]:
            values = comparison_rows(sample(a), sample(b), {"answer": 3})[0][1]
            self.assertEqual(values["Recall@10"][3], "동일")
            self.assertEqual(values["RR@10"][3], direction)
            self.assertEqual(values["nDCG@10"][3], direction)

    def test_plain_language(self):
        row = comparison_rows(sample(5), sample(4), {"answer": 3})[0][1]
        self.assertIn("5위에서 4위", explain_change(row))
        self.assertIn("그대로", explain_change(row))
