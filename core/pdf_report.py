"""Server-side PDF export. Only selected comparison fields enter the document."""

from html import escape
from io import BytesIO
from threading import Lock

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

from config import ROOT
from core.evaluation import ranks
from core.interpretation import explain_change
from core.threshold import analyze
from core.report import comparison_data, plain, summary

FONT = "NanumGothic"
INK = "#152D49"
BLUE = "#225BB8"
_lock = Lock()


def para(text, size=10, color=INK, section=False):
    style = ParagraphStyle(
        "body",
        fontName=FONT,
        fontSize=size,
        leading=size * 1.48,
        textColor=HexColor(color),
        spaceBefore=10 if section else 0,
        spaceAfter=6,
        keepWithNext=section,
        wordWrap="CJK",
    )
    return Paragraph(escape(plain(text)), style)


def table(rows, widths):
    data = [
        [
            para(
                v,
                9,
                "#FFFFFF"
                if not i
                else {"개선": "#047352", "악화": "#B32621"}.get(v, INK),
            )
            for v in row
        ]
        for i, row in enumerate(rows)
    ]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), HexColor(INK)),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [HexColor("#EDF3FB"), HexColor("#FAFBFE")],
                ),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def frame(canvas, doc):
    canvas.setFillColor(HexColor(BLUE))
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(44, 800, "RETRIEVAL LAB    /    SEARCH QUALITY")
    canvas.setStrokeColor(HexColor("#BDD0EB"))
    canvas.line(44, 789, 551, 789)
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(550, 28, f"MIRACL  /  KO      {doc.page:02}")


def build_pdf(a, b, question, grades=None):
    # Dynamic TTFonts share state during subsetting across Streamlit sessions.
    with _lock:
        if FONT not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(
                TTFont(FONT, str(ROOT / "assets/fonts/NanumGothic-Regular.ttf"))
            )
        return render(a, b, question, grades)


def render(a, b, question, grades):
    mode, ga, gb, valid, changes, warnings, rows = comparison_data(a, b, grades)
    out = BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=A4,
        leftMargin=38,
        rightMargin=38,
        topMargin=63,
        bottomMargin=45,
        title=f"검색 비교 보고서 Q{a['q']}",
        author="Retrieval Lab",
    )
    story = [
        para(f"검색 비교 보고서 · Q{a['q']}", 20),
        para(question, 14, BLUE),
        para(
            f"{mode}   /   변화량 B - A   /   기준 {a['id'][:8]} → 비교 {b['id'][:8]}"
        ),
        para(f"설정 변화 · {changes}"),
        para("결과 요약", 13, BLUE, True),
    ]
    if note := analyze(a, b, grades):
        story.append(para(note))
    story.extend(para(w, 10, "#994012") for w in warnings)
    data = [["단계", "지표", "기준 A", "비교 B", "변화량", "판단"]]
    for stage, cells in rows:
        if valid:
            note = (
                explain_change(cells)
                if any(c[3] != "동일" for c in cells.values())
                else "세 지표 모두 동일합니다."
            )
            story.append(para(f"{stage} · {note}"))
        for metric, (x, y, d, state) in cells.items():
            delta = f"{d:+.4f}" if not d or abs(d) >= 0.0001 else f"{d:+.2g}"
            data.append(
                [
                    stage,
                    metric,
                    f"{x:.4f}",
                    f"{y:.4f}",
                    delta,
                    state if valid else "판단 보류",
                ]
            )
    story.extend(
        [
            para("상위 10개 검색 결과 평가", 13, BLUE, True),
            table(data, [73, 100, 80, 80, 90, 83]),
            para(
                "Recall은 발견한 근거 비율, RR은 첫 근거 순위의 역수, nDCG는 관련도에 따른 배치 품질입니다.",
                9,
            ),
            para(
                "한 질문의 결과입니다. 기본 설정을 바꾸기 전에 다른 질문에서도 확인하세요.",
                9,
            ),
            PageBreak(),
            para(f"실험 조건과 근거 순위 · Q{a['q']}", 18),
            para(question, 12, BLUE),
        ]
    )
    for role, r in zip(("기준 A", "비교 B"), (a, b)):
        story.extend(
            [
                para(role, 12, BLUE, True),
                para(r["name"], 12),
                para(f"{r['time']} · {r['id']}", 9),
                para(summary(r["settings"])),
            ]
        )
    story.extend(
        [
            para("근거별 변화", 13, BLUE, True),
            para(
                f"{mode} · A → B 순서입니다. ‘밖’은 해당 단계 결과에 없는 문단입니다."
            ),
        ]
    )
    stages = list(a["stages"])
    data = [["청크 ID", "관련도", *stages]]
    for k in sorted(ga.keys() | gb.keys()):
        if max(ga.get(k, 0), gb.get(k, 0)) <= 0:
            continue
        ra, rb = ranks(a["stages"], k), ranks(b["stages"], k)
        data.append(
            [
                k,
                f"{ga.get(k, '미판정')} → {gb.get(k, '미판정')}",
                *[f"{ra[n] or '밖'} → {rb[n] or '밖'}" for n in stages],
            ]
        )
    story.append(
        table(data, [96, 100] + [310 / len(stages)] * len(stages))
        if len(data) > 1
        else para("관련 문단이 없습니다. 정답지를 확인하세요.")
    )
    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    return out.getvalue()
