"""Build local downloads from the selected comparison without querying services."""

import csv
from html import escape
from io import StringIO
import re

from core.evaluation import ranks
from core.threshold import analyze
from core.interpretation import comparison_rows, explain_change

labels = dict(
    synonyms="동의어",
    candidates="후보 수",
    similarity="임계값",
    topic="주제",
    article_type="유형",
    wa="BM25 가중치",
    wb="kNN 가중치",
)


def setting(k, v):
    if k == "synonyms":
        return "켜짐" if v else "꺼짐"
    return v if v is not None else "없음"


def summary(settings):
    return " · ".join(f"{labels[k]} {setting(k, v)}" for k, v in settings.items())


def differences(a, b):
    return [
        f"{labels[k]} {setting(k, v)} → {setting(k, b['settings'][k])}"
        for k, v in a["settings"].items()
        if b["settings"][k] != v
    ]


def plain(value):
    return " ".join(str(value).split())


def markdown(value):
    return re.sub(r"([\\`*_{}\[\]()|~$!])", r"\\\1", escape(plain(value), quote=False))


def safe_cell(value):
    text = plain(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def comparison_data(a, b, grades):
    if a["q"] != b["q"] or a["id"] == b["id"]:
        raise ValueError("같은 질문의 서로 다른 두 실험을 선택하세요.")
    snapshot = grades is None
    mode = "저장 당시 판정" if snapshot else "최신 판정"
    ga, gb = (a["grades"], b["grades"]) if snapshot else (grades, grades)
    valid = all(any(v > 0 for v in g.values()) for g in (ga, gb))
    diff = differences(a, b)
    changes = " · ".join(diff) or "동일한 검색 설정"
    warnings = []
    if not valid:
        warnings.append(
            "관련 문단이 없는 판정이 있어 성능 판단을 보류합니다. 정답지를 먼저 확인하세요."
        )
    if ga != gb:
        warnings.append(
            "두 실험의 정답지가 다릅니다. 설정 효과를 확인하려면 최신 판정으로 다시 비교하세요."
        )
    if len(diff) > 1:
        warnings.append(
            "여러 설정이 달라 개별 효과를 구분하기 어렵습니다. 한 번에 하나씩 변경하세요."
        )
    rows = comparison_rows(a, b, grades)
    return mode, ga, gb, valid, changes, warnings, rows


def build_report(a, b, question, grades=None):
    snapshot = grades is None
    mode, ga, gb, valid, changes, warnings, rows = comparison_data(a, b, grades)
    lines = [
        f"# 검색 비교 보고서 · Q{a['q']}",
        "",
        f"**{markdown(question)}**",
        "",
        f"판정 기준 · {mode} / 변화량 · B − A",
        "",
        f"설정 변화 · {markdown(changes)}",
        "",
    ]
    lines.extend(f"> {w}\n" for w in warnings)
    lines += ["## 결과 요약", ""]
    threshold_note = analyze(a, b, grades)
    if threshold_note:
        lines.extend([threshold_note, ""])
    if valid:
        for name, cells in rows:
            changed = any(c[3] != "동일" for c in cells.values())
            note = explain_change(cells) if changed else "세 지표 모두 동일합니다."
            lines.append(f"- **{name}** · {note}")
    lines += [
        "",
        "질문 한 건의 결과입니다. 기본 설정을 바꾸기 전에 다른 질문에서도 확인하세요.",
        "",
        "## 비교한 실험",
        "",
    ]
    for role, r in zip(("기준 A", "비교 B"), (a, b)):
        lines += [
            f"- {role} · {markdown(r['name'])} · {r['time']} · {r['id']}",
            f"  - {markdown(summary(r['settings']))}",
        ]
    lines += [
        "",
        "## 단계별 평가",
        "",
        "| 단계 | 지표 | A | B | B − A | 변화 |",
        "|---|---|---:|---:|---:|---|",
    ]
    out = StringIO(newline="")
    writer = csv.writer(out)
    header = ["질문 ID", "질문", "판정 기준", "설정 변화", "주의"]
    meta = [a["q"], question, mode, changes, " ".join(warnings)]
    for role, r in zip("AB", (a, b)):
        header.extend(f"{role} {k}" for k in ("실험 ID", "실험명", "시각", "설정"))
        meta.extend([r["id"], r["name"], r["time"], summary(r["settings"])])
    if threshold_note:
        header.append("임계값 비교")
        meta.append(threshold_note)
    writer.writerow(header + ["단계", "지표", "A", "B", "B-A", "변화"])
    for stage, cells in rows:
        for metric, (x, y, d, state) in cells.items():
            if not valid:
                state = "판단 보류"
            delta = f"{d:+.4f}" if abs(d) >= 0.0001 or d == 0 else f"{d:+.2g}"
            lines.append(
                f"| {stage} | {metric} | {x:.4f} | {y:.4f} | {delta} | {state} |"
            )
            writer.writerow(
                [safe_cell(t) for t in meta]
                + [stage, metric, x, y, round(d, 15), state]
            )
    lines += [
        "",
        "Recall은 찾은 근거 비율, RR은 첫 근거 순위의 역수, nDCG는 관련도에 따른 배치 품질입니다. 상위 10개에서 평가하며 높을수록 좋습니다.",
    ]
    keys = sorted(
        k for k in ga.keys() | gb.keys() if ga.get(k, 0) > 0 or gb.get(k, 0) > 0
    )
    if keys:
        stages = list(a["stages"])
        lines += [
            "",
            "## 근거 순위",
            "",
            "A → B 순서입니다. ‘밖’은 해당 단계 결과에 없는 문단입니다.",
            "",
            "| 청크 ID | 관련도 | " + " | ".join(stages) + " |",
            "|" + "---|" * (2 + len(stages)),
        ]
        for k in keys:
            ra, rb = ranks(a["stages"], k), ranks(b["stages"], k)
            cells = [k, f"{ga.get(k, '미판정')} → {gb.get(k, '미판정')}"]
            cells += [f"{ra[n] or '밖'} → {rb[n] or '밖'}" for n in stages]
            lines.append("| " + " | ".join(cells) + " |")
    filename = f"retrieval-Q{a['q']}-{a['id'][:8]}-vs-{b['id'][:8]}-{'saved' if snapshot else 'latest'}"
    return "\n".join(lines) + "\n", out.getvalue().encode("utf-8-sig"), filename
