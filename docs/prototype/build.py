"""Build offline preview data using only the bundled dataset and captured rankings."""

from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "dataset"


def rows(name):
    return [json.loads(line) for line in (DATA / name).read_text().splitlines()]


docs = {row["docid"]: row for row in rows("corpus.jsonl")}
queries = rows("queries.jsonl")
grades = rows("qrels.jsonl")
facets = json.loads((DATA / "facets-by-title.json").read_text())
labels = {row["query_id"]: {} for row in queries}
for row in grades:
    labels[row["query_id"]][row["docid"]] = row["relevance"]
data = dict(
    totals=[len({k.split("#")[0] for k in docs}), len(docs), len(queries), len(grades)],
    charts=[
        Counter(facets[d["title"]][field] for d in docs.values()).most_common()
        for field in ("topic", "article_type")
    ],
    questions={r["query_id"]: r["text"] for r in queries},
    labels=labels,
    docs={k: {**docs[k], **facets[docs[k]["title"]]} for k in sorted(docs, key=lambda k: tuple(map(int,k.split("#"))))},
)
(HERE / "data.js").write_text(
    "const data = " + json.dumps(data, ensure_ascii=False) + ";\n"
)
