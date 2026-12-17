from config import BM, FIELDS


def search(es, text, filters, synonyms):
    query = {
        "multi_match": dict(
            query=text,
            fields=["title", "text"],
            analyzer="korean_search_synonyms" if synonyms else "korean_text",
        )
    }
    if filters:
        query = {"bool": {"must": query, "filter": filters}}
    return es.search(
        index=BM,
        body={"query": query, "size": 10, "_source": FIELDS},
        allow_partial_search_results=False,
    )["hits"]["hits"]
