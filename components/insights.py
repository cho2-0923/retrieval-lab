from html import escape
import streamlit as st
from core.interpretation import comparison_rows, explain_change


def guide():
    st.caption(
        "Recall@10은 전체 근거 중 찾은 비율, RR@10은 첫 근거 순위의 역수, nDCG@10은 중요한 근거가 앞에 놓인 정도입니다. 세 값 모두 높을수록 좋습니다."
    )


def comparison(before, after, grades=None):
    if not all(
        any(v > 0 for v in (grades if grades is not None else row["grades"]).values())
        for row in (before, after)
    ):
        st.warning(
            "관련 문단이 없는 판정이 포함돼 개선 여부를 판단할 수 없습니다. 정답지에서 관련 문단을 먼저 확인하세요."
        )
        return
    rows = comparison_rows(before, after, grades)
    styles = {
        "개선": ("↑", "#096747", "#e4f7ef"),
        "악화": ("↓", "#b42318", "#fff0ed"),
        "동일": ("＝", "#475569", "#edf2f7"),
    }
    lines = []
    summaries = []
    changed = False
    for name, cells in rows:
        groups = {k: [] for k in styles}
        line = f'<tr><th scope="row">{escape(name)}</th>'
        for key, (x, y, delta, state) in cells.items():
            groups[state].append(key.split("@")[0])
            symbol, fg, bg = styles[state]
            change = (
                ""
                if state == "동일"
                else (f"{delta:+.4f}" if abs(delta) >= 0.0001 else f"{delta:+.2g}")
            )
            line += f'<td>{x:.4f} → {y:.4f}<br><b style="color:{fg};background:{bg}">{symbol} {state} {change}</b></td>'
        lines.append(line + "</tr>")
        changes = [
            f"{'·'.join(keys)} {status}" for status, keys in groups.items() if keys
        ]
        if len(groups["동일"]) < len(cells):
            changed = True
            summaries.append(
                f"**{name}** · {explain_change(cells)} ({', '.join(changes)})"
            )
        elif name == "리랭킹":
            summaries.append("최종 리랭킹 · 세 지표 모두 동일")
    st.markdown(
        "  \n".join(summaries) if changed else "모든 단계에서 세 지표가 같습니다."
    )
    heads = "".join(f'<th scope="col">{escape(k)}</th>' for k in rows[0][1])
    st.html(f"""<style>.rlcompare{{overflow-x:auto}}.rlcompare table{{width:100%;font-size:14px;white-space:nowrap}}.rlcompare td,.rlcompare th{{padding:9px;text-align:right;border:1px solid #e1e7f0}}.rlcompare th{{background:#f1f5fb}}.rlcompare th:first-child{{text-align:left}}.rlcompare b{{display:inline-block;margin-top:4px;font-size:13px;padding:2px 8px;border-radius:6px}}</style>
    <div class="rlcompare"><table><thead><tr><th>단계</th>{heads}</tr></thead><tbody>{"".join(lines)}</tbody></table></div>""")
    guide()
    st.caption(
        "선택한 질문 한 건의 결과입니다. 다른 질문에서도 같은 변화가 나타나는지 확인하세요."
    )
