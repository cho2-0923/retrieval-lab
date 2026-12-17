"""Inspect a ranked chunk without leaving the active experiment."""

import streamlit as st

from core.evaluation import ranks
from core.interpretation import explain_rank
from views.common import body, review, hits_by_id


def grade_text(grades, k):
    return f"{grades[k]}점" if k in grades else "미판정"


def describe(stages, grades, k):
    r = ranks(stages, k)
    if not grades.get(k):
        return f"{grade_text(grades, k)} · 이 판정에서는 평가 근거로 집계하지 않습니다."
    title, detail = explain_rank(r)
    return f"{grade_text(grades, k)} · {title} — {detail}"


def dismiss():
    st.session_state.table_rev = st.session_state.get("table_rev", 0) + 1


def review_source(k, contexts):
    """Prefer the latest search, then the previous search, then the answer key."""
    for name, stages, _ in reversed(contexts):
        if k in hits_by_id(stages):
            return "검색 후보", name == "이전"
    return "정답지", False


@st.dialog("청크 본문", width="large", on_dismiss=dismiss)
def inspect_chunk(k, docs, contexts, review_q):
    for name, stages, grades in contexts:
        st.write(f"**{name}** · {describe(stages, grades, k)}")
    source = docs.get(k)
    if review_q:
        for _, stages, _ in reversed(contexts):
            if k in (hits := hits_by_id(stages)):
                source = hits[k]
                break
    if source:
        body(k, source)
        if review_q and k not in docs:
            st.warning("원본 데이터에 없는 청크입니다. 색인 관리에서 확인하세요.")
        elif review_q:
            tab, previous = review_source(k, contexts)
            if previous:
                st.caption(
                    "직전 검색에서만 발견한 청크입니다. 직전 검색 후보에서 검수합니다."
                )
            if review_q not in st.session_state.work["scope"]:
                st.caption(f"검수를 시작하면 질문 {review_q}이 검수 범위에 추가됩니다.")
            if st.button("이 청크 검수하기", type="primary", width="stretch"):
                dismiss()
                review(
                    review_q,
                    target=k,
                    review_tab=tab,
                    previous_review=review_q if previous else None,
                )
    else:
        st.warning(f"{k} · 현재 데이터셋에 본문이 없습니다.")


def chunk_table(rows, docs, key, contexts, *, review_q=None):
    st.caption("표에서 청크 ID를 클릭하면 본문과 판정을 확인할 수 있습니다.")
    state = st.session_state
    event = st.dataframe(
        rows,
        key=f"{key}_{state.get('table_rev', 0)}",
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-cell",
        column_config={"청크 ID": st.column_config.TextColumn("청크 ID ↗", width=115)},
    )
    cells = event.selection.cells
    if cells:
        index, column = cells[0]
        if column == "청크 ID" and 0 <= index < len(rows):
            k = rows[index]["청크 ID"]
            inspect_chunk(k, docs, contexts, review_q)


def trace_summary(stages, grades):
    keys = {k for k, v in grades.items() if v > 0}
    if not keys:
        return "관련도 1점 이상인 근거가 없어 누락 여부를 판단할 수 없습니다."
    found = {
        n: keys.intersection(h["_id"] for h in hits[:10]) for n, hits in stages.items()
    }
    pool = found["BM25"] | found["kNN"]
    fused = found["RRF"]
    final = found["리랭킹"]
    return (
        f"근거 {len(keys)}개 중 최종 {len(final)}개 발견 · "
        f"두 검색 모두 누락 {len(keys - pool)}개 · 결합에서 제외 {len(pool - fused)}개 · "
        f"재정렬에서 제외 {len(fused - final)}개"
    )


def diagnosis(r, grades, k):
    if not grades.get(k):
        return "근거 아님" if k in grades else "미판정"
    if not r["리랭킹"]:
        return explain_rank(r)[0]
    missing = [n for n in ("BM25", "kNN") if not r[n]]
    if missing:
        return f"{missing[0]} 누락 · 최종 {r['리랭킹']}위"
    if r["리랭킹"] > 1:
        return f"최종 순위 앞에 {r['리랭킹'] - 1}개"
    return "최종 1위"


def evidence_comparison(docs, contexts, key, *, review_q=None):
    keys = sorted({k for _, _, g in contexts for k, v in g.items() if v > 0})
    if not keys:
        return
    st.subheader("근거별 누락과 순위 변화")
    st.caption(
        "관련도 1~3점이 근거입니다. ‘밖’은 해당 단계의 상위 10개에 없다는 뜻입니다. 리랭킹이 최종 순위입니다."
    )
    for name, stages, grades in contexts:
        st.write(f"**{name}** · {trace_summary(stages, grades)}")
    rows = []
    for k in keys:
        for name, stages, grades in contexts:
            r = ranks(stages, k)
            rows.append(
                {
                    "청크 ID": k,
                    "실험": name,
                    "관련도": grade_text(grades, k),
                    **{
                        ("최종 · 리랭킹" if n == "리랭킹" else n): f"{v}위"
                        if v
                        else "밖"
                        for n, v in r.items()
                    },
                    "진단": diagnosis(r, grades, k),
                }
            )
    chunk_table(rows, docs, key, contexts, review_q=review_q)
