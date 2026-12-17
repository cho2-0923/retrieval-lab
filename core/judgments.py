import json
import os
import tempfile
from threading import Lock
from config import STORE
from core.data import rows

lock = Lock()


def read(path=STORE):
    if not path.exists():
        return {}
    result = {}
    for r in rows(path):
        g = r["relevance"]
        if g not in range(4):
            raise ValueError("판정 파일의 관련도 확인 필요")
        result.setdefault(r["query_id"], {})[r["docid"]] = g
    return result


def save(q, id, grade, path=STORE):
    with lock:
        data = read(path)
        if grade is None:
            data.get(q, {}).pop(id, None)
        elif grade in range(4):
            data.setdefault(q, {})[id] = grade
        else:
            raise ValueError("관련도는 0~3점입니다.")
        path.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
            for key, values in data.items():
                for doc, g in values.items():
                    print(
                        json.dumps(dict(query_id=key, docid=doc, relevance=g)), file=f
                    )
        os.replace(f.name, path)
