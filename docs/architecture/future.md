# 장기 확장 설계안 — 라이프로그 기반 스트레스 예측과 주간 회고

아래 내용은 향후 서비스 후보안이다. 현재 구현은 [아키텍처](overview.md)와 [저장·집계 규칙](data.md)을 따른다.

## 구성안

```mermaid
flowchart TB
    subgraph Device[1. 사용자 기기]
        IW[Apple Watch · iPhone 폰 로그] -->|BLE · WatchConnectivity| HK[HealthKit + 동의 폰 센서]
        AW[호환 스마트워치 · Android 폰 로그] -->|BLE · Health Connect Sync| HC[Health Connect + 동의 폰 센서]
        HK -->|iOS SDK · 7일 센서 기록| IOS[SwiftUI iOS 앱]
        HC -->|Android SDK · 7일 센서 기록| AND[Compose Android 앱]
    end
    IOS -->|HTTPS JSON · 스냅샷·자가기록| API[FastAPI: 인증 · 입력 검증 · 원자적 동기화]
    AND -->|HTTPS JSON · 스냅샷·자가기록| API
    API -->|SQL psycopg · 원본·자가기록| DB[(PostgreSQL)]
    API -->|내부 호출 · 스냅샷·집계 요청| AGG[달력 일별 집계 · 관측 이력]
    AGG -->|특징 벡터 · 결측/관측 플래그| MODEL[B0p/LightGBM 볼록 블렌드 · SHAP]
    MODEL -->|SQL psycopg · 예측 확률·기여도| DB
    DB -->|SQL 읽기 · 집계·자가기록·예측| REPORT[일일 요약 · 7일 주간 리포트]
    REPORT -->|JSON 응답 · 요약·7일 회고| API
    subgraph Research[3. 연구 · 학습 환경 - 물리 분리 운영]
        DATA[연구 데이터: ETRI · PMData] -->|로컬 파일 · 원본 CSV/JSON| PREP[어댑터 · 6대 누수 차단 · 시간/그룹 분할]
        PREP -->|DuckDB/Parquet · 특징·정답 테이블| TRAIN[자가 기록 대 워치 추가 · 시간 및 사용자 분할]
        TRAIN -->|파일 저장 · 학습 모델·가중치| ART[버전 고정 아티팩트: 모델 · w*]
    end
    ART -. 사용 범위·버전 확인 후 배치 .-> MODEL
```

- 연구 데이터 원본과 서비스 사용자 DB는 저장 위치와 접근 권한을 물리/논리적으로 분리한다.

## 데이터 모델 (최종 서비스 스키마안)

| 개체 | 주요 필드 | 무결성 · 연결 규칙 |
| --- | --- | --- |
| `User` | `user_id`, `created_at` | 서버가 확인한 사용자 ID로 모든 개인 데이터 접근 제한 |
| `SyncBatch` | `batch_id`, `user_id`, `source`, `period_start/end`, `timezone`, `status` | 전송 범위·출처·성공 상태 기록; 실패 배치의 부분 반영 방지 |
| `HealthRecord` | `user_id`, `source`, `source_record_id`, `type`, `start/end`, `value`, `unit` | 출처별 ID로 중복 방지; 수정·삭제 규약 명시 |
| `DailyFeature` | `user_id`, `day`, `feature_version`, `values`, `missing_flags`, `observed_counts` | 날짜·특징 버전별 관리, 원본 변경 시 재생성 |
| `SelfReport` | `user_id`, `day`, `fatigue`, `stress`, `recorded_at` | 사용자·날짜별 1건, 수정 시각 기록 |
| `Prediction` | `user_id`, `target_day`, `cutoff_at`, `model_version`, `probability` | 추론 시점·입력 버전 추적 |

- 주간 리포트는 `DailyFeature`·`SelfReport`·`Prediction`을 조합해 생성하며, 캐시 도입 시 원본 수정·삭제와 함께 무효화한다.
- 앱 자가 기록과 연구 설문 레이블은 별도 스키마로 관리한다.

## 집계 규칙

향후 모델 학습·추론 파이프라인에서도 현재 [일별 집계](data.md#일별-집계) 규칙(UTC·집계 시간대 보존, 플랫폼 중복 보정 걸음 집계 우선, 심박 관측 분포 병행 관리, 수면 합집합·고정 야간창 `전날 21시~당일 11시`, 미관측과 0 구분)을 동일하게 적용한다. 수면 단계가 없으면 단계 비율을 추정하지 않는다.

## MLOps 운영 설계

현재 오프라인 학습·로컬 추론 방법은 [ML 실행 가이드](../../research/baseline/README.md)에 있다. 모델을 서비스에 배포할 때 다음 절차를 제안한다.

1. **학습 기록** — 실행마다 데이터셋 버전, 코드 커밋, 의존성 버전, 특징·라벨 정의, 분할 조건과 평가 결과를 비공개 릴리스 명세에 기록한다.
2. **배포 승인** — [평가 프로토콜](../research/protocol.md)에 따라 대상별 기준선 성능을 검토한다. 합성 스냅샷으로 앱 입력과 학습 입력의 날짜 경계·결측·특징값이 일치하는지 확인하고 사람이 배포 버전을 선택한다.
3. **서빙과 복구** — 승인된 모델 파일과 명세를 버전별로 보관한다. FastAPI의 예측 모듈은 시작 시 지정한 파일의 해시·특징 버전을 확인한 뒤 한 번 로드한다. 복구 시 직전 승인 버전과 호환되는 특징 코드를 함께 배포한다.
4. **운영 관측** — 모델 버전별 추론 오류·지연, 입력 결측률을 집계한다. 원본 건강 기록이나 사용자 식별자는 운영 로그에서 제외한다. 입력 분포 변화는 재평가 신호로 사용하고, 성능 판단은 같은 라벨 정의로 결과가 확보된 표본에서 수행한다.

## 모델 설정

아래 설정은 후속 모델 후보이다. 현재 주 실험의 재현 설정은 [평가 프로토콜](../research/protocol.md)에 있다.

| 항목 | 설계안 및 재현성 규약 |
| --- | --- |
| 로지스틱 회귀 (`B1`) | 학습 구간 중앙값 대치·표준화, 정규화 `C ∈ {0.1, 1, 10}` |
| LightGBM (`B2`/`P1`~`P3`) | `num_leaves ∈ {7, 15, 31}`, `learning_rate ∈ {0.03, 0.1}` (내부 시간 검증 조기종료) |
| 아티팩트 · 버전 재현성 | `feature_ver` · `model_ver` · `cutoff_at` · `w*`를 `Prediction` 행에 영구 기록, SHAP 상위 3요인 비인과 연결 |
