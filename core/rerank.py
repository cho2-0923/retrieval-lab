from core.knn import api


def rerank(text, hits):
    if not hits:
        return []
    docs = [h["_source"]["title"] + "\n" + h["_source"]["text"] for h in hits]
    results = api(
        "rerank",
        model="bge-reranker-v2-m3",
        query=text,
        documents=docs,
        top_n=len(hits),
    )["results"]
    if sorted(r["index"] for r in results) != list(range(len(hits))):
        raise ValueError("리랭커 응답 순번 오류")
    return [{**hits[r["index"]], "_score": r["relevance_score"]} for r in results]
