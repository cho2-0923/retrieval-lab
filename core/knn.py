import requests
import os
from config import VEC, FIELDS


def api(endpoint, **payload):
    auth = (os.getenv("LABIV_API_ID"), os.getenv("LABIV_API_PASSWORD"))
    base = os.getenv("LABIV_API_BASE_URL", "")
    if not base.startswith("https://"):
        raise ValueError("LABIV_API_BASE_URL에 수업용 HTTPS API 주소를 입력하세요.")
    if not all(auth):
        raise ValueError(
            "저장소 .env의 LABIV_API_ID 및 LABIV_API_PASSWORD를 확인하세요."
        )
    try:
        res = requests.post(
            base.rstrip("/") + "/" + endpoint,
            auth=auth,
            json=payload,
            timeout=60,
        )
        res.raise_for_status()
        return res.json()
    except requests.RequestException as exc:
        raise RuntimeError(
            f"{endpoint} 요청 실패 ({type(exc).__name__}). 네트워크와 LABIV 인증 정보를 확인하세요."
        ) from exc


def embed(texts):
    items = api("embeddings", model="bge-m3", input=texts)["data"]
    items = sorted(items, key=lambda x: x["index"])
    if [x["index"] for x in items] != list(
        range(1 if isinstance(texts, str) else len(texts))
    ) or any(len(x["embedding"]) != 1024 for x in items):
        raise ValueError("임베딩 응답의 개수 또는 차원이 다릅니다.")
    return [x["embedding"] for x in items]


def search(es, text, filters, candidates, similarity):
    return search_vector(es, embed(text)[0], filters, candidates, similarity)


def search_vector(es, vector, filters, candidates, similarity):
    knn = dict(field="embedding", query_vector=vector, k=10, num_candidates=candidates)
    if similarity is not None:
        knn["similarity"] = similarity
    if filters:
        knn["filter"] = filters
    return es.search(
        index=VEC,
        body={"knn": knn, "size": 10, "_source": FIELDS},
        allow_partial_search_results=False,
    )["hits"]["hits"]
