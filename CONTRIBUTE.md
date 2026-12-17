# Retrieval Lab 기여 시작하기

[실행 안내](README.md)로 개발 환경을 준비하고 [브랜치 및 커밋 규칙](CONTRIBUTING.md)을 확인하세요. 화면을 변경할 때는 [UI/UX 계획](docs/UI_UX_PLAN.md)에서 해당 업무 흐름을 먼저 확인합니다.

## 변경 사항 검증

```sh
uv sync --locked
uv run python -m unittest discover -s tests
```

- 검수 기능은 임시 저장소에서 테스트합니다. 같은 문단을 두 질문에 추가한 뒤 한 질문에서만 빼고, 다른 질문의 목록과 기존 판정 및 보류 상태가 유지되는지 확인합니다.
- 검색 기능은 [실사용 시나리오](docs/USABILITY_TEST.md)에 따라 질문과 설정, 예상 순위와 실제 순위를 기록합니다.
- 사용자에게 보이는 변경은 CHANGELOG.md에 기록합니다. PR에는 재현 순서와 테스트 결과를 적고 화면 변경 시 전후 이미지를 첨부합니다.

## 제출 전 점검

`git diff --cached`로 변경 내용을 확인합니다. 원본 데이터와 개인 판정을 분리하고 .env, 인증서, storage의 작업 기록, 로그를 제외합니다. 실제 서비스 인증 정보는 CI에 전달하지 않습니다.
