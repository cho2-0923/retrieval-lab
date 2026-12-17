import streamlit as st
from core import workspace
from core.data import sort_id
from core.judgments import read
from views.indexing import ensure
from views.common import question, pick, body, review, go


PAGE_SIZE = 25


def move_page(delta):
    st.session_state.chunk_page += delta


def pagination(count, previous):
    s = st.session_state
    pages = (count + PAGE_SIZE - 1) // PAGE_SIZE
    if previous is None or "chunk_page" not in s:
        s.chunk_page = min(previous or 1, pages)
    page = min(max(s.chunk_page, 1), pages)
    if page != s.chunk_page:
        s.chunk_page = page
    start = (page - 1) * PAGE_SIZE
    st.markdown(
        f"**{start + 1:,}–{min(start + PAGE_SIZE, count):,}** / {count:,}개　·　{page} / {pages}페이지"
    )
    if pages > 1:
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.button(
                "이전",
                key="prev_chunk",
                disabled=page == 1,
                on_click=move_page,
                args=(-1,),
            )
            st.number_input(
                "페이지 번호",
                min_value=1,
                max_value=pages,
                step=1,
                key="chunk_page",
                width=130,
                label_visibility="collapsed",
            )
            st.button(
                "다음",
                key="next_chunk",
                disabled=page == pages,
                on_click=move_page,
                args=(1,),
            )
        st.caption(f"페이지 번호를 입력하고 Enter를 누르세요. 1–{pages}페이지")
    return page


def render(docs, questions, grades):
    s = st.session_state
    q = question(questions)
    edits = read()
    g = grades[q] | edits.get(q, {})
    sources = {
        "원본": docs,
        **{k: v for k, v in ensure().items() if isinstance(v, dict)},
    }
    if len(sources) == 1:
        st.info("색인 연결이 없어 원본만 표시합니다.")
    old = s.get("browse", {})
    rev = s.get("filter_rev", 0)
    scopes = ["전체 청크", "판정된 청크", "관련 청크"]
    view = st.segmented_control(
        "표시 범위",
        scopes,
        key=f"range_{rev}",
        default=old.get("view", scopes[0]),
        required=True,
    )
    st.caption(
        f"Q{q} 기준 · 전체 청크는 질문과 무관하게 모두 표시합니다. 판정된 청크는 0점 포함 {len(g)}개, 관련 청크는 1점 이상 {sum(v > 0 for v in g.values())}개입니다."
    )
    a, b, c = st.columns([2, 1, 1])
    term = a.text_input(
        "제목·본문 검색", old.get("term", ""), key=f"term_{rev}"
    ).strip()
    post = b.text_input(
        "게시글 ID", old.get("post", ""), key=f"post_{rev}", placeholder="예: 64649"
    ).strip()
    chunk = c.text_input(
        "청크 ID", old.get("chunk", ""), key=f"chunk_{rev}", placeholder="예: 64649#3"
    ).strip()
    a, b, c, d = st.columns([2, 1, 1, 1])
    source = a.selectbox(
        "데이터 출처",
        list(sources),
        key=f"source_{rev}",
        index=list(sources).index(old["source"]) if old.get("source") in sources else 0,
    )
    data = sources[source]
    f = {}
    for col, key, label in [(b, "topic", "주제"), (c, "article_type", "문서 유형")]:
        with col:
            f[key] = pick(
                label,
                [None] + sorted({v[key] for v in data.values() if v.get(key)}),
                old.get(key),
                lambda v: v or "전체",
                key=f"{key}_{rev}",
            )
    if d.button("필터 초기화"):
        go("문서 탐색", browse={}, filter_rev=rev + 1)
    current = dict(
        view=view,
        question=q if view != scopes[0] else None,
        term=term,
        post=post,
        chunk=chunk,
        source=source,
        **f,
    )
    same = all(old.get(k) == v for k, v in current.items())
    s.browse = current
    ids = sorted(
        [
            k
            for k, row in data.items()
            if (
                view == scopes[0]
                or (view == scopes[1] and k in g)
                or (view == scopes[2] and g.get(k, 0) > 0)
            )
            and (not post or k.split("#")[0] == post)
            and (not chunk or chunk == k)
            and term.casefold()
            in (row.get("title", "") + " " + row.get("text", "")).casefold()
            and all(not v or row.get(key) == v for key, v in f.items())
        ],
        key=lambda k: sort_id(k)
        if k.replace("#", "").isdigit() and k.count("#") == 1 and all(k.split("#"))
        else (float("inf"), k),
    )
    if not ids:
        st.info("일치하는 문단이 없습니다. 필터를 확인하세요.")
        return
    a, b = st.columns([2, 3])
    with a.container(border=True):
        page = pagination(len(ids), old.get("page") if same else None)
        current["page"] = page
        subset = ids[PAGE_SIZE * (page - 1) : PAGE_SIZE * page]
        with st.container(height=455):
            k = st.radio(
                "청크 목록",
                subset,
                index=subset.index(old["id"])
                if same and old.get("id") in subset
                else 0,
                format_func=lambda v: f"{v}　{data[v].get('title', '제목 없음')} · {str(g[v]) + '점' if v in g else '미판정'}",
            )
        current["id"] = k
    with b.container(border=True):
        row = data[k]
        if not row.get("title") or not row.get("text"):
            st.warning("제목 또는 본문 누락")
            st.json(row)
            return
        body(k, row, term)
        st.code(k, language=None)
        related = [i for i in questions if k in grades[i] or k in edits.get(i, {})]
        with st.expander(f"연결된 평가 질문 {len(related)}개"):
            for i in related:
                if st.button(f"Q{i} · {questions[i]}", key="related" + i):
                    review(i, target=k, review_tab="정답지")
        if st.button("같은 문서 모아보기"):
            go(
                "문서 탐색",
                filter_rev=rev + 1,
                browse={"post": k.split("#")[0], "source": source},
            )
        st.caption(f"Q{q} · 추가해도 점수는 자동으로 변경되지 않습니다.")
        if st.button(
            "이 질문에 추가하고 검수 →", type="primary", disabled=k not in docs
        ):
            workspace.update(q, "add", k)
            review(q, target=k, review_tab="직접 추가")
        if st.button("검수로 돌아가기"):
            review(q)
