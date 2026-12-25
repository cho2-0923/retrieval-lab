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
    compare_threshold=False,
):
    if min(wa, wb) < 0 or wa + wb == 0:
        raise ValueError("가중치 중 하나 이상은 양수여야 합니다.")
    filters = [
        {"term": {k: v}}
        for k, v in [("topic", topic), ("article_type", article_type)]
        if v
    ]
    a = bm25.search(es, text, filters, synonyms)

    def finish(b):
        fused = fuse(a, b, wa, wb)
        return {"BM25": a, "kNN": b, "RRF": fused, "리랭킹": rerank(text, fused)}

    if compare_threshold:
        if similarity is None:
            raise ValueError("비교할 최소 코사인 유사도를 입력하세요.")
        vector = knn.embed(text)[0]
        baseline = knn.search_vector(es, vector, filters, candidates, None)
        limited = knn.search_vector(es, vector, filters, candidates, similarity)
        return finish(baseline), finish(limited)
    return finish(knn.search(es, text, filters, candidates, similarity))
