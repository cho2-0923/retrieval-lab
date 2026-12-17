import streamlit as st
from elasticsearch import ApiError, TransportError
from core.data import load
from core import workspace
from components.layout import style
from views import overview, chunks, judgments, experiment, history, indexing

st.set_page_config(page_title="Retrieval Lab · MIRACL", layout="wide")
style()
pages = {
    "대시보드": (overview, "dashboard"),
    "문서 탐색": (chunks, "article"),
    "정답지 검수": (judgments, "fact_check"),
    "검색 실험실": (experiment, "science"),
    "실험 기록 및 비교": (history, "bar_chart"),
    "색인 관리": (indexing, "database"),
}
s = st.session_state
s.setdefault("page", "대시보드")
s.setdefault("qid", "1192")
with st.sidebar:
    st.subheader("Retrieval Lab", anchor=False)
    for name, (_, icon) in pages.items():
        if name in ("대시보드", "문서 탐색", "검색 실험실", "색인 관리"):
            st.caption(
                {
                    "대시보드": "OVERVIEW",
                    "문서 탐색": "DATA",
                    "검색 실험실": "EVALUATION",
                    "색인 관리": "SYSTEM",
                }[name]
            )
        st.button(
            name,
            key="nav_" + name,
            icon=f":material/{icon}:",
            width="stretch",
            type="primary" if s.page == name else "secondary",
            on_click=s.update,
            args=({"page": name},),
        )
    st.divider()
    st.write("**MIRACL Korean**")
    st.caption("한국어 위키백과 · 개발 데이터셋")
st.title(s.page)
try:
    if s.page != "정답지 검수":
        s.pop("previous_review", None)
    s.work = workspace.review_state()
    s.records = workspace.records()
    if notice := s.pop("notice", None):
        st.success(notice)
    pages[s.page][0].render(*load())
except TransportError:
    st.error("Elasticsearch 연결 실패 · https://localhost:9200 실행 상태를 확인하세요.")
except ApiError as e:
    st.error(
        f"Elasticsearch {e.status_code} · {e.error} · 인증, 색인, 분석기 설정을 확인하세요."
    )
except (ValueError, RuntimeError, OSError, KeyError) as e:
    st.error(f"{type(e).__name__} · {e} · 데이터 파일과 API 응답을 확인하세요.")
