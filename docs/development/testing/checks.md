# 개발 환경과 문서 검증 — 라이프로그 기반 스트레스 예측과 주간 회고

GitHub Actions는 `main` 푸시와 풀 리퀘스트에서 Ruff·ty 정적 검사, OpenAPI 스키마 일치 확인, Python 테스트·문서 검사, Android와 iOS의 단위 테스트·디버그 빌드를 실행한다. 보안 워크플로([`security.yml`](../../../.github/workflows/security.yml))는 CodeQL(`python`, `java-kotlin`), Gitleaks, Trivy 검사를 수행하고 [`dependabot.yml`](../../../.github/dependabot.yml)은 의존성 보안 업데이트 PR만 허용한다.

Gitleaks는 Git 이력에서 비밀정보를 검사하고 로그에서 값을 가린다. Trivy는 의존성 취약점을 한 번 검사해 수정 버전이 있는 HIGH·CRITICAL 항목이 발견되면 작업을 실패로 처리한다. 검사에 실패해도 SARIF 보고서가 생성됐다면 해당 실행의 `trivy-sarif` 아티팩트에서 확인할 수 있다.

## 개발 검증

로컬 백엔드 테스트와 `mise run check`에는 PostgreSQL 18.7의 `initdb`와 `pg_ctl`이 필요하다. [설치 예시](../setup.md#로컬-서버-실행)를 참고해 실행 경로를 설정한다. GitHub Actions는 `postgres:18.7` 서비스 컨테이너를 사용한다. 로컬 테스트는 임시 디렉터리의 전용 소켓을 사용하므로 별도로 서버를 시작할 필요가 없다.

```sh
# 백엔드·ML·연구 코드의 Ruff 및 ty 검사
mise run lint
uv run --locked --extra ml python -m unittest discover -s research/baseline -v
uv run --locked python backend/export_openapi.py --check
uv run --locked python -m unittest discover -s backend -v
# 연구 의존성 설치 후 (uv sync --locked --all-extras)
uv run --locked --extra research python -m unittest discover -s research/experiments -v
# 모바일 앱
(cd android && ./gradlew :app:testDebugUnitTest :app:assembleDebug)
mise run test:ios
xcodebuild -project ios/Lifelog.xcodeproj -scheme Lifelog \
  -configuration Debug -sdk iphoneos -derivedDataPath .build \
  CODE_SIGNING_ALLOWED=NO build
```

실기기 대조는 [시험 계획](plan.md)을 따른다.

## 문서 검증

저장소 루트에서 Markdown 문법과 내부 링크를 검사한다.

```sh
mise run docs
```
