from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from core.data import load
from core import workspace
from core.judgments import read, save
from config import BM, VEC


class Screens(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.path = root / "edits"
        self.enterContext(patch.object(workspace, "FOLDER", root))
        self.enterContext(
            patch(
                "views.indexing.check",
                return_value=({BM: "offline", VEC: "offline"}, {}),
            )
        )
        for module in ["judgments", "chunks", "experiment", "history"]:
            self.enterContext(
                patch(f"views.{module}.read", side_effect=lambda: read(self.path))
            )
        self.enterContext(
            patch(
                "views.judgments.save",
                side_effect=lambda q, k, g: save(q, k, g, self.path),
            )
        )
        self.app = self.start()

    def start(self):
        return AppTest.from_file("../app.py", default_timeout=15).run()

    def click(self, label):
        next(b for b in self.app.button if b.label == label).click().run()
        self.assertFalse(
            self.app.exception or self.app.error, (self.app.exception, self.app.error)
        )

    def test_readiness_and_guide(self):
        app = self.app
        self.assertTrue(any("검색 준비 불가" in m.value for m in app.warning))
        self.assertTrue(any("2.34" in m.value for m in app.caption))
        docs, _, _ = load()
        app.session_state["indices"] = {BM: docs, VEC: docs}
        app.run()
        self.assertTrue(any("데이터 검증 완료" in m.value for m in app.success))
        app.session_state["indices"] = {BM: docs, VEC: dict(list(docs.items())[:2])}
        app.run()
        self.assertTrue(any("데이터 확인 필요" in m.value for m in app.warning))
        self.click("정답지 검수")
        self.assertTrue(any("판정 가이드" in e.label for e in app.expander))

    def test_reset_search(self):
        self.click("검색 실험실")
        app = self.app
        initial = app.session_state["settings"].copy()
        app.toggle[0].set_value(True).run()
        self.click("기본값 복원")
        self.assertEqual(initial, app.session_state["settings"])
        app.toggle[0].set_value(True)
        app.toggle[1].set_value(True)
        app.number_input[0].set_value(75)
        app.number_input[2].set_value(2.0)
        app.number_input[3].set_value(0.5)
        app.selectbox[1].select_index(1)
        app.selectbox[2].select_index(1)
        app.run()
        app.number_input[1].set_value(0.6).run()
        self.assertTrue(
            all(initial[k] != v for k, v in app.session_state["settings"].items())
        )
        self.click("기본값 복원")
        self.assertEqual(initial, app.session_state["settings"])
        self.assertFalse(any(t.value for t in app.toggle))
        self.assertTrue(app.number_input[1].disabled)
        self.assertNotIn("captures", app.session_state)

    def test_remove_added(self):
        self.click("문서 탐색")
        self.click("이 질문에 추가하고 검수 →")
        q, item = next(iter(workspace.review_state()["items"].items()))
        k = item["added"][0]
        self.click("판정 보류")
        self.click("직접 추가 목록에서 빼기")
        state = workspace.review_state()["items"][q]
        self.assertEqual(state["added"], [])
        self.assertEqual(state["held"], [k])
        self.assertFalse(
            any(b.label == "직접 추가 목록에서 빼기" for b in self.app.button)
        )

    def test_pages(self):
        self.assertTrue(self.app.warning)
        for b in self.app.sidebar.button[1:]:
            self.click(b.label)
        self.click("검색 실험실")
        docs, _, _ = load()
        hits = [{"_id": "64649#3", "_score": 1.0, "_source": docs["64649#3"]}]
        with (
            patch("views.experiment.client"),
            patch(
                "views.experiment.run",
                return_value=dict.fromkeys(["BM25", "kNN", "RRF", "리랭킹"], hits),
            ) as search,
        ):
            self.click("검색 실행")
            self.assertNotIn("본문 확인", [box.label for box in self.app.selectbox])
            self.assertEqual(self.app.dataframe[0].value["RR@10"].tolist(), [1.0] * 4)
            self.click("저장 후 비교")
            self.assertFalse(self.app.get("download_button"))
            self.click("검색 실험실")
            self.app.toggle[0].set_value(True).run()
            self.assertEqual(search.call_count, 1)
            self.click("검색 실행")
            self.assertTrue(self.app.expander)
            self.click("저장 후 비교")
            self.assertEqual(len(workspace.records()), 2)
            evidence = self.app.dataframe[1].value
            self.assertEqual(evidence["실험"].tolist(), ["A", "B"])
            self.assertEqual(evidence["진단"].tolist(), ["최종 1위"] * 2)
            self.assertEqual(len(self.app.dataframe[2].value), 4)
            self.app = self.start()
            self.click("실험 기록 및 비교")
            self.assertEqual(len(self.app.dataframe[0].value), 2)
            self.assertEqual(len(self.app.get("download_button")), 3)
            self.assertTrue(
                any("보고서 미리보기" == e.label for e in self.app.expander)
            )
            self.assertEqual(search.call_count, 2)
            first, second = workspace.records()
            self.app.multiselect[0].select(first["id"]).run()
            self.app.text_input[0].set_value(second["id"]).run()
            self.assertFalse(self.app.multiselect[0].value)
            self.app.text_input[0].set_value("").run()
            self.app.multiselect[0].select(second["id"]).run()
            self.click("1건 삭제 확정")
            self.assertEqual(workspace.records(), [first])
            self.assertFalse(self.app.get("download_button"))
            self.assertEqual(len(self.app.dataframe[0].value), 1)
            self.assertEqual(search.call_count, 2)

    def test_threshold_pair(self):
        self.click("검색 실험실")
        app = self.app
        docs, _, _ = load()
        hit = {"_id": "64649#3", "_score": 0.84, "_source": docs["64649#3"]}
        base = dict.fromkeys(["BM25", "kNN", "RRF", "리랭킹"], [hit])
        with (
            patch("views.experiment.client"),
            patch(
                "views.experiment.run", return_value=(base, dict(base, kNN=[]))
            ) as search,
        ):
            app.toggle[1].set_value(True).run()
            app.number_input[1].set_value(0.7).run()
            search.assert_not_called()
            self.click("임계값만 비교 실행")
            self.assertTrue(search.call_args.kwargs["compare_threshold"])
            self.assertEqual(app.dataframe[0].value["kNN 변화"].tolist(), ["이탈"])
            self.assertFalse(workspace.records())
            self.click("비교한 두 실험 저장")
            self.assertEqual(
                [r["settings"]["similarity"] for r in workspace.records()], [None, 0.7]
            )
            self.assertEqual(len(app.get("download_button")), 3)
            self.assertTrue(any("BM25를 통해" in m.value for m in app.markdown))
            search.assert_called_once()

    def test_delete_last_record(self):
        record = workspace.capture("1192", {"synonyms": False}, {}, {})
        workspace.store(record, "기본", "메모")
        self.click("실험 기록 및 비교")
        app = self.app
        app.multiselect[0].select(record["id"]).run()
        self.click("선택 취소")
        self.assertEqual(len(workspace.records()), 1)
        self.assertFalse(app.multiselect[0].value)
        app.multiselect[0].select(record["id"]).run()
        self.click("1건 삭제 확정")
        self.assertEqual(workspace.records(), [])
        self.assertTrue(any("실험을 저장하면" in m.value for m in app.info))

    def test_previous_candidate_review(self):
        docs, _, _ = load()

        def run(k):
            return ({}, {"BM25": [{"_id": k, "_source": docs[k]}]})

        state = self.app.session_state
        state["runs"] = {"1192": [run("64649#24"), run("64649#3")]}
        state["previous_review"] = "1192"
        state["target"] = "64649#24"
        state["review_tab"] = "검색 후보"
        self.click("정답지 검수")
        self.assertEqual(state["target"], "64649#24")
        self.click("최근 검색 후보로 돌아가기")
        self.assertEqual(state["target"], "64649#3")
        self.assertFalse(self.path.exists())

    def test_edit(self):
        self.click("정답지 검수")
        a = self.app
        next(x for x in a.radio if x.label == "관련도").set_value(2).run()
        self.click("판정 적용")
        self.assertEqual(read(self.path)["1192"]["64649#3"], 2)
        self.click("원본 복원")
        self.assertFalse(read(self.path))
        self.click("판정 보류")
        self.assertEqual(workspace.review_state()["items"]["1192"]["held"], ["64649#3"])
        self.click("보류 해제")
        self.click("검수 완료 후 다음 질문 →")
        self.assertEqual(a.session_state.qid, "947")
        self.click("마지막 질문 검수 완료")
        self.assertEqual(a.session_state.page, "대시보드")
        self.assertTrue(workspace.review_state()["items"]["947"]["done"])

    def test_document(self):
        self.click("문서 탐색")
        a = self.app
        a.text_input[2].set_value("44#0").run()
        self.click("이 질문에 추가하고 검수 →")
        self.assertEqual(a.session_state.target, "44#0")
        self.assertFalse(read(self.path))
        self.click("전체 문서에서 찾기")
        self.assertEqual(a.text_input[2].value, "44#0")
        self.click("필터 초기화")
        self.assertEqual(a.text_input[2].value, "")

    def test_chunk_pages(self):
        self.click("문서 탐색")
        a = self.app
        self.assertTrue(a.button(key="prev_chunk").disabled)
        self.click("다음")
        self.assertEqual(a.session_state.browse["page"], 2)
        a.number_input(key="chunk_page").set_value(40).run()
        self.assertTrue(a.button(key="next_chunk").disabled)
        self.assertEqual(len(a.radio[0].options), 25)
        self.click("이전")
        self.assertEqual(a.session_state.browse["page"], 39)
        self.click("대시보드")
        self.click("문서 탐색")
        self.assertEqual(a.session_state.browse["page"], 39)
        a.text_input[1].set_value("64649").run()
        self.assertEqual(a.session_state.browse["page"], 1)
        self.click("필터 초기화")
        self.assertEqual(a.number_input(key="chunk_page").value, 1)
        a.segmented_control[0].set_value("판정된 청크").run()
        self.assertEqual(len(a.radio[0].options), 12)
        a.segmented_control[0].set_value("관련 청크").run()
        self.assertEqual(a.radio[0].value, "64649#3")
        self.assertEqual(len(a.radio[0].options), 1)

    def test_scope(self):
        self.click("검수 대상 설정")
        self.click("선택 해제")
        self.app.checkbox[0].check().run()
        self.click("선택한 1개 질문 검수 시작")
        self.assertEqual(len(workspace.review_state()["scope"]), 1)

    def test_index_review_shortcut(self):
        self.click("색인 관리")
        self.click("검수 대상 설정")
        self.assertTrue(self.app.checkbox)
