# 기여 방법

[실행 안내](README.md)와 [UI/UX 계획](docs/UI_UX_PLAN.md)을 먼저 확인합니다.

## 브랜치와 커밋

GitHub Flow를 사용합니다. 실행 가능한 main에서 작업별 브랜치를 만들고 PR로 병합합니다.

```sh
git switch main
git pull --ff-only
git switch -c design/dashboard
uv sync --locked
uv run python -m unittest discover -s tests
```

브랜치는 작업에 맞춰 feat/, fix/, design/, docs/, ci/ 등을 사용합니다. 커밋은 Conventional Commits에 따라 유형과 선택 범위 뒤에 한글 요약을 씁니다. 예를 들어 `design(views): 대시보드 여백 조정`, `fix: 미판정 표시 오류 수정`을 사용합니다. 기능은 feat, 테스트는 test, 문서는 docs, 자동화는 ci, 내부 구조 변경은 refactor, 환경 관리는 chore로 구분합니다.

## 변경 사항 검증

- 검수 기능은 임시 저장소에서 테스트합니다. 같은 문단을 두 질문에 추가한 뒤 한 질문에서만 빼고, 다른 질문의 목록과 기존 판정 및 보류 상태가 유지되는지 확인합니다.
- 검색 기능은 [실사용 시나리오](docs/USABILITY_TEST.md)에 따라 질문과 설정, 예상 순위와 실제 순위를 기록합니다.
- 사용자에게 보이는 변경은 CHANGELOG.md에 기록합니다. PR에는 재현 순서와 테스트 결과를 적고 화면 변경 시 전후 이미지를 첨부합니다.

## 제출 전 점검

`git diff --cached`로 변경 내용을 확인합니다. 원본 데이터와 개인 판정을 분리하고 .env, 인증서, storage의 작업 기록, 로그를 제외합니다. 실제 서비스 인증 정보는 CI에 전달하지 않습니다.

계획 변경은 관련 문서와 [변경 이력](CHANGELOG.md)에 함께 반영합니다. `git push -u origin HEAD`로 작업 브랜치를 올리고 main을 대상으로 PR을 엽니다. CI 통과 후 병합하고 병합한 브랜치를 정리합니다.
