from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from core import workspace


class Storage(TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(workspace, "FOLDER", Path(folder)))

    def test_delete_snapshots(self):
        for k in ["a", "b", "c", "d"]:
            workspace.store({"q": "947" if k == "d" else "1192", "id": k}, "동일", k)
        before = workspace.records()
        for wrong in ["d", "missing"]:
            with self.assertRaises(ValueError):
                workspace.delete_records("1192", ["a", wrong])
        with patch.object(Path, "replace", side_effect=OSError):
            with self.assertRaises(OSError):
                workspace.delete_records("1192", ["a"])
        self.assertEqual(workspace.records(), before)
        self.assertEqual(workspace.delete_records("1192", ["a", "c"]), 2)
        self.assertEqual(workspace.records(), [before[1], before[3]])

    def test_hold_and_reopen(self):
        workspace.update(scope=["947"])
        workspace.update("947", "hold", "a")
        with self.assertRaises(ValueError):
            workspace.update("947", "complete")
        workspace.update("947", "release", "a")
        workspace.update("947", "complete")
        self.assertTrue(workspace.review_state()["items"]["947"]["done"])
        for _ in range(2):
            workspace.update("947", "add", "a")
        state = workspace.review_state()
        self.assertEqual(state["scope"], ["947"])
        self.assertEqual(
            state["items"]["947"], {"held": [], "added": ["a"], "done": False}
        )

    def test_remove_only_selected_membership(self):
        for q in ["1192", "947"]:
            workspace.update(q, "add", "a")
        workspace.update("947", "add", "b")
        workspace.update("947", "complete")
        for _ in range(2):
            workspace.update("947", "remove_added", "a")
        items = workspace.review_state()["items"]
        self.assertEqual(items["947"]["added"], ["b"])
        self.assertTrue(items["947"]["done"])
        self.assertEqual(items["1192"]["added"], ["a"])

    def test_comparison(self):
        stages = {"BM25": [{"_id": "d", "_score": 8}]}
        a = workspace.capture("947", {}, stages, {"d": 1})
        b = workspace.capture("947", {}, stages, {"d": 0})
        for r in [a, b, a]:
            workspace.store(r, "실험", "메모")
        first, last = workspace.records()
        self.assertIn("-1.0000", workspace.compare(first, last)[0]["RR@10"])
        self.assertIn("+0.0000", workspace.compare(first, last, {"d": 1})[0]["RR@10"])
        with self.assertRaises(ValueError):
            workspace.compare(first, {**last, "q": "1192"})
