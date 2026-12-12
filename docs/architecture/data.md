# 저장과 집계 — 라이프로그 기반 스트레스 예측과 주간 회고

[PostgreSQL 스키마](../../backend/lifelog/infrastructure/postgres.py) · [도메인 집계 규칙](../../backend/lifelog/domain/policies.py) · [유스케이스](../../backend/lifelog/application/use_cases.py)

## 저장 범위

```mermaid
erDiagram
    SNAPSHOTS ||--o{ DAILY_HISTORY : "기간 내 일별 집계 교체 (owner, platform FK)"
    SNAPSHOTS ||--o{ MORNING_INPUTS : "00시-11시 마지막 입력 보존 (owner, platform FK)"
    REPORT_VERSIONS ||--o{ REPORT_SUBMISSIONS : "제출 ID 매핑 (owner, version FK)"

    SNAPSHOTS {
        text owner PK
        text platform PK
        bigint sequence UK
        timestamptz stored_at
        timestamptz snapshot_end
        text body
    }
    DAILY_HISTORY {
        text owner PK,FK
        text platform PK,FK
        text timezone PK
        date day PK
        timestamptz stored_at
        text body
    }
    MORNING_INPUTS {
        text owner PK,FK
        text platform PK,FK
        text timezone PK
        date day PK
        timestamptz stored_at
        text body
    }
    REPORT_VERSIONS {
        bigint version PK
        text owner UK
        date day
        int fatigue
        int stress
        timestamptz saved_at
        text timezone
    }
    REPORT_SUBMISSIONS {
        text owner PK,FK
        text submission_id PK
        bigint version FK
    }
```

- **센서** (`snapshots`, `daily_history`) — 사용자·플랫폼별로 최신 원본과 전송 기간의 일별 집계를 한 트랜잭션에서 교체한다. 빈 동기화도 반영하며 기간 밖 집계는 보존한다. `snapshots`는 `(owner, platform)`을 PK로 쓰고 `sequence`는 최신 플랫폼 판별용 `UNIQUE` 컬럼으로 둔다. `daily_history`·`morning_inputs`는 `(owner, platform)` 복합 FK(`ON DELETE CASCADE`)로 `snapshots`를 참조하며, `platform`은 `ios`·`android`·`legacy`로 제한하고 트리거로 `snapshot_end` 역행을 DB에서도 차단한다.
- **오전 11시** — 현지 당일 자정부터 11시 정각까지 서버에 저장된 당일 스냅샷 중 마지막 입력을 사용자·플랫폼·시간대·날짜별로 보존한다. `morning_inputs`에는 직전 6일의 일별 걸음 수와 심박 평균·표본 수, 종료가 확인된 야간 수면 분, 기준 시각과 저장 시각이 남는다. 세션 종료를 확인할 수 없는 iOS 수면은 회고에만 표시한다. 늦은 동기화는 회고 수치를 갱신하며 과거 판단을 바꾸지 않는다. 주간 회고의 플랫폼·시간대 폴백 순서는 [API 동작 규칙](../api/README.md)을 따른다.
- **출처** — 기기 메타데이터로 확인되는 심박·수면은 `watch` 또는 `phone`, 일별 걸음 집계와 불명확한 기기는 `unknown`이다. `observed_days`는 출처와 무관한 건강 기록 관측일 수다.
- **자가 기록** (`report_versions`, `report_submissions`) — 플랫폼 간에 공유한다. `fatigue`·`stress`는 DB `CHECK (BETWEEN 1 AND 5)`로 제한하고, `report_versions`의 `UNIQUE(owner, version)`과 `report_submissions`의 `(owner, version)` 복합 FK(`ON DELETE CASCADE`)·인덱스로 교차 소유자 참조를 막는다. 점수나 시간대가 바뀌거나 오전 11시 기준선을 넘어설 때만 새 버전을 만들고, `X-Timezone`을 생략하면 기존 시간대를 유지한다. 같은 `submission_id` 재시도 시 충돌 처리는 [요청 제한과 데이터 변경](../api/README.md#요청-제한과-데이터-변경)을 따른다. 같은 내용의 반복 제출은 최신 버전에 `submission_id`만 매핑해 멱등성을 유지한다. 입력·수정 버전, UTC 접수 시각(`TIMESTAMPTZ`)과 기기 시간대를 보존하고 회고에는 날짜별 최신 점수를 쓴다.
- **삭제** — 한 트랜잭션에서 본인의 모든 서버 기록을 자식 테이블부터 지운다. 저장 매체와 백업에서의 영구 삭제는 보장하지 않는다.

같은 사용자의 쓰기 요청은 트랜잭션 잠금으로 순서대로 처리한다. 조회 요청은 읽기 트랜잭션이 끝날 때까지 같은 시점의 자료를 읽는다. [저장소 선택 근거](../../backlog/decisions/로컬-서버에-PostgreSQL-사용.md)

## 일별 집계

```mermaid
flowchart LR
    SYNC["스냅샷 동기화"] --> SPLIT["현지 자정 기준 분할"]
    SPLIT --> HIST["daily_history 갱신 (걸음·심박·자정 분할 수면)"]
    SYNC --> CUT{"현지 당일 00:00~11:00 저장?"}
    CUT -->|예| MORN["morning_inputs 갱신 (직전 6일 걸음·심박·heart_hours + 전날 21시~당일 11시 종료 수면)"]
    CUT -->|11시 이후 늦은 동기화| LATE["과거 morning_inputs 유지 (회고만 갱신)"]
```

오전 입력의 각 날짜에는 심박이 관측된 현지 시각의 시간대 수(`heart_hours`, 0~24)도 저장한다. 같은 시간대의 여러 표본은 한 번만 센다. 이 필드가 없는 과거 입력은 D4 재현에 사용할 수 없다. 표본 수로 대체하거나 이후 동기화 자료로 소급해서 채우지 않는다.

[집계 코드](../../backend/lifelog/domain/policies.py)는 스냅샷 시간대의 자정을 기준으로 날짜를 나눈다.

- 걸음은 해당 날짜에 시작한 기록을 합산한다. 심박은 표본 수와 산술평균을 구한다. 관측한 0과 미관측을 구분한다.
- 수면은 날짜별로 잘라 실제 수면 구간의 합집합을 분 단위로 계산한다. 단계별 중복도 별도로 제거한다.
- [오전 입력](../../backlog/decisions/오전-예측-입력-보존.md)의 수면은 전날 21시부터 당일 11시까지 본다. 스냅샷 종료 시각까지 세션 종료가 확인된 구간만 쓴다.
