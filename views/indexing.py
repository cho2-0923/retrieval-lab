from datetime import datetime
import streamlit as st
from elasticsearch import ApiError, TransportError
from config import client, BM, VEC
from core.indexing import snapshot
from views.common import go
from views.judgments import scope_dialog


def check():
    indices, meta = {}, {}
    try:
        with client() as es:
            for idx in (BM, VEC):
                try:
                    indices[idx] = snapshot(es, idx)
                    info = es.indices.get(index=idx)[idx]
                    props = info["mappings"].get("properties", {})
                    analyzer = (
                        info["settings"]["index"]
                        .get("analysis", {})
                        .get("tokenizer", {})
                    )
                    meta[idx] = (props, analyzer)
                except (ApiError, TransportError) as exc:
                    code = getattr(exc, "status_code", None)
                    indices[idx] = {
                        401: "인증 실패 · ES_PASSWORD 확인",
                        403: "읽기 권한 확인",
                        404: "색인 없음",
                    }.get(code, "연결 실패 · 로컬 ES 실행 상태 확인")
    except ValueError as exc:
        indices = {idx: str(exc) for idx in (BM, VEC)}
    return indices, meta


def ensure(refresh=False):
    s = st.session_state
    if refresh or "indices" not in s:
        s.indices, s.metadata = check()
        s.checked = datetime.now().strftime("%m.%d %H:%M:%S")
    return s.indices


def readiness(docs, indices):
    if any(
        isinstance(indices.get(idx), str) or not indices.get(idx) for idx in (BM, VEC)
    ):
        st.warning("검색 준비 불가 · 두 색인의 연결과 문서 등록 상태를 확인하세요.")
    elif any(indices[idx] != docs for idx in (BM, VEC)):
        st.warning("데이터 확인 필요 · 색인 관리에서 원본과 다른 문단을 확인하세요.")
    else:
        st.success(
            "데이터 검증 완료 · 두 색인의 문단 ID와 저장 필드가 원본과 일치합니다."
        )
    st.caption(
        st.session_state.get(
            "last_search",
            "모델 연결 미확인 · 검색 실험실에서 검색을 실행하면 이 세션의 결과가 표시됩니다.",
        )
    )


def differences(docs, actual):
    def changed(fields):
        return sorted(
            k
            for k in docs.keys() & actual.keys()
            if any(docs[k].get(f) != actual[k].get(f) for f in fields)
        )

    return {
        "청크 ID 누락": sorted(docs.keys() - actual.keys()),
        "추가 청크": sorted(actual.keys() - docs.keys()),
        "제목·본문 차이": changed(["title", "text"]),
        "주제·유형 차이": changed(["topic", "article_type"]),
    }


def render(docs, questions, grades):
    s = st.session_state
    indices = ensure(st.button("색인 다시 점검", icon=":material/refresh:"))
    st.caption(
        f"마지막 확인 {s.checked} · 저장 필드와 매핑 기준입니다. 벡터 값과 모델 API는 검사하지 않습니다."
    )
    readiness(docs, indices)
    diffs = {}
    for col, idx, name in zip(st.columns(2), [BM, VEC], ["BM25", "벡터"]):
        with col.container(border=True):
            st.subheader(name + " 인덱스")
            st.caption(idx)
            actual = indices[idx]
            if isinstance(actual, str):
                st.warning(actual)
                continue
            st.metric("색인 청크", f"{len(actual):,} / {len(docs):,}")
            st.progress(min(1.0, len(actual) / len(docs)))
            props, tokens = s.metadata[idx]
            if idx == BM:
                st.write(
                    "토크나이저 · "
                    + ", ".join(t.get("type", "—") for t in tokens.values())
                )
                st.write(
                    "제목 / 본문 · "
                    + " / ".join(
                        props.get(k, {}).get("analyzer", "기본")
                        for k in ["title", "text"]
                    )
                )
            else:
                v = props.get("embedding", {})
                st.write(
                    f"설정 모델 BGE-M3 · {v.get('dims', '—')}차원 · {v.get('similarity', '—')}"
                )
                if v.get("dims") != 1024 or v.get("similarity") != "cosine":
                    st.warning("벡터 매핑을 확인하세요.")
            st.caption(
                "주제 / 유형 · "
                + " / ".join(
                    props.get(k, {}).get("type", "없음")
                    for k in ["topic", "article_type"]
                )
            )
            diffs[idx] = differences(docs, actual)
            if not any(diffs[idx].values()):
                st.success("청크 ID와 저장 필드 일치")
            else:
                st.warning("정합성 상세 내역을 확인하세요.")
    with st.container(border=True):
        st.subheader("데이터 정합성")
        if diffs:
            st.dataframe(
                [
                    {
                        "점검 항목": key,
                        **{
                            label: len(diffs[idx][key]) if idx in diffs else None
                            for label, idx in [("BM25", BM), ("벡터", VEC)]
                        },
                    }
                    for key in next(iter(diffs.values()))
                ],
                hide_index=True,
                width="stretch",
            )
            for idx, diff in diffs.items():
                for field, ids in diff.items():
                    if ids:
                        k = st.selectbox(f"{idx} · {field}", ids)
                        if st.button("문단 열기", key=idx + field):
                            go(
                                "문서 탐색",
                                browse={
                                    "source": idx if k in indices[idx] else "원본",
                                    "chunk": k,
                                },
                            )
        else:
            st.info("연결을 복구하거나 원본을 탐색하세요.")
        if len(diffs) == 2 and not any(any(group.values()) for group in diffs.values()):
            st.info(
                "두 색인의 청크 ID와 저장 필드가 원본과 일치합니다. 다음으로 검수할 질문을 선택하세요."
            )
        st.caption(
            "검수 대상 설정에서 질문을 고릅니다. 원본 문서 탐색에서는 질문과 관계없이 전체 문단을 볼 수 있습니다."
        )
        a, b, c = st.columns(3)
        if a.button("검수 대상 설정", type="primary", width="stretch"):
            scope_dialog(questions)
        if b.button("대시보드로 이동", width="stretch"):
            go("대시보드")
        if c.button("원본 문서 탐색", width="stretch"):
            go("문서 탐색", browse={})
    with st.expander("터미널 색인 명령 보기"):
        st.caption(
            "먼저 점검한 뒤 누락된 인덱스에만 실행하세요. 기존 문서의 내용 차이는 별도 확인이 필요합니다."
        )
        st.code(
            "uv run python cli.py check\nuv run python cli.py index --index bm25\nuv run python cli.py index --index vector",
            "bash",
        )
