# 기여 방법

GitHub Flow를 사용합니다. 실행 가능한 main에서 작업별 브랜치를 만들고 PR로 병합합니다.

```sh
git switch main
git pull --ff-only
git switch -c design/dashboard
uv sync --locked
uv run python -m unittest discover -s tests
```

브랜치는 작업에 맞춰 feat/, fix/, design/, docs/, ci/ 등을 사용합니다. 커밋은 Conventional Commits에 따라 유형과 선택 범위 뒤에 한글 요약을 씁니다. 예를 들어 `design(views): 대시보드 여백 조정`, `fix: 미판정 표시 오류 수정`을 사용합니다. 기능은 feat, 테스트는 test, 문서는 docs, 자동화는 ci, 내부 구조 변경은 refactor, 환경 관리는 chore로 구분합니다.

계획 변경은 docs의 관련 계획과 변경 이력에 반영합니다. git diff --cached로 민감 정보를 점검하고 git push -u origin HEAD 후 PR을 엽니다. 테스트 결과와 화면 변경 전후를 첨부하고 CI 통과 후 병합합니다. 병합한 브랜치는 정리합니다.
