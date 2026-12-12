# API 동작 규칙 — 라이프로그 기반 스트레스 예측과 주간 회고

두 앱은 로컬 서버에도 HTTPS로만 연결하며 리디렉션을 따르지 않는다. 설정에 최종 서버 주소를 입력한다.

두 앱은 각 REST 엔드포인트를 직접 호출한다. 보호된 요청마다 개인 Bearer 토큰과 W3C `traceparent` 헤더를 보낸다. 참여자 토큰 파일의 추가·교체·삭제는 다음 인증부터 반영된다. 토큰 설정을 읽거나 검증할 수 없으면 인증을 중단하고 503을 반환한다. 건강 기록 조회 HTTP 응답은 `Cache-Control: no-store`로 중간 캐시를 막고, 모바일 앱의 저장 범위는 [초안과 회고 보존](../architecture/overview.md#모바일-초안과-회고-보존)을 따른다.

요청·응답 스키마는 저장소의 [`openapi.json`](openapi.json)과 [문서 모드](#api-확인)의 Scalar(`/docs`) 또는 OpenAPI(`/openapi.json`)에서 확인한다. 스키마를 바꾼 뒤에는 `mise run api:export`로 파일을 갱신하고 `mise run api:check`로 서버·모바일 계약 일치를 검증한다. [스키마 내보내기](../../backend/export_openapi.py)는 DB 연결 없이 정렬된 JSON을 생성한다. [계약 시험](../../backend/test_openapi_contract.py)은 스키마 최신 상태와 Android·iOS 액션·헤더·필드 일치를 검사한다.

| 요청 | 동작 |
|---|---|
| `PUT /snapshot`, `PUT /reports/{day}` | 최초 저장 201, 갱신·재전송 200. `save-report`의 날짜는 `YYYY-MM-DD`. |
| `GET /summary` | `snapshot_stored_at`은 현재 원본의 서버 저장 시각(UTC). `counts`는 항목별 건수다. 저장 시각은 동일 원본 재전송 시 유지하며 원본이 없으면 `null`이다. |
| `GET /weekly-report` | `snapshot_stored_at`은 최신 원본, 날짜별 `morning_stored_at`은 오전 입력의 서버 저장 시각이다. 현지 오늘 또는 `end_day=YYYY-MM-DD`까지 7일을 반환한다. 스냅샷 시간대를 우선하고 없으면 앱의 `X-Timezone`을 쓴다. |

`X-Platform`은 `ios` 또는 `android`다. 헤더가 없으면 본인의 최근 스냅샷을 조회한다. 주간 회고의 일별 집계와 오전 입력은 각각 날짜별로 요청 플랫폼·현재 시간대 자료를 우선하고, 해당 날짜가 없으면 이전 시간대(최신 저장 순) 또는 같은 소유자의 출처 미지정 자료로 폴백한다. 실기기 대조는 지정한 플랫폼과 시간대의 오전 입력만 사용한다.

## 요청 추적

`traceparent`는 W3C Trace Context 형식을 따른다. `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` 또는 `OTEL_EXPORTER_OTLP_ENDPOINT`가 설정된 경우에만 서버가 OpenTelemetry OTLP/HTTP로 스팬을 내보낸다. OpenObserve로 전송할 때는 기본 엔드포인트(`http://127.0.0.1:5080/api/default`)와 `OTEL_EXPORTER_OTLP_HEADERS=Authorization=Basic%20<BASE64_CREDENTIAL>`을 함께 설정한다. `OTEL_METRICS_EXPORT_ENABLED=true`를 추가하면 같은 엔드포인트(`/v1/metrics`)로 등록 경로의 `http.server.request.duration` 히스토그램을 내보낸다. HTTP 속성은 메서드, 등록된 경로 서식과 응답 상태 코드로 제한한다. 원본 URL, 쿼리, `tracestate`와 예외 내용은 수집하지 않는다. HTTP 요청·응답 헤더, 인증 토큰, 건강 기록과 자가 점수는 스팬과 메트릭에 기록하지 않는다([설계 근거](../../backlog/decisions/OpenTelemetry-추적과-OpenAPI-계약-검증.md)).

## 요청 제한과 데이터 변경

- 스냅샷은 최대 50,000건이다. 요청 본문이 10 MiB를 넘으면 413, 기존 스냅샷보다 종료 시각이 이르면 409를 반환한다.
- 자가 기록을 재전송할 때는 같은 제출 ID를 쓴다. 같은 ID로 날짜·점수나 시간대를 바꾸면 409를 반환한다.
- `DELETE /data`는 인증한 사용자의 모든 플랫폼 기록을 삭제한다. [저장 범위](../architecture/data.md)

## API 확인

엔드포인트와 요청 형식을 확인하려면 Scalar 문서 모드로 서버를 시작한다.

```sh
LIFELOG_API_DOCS=1 uv run --locked python backend/run.py
```

로컬 CA를 신뢰하는 브라우저에서 `https://MAC_IP:8443/docs`를 열고, 인증이 필요한 요청에는 `.local/token` 값을 입력한다. 문서 모드는 [별도 PostgreSQL 데이터베이스](../development/setup.md#로컬-서버-실행) `lifelog_demo`를 사용한다. 화면을 불러오려면 jsDelivr에 접속할 수 있어야 한다.
