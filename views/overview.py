from collections import Counter
import streamlit as st
from components.layout import chart
from views.common import go, review
from views.indexing import ensure, readiness
from views.judgments import scope_dialog, status


def render(docs, questions, grades):
    s = st.session_state
    scope = s.work["scope"]
    todo = [q for q in scope if status(q) != "완료"]
    st.caption(
        "MIRACL Korean · 한국어 위키백과에서 질문의 근거 문단을 찾는 검색 평가셋"
    )
    tips = {
        "원본 문서": "검색 문단을 가져온 위키백과 글의 수입니다. 같은 글에서 여러 문단을 가져와도 한 번만 셉니다.",
        "검색 청크": "검색할 때 한 건으로 다루는 문단입니다. 예를 들어 64649#3은 글 64649에서 3번으로 표시된 문단입니다.",
        "평가 질문": "검색 품질을 점검하기 위해 미리 준비한 질문 수입니다. 이 중 담당할 질문을 검수 대상으로 선택합니다.",
        "원본 판정": "원본 정답지에 기록된 질문과 문단의 관련도 점수 건수입니다. 0점도 포함하며, 직접 추가하거나 수정한 판정은 반영하지 않습니다.",
    }
    for col, key, n in zip(
        st.columns(4),
        tips,
        [
            len({k.split("#")[0] for k in docs}),
            len(docs),
            len(questions),
            sum(map(len, grades.values())),
        ],
    ):
        col.metric(key, f"{n:,}", border=True, help=tips[key])
    readiness(docs, ensure())
    a, b = st.columns(2)
    with a:
        chart("주제별 청크 분포", Counter(d["topic"] for d in docs.values()), "#477cf1")
    with b:
        chart(
            "문서 유형별 청크 분포",
            Counter(d["article_type"] for d in docs.values()),
            "#8267db",
        )
    a, b = st.columns(2)
    with a.container(border=True):
        st.subheader("정답지 검수")
        n = len(scope) - len(todo)
        st.progress(
            n / len(scope),
            text=f"선택 범위 {n} / {len(scope)} 완료 · 전체 {sum(status(q) == '완료' for q in questions)} / {len(questions)}",
        )
        if st.button("검수 대상 설정"):
            scope_dialog(questions)
        if todo:
            statuses = {k: status(k) for k in todo}
            q = st.selectbox(
                f"검수 대기 · {len(todo)}개",
                todo,
                format_func=lambda k: f"{statuses[k]} · Q{k} {questions[k]}",
            )
            if st.button("검수 이어가기 →", type="primary"):
                review(q)
        else:
            st.success("선택한 질문을 모두 검수했습니다.")
        if n:
            with st.expander("완료한 질문 보기"):
                for k in scope:
                    if status(k) == "완료" and st.button(f"Q{k} · {questions[k]}"):
                        review(k)
    with b.container(border=True):
        st.subheader("최근 실험")
        seen = {r["q"] for r in s.records} | set(s.get("captures", {}))
        st.caption(
            f"저장 기록 및 현재 세션 기준 · {len(seen)} / {len(questions)}개 질문 실행"
        )
        for r in s.records[-3:][::-1]:
            if st.button(f"Q{r['q']} · {r['name']}", key=r["id"]):
                go("실험 기록 및 비교", r["q"], record_id=r["id"])
        if not s.records:
            st.caption("검색 실험실에서 결과를 저장하면 여기에 표시됩니다.")
        if st.button("검색 실험 시작 →"):
            go("검색 실험실")
        st.divider()
        if st.button("색인 점검 보기"):
            go("색인 관리")

    totals = Counter(sum(v > 0 for v in grades[q].values()) for q in questions)
    avg = sum(n * count for n, count in totals.items()) / len(questions)
    st.subheader("질문별 관련 청크 수 분포")
    st.caption(
        f"원본 정답지의 1점 이상 기준 · 질문당 평균 {avg:.2f}개 · 막대 길이는 질문 수입니다."
    )
    for n, count in sorted(totals.items()):
        st.html(
            f'<section class="rlbar"><span>근거 {n}개</span><div><i style="width:{100 * count / max(totals.values())}%;background:#2466c2"></i></div><b>{count}개</b></section>'
        )
    st.caption(
        "근거가 12개인 질문 947은 상위 10개가 전부 관련 문단이어도 Recall@10이 최대 83.3%입니다."
    )
