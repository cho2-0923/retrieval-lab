import streamlit as st
from core.threshold import analyze, detail_rows
from components.chunk_inspection import chunk_table


def show_threshold(docs, a, b, grades, key, review_q=None):
    note = analyze(a, b, grades)
    if not note:
        return
    ga, gb = (a["grades"], b["grades"]) if grades is None else (grades, grades)
    left, right = a["stages"], b["stages"]
    with st.container(border=True):
        st.subheader("임계값 전후 비교")
        st.write(note)
        if review_q and a["settings"].get("similarity") is None:
            st.caption(
                "아래 근거 청크 순위와 검색 성능은 B 기준입니다. 두 실행의 지표는 ‘직전 실험과 비교’에서 확인하세요."
            )
        st.caption(
            ("A = 직전 실행 · B = 현재 실행 · " if review_q else "")
            + "각 실행의 kNN 상위 10개 기준입니다. 이탈은 A에만, 진입은 B에만 있는 청크입니다. "
            "—는 해당 목록에 없다는 뜻입니다. 코사인은 검색 점수에서 환산한 근삿값입니다."
        )
        rows = detail_rows(left, right, ga, gb)
        if rows:
            contexts = [
                ("이전" if review_q else "A", left, ga),
                ("현재" if review_q else "B", right, gb),
            ]
            chunk_table(rows, docs, key, contexts, review_q=review_q)
