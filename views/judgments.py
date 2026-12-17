import streamlit as st
from core import workspace
from core.judgments import read, save
from views.common import go, question, body, hits_by_id


def status(q):
    item = st.session_state.work["items"].get(q, {})
    return "완료" if item.get("done") else "보류" if item.get("held") else "대기"


@st.dialog("검수 대상 설정", width="large")
def scope_dialog(questions):
    s = st.session_state
    selected = set(s.work["scope"])
    keys = {q: "scope_" + q for q in questions}
    a, b = st.columns([3, 1])
    term = a.text_input("질문 ID 또는 내용 검색")
    f = b.selectbox("검수 상태", ["전체", "대기", "보류", "완료"])
    a, b, c = st.columns(3)
    if a.button("전체 선택"):
        selected = set(questions)
    elif b.button("미완료 전체"):
        selected = {q for q in questions if status(q) != "완료"}
    elif c.button("선택 해제"):
        selected = set()
    else:
        selected = {q for q in questions if s.get(keys[q], q in selected)}
    with st.container(height=340):
        for q, text in questions.items():
            s[keys[q]] = q in selected
            if term.strip().casefold() in (q + " " + text).casefold() and (
                f == "전체" or status(q) == f
            ):
                if st.checkbox(f"{status(q)} · Q{q}　{text}", key=keys[q]):
                    selected.add(q)
                else:
                    selected.discard(q)
    if st.button(
        f"선택한 {len(selected)}개 질문 검수 시작",
        type="primary",
        disabled=not selected,
    ):
        ids = [q for q in questions if q in selected]
        workspace.update(scope=ids)
        go(
            "정답지 검수",
            next((q for q in ids if status(q) != "완료"), ids[0]),
            review_tab="정답지",
            target=None,
        )


