import re
import streamlit as st
from core.data import sort_id


def body(id, doc):
    with st.container(border=True):
        st.caption(
            f"{id}   ·   {doc.get('topic', '—')}   /   {doc.get('article_type', '—')}"
        )
        st.subheader(doc["title"])
        st.text(re.sub(r"(?<=\.)\s+", "\n", doc["text"]))


def question(questions):
    s = st.session_state
    term = st.text_input("질문 ID 또는 내용 검색", placeholder="1192 또는 혼다 미나코")
    ids = [q for q, t in questions.items() if term.strip() in q + " " + t]
    if not ids:
        st.info("일치하는 질문이 없습니다.")
        st.stop()
    q = s.get("qid", "1192")
    s.qid = st.selectbox(
        "평가 질문",
        ids,
        index=ids.index(q) if q in ids else 0,
        format_func=lambda k: f"{k} · {questions[k]}",
    )
    return s.qid


def filters(docs, defaults=None):
    defaults = defaults or {}
    result = {}
    for col, key, label in zip(
        st.columns(2), ["topic", "article_type"], ["주제", "문서 유형"]
    ):
        choices = [None] + sorted({row[key] for row in docs.values() if row.get(key)})
        v = defaults.get(key)
        result[key] = col.selectbox(
            label,
            choices,
            index=choices.index(v) if v in choices else 0,
            format_func=lambda x: x or "전체",
        )
    return result


def hits_by_id(stages):
    return {h["_id"]: h["_source"] for hits in stages.values() for h in hits}


def select_doc(options, docs, label="청크 선택"):
    return st.selectbox(
        label,
        sorted(options, key=sort_id),
        format_func=lambda k: f"{k} · {docs[k]['title']}",
    )
