import streamlit as st
from views.common import filters, body, select_doc
from core.data import sort_id
from views.overview import check


def render(docs, questions, grades):
    if "indices" not in st.session_state:
        st.session_state.indices = check()
    sources = {k: v for k, v in st.session_state.indices.items() if isinstance(v, dict)}
    if not sources:
        st.info(
            "원본 데이터로 탐색 중입니다. 연결 후 현황 화면에서 색인을 다시 확인하세요."
        )
    sources["원본 데이터"] = docs
    source = st.selectbox("데이터 출처", list(sources))
    data = sources[source]
    a, b, c = st.columns([2, 1, 1])
    term = a.text_input("제목·본문 검색").strip().casefold()
    post = b.text_input("게시글 ID", placeholder="64649").strip()
    chunk = c.text_input("청크 ID", placeholder="64649#3").strip()
    f = filters(data)
    ids = sorted(
        [
            k
            for k, d in data.items()
            if (not post or k.split("#")[0] == post)
            and (not chunk or k == chunk)
            and term in (d["title"] + " " + d["text"]).casefold()
            and all(not v or d.get(key) == v for key, v in f.items())
        ],
        key=sort_id,
    )
    if not ids:
        st.info("조건에 맞는 청크가 없습니다.")
        return
    n = (len(ids) + 24) // 25
    page = st.selectbox(
        f"{len(ids):,}개 청크 · 페이지당 25개",
        range(1, n + 1),
        format_func=lambda i: f"{i} / {n}",
        key=str((term, post, chunk, source, f)),
        width=180,
    )
    subset = ids[25 * (page - 1) : 25 * page]
    event = st.dataframe(
        [
            {"청크 ID": k, "제목": data[k]["title"], "본문": data[k]["text"][:90]}
            for k in subset
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=str((source, subset)),
        width="stretch",
    )
    id = (
        subset[event.selection.rows[0]]
        if event.selection.rows
        else select_doc(subset, data)
    )
    body(id, data[id])
