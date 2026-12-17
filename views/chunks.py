import streamlit as st
from core import workspace
from core.data import sort_id
from core.judgments import read
from views.indexing import ensure
from views.common import question, pick, body, review, go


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
    a, b, c = st.columns([2, 1, 1])
    term = a.text_input("제목·본문 검색", old.get("term", "")).strip()
    post = b.text_input("게시글 ID", old.get("post", "")).strip()
    chunk = c.text_input("청크 ID", old.get("chunk", "")).strip()
    a, b, c, d = st.columns([2, 1, 1, 1])
    source = a.selectbox(
        "데이터 출처",
        list(sources),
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
            )
    if d.button("필터 초기화"):
        go("문서 탐색", browse={})
    current = dict(term=term, post=post, chunk=chunk, source=source, **f)
    same = all(old.get(k) == v for k, v in current.items())
    s.browse = current
    ids = sorted(
        [
            k
            for k, row in data.items()
            if (not post or k.split("#")[0] == post)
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
        n = (len(ids) + 24) // 25
        page = pick(
            f"{len(ids):,}개 · 페이지당 25개",
            list(range(1, n + 1)),
            old.get("page") if same else 1,
            lambda i: f"{i} / {n}",
        )
        current["page"] = page
        subset = ids[25 * (page - 1) : 25 * page]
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
            go("문서 탐색", browse={"post": k.split("#")[0], "source": source})
        st.caption(f"Q{q} · 추가해도 점수는 자동으로 변경되지 않습니다.")
        if st.button(
            "이 질문에 추가하고 검수 →", type="primary", disabled=k not in docs
        ):
            workspace.update(q, "add", k)
            review(q, target=k, review_tab="직접 추가")
        if st.button("검수로 돌아가기"):
            review(q)
