import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from core.data import load
from core.judgments import read, save
from core.evaluation import metrics, ranks
from core.pipeline import run
from core.indexing import audit, build
from config import BM
from core.knn import embed
import requests


def hit(id):
    return {"_id": id, "_source": {"title": id, "text": "본문"}, "_score": 1}


class Tests(unittest.TestCase):
    def test_data(self):
        d, q, g = load()
        self.assertEqual((len(d), len(q), sum(map(len, g.values()))), (1000, 50, 716))
        self.assertEqual(g["1192"]["64649#3"], 3)
        self.assertIn("나리마스 산원", d["64649#3"]["text"])

    def test_grades(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "data"
            save("q", "a", 0, p)
            save("q", "b", 3, p)
            self.assertEqual(read(p), {"q": {"a": 0, "b": 3}})
            save("q", "b", None, p)
            self.assertEqual(read(p), {"q": {"a": 0}})

    def test_metrics(self):
        hits = [hit("x"), hit("a")]
        m = metrics(hits, {"a": 3, "b": 1})
        self.assertEqual(m["Recall@10"], 0.5)
        self.assertEqual(m["RR@10"], 0.5)
        self.assertAlmostEqual(m["nDCG@10"], 0.521296, places=5)
        self.assertFalse(any(metrics([], {}).values()))

    @patch("core.knn.embed", return_value=[[0] * 1024])
    @patch(
        "core.rerank.api",
        return_value={
            "results": [
                {"index": 1, "relevance_score": 0.9},
                {"index": 0, "relevance_score": 0.4},
            ]
        },
    )
    def test_pipeline(self, api, embedding):
        es = MagicMock()
        es.search.side_effect = [
            {"hits": {"hits": [hit(k) for k in ids]}} for ids in ["ab", "b", "", ""]
        ]
        stages = run(es, "질문", True, 80, 0.6, "역사", "사건")
        self.assertEqual(list(ranks(stages, "a").values()), [1, None, 2, 1])
        a, b = [x.kwargs["body"] for x in es.search.call_args_list]
        self.assertEqual(a["query"]["bool"]["filter"], b["knn"]["filter"])
        self.assertIn("korean_search_synonyms", str(a))
        self.assertEqual(b["knn"]["similarity"], 0.6)
        self.assertEqual(b["knn"]["num_candidates"], 80)
        self.assertFalse(any(run(es, "질문").values()))
        api.assert_called_once()

    @patch("core.indexing.snapshot", return_value={"a": {}})
    @patch("core.indexing.bulk")
    def test_preserve(self, bulk, snap):
        build(MagicMock(), BM, {"a": {}})
        bulk.assert_not_called()
        self.assertEqual(audit({"a": {}}, {})["누락"], ["a"])

    @patch("requests.post", side_effect=requests.Timeout)
    @patch.dict("os.environ", LABIV_API_ID="test", LABIV_API_PASSWORD="test", LABIV_API_BASE_URL="https://example.invalid/v1")
    def test_timeout(self, post):
        with self.assertRaises(RuntimeError):
            embed("test")

    def test_regrade(self):
        hits = [hit("a"), hit("b")]
        self.assertEqual(metrics(hits, {"a": 0, "b": 3})["RR@10"], 0.5)
        self.assertEqual(metrics(hits, {"a": 1, "b": 3})["RR@10"], 1)

    @patch("core.rerank.api", side_effect=RuntimeError("rerank"))
    def test_rerank_failure(self, api):
        from core.rerank import rerank

        with self.assertRaisesRegex(RuntimeError, "rerank"):
            rerank("test", [hit("a")])
