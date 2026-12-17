import streamlit as st
from elasticsearch import ApiError, TransportError
from core.data import load
from views import overview, chunks, judgments, experiment

st.set_page_config(page_title="검색 검증실 · MIRACL", layout="wide")
pages = {
    "데이터 및 색인 현황": overview,
    "청크 탐색": chunks,
    "질문 및 정답지 관리": judgments,
    "검색 실험 및 평가": experiment,
}
with st.sidebar:
    st.caption("MIRACL  /  KOREAN")
    st.title("검색 검증실")
    page = st.radio("메뉴", list(pages), label_visibility="collapsed")
    st.divider()
    st.caption("BGE-M3  ·  Nori  ·  Elasticsearch 8")
    st.caption("질문별 최근 두 실험을 현재 세션에 보관합니다.")
st.title(page)
try:
    pages[page].render(*load())
except TransportError:
    st.error(
        "Elasticsearch에 연결하지 못했습니다. https://localhost:9200 실행 상태를 확인하세요."
    )
except ApiError as e:
    st.error(
        f"Elasticsearch {e.status_code} · {e.error} · 인증, 색인, 분석기 설정을 확인하세요."
    )
except (ValueError, RuntimeError, OSError, KeyError, TypeError) as e:
    st.error(f"{type(e).__name__} · {e} · 데이터 파일과 API 응답을 확인하세요.")
