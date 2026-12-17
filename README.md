# Retrieval Lab · 검색 검증실

MIRACL 한국어 데이터에서 질문 하나를 선택하고 근거 청크가 어떤 단계에서 빠지거나 순위가 달라지는지 확인하는 로컬 Streamlit 앱입니다. [개발 계획](docs/PLAN.md) · [UI 계획](docs/UI_UX_PLAN.md) · [데이터 안내](dataset/DATASET_GUIDE.md) · [기여 방법](CONTRIBUTING.md) · [변경 이력](CHANGELOG.md)

## 실행

이 디렉터리에서 실행합니다. Python 3.12와 uv, Nori가 설치된 로컬 Elasticsearch 8.19, 저장소 루트의 .env에 ES_PASSWORD, LABIV_API_ID, LABIV_API_PASSWORD와 LABIV_API_BASE_URL(수업에서 제공한 HTTPS 주소, `/v1/` 포함)이 필요합니다. 실습 서버의 자체 서명 인증서를 위해 로컬 ES 연결에 한해 인증서 검증을 생략합니다.

```sh
uv sync --locked
cp -n .env.example .env  # 최초 한 번만 실행하고 발급받은 네 값을 입력하세요.
uv run python cli.py check
uv run streamlit run app.py --server.address=127.0.0.1 --server.port=8100
```

[검색 검증실 열기](http://127.0.0.1:8100). ES가 꺼져 있어도 원본 청크와 판정은 열 수 있습니다. 이 컴퓨터의 실습 서버가 꺼져 있다면 별도 터미널에서 다음 명령으로 시작합니다.

```sh
~/elk/elasticsearch-8.19.21/bin/elasticsearch -Ehttp.host=127.0.0.1
```

## 색인 준비

기존 두 색인이 정상이면 이 단계는 건너뜁니다. 아래 명령은 없는 색인을 생성하고 누락 ID만 추가합니다. 기존 문서와 매핑은 덮어쓰지 않습니다. 기존 필드나 분석기가 다르면 check 결과와 ES 매핑을 확인하세요. 새 BM25 색인에는 병원 → 병원, 산원 규칙을 검색 분석기에 내장합니다. 벡터 색인은 제목과 본문을 10개씩 수업용 LabIV API로 전송합니다. 실패 시 같은 명령으로 누락분을 재시도할 수 있습니다.

```sh
uv run python cli.py index --index bm25
uv run python cli.py index --index vector
uv run python cli.py check
```

## 발표 및 사용 순서

1. **데이터 및 색인 현황**에서 두 인덱스의 ID와 저장 필드를 대조합니다. 색인 후에는 다시 확인 버튼으로 갱신합니다. 벡터 자체의 동일성은 점검 대상에서 제외됩니다.
2. **청크 탐색**에서 게시글 64649를 찾고 0번 인물 소개와 3번 출생 장소를 비교합니다. 데이터 출처를 바꿔 원본과 각 인덱스를 대조할 수 있습니다.
3. **검색 실험 및 평가**에서 1192를 기본값으로 실행합니다. 질문은 임베딩 API에, 질문 및 RRF 상위 청크는 리랭커 API에 전달됩니다. 동의어만 켜고 다시 실행한 뒤 직전 실험과 비교합니다. 단계별 점수의 단위가 다르므로 순위와 지표로 비교합니다.
4. **질문 및 정답지 관리**에서 최근 검색 결과와 등록 근거를 대조합니다. 0은 무관, 1~3은 관련이며 높은 점수일수록 근거가 강합니다. 미판정은 계산 시 0입니다. 저장 시 storage/qrels_overrides.jsonl에 기록합니다. 원본 복원은 선택한 수정만 지웁니다.
5. 실험 화면에 돌아오면 최근 두 실행을 같은 최신 판정으로 재평가합니다. 세션을 종료하면 검색 이력은 사라지고 판정은 유지됩니다. RRF 상위 10개를 그대로 재정렬하므로 Recall@10은 유지됩니다.

## 검증

```sh
uv run python -m unittest discover -s tests
uv run python cli.py search --query 1192
uv run python -m tests.live
```

첫 명령은 외부 서비스 없이 실행합니다. 마지막 명령은 두 실습 인덱스와 모델 API를 사용하여 실제 Streamlit 실행 결과와 터미널 검색의 단계별 ID 및 지표를 비교합니다.

### 2026-12-15 검증 결과

두 인덱스 각각 1,000건, 누락·추가·필드 차이 0건. 질문 1192의 원본 판정에서 64649#3은 나리마스 산원을 명시한 3점 근거입니다.

| 단계 | 순위 | Recall@10 | RR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 | 5 | 1 | 0.2 | 0.3869 |
| kNN | 1 | 1 | 1 | 1 |
| RRF | 2 | 1 | 0.5 | 0.6309 |
| 리랭킹 | 1 | 1 | 1 | 1 |

동의어 적용 시 BM25 4위. 문화·스포츠 필터, 임계값 0.5, BM25 가중치 0을 함께 적용한 경우 RRF 1위. 후자는 복합 조건 테스트이므로 단일 설정의 효과로 해석하지 않습니다.
