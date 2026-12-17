import streamlit as st
from views.common import body, question, hits_by_id, select_doc
from core.judgments import save, read
from core.data import sort_id


def render(docs, questions, grades):
    q = question(questions)
    original = grades[q]
    edits = read().get(q, {})
    current = original | edits
    hits = hits_by_id(st.session_state.get("runs", {}).get(q, [({}, {})])[-1][1])
    all_docs = docs | hits
    if st.session_state.pop("saved", False):
        st.success("판정을 반영했습니다. 실험 화면의 지표도 다시 계산됩니다.")
    st.dataframe(
        [
            {
                "청크 ID": k,
                "제목": all_docs[k]["title"],
                "원본": original.get(k),
                "현재": current.get(k),
                "검색 후보": "포함" if k in hits else "—",
            }
            for k in sorted(current, key=lambda k: (-current[k], sort_id(k)))
        ],
        hide_index=True,
        width="stretch",
    )
    left, right = st.columns(2)
    with left:
        st.subheader("정답지 근거")
        if current:
            keys = sorted(current, key=lambda k: -current[k])
            ref = st.selectbox(
                "등록 청크", keys, format_func=lambda k: f"{k} · {current[k]}점"
            )
            body(ref, all_docs[ref])
    with right:
        st.subheader("판정할 청크")
        options = {"전체 청크": all_docs, "등록 청크": current}
        if hits:
            options = {"최근 검색 결과": hits, **options}
        source = st.radio("후보 범위", list(options), horizontal=True)
        if not options[source]:
            return
        id = select_doc(options[source], all_docs)
        body(id, all_docs[id])
        st.caption(
            f"원본 {original.get(id, '미판정')}  ·  현재 {current.get(id, '미판정')}"
        )
        value = st.radio(
            "관련도",
            [0, 1, 2, 3],
            index=current.get(id),
            horizontal=True,
            key=str((q, id, current.get(id))),
        )
        a, b = st.columns(2)
        apply = a.button("판정 저장", disabled=value is None, type="primary")
        restore = b.button("원본 복원", disabled=id not in edits)
        if apply or restore:
            save(q, id, None if restore or value == original.get(id) else value)
            st.session_state.saved = True
            st.rerun()
