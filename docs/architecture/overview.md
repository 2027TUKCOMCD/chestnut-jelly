# 기술 구조 — 라이프로그 기반 스트레스 예측과 주간 회고

```mermaid
flowchart LR
    HK[HealthKit] -->|iOS SDK · 걸음·심박·수면| IOS[iOS]
    HC[Health Connect] -->|Android SDK · 걸음·심박·수면| AND[Android]
    IOS <-->|HTTPS JSON · 스냅샷·자가기록 / 요약·회고| API[FastAPI]
    AND <-->|HTTPS JSON · 스냅샷·자가기록 / 요약·회고| API
    API <-->|TCP·SQL psycopg · 스냅샷·집계·자가기록| DB[(PostgreSQL)]
```

두 앱은 사용자가 확인한 건강 기록과 자가 점수를 로컬 서버로 보낸다. 서버는 개인별 일일 요약과 7일 회고를 제공한다.

## Groma 지도

저장소 루트에서 [Groma 지도](../../groma/index.md)를 연다. 구성 요소별 소스 경로, 기록 동기화와 주간 회고 흐름, 연결된 Backlog.md 작업을 탐색할 수 있다.

`mise run backlog browser`를 실행하고 [Backlog 아키텍처 탭](http://127.0.0.1:6420/architecture)을 열면 보드에서 지도를 볼 수 있다.

```sh
mise run groma -- web --no-scan
mise run groma -- view --plain
```

웹 지도는 기본으로 `http://127.0.0.1:4747`에서 열린다. 처음 다시 스캔할 때는 `mise run groma -- plugin install`로 지정된 스캐너를 준비한다. 소스가 바뀌면 `mise run groma -- scan`으로 지도 근거를 갱신한다. macOS에서 Groma는 Apple Silicon을 지원한다.

## 모바일 앱

두 앱은 MVVM과 실용적 클린 아키텍처 계층을 함께 사용한다. 화면(`ui`/`App`)은 ViewModel에 동작을 전달하고, ViewModel은 도메인 유스케이스를 호출한다. 유스케이스와 도메인 규칙은 포트 인터페이스에만 의존하며 기기·네트워크·저장소 어댑터(`data`/`Data`)는 포트 구현체를 제공한다. 확인 대화상자는 화면에서 관리한다.

| 계층·책임 | Android | iOS |
|---|---|---|
| 표현 — 화면 | Compose [`LifelogScreen`](../../android/app/src/main/java/org/capstone/lifelog/ui/LifelogScreen.kt) | SwiftUI [`ContentView`](../../ios/App/ContentView.swift) |
| 표현 — 화면 상태 | [`LifelogViewModel`](../../android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt)의 `StateFlow` | [`Model`](../../ios/App/Model.swift)의 `@Published` 상태 |
| 도메인 — 모델·규칙 | [`Models.kt`](../../android/app/src/main/java/org/capstone/lifelog/domain/Models.kt) | [`Models.swift`](../../ios/Domain/Models.swift) |
| 도메인 — 포트 인터페이스 | [`Ports.kt`](../../android/app/src/main/java/org/capstone/lifelog/domain/Ports.kt) | [`Ports.swift`](../../ios/Domain/Ports.swift) |
| 응용 — 유스케이스 | [`LifelogUseCases.kt`](../../android/app/src/main/java/org/capstone/lifelog/domain/LifelogUseCases.kt) | [`LifelogUseCases.swift`](../../ios/Domain/LifelogUseCases.swift) |
| 데이터 — 기기·서버 어댑터 | [`HealthReader`](../../android/app/src/main/java/org/capstone/lifelog/data/HealthReader.kt), [`LifelogApi`](../../android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt), [`TraceContext`](../../android/app/src/main/java/org/capstone/lifelog/data/TraceContext.kt) | [`HealthReader`](../../ios/Data/HealthReader.swift), [`LifelogAPI`](../../ios/Data/LifelogAPI.swift), [`TraceContext`](../../ios/Data/TraceContext.swift) |
| 데이터 — 로컬 초안·요약 보존 | [`SharedPreferencesLocalDraftStore`](../../android/app/src/main/java/org/capstone/lifelog/data/LocalDraftStore.kt) | [`UserDefaultsDraftStore`](../../ios/Data/LocalDraftStore.swift) |
| 조립 루트 | [`MainActivity`](../../android/app/src/main/java/org/capstone/lifelog/MainActivity.kt) | [`LifelogApp`](../../ios/App/LifelogApp.swift) |

두 앱은 [스냅샷 건수 한도](../api/README.md#요청-제한과-데이터-변경)와 이전·현재 항목별 건수 기반의 [전송 전 경고](../features/ux.md)를 각자 네이티브 도메인 코드로 직접 확인한다(iOS [`Models.swift`](../../ios/Domain/Models.swift), Android [`Models.kt`](../../android/app/src/main/java/org/capstone/lifelog/domain/Models.kt)·[`HealthReader.kt`](../../android/app/src/main/java/org/capstone/lifelog/data/HealthReader.kt)). 원본 기록 조회, 메시지 표시, 전송과 재시도도 각 앱이 맡는다. [설계 근거](../../backlog/decisions/모바일-전송-전-검증을-각-앱에-직접-구현.md)

### 모바일 초안과 회고 보존

ViewModel은 조회한 센서 스냅샷을 메모리에만 보관하고 사용자가 확인한 뒤 전송한다. 앱 전용 저장소는 한 연결의 작성 중 점수, 제출 대기 중인 날짜·점수·제출 ID, 마지막 주간 회고를 보존한다. 연결 식별자는 서버 주소와 토큰을 결합한 SHA-256 해시다.

```mermaid
stateDiagram-v2
    state "미보존 · 비어 있음" as Empty
    state "현재 연결 활성 (초안·회고 복원)" as Active
    state "기존 자료 숨김 (타 연결 입력)" as Hidden
    state "요약 비움 · 재조회 안내" as StaleCleared

    [*] --> Empty
    Empty --> Active: 유효 연결 저장 / 해시 일치 복원
    Active --> Active: 자가 기록 저장 성공 (초안 삭제)
    Active --> Active: 단순 조회 실패 (직전 회고 유지)
    Active --> StaleCleared: 전송·저장 후 갱신 실패
    StaleCleared --> Active: 재조회 성공
    Active --> Hidden: 재시작 후 다른 연결 입력
    Hidden --> Active: 새 연결 자료 첫 저장 (교체)
    Active --> Empty: 연결 변경 또는 전체 삭제 성공
    StaleCleared --> Empty: 연결 변경 또는 전체 삭제 성공
```

- 주소와 토큰 형식이 유효하고 식별자가 같을 때 복원한다. iOS는 저장한 주소와 Keychain 토큰으로 자동 복원한다. Android의 재입력 절차는 [연결 안내](../development/setup.md#android-앱-실행)를 따른다. 연결 정보가 불완전하면 새 점수와 제출본을 보존할 수 없다. 서버는 각 요청의 토큰을 검증한다.
- 복원한 연결을 변경하거나 서버 기록을 삭제하면 해당 연결의 초안과 회고를 비운다. 재시작 후 다른 연결 정보를 입력하면 기존 자료를 숨기고, 그 연결의 자료를 처음 저장할 때 교체한다.
- 자가 기록 저장에 성공하면 제출본과 작성 중 점수를 지운다. 전송이나 저장 후 갱신에 실패하면 저장 완료를 표시하고 오래된 요약을 비운 뒤 재조회를 안내한다. 단순 조회 실패 시에는 직전 회고를 유지한다.
- 식별자가 없는 구버전 초안과 회고는 복원할 수 없다. 업데이트 전에 미전송 기록을 처리한다. 손상된 회고는 복원 시 폐기한다.

[설계 근거](../../backlog/decisions/모바일-자가-기록-초안과-주간-회고-로컬-보존.md)

## 서버

[조립 루트](../../backend/lifelog/main.py)에서 저장소·인증·추적 어댑터와 [HTTP 표현 계층](../../backend/lifelog/presentation/http.py)을 연결한다. 의존성은 안쪽(`presentation`·`infrastructure` → `application` → `domain`)으로만 향한다.

FastAPI 앱 하나가 PostgreSQL 연결과 트랜잭션 규칙을 공유한다.

| 계층·모듈 | 책임 |
| --- | --- |
| [domain/errors.py](../../backend/lifelog/domain/errors.py) | 도메인 예외 (`Conflict`, `InvalidPeriod`, 인증 예외) |
| [domain/models.py](../../backend/lifelog/domain/models.py) | 스냅샷·자가 기록·요약·주간 회고 모델과 입력 검증 |
| [domain/policies.py](../../backend/lifelog/domain/policies.py) | 일별 집계, 수면 합집합, 오전 11시 입력·라벨 창, 회고 구성 등 순수 규칙 |
| [domain/ports.py](../../backend/lifelog/domain/ports.py) | 저장소·UnitOfWork·토큰 인증 `Protocol` 포트 |
| [application/use_cases.py](../../backend/lifelog/application/use_cases.py) | `LifelogService`: 스냅샷 교체, 자가 기록 저장, 일일 요약·주간 회고, 삭제 유스케이스 |
| [infrastructure/postgres.py](../../backend/lifelog/infrastructure/postgres.py) | PostgreSQL 연결·잠금, 스키마 초기화, 저장소·UnitOfWork 구현체 |
| [infrastructure/auth.py](../../backend/lifelog/infrastructure/auth.py) | 환경 변수·파일 기반 토큰 인증 어댑터 |
| [infrastructure/telemetry.py](../../backend/lifelog/infrastructure/telemetry.py) | W3C `traceparent` 전파와 선택적 OTLP 추적·메트릭 |
| [presentation/http.py](../../backend/lifelog/presentation/http.py) | FastAPI 라우트, 본문 크기 제한, 인증·오류→HTTP 상태 변환 |
| [main.py](../../backend/lifelog/main.py) | 앱 생성과 의존성 조립 (`create_app`, `app`) |

동기화는 회고에 의존하지 않는다. 삭제 도중 오류가 발생하면 같은 트랜잭션의 변경이 함께 취소된다.

[API 동작 규칙](../api/README.md) · [저장과 집계](data.md)

## 연구와 서비스

[주 실험](../../research/README.md)은 ETRI와 PMData에서 LightGBM 설정을 고정하고 관측 정보, 개인별 변화량, 심박 집계 방식의 효과를 비교한다. [기존 P1 모델](../../research/baseline/README.md)은 오프라인 비교용이다. 두 실험은 오프라인에서 수행한다. 서버는 연구 데이터와 학습 모델을 불러오지 않고 회고를 제공한다. [설계 근거](../../backlog/decisions/연구와-서비스-분리.md)

[설계 결정](../README.md#설계-결정) · [장기 확장 설계안](future.md)
