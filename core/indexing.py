from elasticsearch.helpers import bulk, scan
from config import BM, VEC, FIELDS
from core.knn import embed


def mapping(index):
    props = {key: {"type": "keyword"} for key in FIELDS[2:]}
    body = {"mappings": {"properties": props}}
    field = {"type": "text"}
    if index == BM:
        field["analyzer"] = "korean_text"
        tags = "E IC J MAG MAJ MM NP SF SP SSC SSO SC SY SE VA VCN VCP VV VX XPN XR XSA XSV UNKNOWN UNA NA VSV".split()
        base = dict(
            type="custom",
            tokenizer="korean_tokenizer",
            filter=["noun_pos", "lowercase"],
        )
        body["settings"] = {
            "analysis": {
                "tokenizer": {
                    "korean_tokenizer": dict(
                        type="nori_tokenizer", decompound_mode="discard"
                    )
                },
                "filter": {
                    "noun_pos": dict(type="nori_part_of_speech", stoptags=tags),
                    "course_synonyms": dict(
                        type="synonym_graph", synonyms=["병원 => 병원, 산원"]
                    ),
                },
                "analyzer": {
                    "korean_text": base,
                    "korean_search_synonyms": {
                        **base,
                        "filter": base["filter"] + ["course_synonyms"],
                    },
                },
            }
        }
    else:
        props["embedding"] = dict(
            type="dense_vector", dims=1024, index=True, similarity="cosine"
        )
    props.update(title=field, text=field)
    return body


def snapshot(es, index):
    return {
        h["_id"]: h["_source"]
        for h in scan(
            es,
            index=index,
            query={"_source": FIELDS, "query": {"match_all": {}}},
            size=500,
        )
    }


def audit(docs, actual):
    return {
        "누락": sorted(docs.keys() - actual.keys()),
        "추가": sorted(actual.keys() - docs.keys()),
        "내용 차이": sorted(
            k for k in docs.keys() & actual.keys() if docs[k] != actual[k]
        ),
    }


def build(es, index, docs):
    if not es.indices.exists(index=index):
        es.indices.create(index=index, body=mapping(index))
    existing = snapshot(es, index)
    missing = [k for k in docs if k not in existing]
    for start in range(0, len(missing), 10):
        ids = missing[start : start + 10]
        batch = [dict(docs[k]) for k in ids]
        if index == VEC:
            vectors = embed([d["title"] + "\n" + d["text"] for d in batch])
            for d, v in zip(batch, vectors, strict=True):
                d["embedding"] = v
        bulk(
            es,
            [
                {"_op_type": "create", "_index": index, "_id": k, "_source": d}
                for k, d in zip(ids, batch, strict=True)
            ],
        )
        print(index, start + len(ids), "/", len(missing), flush=True)
    es.indices.refresh(index=index)
