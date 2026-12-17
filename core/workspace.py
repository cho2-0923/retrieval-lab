"""Local review state and reproducible experiment snapshots."""

from datetime import datetime
from pathlib import Path
import json
from tempfile import NamedTemporaryFile
from threading import RLock
from uuid import uuid4

from config import ROOT
from core.evaluation import metrics
from core.data import rows

FOLDER = ROOT / "storage"
lock = RLock()


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def review_state():
    path = FOLDER / "review_status.json"
    return (
        json.loads(path.read_text())
        if path.exists()
        else {"scope": ["1192", "947"], "items": {}}
    )


def update(q=None, action=None, doc=None, scope=None):
    with lock:
        state = review_state()
        if scope is not None:
            if not scope:
                raise ValueError("검수할 질문을 선택하세요.")
            state["scope"] = list(dict.fromkeys(scope))
        if q:
            item = state["items"].setdefault(
                q, {"held": [], "added": [], "done": False}
            )
            if action == "complete":
                if item["held"]:
                    raise ValueError("보류한 청크를 먼저 확인하세요.")
                item["done"] = True
            elif action == "remove_added":
                if doc in item["added"]:
                    item["added"].remove(doc)
            elif action == "add":
                if doc not in item["added"]:
                    item["added"].append(doc)
                    item["done"] = False
            else:
                if action == "hold" and doc not in item["held"]:
                    item["held"].append(doc)
                elif doc in item["held"]:
                    item["held"].remove(doc)
                item["done"] = False
        FOLDER.mkdir(exist_ok=True)
        with NamedTemporaryFile("w", dir=FOLDER, delete=False) as f:
            json.dump(state, f, ensure_ascii=False)
        Path(f.name).replace(FOLDER / "review_status.json")
        return state


def records():
    path = FOLDER / "experiments.jsonl"
    with lock:
        return list(rows(path)) if path.exists() else []


def capture(q, settings, stages, grades):
    return dict(
        id=uuid4().hex,
        q=q,
        time=now(),
        settings=settings,
        grades=grades,
        stages={
            name: [{"_id": h["_id"], "_score": h["_score"]} for h in hits]
            for name, hits in stages.items()
        },
        scores={name: metrics(hits, grades) for name, hits in stages.items()},
    )


def store(record, name, memo):
    if not name.strip():
        raise ValueError("실험명을 입력하세요.")
    with lock:
        FOLDER.mkdir(exist_ok=True)
        if any(r["id"] == record["id"] for r in records()):
            return
        with (FOLDER / "experiments.jsonl").open("a", encoding="utf8") as f:
            print(
                json.dumps(
                    dict(record, name=name.strip(), memo=memo.strip()),
                    ensure_ascii=False,
                ),
                file=f,
            )


def delete_records(q, ids):
    """Delete only the confirmed snapshots, preserving concurrently saved runs."""
    selected = set(ids)
    if not selected:
        return 0
    path = FOLDER / "experiments.jsonl"
    with lock:
        current = records()
        matches = [r for r in current if r["id"] in selected]
        if (
            len(matches) != len(selected)
            or {r["id"] for r in matches} != selected
            or any(r["q"] != q for r in matches)
        ):
            raise ValueError("기록 목록이 바뀌었습니다. 새로고침 후 다시 선택하세요.")
        with NamedTemporaryFile(
            mode="w", encoding="utf8", dir=FOLDER, delete=False
        ) as f:
            temp = Path(f.name)
            try:
                for r in current:
                    if r["id"] not in selected:
                        print(json.dumps(r, ensure_ascii=False), file=f)
                f.close()
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
    return len(selected)


def compare(a, b, grades=None):
    if a["q"] != b["q"]:
        raise ValueError("같은 질문의 실험을 선택하세요.")
    result = []
    for stage in a["stages"]:
        x, y = [
            metrics(r["stages"][stage], grades)
            if grades is not None
            else r["scores"][stage]
            for r in (a, b)
        ]
        result.append(
            {
                "단계": stage,
                **{k: f"{x[k]:.4f} → {y[k]:.4f}  ({y[k] - x[k]:+.4f})" for k in x},
            }
        )
    return result
