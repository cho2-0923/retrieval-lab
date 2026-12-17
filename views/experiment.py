import streamlit as st
from config import client
from core.pipeline import run
from core.judgments import read
from core.evaluation import metrics, ranks
from views.common import filters, question, body, hits_by_id


from core import workspace
from components.layout import flow
from views.common import go, review
from views.history import summary


def render(docs, questions, grades):
    s = st.session_state
    selector, action = st.columns([4, 1], vertical_alignment="bottom")
    with selector:
        q = question(questions)
    execute = action.button(
        "검색 실행",
        key="search",
        type="primary",
        icon=":material/search:",
        width="stretch",
    )
    history = s.setdefault("runs", {}).setdefault(q, [])
    g = grades[q] | read().get(q, {})
    controls, output = st.columns([1, 2.6])
    prev = s.get("settings", {})
    with controls.container(border=True):
        st.subheader("검색 설정")
        st.caption("BM25 · 단어 검색")
        synonyms = st.toggle(
            "동의어 확장", prev.get("synonyms", False), help="병원 → 병원, 산원"
        )
        st.caption("kNN · 벡터 검색")
        candidates = st.number_input(
            "kNN 후보 수", 10, 10000, prev.get("candidates", 50)
        )
        enabled = st.toggle("유사도 제한", prev.get("similarity") is not None)
        threshold = st.number_input(
            "최소 코사인 유사도",
            -1.0,
            1.0,
            prev.get("similarity") or 0.0,
            0.05,
            disabled=not enabled,
        )
        f = filters(docs, prev)
        st.caption("RRF · 순위 결합")
        wa = st.number_input("BM25 가중치", 0.0, value=prev.get("wa", 1.0), step=0.1)
        wb = st.number_input("kNN 가중치", 0.0, value=prev.get("wb", 1.0), step=0.1)
        settings = dict(
            synonyms=synonyms,
            candidates=candidates,
            similarity=threshold if enabled else None,
            wa=wa,
            wb=wb,
            **f,
        )
        s.settings = settings
        if st.button("기본값 복원"):
            s.settings = {}
            st.rerun()
        if execute:
            with st.spinner("후보 검색 및 재정렬 중"), client() as es:
                stages = run(es, questions[q], **settings)
            s.setdefault("captures", {})[q] = workspace.capture(q, settings, stages, g)
            history.append((settings, stages))
            del history[:-2]
    with output:
        if not history:
            with st.container(border=True):
                st.subheader("검색할 근거 확인")
                keys = [k for k, v in g.items() if v]
                st.caption(
                    f"Q{q} · 관련 청크 {len(keys)}개 · 검색 실행 후 네 단계의 순위와 평가 지표를 비교합니다."
                )
                if keys:
                    key = st.selectbox("등록된 근거", keys)
                    body(key, docs[key])
                if st.button("정답지 검수로 이동"):
                    review(q, review_tab="정답지", target=key if keys else None)
            if any(r["q"] == q for r in s.records) and st.button("저장한 실험 보기"):
                go("실험 기록 및 비교")
            return
        used, stages = history[-1]
        if used != settings:
            st.warning(
                "변경한 설정이 아직 적용되지 않았습니다. 마지막 실행 결과를 표시합니다."
            )
        with st.container(border=True):
            st.subheader("근거 청크 순위")
            keys = sorted([k for k, v in g.items() if v], key=lambda k: -g[k])
            if keys:
                id = st.selectbox(
                    "근거 선택", keys, format_func=lambda k: f"{k} · {docs[k]['title']}"
                )
                r = ranks(stages, id)
                flow(r)
                if not r["BM25"] and not r["kNN"]:
                    reason = "두 후보 목록에 모두 없습니다."
                elif not r["RRF"]:
                    reason = "RRF 상위 10개에서 제외됐습니다."
                else:
                    delta = r["RRF"] - r["리랭킹"]
                    reason = (
                        f"리랭킹 후 {abs(delta)}계단 "
                        + ("상승했습니다." if delta > 0 else "하락했습니다.")
                        if delta
                        else "리랭킹 전후 순위가 같습니다."
                    )
                st.info(reason)
                if len(keys) > 1:
                    with st.expander("모든 근거 순위"):
                        st.dataframe(
                            [
                                {"청크 ID": k, "관련도": g[k], **ranks(stages, k)}
                                for k in keys
                            ],
                            hide_index=True,
                        )
            else:
                st.warning("관련 청크가 없습니다. 정답지를 확인하세요.")
        with st.container(border=True):
            st.subheader("검색 성능 · 상위 10개")
            st.dataframe(
                [
                    {
                        "단계": n,
                        "발견": f"{sum(g.get(h['_id'], 0) > 0 for h in hits[:10])}/{len(keys)}",
                        "첫 근거": next(
                            (
                                i
                                for i, h in enumerate(hits[:10], 1)
                                if g.get(h["_id"], 0)
                            ),
                            None,
                        ),
                        **metrics(hits, g),
                    }
                    for n, hits in stages.items()
                ],
                hide_index=True,
                width="stretch",
            )
            if len(keys) > 10:
                st.caption(
                    f"관련 청크 {len(keys)}개 · Recall@10 상한 {10 / len(keys):.4f}"
                )
            st.caption(
                "최신 판정 기준 · 미판정은 0점 처리 · 단계별 점수의 단위는 다릅니다."
            )
            with st.expander("지표 설명 및 실행 설정"):
                st.write(
                    "Recall은 발견한 근거 비율, RR은 첫 근거 순위의 역수, nDCG는 관련도가 높은 문단을 앞에 배치한 정도입니다."
                )
                st.write(summary(used))
        record = s.captures[q]
        if record["grades"] != g:
            st.warning(
                "실행 후 판정이 변경되었습니다. 기록에는 실행 시점의 판정을 저장합니다."
            )
        if not any(r["id"] == record["id"] for r in s.records):
            with st.expander("실험 저장"):
                name = st.text_input(
                    "실험명",
                    f"Q{q} · " + ("동의어 적용" if used["synonyms"] else "기본 검색"),
                    key="name" + record["id"],
                )
                memo = st.text_area("검토 메모", key="memo" + record["id"])
                if st.button("저장 후 비교", disabled=not name.strip()):
                    workspace.store(record, name, memo)
                    go(
                        "실험 기록 및 비교",
                        q,
                        record_id=record["id"],
                        notice="실험을 저장했습니다.",
                    )
        elif st.button("저장한 실험 비교"):
            go("실험 기록 및 비교", q, record_id=record["id"])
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

    if st.button("이 청크 검수하기", disabled=doc not in docs):
        review(q, target=doc, review_tab="검색 후보")
