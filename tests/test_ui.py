import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from core.data import load


class Screens(unittest.TestCase):
    @patch("views.overview.check", return_value={"ES": "ConnectionError"})
    def test_pages(self, check):
        docs, _, _ = load()
        app = AppTest.from_file("../app.py", default_timeout=15).run()
        self.assertTrue(app.warning)
        for label in app.sidebar.radio[0].options[1:]:
            app.sidebar.radio[0].set_value(label).run()
            self.assertFalse(app.exception or app.error)
        hits = [{"_id": "64649#3", "_score": 1.0, "_source": docs["64649#3"]}]
        with patch("views.experiment.client"), patch(
            "views.experiment.run",
            return_value=dict.fromkeys(["BM25", "kNN", "RRF", "리랭킹"], hits),
        ) as search:
            app.button[0].click().run()
            self.assertFalse(app.exception or app.error)
            self.assertEqual(app.dataframe[0].value["RR@10"].tolist(), [1.0] * 4)
            app.toggle[0].set_value(True).run()
            self.assertEqual(search.call_count, 1)
            app.button[0].click().run()
            self.assertFalse(app.exception or app.error)
            self.assertTrue(app.expander)
            app.sidebar.radio[0].set_value("질문 및 정답지 관리").run()
            self.assertFalse(app.exception or app.error)
            self.assertEqual(search.call_count, 2)

    @patch("views.overview.check", return_value={})
    def test_edit(self, check):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from core.judgments import read, save

        with TemporaryDirectory() as folder:
            path = Path(folder) / "edits"
            with (
                patch("views.judgments.read", side_effect=lambda: read(path)),
                patch(
                    "views.judgments.save",
                    side_effect=lambda q, k, v: save(q, k, v, path),
                ),
            ):
                app = AppTest.from_file("../app.py", default_timeout=15).run()
                app.sidebar.radio[0].set_value("질문 및 정답지 관리").run()
                app.radio(
                    key=next(x.key for x in app.radio if x.label == "관련도")
                ).set_value(2).run()
                app.button[0].click().run()
                self.assertEqual(list(read(path)["1192"].values()), [2])
                app.button[1].click().run()
                self.assertFalse(read(path))
