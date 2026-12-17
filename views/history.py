import streamlit as st
from core import workspace
from components.insights import comparison
from core.evaluation import ranks
from core.judgments import read
from views.common import go, pick

from core.pdf_report import build_pdf
from core.report import build_report, differences, summary


def downloads(a, b, question, grades):
    md, csv_data, filename = build_report(a, b, question, grades)
    with st.container(border=True):
        st.markdown("**팀 공유용 비교 보고서**")
        st.caption(
            f"Q{a['q']} · {a['id'][:8]} → {b['id'][:8]} · "
            + ("저장 당시 판정" if grades is None else "최신 판정")
        )
        st.caption(
            "질문과 실험명이 포함됩니다. 개인 메모와 문서 본문은 제외하며 파일은 내 기기에 저장됩니다."
        )
        pdf, left, right = st.columns(3)
        pdf.download_button(
            "보고서 다운로드 (.pdf)",
            build_pdf(a, b, question, grades),
            filename + ".pdf",
            "application/pdf",
            on_click="ignore",
            width="stretch",
        )
        left.download_button(
            "보고서 다운로드 (.md)",
            md.encode("utf-8"),
            filename + ".md",
            "text/markdown",
            on_click="ignore",
            width="stretch",
        )
        right.download_button(
            "지표 다운로드 (.csv)",
            csv_data,
            filename + ".csv",
            "text/csv",
            on_click="ignore",
            width="stretch",
        )
        with st.expander("보고서 미리보기"):
            st.markdown(md)


def render(docs, questions, grades):
    s = st.session_state
    if not s.records:
        st.info(
            "검색 실험실에서 실험을 저장하면 같은 질문의 기록을 비교할 수 있습니다."
        )
        if st.button("검색 실험 시작 →"):
            go("검색 실험실")
        return
    options = list(dict.fromkeys(r["q"] for r in reversed(s.records)))
    q = pick("평가 질문", options, s.qid, lambda k: f"Q{k} · {questions[k]}")
    s.qid = q
    term = st.text_input("실험명 · ID · 메모 검색").strip().casefold()
    records = {
        r["id"]: r
        for r in reversed(s.records)
        if r["q"] == q and term in " ".join([r["name"], r["memo"], r["id"]]).casefold()
    }
    if st.button("검색 실험실 →"):
        go("검색 실험실", q)
    if not records:
        st.info("검색 조건에 해당하는 실험이 없습니다.")
        return
    st.dataframe(
        [
            {
                "실험명": r["name"],
                "실행 시각": r["time"][:19].replace("T", " "),
                "동의어": r["settings"]["synonyms"],
                "메모": r["memo"],
                "ID": k[:8],
            }
            for k, r in records.items()
        ],
        hide_index=True,
        width="stretch",
    )
    ids = list(records)
    seed = s.get("record_id")
    target = seed if seed in records else ids[0]
    order = [k for k in ids if k != target]

    def label(k):
        return f"{records[k]['name']} · {k[:8]}"

    left, right = st.columns(2)
    with left:
        a = records[pick("기준 A", ids, order[0] if order else target, label)]
        st.caption(summary(a["settings"]))
    if not order:
        st.info("비교하려면 같은 질문의 기록이 한 건 더 필요합니다.")
        st.json(a, expanded=False)
        return
    with right:
        b = records[pick("비교 B", [k for k in ids if k != a["id"]], target, label)]
        st.caption(summary(b["settings"]))
    if st.toggle("A와 B 순서 바꾸기"):
        a, b = b, a
    st.write(f"기준 A · {a['name']}  →  비교 B · {b['name']}")
    diff = differences(a, b)
    st.info(" · ".join(diff) or "동일한 검색 설정입니다.")
    snapshot = st.toggle(
        "저장 당시 판정 사용", help="끄면 두 실험 모두 최신 판정으로 재평가합니다."
    )
    g = grades[q] | read().get(q, {})
    st.caption(
        "B − A · "
        + (
            "실험별 판정 차이도 반영됩니다."
            if snapshot
            else "두 기록에 같은 최신 판정을 적용했습니다."
        )
    )
    if len(diff) > 1:
        st.caption(
            "여러 설정을 함께 바꿨으므로 어떤 설정이 변화의 원인인지 구분하려면 하나씩 다시 실험하세요."
        )
    if snapshot and a["grades"] != b["grades"]:
        st.warning(
            "두 실험의 정답지가 다릅니다. 설정의 효과만 비교하려면 저장 당시 판정 사용을 끄세요."
        )
    comparison(a, b, None if snapshot else g)
    downloads(a, b, questions[q], None if snapshot else g)
    with st.expander("점수 표 원본 보기"):
        st.dataframe(
            workspace.compare(a, b, None if snapshot else g),
            hide_index=True,
            width="stretch",
        )
    keys = sorted(
        {
            k
            for record in [a, b]
            for k, v in (record["grades"] if snapshot else g).items()
            if v
        }
    )
    if keys:
        st.subheader("근거 청크 순위")
        st.dataframe(
            [
                {
                    "청크 ID": k,
                    **{
                        n: f"{v or '밖'} → {ranks(b['stages'], k)[n] or '밖'}"
                        for n, v in ranks(a["stages"], k).items()
                    },
                }
                for k in keys
            ],
            hide_index=True,
            width="stretch",
        )
    with st.expander("저장한 판정과 단계별 검색 점수"):
        st.json([a, b], expanded=False)
