import json
from config import DATA, FIELDS


def rows(path):
    with path.open(encoding="utf8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def sort_id(id):
    return tuple(map(int, id.split("#")))


def load():
    facets = json.loads((DATA / "facets-by-title.json").read_text())
    docs, questions, grades = {}, {}, {}
    for row in rows(DATA / "corpus.jsonl"):
        id = row.pop("docid")
        row.update(facets[row["title"]])
        if (
            id in docs
            or len(sort_id(id)) != 2
            or not all(row[k].strip() for k in FIELDS)
        ):
            raise ValueError(f"청크 오류 {id}")
        docs[id] = row
    for row in rows(DATA / "queries.jsonl"):
        q = row["query_id"]
        if q in questions or not row["text"].strip():
            raise ValueError(f"질문 오류 {q}")
        questions[q] = row["text"]
        grades[q] = {}
    for row in rows(DATA / "qrels.jsonl"):
        q, id, g = row["query_id"], row["docid"], row["relevance"]
        if q not in questions or id not in docs or id in grades[q] or g not in range(4):
            raise ValueError(f"판정 오류 {q} {id}")
        grades[q][id] = g
    return docs, questions, grades
