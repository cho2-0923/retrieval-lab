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
runs = json.loads((HERE / "ranks.js").read_text().split("=", 1)[1].strip().rstrip(";"))
ids = {
    k for pair in runs.values() for run in pair for hits in run.values() for k in hits
}
labels = {
    q: {r["docid"]: r["relevance"] for r in grades if r["query_id"] == q} for q in runs
}
for judged in labels.values():
    ids.update(judged)
data = dict(
    totals=[len({k.split("#")[0] for k in docs}), len(docs), len(queries), len(grades)],
    charts=[
        Counter(facets[d["title"]][field] for d in docs.values()).most_common()
        for field in ("topic", "article_type")
    ],
    questions={r["query_id"]: r["text"] for r in queries if r["query_id"] in runs},
    labels=labels,
    docs={k: {**docs[k], **facets[docs[k]["title"]]} for k in sorted(ids)},
)
(HERE / "data.js").write_text(
    "const data = " + json.dumps(data, ensure_ascii=False) + ";\n"
)
