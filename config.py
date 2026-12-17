import os
from pathlib import Path
from dotenv import load_dotenv
from elasticsearch import Elasticsearch

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
DATA = ROOT / "dataset"
STORE = ROOT / "storage/qrels_overrides.jsonl"
BM = "rag-miracl-ko-bm25"
VEC = "rag-miracl-ko-bge-m3-title-body"
FIELDS = ["title", "text", "topic", "article_type"]


def client():
    if not os.getenv("ES_PASSWORD"):
        raise ValueError("저장소 .env의 ES_PASSWORD를 확인하세요.")
    return Elasticsearch(
        "https://localhost:9200",
        basic_auth=("elastic", os.environ["ES_PASSWORD"]),
        verify_certs=False,
        ssl_show_warn=False,
        max_retries=0,
        request_timeout=10,
    )
