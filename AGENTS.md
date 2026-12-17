# Retrieval Lab 작업 규칙

- 이 저장소에서만 작업한다. 강의 저장소와 기존 ES 색인을 변경하지 않는다. 사용자 요청 없이 공개로 전환하지 않는다.
- CONTRIBUTING.md의 GitHub Flow와 한글 커밋 규칙을 따른다. UI 작업은 docs/UI_UX_PLAN.md를 먼저 읽고 design 브랜치에서 진행한다. 검색 기본값과 알고리즘을 보존한다.
- 계획을 바꾸면 관련 Markdown과 CHANGELOG.md를 함께 갱신한다. 실제 검증 후에만 완료 표시한다.
- uv sync --locked 후 uv run python -m unittest discover -s tests를 실행한다. 실서비스 검증은 README.md를 참조한다. CI에는 인증 정보를 제공하지 않는다.
- .env, storage, 인증서와 로그는 커밋하지 않는다. 데이터 원본과 수정 판정을 분리한다.