def render(docs, questions, grades):
    s = st.session_state
    scope = s.work["scope"]
    a, b = st.columns([4, 1])
    with a:
        q = question(questions, scope)
    if b.button("검수 대상 설정"):
        scope_dialog(questions)
    item = s.work["items"].get(q, {})
    added = item.get("added", [])
    held = item.get("held", [])
    g = grades[q] | read().get(q, {})
    done = sum(status(k) == "완료" for k in scope)
    st.progress(
        done / len(scope),
        text=f"선택 범위 {done} / {len(scope)} 완료　·　Q{q} 검수 {status(q)}　·　판정 {len(g)}건　·　관련 {sum(v > 0 for v in g.values())}개　·　보류 {len(held)}건",
    )
    runs = s.get("runs", {}).get(q, [])
    last = next((r for r in reversed(s.records) if r["q"] == q), {})
    stages = runs[-1][1] if runs else last.get("stages", {})
    previous = s.get("previous_review") == q and len(runs) > 1
    if previous:
        stages = runs[-2][1]
    else:
        s.pop("previous_review", None)
    data = docs | hits_by_id(stages)
    a, b = st.columns([2, 3])
    with a.container(border=True):
        modes = ["정답지", "검색 후보", "직접 추가", "보류"]
        mode = st.segmented_control(
            "검수 목록", modes, default=s.get("review_tab", "정답지"), required=True
        )
        s.review_tab = mode
        st.caption(
            {
                "정답지": "이미 사람이 판정한 문단입니다. 0점도 포함됩니다. ‘검색 후보’에서 검색 시스템이 찾아온 다른 문단을 확인하세요.",
                "검색 후보": "검색 시스템이 답변 근거로 제안한 문단입니다. 본문을 읽고 실제로 답할 수 있는지 직접 판단하세요.",
                "직접 추가": "문서 탐색에서 이 질문에 추가한 문단입니다. 추가만으로는 점수가 바뀌지 않습니다.",
                "보류": "결정을 미룬 문단입니다. 점수를 정해 ‘판정 적용’을 누르거나 기존 상태를 유지하려면 ‘보류 해제’를 누르세요.",
            }[mode]
        )
        if st.button("전체 문서에서 찾기", icon=":material/search:", width="stretch"):
            go("문서 탐색", q)
        ids = {
            "정답지": sorted(g, key=lambda v: -g[v]),
            "직접 추가": added,
            "보류": held,
        }.get(mode, [])
        if mode == "검색 후보":
            if stages:
                if previous:
                    st.caption(
                        "직전 검색 기준 · 현재 검색에서 제외된 문단을 검수할 수 있습니다."
                    )
                    if st.button("최근 검색 후보로 돌아가기"):
                        go("정답지 검수", q, previous_review=None, target=None)
                else:
                    st.caption(
                        "이번 세션의 최근 검색" if runs else "마지막 저장 기록 기준"
                    )
                stage = st.selectbox("검색 방식", ["전체 · 중복 제거", *stages])
                ids = list(
                    dict.fromkeys(
                        h["_id"]
                        for name, hits in stages.items()
                        if name == stage or stage not in stages
                        for h in hits
                        if h["_id"] in docs
                    )
                )
                unknown = sum(k not in g for k in ids)
                st.caption(
                    f"후보 {len(ids)}개 중 {unknown}개는 아직 판정하지 않았습니다."
                )
                if st.checkbox(
                    "미판정만", help="이미 0점으로 판단한 문단은 제외합니다."
                ):
                    ids = [k for k in ids if k not in g]
                    if not ids:
                        st.info(
                            "이 검색 결과는 모두 판정했습니다. 다른 방식을 선택하거나 미판정만을 해제하세요."
                        )
            else:
                st.info("검색 실험실에서 이 질문을 먼저 실행하세요.")
        if st.button("검색 실험실 →"):
            go("검색 실험실", q)
        with st.container(height=350):
            if ids:
                k = pick_radio(ids, g, held, s.get("target"))
                s.target = k
            else:
                k = None
                if mode != "검색 후보":
                    st.caption(
                        "보류 중인 문단이 없습니다."
                        if mode == "보류"
                        else "전체 문서에서 찾기로 문단을 추가하세요."
                    )
    with b.container(border=True):
        if k and k in data:
            if mode == "직접 추가":
                st.caption(
                    f"{k} · 목록에서 빼도 원문, 관련도 판정과 보류 상태는 유지됩니다."
                )
                if st.button("직접 추가 목록에서 빼기", key=f"remove_{q}_{k}"):
                    workspace.update(q, "remove_added", k)
                    go(
                        "정답지 검수",
                        q,
                        target=None,
                        review_tab="직접 추가",
                        notice=f"Q{q} · {k} 문단을 직접 추가 목록에서 뺐습니다.",
                    )
            if st.button("문서 탐색에서 보기"):
                go("문서 탐색", q, browse={"chunk": k})
            body(k, data[k])
            if mode == "검색 후보" and g:
                with st.expander("정답지 본문과 대조"):
                    ref = st.selectbox("등록된 근거", sorted(g, key=lambda v: -g[v]))
                    body(ref, docs[ref])
            st.divider()
            st.subheader("관련도 직접 판정")

            def show(v):
                return f"{v}점" if v is not None else "미판정"

            st.caption(
                f"원본 {show(grades[q].get(k))} · 현재 {show(g.get(k))}　|　0점은 관련 없음, 1~3점은 관련 있음"
            )
            with st.expander("관련도 0~3점 판정 가이드"):
                st.caption(
                    "새 판정을 위한 팀 기준 예시입니다. 기존 1점 근거를 일괄 변경하지 마세요."
                )
                st.markdown("""**0점** · 질문에 답할 근거가 없습니다. 예를 들어 가수의 경력만 소개합니다.

**1점** · 답을 뒷받침하는 간접 단서가 있습니다.

**2점** · 핵심 정보를 일부 제공해 다른 문단과 함께 답할 수 있습니다.

**3점** · 문단만으로 답을 확인할 수 있습니다. 예를 들어 출생 병원 이름이 명시돼 있습니다.""")
                st.caption(
                    "미판정은 아직 읽고 결정하지 않은 상태입니다. 판단이 어려우면 보류하세요. 1~3점은 모두 근거로 집계하며 nDCG는 점수를 구분합니다."
                )
            if k in held:
                st.warning(
                    "판정 보류 중 · 기존 점수는 유지됩니다. 질문을 완료하기 전에 보류를 해제하거나 판정을 적용하세요."
                )
            elif k not in g:
                st.info(
                    "미판정 · 아직 점수가 없습니다. 질문에 답할 근거가 없으면 0점, 있으면 1~3점을 선택해 적용하세요. 확신이 없으면 판정 보류를 누르세요."
                )
            grade = st.radio(
                "관련도",
                [0, 1, 2, 3],
                index=g.get(k),
                horizontal=True,
                key=f"grade_{q}_{k}_{g.get(k)}",
            )
            x, y, z = st.columns(3)
            apply = x.button("판정 적용", type="primary", disabled=grade is None)
            hold = y.button("보류 해제" if k in held else "판정 보류")
            restore = z.button("원본 복원", disabled=g.get(k) == grades[q].get(k))
            if apply or restore:
                value = grades[q].get(k) if restore else grade
                save(q, k, None if value == grades[q].get(k) else value)
                if value != g.get(k) or k in held:
                    workspace.update(q, "grade", k)
                go("정답지 검수", q, notice=f"{k} · {show(value)} 반영 완료")
            if hold:
                workspace.update(q, "release" if k in held else "hold", k)
                go(
                    "정답지 검수",
                    q,
                    notice=f"{k} · 보류를 해제했습니다. 기존 판정을 유지합니다."
                    if k in held
                    else f"{k} · 판정을 보류했습니다. ‘보류’ 목록에서 나중에 다시 확인하세요.",
                )
        else:
            st.info("검수할 문단을 선택하세요.")
    pos = scope.index(q)
    x, y, z = st.columns([1, 1, 2])
    if x.button("← 이전 질문", disabled=pos == 0):
        go("정답지 검수", scope[pos - 1], target=None, review_tab="정답지")
    if y.button("다음 질문 →", disabled=pos == len(scope) - 1):
        go("정답지 검수", scope[pos + 1], target=None, review_tab="정답지")
    if held:
        st.caption("보류 중인 문단을 모두 처리하면 질문 검수를 완료할 수 있습니다.")
        if z.button(f"보류 {len(held)}건 확인 후 완료"):
            go("정답지 검수", review_tab="보류")
    elif status(q) == "완료":
        if z.button("다시 검수하기"):
            workspace.update(q, "reopen")
            st.rerun()
    else:
        pending = [v for v in scope[pos + 1 :] + scope[:pos] if status(v) != "완료"]
        if z.button(
            "검수 완료 후 다음 질문 →" if pending else "마지막 질문 검수 완료",
            type="primary",
        ):
            workspace.update(q, "complete")
            if pending:
                go("정답지 검수", pending[0], target=None, review_tab="정답지")
            go("대시보드", notice="선택한 질문의 검수를 마쳤습니다.")


def pick_radio(ids, g, held, target):
    return st.radio(
        "청크 ID　/　관련도 점수",
        ids,
        index=ids.index(target) if target in ids else 0,
        format_func=lambda k: f"{k}　{str(g[k]) + '점' if k in g else '미판정'}{' · 보류' if k in held else ''}",
    )
