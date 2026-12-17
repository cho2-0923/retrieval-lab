"""Run explicitly with python -m tests.live using the course services."""

from streamlit.testing.v1 import AppTest
from core.data import load
from core.evaluation import metrics, ranks
from core.pipeline import run
from core.judgments import read
from config import client

docs, questions, grades = load()
q = "1192"
with client() as es:
    reference = run(es, questions[q])
app = AppTest.from_file("../app.py", default_timeout=150).run()
app.button(key="nav_색인 관리").click().run()
assert sum(m.value == "청크 ID와 저장 필드 일치" for m in app.success) == 2, app.warning
assert any("데이터 검증 완료" in m.value for m in app.success)
app.button(key="nav_검색 실험실").click().run()
app.button(key="search").click().run()
assert not app.exception and not app.error, app.error
actual = app.session_state["runs"][q][-1][1]
for i, (name, hits) in enumerate(reference.items()):
    assert [h["_id"] for h in hits] == [h["_id"] for h in actual[name]]
    for key, value in metrics(hits, grades[q] | read().get(q, {})).items():
        assert abs(value - app.dataframe[0].value.iloc[i][key]) < 1e-8
print("일치", ranks(actual, "64649#3"))
app.toggle[0].set_value(True).run()
app.button(key="search").click().run()
assert app.expander and not app.error
print("동의어", ranks(app.session_state["runs"][q][-1][1], "64649#3"))
with client() as es:
    facet = docs["64649#3"]["topic"]
    filtered = run(es, questions[q], topic=facet, similarity=0.5, wa=0.0)
    assert all(
        h["_source"]["topic"] == facet for hits in filtered.values() for h in hits
    )
    assert [h["_id"] for h in filtered["RRF"]] == [h["_id"] for h in filtered["kNN"]]
    print("필터", facet, ranks(filtered, "64649#3"))
