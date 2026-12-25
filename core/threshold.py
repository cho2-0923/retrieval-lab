"""Compare observed top-k lists, including snapshots saved before this feature."""


def cosine(hit):
    # Unboosted cosine dense_vector scores in this index are (1 + cosine) / 2.
    return 2 * hit["_score"] - 1


def limit(value):
    return "제한 없음" if value is None else f"{value:g}"


def analyze(a, b, grades):
    x, y = a["settings"], b["settings"]
    if x.get("similarity") == y.get("similarity"):
        return None
    left, right = a["stages"], b["stages"]
    if "kNN" not in left or "kNN" not in right:
        return None
    before, after = [{h["_id"]: h for h in s["kNN"]} for s in (left, right)]
    lost = before.keys() - after.keys()
    gained = after.keys() - before.keys()
    other = any(x.get(k) != y.get(k) for k in (x.keys() | y.keys()) - {"similarity"})
    ga, gb = (a["grades"], b["grades"]) if grades is None else (grades, grades)
    title = f"{limit(x.get('similarity'))} → {limit(y.get('similarity'))}"
    note = (
        f"최소 코사인 유사도 {title} · kNN {len(before)}개 → {len(after)}개 "
        f"(이탈 {len(lost)}개, 진입 {len(gained)}개). "
    )
    if other or ga != gb:
        note += "다른 설정이나 판정도 달라 임계값만의 효과로 볼 수 없습니다."
    else:
        evidence = {k for k, v in ga.items() if v > 0}
        if not evidence:
            note += "관련도 1점 이상인 근거가 없어 누락 여부를 판단할 수 없습니다."
        else:
            final = {h["_id"] for h in right.get("리랭킹", [])}
            missing = lost & evidence
            note += f"등록 근거 {len(evidence)}개 중 kNN에서 {len(evidence & before.keys())}개 → {len(evidence & after.keys())}개를 찾았습니다."
            if missing:
                retained = len(missing & final)
                note += f" kNN에서 빠진 근거는 {len(missing)}개입니다."
                if retained:
                    note += f" 이 중 {retained}개는 BM25를 통해 최종 결과에 남았습니다."
                if missing - final:
                    note += f" {len(missing - final)}개는 최종 결과에도 없습니다."
            elif lost:
                note += " 빠진 청크 중 등록 근거는 없습니다."
            elif not gained:
                note += " 반환된 청크 구성은 같습니다."
    if not after:
        note += " B의 kNN 결과가 비었습니다. 임계값을 낮추거나 필터를 확인하세요."
    if y.get("wb") == 0:
        note += " B의 kNN 가중치가 0이어서 RRF에 반영되지 않습니다."
    return note


def detail_rows(left, right, ga, gb):
    def index(stages, stage):
        return {h["_id"]: (i, h) for i, h in enumerate(stages[stage], 1)}

    a, b = [index(s, "kNN") for s in (left, right)]
    fa, fb = [index(s, "리랭킹") for s in (left, right)]

    def rank(table, k):
        return str(table[k][0]) if k in table else "—"

    def score(table, k):
        return f"{cosine(table[k][1]):.5f}" if k in table else "—"

    rows = []
    for k in sorted(a | b, key=lambda k: (k in a and k in b, k not in a)):
        rows.append(
            {
                "청크 ID": k,
                "kNN 변화": "이탈" if k not in b else "진입" if k not in a else "유지",
                "관련도": str(ga.get(k, "미판정"))
                if ga == gb
                else f"{ga.get(k, '미판정')} → {gb.get(k, '미판정')}",
                "코사인 A": score(a, k),
                "코사인 B": score(b, k),
                "kNN 순위": f"{rank(a, k)} → {rank(b, k)}",
                "최종 순위": f"{rank(fa, k)} → {rank(fb, k)}",
            }
        )
    return rows
