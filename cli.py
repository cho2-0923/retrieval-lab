import argparse
from elasticsearch import ApiError, TransportError
from config import client, BM, VEC
from core.data import load
from core.indexing import audit, build, snapshot
from core.pipeline import run
from core.evaluation import metrics
from core.judgments import read


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["check", "index", "search"])
    p.add_argument("--query", default="1192")
    p.add_argument("--index", choices=["bm25", "vector", "both"], default="both")
    args = p.parse_args()
    docs, questions, grades = load()
    print(
        len(docs),
        "청크",
        len(questions),
        "질문",
        sum(map(len, grades.values())),
        "판정",
    )
    with client() as es:
        if args.action == "search":
            q = args.query
            if q not in questions:
                p.error("등록되지 않은 질문 ID")
            g = grades[q] | read().get(q, {})
            for name, hits in run(es, questions[q]).items():
                print(name, metrics(hits, g), [h["_id"] for h in hits])
        else:
            for index in {"bm25": [BM], "vector": [VEC], "both": [BM, VEC]}[args.index]:
                if args.action == "index":
                    build(es, index, docs)
                if not es.indices.exists(index=index):
                    print(index, "색인 없음")
                    continue
                actual = snapshot(es, index)
                print(index, len(actual), audit(docs, actual))


if __name__ == "__main__":
    try:
        main()
    except (ApiError, TransportError, RuntimeError, ValueError) as exc:
        raise SystemExit(
            f"{type(exc).__name__} · {exc} · ES 연결, 인증 정보와 Nori 설치를 확인하세요."
        )
