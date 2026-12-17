import streamlit as st
from config import BM, VEC, client
from core.indexing import snapshot, audit
from elasticsearch import ApiError, TransportError


def check():
    state = {}
    with client() as es:
        for idx in [BM, VEC]:
            try:
                state[idx] = snapshot(es, idx)
            except (ApiError, TransportError) as e:
                state[idx] = str(getattr(e, "status_code", None) or type(e).__name__)
    return state


def render(docs, questions, grades):
    for col, name, n in zip(
        st.columns(3),
        ["원본 청크", "평가 질문", "원본 판정"],
        [len(docs), len(questions), sum(map(len, grades.values()))],
    ):
        col.metric(name, f"{n:,}", border=True)
    st.subheader("Elasticsearch 색인 점검")
    if (
        st.button("연결 및 데이터 다시 확인", icon=":material/refresh:")
        or "indices" not in st.session_state
    ):
        st.session_state.indices = check()
    for idx, actual in st.session_state.indices.items():
        with st.container(border=True):
            st.write(idx)
            if isinstance(actual, str):
                st.warning(
                    {
                        "404": "색인이 없습니다. 터미널에서 python cli.py index를 실행하세요.",
                        "401": "인증 실패 · .env의 ES_PASSWORD를 확인하세요.",
                        "403": "인덱스 읽기 권한을 확인하세요.",
                    }.get(
                        actual,
                        f"{actual} · https://localhost:9200에서 Elasticsearch가 실행 중인지 확인하세요.",
                    )
                )
                continue
            diff = audit(docs, actual)
            st.metric("색인 청크", len(actual))
            if any(diff.values()):
                st.json(diff)
            else:
                st.success("모든 청크 ID와 제목, 본문, 분류가 원본과 일치합니다.")
    st.caption(
        "색인 점검은 벡터를 제외한 저장 필드를 비교합니다. 각 인덱스의 본문은 청크 탐색에서 확인하세요."
    )
