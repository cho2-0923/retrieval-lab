import streamlit as st
from config import client
from core.pipeline import run
from core.judgments import read
from core.evaluation import metrics, ranks
from views.common import filters, question, body, hits_by_id


def render(docs, questions, grades):
    q = question(questions)
    s = st.session_state
    history = s.setdefault("runs", {}).setdefault(q, [])
    prev = s.get("settings", {})
    with st.container(border=True):
        a, b, c, d = st.columns(4)
        synonyms = a.toggle(
            "동의어 확장", prev.get("synonyms", False), help="병원 → 병원, 산원"
        )
        candidates = b.number_input(
            "kNN 후보 수", 10, 10000, prev.get("candidates", 50)
        )
        enabled = c.toggle("유사도 제한", prev.get("similarity") is not None)
        threshold = d.number_input(
            "최소 코사인 유사도",
            -1.0,
            1.0,
            prev.get("similarity") or 0.0,
            0.05,
            disabled=not enabled,
        )
        f = filters(docs, prev)
        a, b = st.columns(2)
        wa = a.number_input("BM25 가중치", 0.0, value=prev.get("wa", 1.0), step=0.1)
        wb = b.number_input("kNN 가중치", 0.0, value=prev.get("wb", 1.0), step=0.1)
        settings = dict(
            synonyms=synonyms,
            candidates=candidates,
            similarity=threshold if enabled else None,
            wa=wa,
            wb=wb,
            **f,
        )
        s.settings = settings
        if st.button("검색 실행", type="primary", icon=":material/search:"):
            with st.spinner("후보 검색 및 재정렬 중"), client() as es:
                stages = run(es, questions[q], **settings)
            history.append((settings, stages))
            del history[:-2]
    if not history:
        st.info("검색을 실행하면 네 단계의 순위와 평가 지표를 비교할 수 있습니다.")
        return
    used, stages = history[-1]
    if used != settings:
        st.warning(
            "현재 결과는 마지막 실행 기준입니다. 변경한 설정은 검색 실행 후 적용됩니다."
        )
    g = grades[q] | read().get(q, {})
    st.subheader("검색 성능 · 상위 10개")
    st.caption("최신 판정 기준 · 미판정은 지표 계산 시 0점으로 처리합니다.")
    st.dataframe(
        [
            {"단계": name, "결과 수": len(hits), **metrics(hits, g)}
            for name, hits in stages.items()
        ],
        hide_index=True,
        width="stretch",
    )
    st.subheader("근거 청크 순위")
    trace = []
    for id, grade in g.items():
        if not grade:
            continue
        r = ranks(stages, id)
        reason = (
            "후보 누락"
            if not (r["BM25"] or r["kNN"])
            else "RRF 상위 10개 제외"
            if not r["RRF"]
            else f"리랭킹 {r['RRF'] - r['리랭킹']:+d}위"
        )
        trace.append({"청크 ID": id, "관련도": grade, **r, "진단": reason})
    if trace:
        st.dataframe(trace, hide_index=True, width="stretch")
    else:
        st.info("관련도 1점 이상인 청크가 없습니다.")
    if len(history) == 2:
        old, before = history[0]
        with st.expander("직전 실험과 비교", expanded=True):
            labels = dict(
                synonyms="동의어",
                candidates="후보 수",
                similarity="임계값",
                wa="BM25 가중치",
                wb="kNN 가중치",
                topic="주제",
                article_type="문서 유형",
            )
            st.write(
                " · ".join(
                    f"{labels[k]} {old[k]} → {v}"
                    for k, v in used.items()
                    if old[k] != v
                )
                or "동일한 설정"
            )
            st.caption("변화량 = 현재 − 이전 · 두 실험 모두 최신 판정으로 계산")
            st.dataframe(
                [
                    {
                        "단계": name,
                        **{
                            k: v - metrics(before[name], g)[k]
                            for k, v in metrics(hits, g).items()
                        },
                    }
                    for name, hits in stages.items()
                ],
                hide_index=True,
                width="stretch",
            )
            ids = (
                hits_by_id(before).keys()
                | hits_by_id(stages).keys()
                | {k for k, v in g.items() if v}
            )
            changes = []
            for id in sorted(ids):
                a, b = ranks(before, id), ranks(stages, id)
                changes.append(
                    {
                        "청크 ID": id,
                        "관련도": g.get(id),
                        **{k: f"{a[k] or '—'} → {b[k] or '—'}" for k in a},
                    }
                )
            if changes:
                st.dataframe(changes, hide_index=True, width="stretch")
    st.subheader("단계별 검색 결과")
    name = st.segmented_control(
        "검색 단계", list(stages), default="BM25", required=True
    )
    hits = stages[name]
    if not hits:
        st.info("해당 단계에 결과가 없습니다. 필터와 임계값을 확인하세요.")
        return
    st.dataframe(
        [
            {
                "순위": i,
                "청크 ID": h["_id"],
                "제목": h["_source"]["title"],
                "점수": h["_score"],
                "관련도": str(g.get(h["_id"], "미판정")),
            }
            for i, h in enumerate(hits, 1)
        ],
        hide_index=True,
        width="stretch",
    )
    doc = st.selectbox("본문 확인", [h["_id"] for h in hits])
    body(doc, hits_by_id(stages)[doc])
