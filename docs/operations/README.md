# 실행 환경과 운영 — 라이프로그 기반 스트레스 예측과 주간 회고

개발·운용(실행)·데모 환경을 DB·계정·실행 경로 기준으로 분리한다. 오프라인 예측 연구([주 실험](../../research/README.md))는 세 환경 모두에서 서버에 학습 모델과 연구 데이터를 로드하지 않는다.

## 환경별 비교

| 구분 | 개발 환경 | 운용(실행) 환경 | 데모 환경 |
| --- | --- | --- | --- |
| 목적 | 빌드, 정적 검사, 자동 테스트, 문서 검사 | 실기기 연동 및 7일 원본 대조 | 5분 시연, OpenAPI 문서 확인(`/docs`) |
| PostgreSQL DB | 테스트별 임시 디렉터리 소켓 DB(자동 생성·종료) | `lifelog` | `lifelog_demo` (실측 DB와 완전 분리) |
| 인증·계정 | 테스트 픽스처 토큰 | `.local/token` 및 참여자별 `.local/users/*.token` | `weekly-demo`(7일 회고) · `delete-demo`(삭제 시연) |
| 네트워크·인증서 | 로컬 루프백(임시 PG) | Mac 로컬 서버 + 동일 신뢰 Wi-Fi, 사설 CA(`.local/Lifelog-CA.cer`) HTTPS `:8443` | Mac 로컬 서버(백업 서버 병행) + 사설 CA HTTPS `:8443` |
| 연구 모델 로드 | 없음(오프라인 실험 별도 실행) | 없음 | 없음 |
| 진입 명령 | `mise run setup` → `mise run check` | `createdb lifelog` → `prepare_local.py` → `mise run dev` | `createdb lifelog_demo` → `issue_token.py`·`weekly_demo.py` → `mise run demo` |

상용·외부 서버 배포는 과제 범위에서 제외한다.

## 환경별 실행 경로

- **개발** — [개발 검증과 검사 명령](../development/testing/checks.md)에 따라 `mise run setup` 후 `mise run check`로 정적 검사, 테스트(임시 PostgreSQL 자동 기동), OpenAPI 계약, 문서 검사를 실행한다.
- **운용(실행)** — [로컬 서버 실행](../development/setup.md#로컬-서버-실행) 절차로 `lifelog` DB와 사설 CA 인증서를 준비한 뒤 `mise run dev`(또는 `uv run --locked python backend/run.py`)로 서버를 시작한다. 기기에서 동기화한 값은 [실기기 대조](../development/testing/plan.md#실기기-대조) 절차로 확인한다.
- **데모** — [5분 시연](../development/testing/demo.md)과 [API 확인](../api/README.md#api-확인) 절차에 따라 `lifelog_demo` DB와 합성 계정(`weekly-demo`, `delete-demo`)을 준비한 뒤 `mise run demo`(또는 `LIFELOG_API_DOCS=1 uv run --locked python backend/run.py`)로 문서 모드 서버를 실행한다.
- **선택적 로컬 모니터링** — 트레이스·메트릭 확인이 필요할 때만 [docker-compose.monitoring.yml](../../docker-compose.monitoring.yml)로 루프백 전용 OpenObserve(`http://127.0.0.1:5080`)를 기동하고, 서버에 `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:5080/api/default`와 `OTEL_EXPORTER_OTLP_HEADERS`를 지정한다([요청 추적](../api/README.md#요청-추적)). `OPENOBSERVE_PASSWORD`는 실행 환경에서만 주입하며 Git에 커밋하지 않는다.
