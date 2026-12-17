def fuse(a, b, wa, wb):
    scores = {}
    for hits, w in [(a, wa), (b, wb)]:
        if not w:
            continue
        for rank, h in enumerate(hits, 1):
            row = scores.setdefault(h["_id"], {**h, "_score": 0.0})
            row["_score"] += w / (60 + rank)
    return sorted(scores.values(), key=lambda h: -h["_score"])[:10]
