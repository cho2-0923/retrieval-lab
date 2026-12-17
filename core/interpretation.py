"""Explain measured ranks without guessing why a model returned them."""

from core.evaluation import metrics


def explain_rank(r):
    a, b, f, last = (r[k] for k in ("BM25", "kNN", "RRF", "리랭킹"))
    if not a and not b:
        return (
            "후보 누락",
            "두 검색 방식 모두 이 문단을 상위 10개에서 찾지 못했습니다. 필터와 유사도 제한을 확인하세요. 후보에 없으면 리랭킹에서도 찾을 수 없습니다.",
        )
    if a and b:
        start = f"BM25 {a}위, kNN {b}위로 두 방식 모두 찾았습니다."
    else:
        start = f"{'BM25' if a else 'kNN'}에서만 {a or b}위로 찾았습니다."
    if not f:
        return (
            "결합 단계에서 제외",
            start
            + " 두 목록을 합친 뒤 상위 10개에서 빠졌습니다. RRF 가중치와 다른 후보 순위를 확인하세요.",
        )
    if not last:
        return (
            "최종 결과에서 제외",
            start + f" 결합 후 {f}위였지만 최종 목록에는 없습니다.",
        )
    if f == last:
        end = f"결합 후와 재정렬 후 모두 {last}위입니다."
    else:
        end = f"결합 후 {f}위에서 재정렬 후 {last}위로 {abs(f - last)}계단 " + (
            "올랐습니다." if f > last else "내려갔습니다."
        )
    return (
        "최종 1위" if last == 1 else f"최종 {last}위 · 앞에 다른 문단 {last - 1}개"
    ), start + " " + end


def explain_stage(hits, grades):
    total = sum(v > 0 for v in grades.values())
    if not total:
        return "정답지에 관련 문단이 없어 검색 성능을 판단할 수 없습니다. 먼저 정답지를 검수하세요."
    first = [i for i, h in enumerate(hits[:10], 1) if grades.get(h["_id"], 0) > 0]
    if not first:
        return f"등록된 근거 {total}개 중 상위 10개에서 찾은 문단이 없습니다. 미판정 결과에 답이 있는지도 확인하세요."
    pos = first[0]
    result = f"근거 {total}개 중 {len(first)}개를 찾았고 첫 근거는 {pos}위입니다."
    if pos > 1:
        result += f" 첫 근거보다 앞에 다른 문단이 {pos - 1}개 있습니다."
    if total > 10:
        result += f" 상위 10개만 평가하므로 Recall@10은 최대 10/{total} = {10 / total:.4f}입니다."
    return result


def comparison_rows(before, after, grades=None):
    rows = []
    for name in before["stages"]:
        a, b = [
            metrics(r["stages"][name], grades)
            if grades is not None
            else r["scores"][name]
            for r in (before, after)
        ]
        cells = {}
        for key, x in a.items():
            y = b[key]
            delta = y - x
            state = "동일" if abs(delta) < 1e-12 else "개선" if delta > 0 else "악화"
            cells[key] = (x, y, delta, state)
        rows.append((name, cells))
    return rows


def explain_change(cells):
    """Translate the reciprocal rank back into the first matching position."""
    old, new, _, direction = cells["RR@10"]
    recall = cells["Recall@10"][3]
    if direction == "동일":
        if recall != "동일":
            return "첫 근거 순위는 같고, 상위 10개에서 찾은 근거 비율이 달라졌습니다."
        return "첫 근거 순위와 발견 비율은 같지만 관련도에 따른 순서가 달라졌습니다."
    if not old:
        return f"이전에는 상위 10개에 근거가 없었고 이번에는 {round(1 / new)}위에서 처음 찾았습니다."
    if not new:
        return f"이전에는 {round(1 / old)}위에서 처음 찾았지만 이번에는 상위 10개에 근거가 없습니다."
    a, b = round(1 / old), round(1 / new)
    text = f"첫 근거가 {a}위에서 {b}위로 " + (
        "올랐습니다." if b < a else "내려갔습니다."
    )
    if recall == "동일":
        text += " 찾은 근거의 비율은 그대로입니다."
    return text
