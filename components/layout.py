from html import escape
import streamlit as st


def style():
    st.html("""<style>
    .stMainBlockContainer{max-width:1480px;padding:3.6rem 3.4% 4rem}
    [data-testid=stSidebar]{border-right:1px solid #dfe6f0}
    [data-testid=stSidebar] .stButton button{justify-content:flex-start;border:0;padding:.72rem 1rem}
    [data-testid=stSidebar] .stButton button[kind=primary]{background:#eaf2ff;color:#1957c8}
    [data-testid=stSidebar] .stButton button[kind=secondary]{background:white}
    [data-testid=stLayoutWrapper]:has(> [data-testid=stVerticalBlock]), [data-testid=stMetric]{background:white}
    [data-testid=stMetric]{border-radius:13px}
    .stMain h1{font-size:1.85rem;letter-spacing:-.045em}
    .stMain h2,.stMain h3{font-size:1.15rem;letter-spacing:-.035em}
    .rlbar{display:grid;grid-template-columns:86px 1fr 36px;gap:12px;align-items:center;font-size:14px;margin:15px 0}
    .rlbar div{background:#eef2fa;border-radius:4px}.rlbar i{display:block;height:10px;border-radius:4px;min-width:2px}
    .rlbar b{text-align:right}.rlbody{white-space:pre-line;line-height:1.9;overflow-wrap:anywhere}
    .rlflow{display:grid;grid-template-columns:1fr 11% 1fr 11% 1fr;align-items:center;margin:10px 0}
    .rlflow div div+div{margin-top:10px}.node{text-align:center;padding:10px 0;font-weight:600;font-size:14px;background:color-mix(in srgb,currentColor 7%,white);border:1px solid color-mix(in srgb,currentColor 22%,white);border-radius:10px}
    .node b{display:block;font-size:21px}.wire{height:2px;background:#96adcf;position:relative}
    .wire:after{content:"";position:absolute;right:0;top:-3px;border-left:6px solid #96adcf;border-top:4px solid transparent;border-bottom:4px solid transparent}
    .join{width:50%;margin-left:50%}
    .join:before{content:"";position:absolute;right:100%;width:100%;height:80px;top:-40px;border:2px solid #96adcf;border-left:0;border-radius:0 10px 10px 0}
    [data-testid=stSidebar] .stButton button > div{justify-content:flex-start}
    [data-testid=stLayoutWrapper]{border-radius:12px}
    .stMain [data-testid=stVerticalBlock]{gap:.78rem}
    @media(max-width:750px){.stMainBlockContainer{padding:4rem 1rem}.node b{font-size:17px}}
    </style>""")


def chart(title, counts, color):
    with st.container(border=True):
        st.subheader(title)
        st.html(
            "".join(
                f'<section class="rlbar"><span>{escape(k)}</span><div><i style="width:{100 * n / max(counts.values())}%;background:{color}"></i></div><b>{n}</b></section>'
                for k, n in counts.most_common()
            )
        )


def flow(ranks):
    def node(k, c):
        label = f"{ranks[k]}위" if ranks[k] else "순위 밖"
        return f'<div class="node" style="color:{c}">{"최종 · 리랭킹" if k == "리랭킹" else k}<b>{label}</b></div>'

    st.html(f"""<section class="rlflow"><div>{node("BM25", "#235ccb")}{node("kNN", "#7942c4")}</div>
    <span class="wire join"></span>
    {node("RRF", "#ad4809")}<span class="wire"></span>{node("리랭킹", "#08766a")}</section>""")
