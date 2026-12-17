from math import log2


def metrics(hits, grades):
    def dcg(values):
        return sum(g / log2(i + 2) for i, g in enumerate(values[:10]))

    found = [grades.get(h["_id"], 0) for h in hits[:10]]
    ranks = [i for i, g in enumerate(found, 1) if g > 0]
    ideal = dcg(sorted(grades.values(), reverse=True))
    return {
        "Recall@10": len(ranks) / max(1, sum(g > 0 for g in grades.values())),
        "RR@10": 1 / ranks[0] if ranks else 0.0,
        "nDCG@10": dcg(found) / ideal if ideal else 0.0,
    }


def ranks(stages, id):
    return {
        name: next((i for i, h in enumerate(hits, 1) if h["_id"] == id), None)
        for name, hits in stages.items()
    }
