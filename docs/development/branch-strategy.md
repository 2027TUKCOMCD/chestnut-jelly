# 브랜치 전략 — 라이프로그 기반 스트레스 예측과 주간 회고

[문서 목차](../README.md) · [검사 명령](testing/checks.md) · [PR 템플릿](../../.github/PULL_REQUEST_TEMPLATE.md)

이 저장소는 4인 스크럼 팀 운영에 맞춰 **GitHub Flow**를 사용한다.

## 기본 원칙 (GitHub Flow)

- `main`을 항상 검증 가능한 단일 기본 브랜치로 유지한다.
- 모든 변경은 `main`에서 분기한 짧은 수명의 작업 브랜치에서 수행하고 Pull Request(PR)로 병합한다.
- `main`에 직접 푸시하거나 강제 푸시(force-push)하지 않는다.

## 브랜치 명명 규칙

브랜치 이름은 소문자 kebab-case로 `<type>/<short-desc>` 또는 `<type>/<task-id>-<short-desc>` 형식을 따른다.

| 접두사 | 용도 | 예시 |
| --- | --- | --- |
| `feat` | 기능 추가 | `feat/task-22-healthkit-query` |
| `fix` | 버그 수정 | `fix/weekly-review-timezone` |
| `docs` | 문서 수정 | `docs/branch-strategy` |
| `refactor` | 동작 변경 없는 구조 개선 | `refactor/sync-validation` |
| `test` | 테스트 추가·수정 | `test/api-contract-edge-cases` |
| `chore` | 빌드·CI·설정·의존성 관리 | `chore/ci-concurrency` |

## 커밋 메시지 규칙

초기 커밋(`feat: initial commit`)과 일관되게 Conventional Commits 형식(`<type>: <요약>`)을 사용한다. `<type>`은 위 브랜치 접두사와 같은 목록을 사용한다.

건강 기록, 개인별 연구 결과, 키, 토큰은 커밋하지 않으며 로그와 텔레메트리 스팬에도 남기지 않는다.

## PR 및 병합 절차

1. 최신 `main`을 받은 뒤 작업 브랜치를 만든다.

   ```sh
   git switch main && git pull --ff-only
   git switch -c feat/task-22-healthkit-query
   ```

2. 변경 범위에 맞는 검사를 실행한다. 세부 명령은 [검사 명령](testing/checks.md)을 따른다.

   ```sh
   mise run check
   # Android·iOS 변경 시
   mise run test:android
   mise run test:ios
   ```

3. [PR 템플릿](../../.github/PULL_REQUEST_TEMPLATE.md)에 따라 `main` 대상 PR을 열고 관련 Backlog 작업 ID(`TASK-XX`) 또는 이슈 번호와 검증 결과를 적는다.
4. 필수 CI 검사 7개(`python`, `android`, `ios`, `CodeQL (python)`, `CodeQL (java-kotlin)`, `Gitleaks secret scan`, `Trivy filesystem scan`)가 모두 통과하고 팀원 1명 이상의 승인을 받았는지 확인한다.
5. **Squash and merge**로 병합하고 병합된 작업 브랜치를 삭제한다.

## GitHub 저장소 보호 규칙

`main` 보호와 병합 일관성을 위해 아래 설정을 적용한다. 저장소 Ruleset 및 General 설정 변경에는 GitHub 저장소 **Admin** 권한이 필요하다.

### 저장소 병합 설정 (Settings → General)

- **Pull Requests**: `Allow squash merging`만 허용하고 `Allow merge commits`·`Allow rebase merging`은 끈다.
- **Squash merge 커밋 형식**: 제목은 `PR_TITLE`, 본문은 `COMMIT_MESSAGES`를 사용한다.
- **Automatically delete head branches**: 켠다.

### `main` Ruleset (`main-protection`)

- **Target**: branch, `~DEFAULT_BRANCH` 포함 (`enforcement: active`)
- **규칙**:
  - 삭제 차단 (`deletion`) 및 강제 푸시 차단 (`non_fast_forward`)
  - PR 필수 (`pull_request`): 최소 승인 1명, 새 푸시 시 기존 승인 무효화(`dismiss_stale_reviews_on_push`), 모든 리뷰 스레드 해결 필수(`required_review_thread_resolution`), 병합 방식은 `squash`만 허용
  - 필수 상태 검사 (`required_status_checks`): 병합 전 최신 `main` 반영 필수(`strict_required_status_checks_policy`), GitHub Actions(`integration_id: 15368`)의 `python`, `android`, `ios`, `CodeQL (python)`, `CodeQL (java-kotlin)`, `Gitleaks secret scan`, `Trivy filesystem scan` 통과 필수
