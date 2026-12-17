import re
from html import escape
import streamlit as st
from core import workspace


def go(page, q=None, **kwargs):
    s = st.session_state
    if q:
        s.qid = q
    s.update(kwargs)
    s.page = page
    st.rerun()


def review(q, **kwargs):
    scope = st.session_state.work["scope"]
    if q not in scope:
        workspace.update(scope=scope + [q])
    go("정답지 검수", q, **kwargs)


def body(id, doc, term=""):
    st.caption(
        f"{id}   ·   {doc.get('topic', '—')}   /   {doc.get('article_type', '—')}"
    )
    st.subheader(doc["title"])
    text = re.sub(r"(?<=\.)\s+", "\n", doc["text"])
    parts = re.split("(" + re.escape(term) + ")", text, flags=re.I) if term else [text]
    st.html(
        '<div class="rlbody">'
        + "".join(
            f"<mark>{escape(p)}</mark>" if i % 2 else escape(p)
            for i, p in enumerate(parts)
        )
        + "</div>"
    )


def pick(label, options, value, fmt=str, **kwargs):
    return st.selectbox(
        label,
        options,
        index=options.index(value) if value in options else 0,
        format_func=fmt,
        **kwargs,
    )


def question(questions, scope=None):
    s = st.session_state
    ids = scope or list(questions)
    s.qid = pick(
        "평가 질문 · ID 또는 내용으로 검색",
        ids,
        s.qid,
        lambda k: f"Q{k}　{questions[k]}",
    )
    return s.qid


def filters(docs, defaults, prefix):
    result = {}
    for key, label in [("topic", "주제"), ("article_type", "문서 유형")]:
        choices = [None] + sorted({row[key] for row in docs.values() if row.get(key)})
        result[key] = pick(
            label, choices, defaults.get(key), lambda x: x or "전체", key=prefix + key
        )
    return result


def hits_by_id(stages):
    return {
        h["_id"]: h["_source"]
        for hits in stages.values()
        for h in hits
        if "_source" in h
    }
