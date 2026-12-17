from core import bm25, knn
from core.rrf import fuse
from core.rerank import rerank


def run(
    es,
    text,
    synonyms=False,
    candidates=50,
    similarity=None,
    topic=None,
    article_type=None,
    wa=1.0,
    wb=1.0,
):
    if min(wa, wb) < 0 or wa + wb == 0:
        raise ValueError("가중치 중 하나 이상은 양수여야 합니다.")
    filters = [
        {"term": {k: v}}
        for k, v in [("topic", topic), ("article_type", article_type)]
        if v
    ]
    a = bm25.search(es, text, filters, synonyms)
    b = knn.search(es, text, filters, candidates, similarity)
    fused = fuse(a, b, wa, wb)
    return {"BM25": a, "kNN": b, "RRF": fused, "리랭킹": rerank(text, fused)}
