# 화면 및 UX — 라이프로그 기반 스트레스 예측과 주간 회고

## 화면 구성

| 화면 | 사용자가 할 수 있는 일 |
|---|---|
| 오늘 | 마지막 동기화 시각과 건강 기록을 확인하고 오늘 또는 직전 6일의 피로·스트레스를 1~5점으로 저장·수정한다. 응답이 끊긴 초안은 재전송하거나 새로 작성한다. |
| 오늘 · 동기화 | 최근 7일 기기 기록을 조회해 직전 서버 스냅샷과 항목별 건수를 비교한 뒤 교체를 승인한다. 건수 한도 초과나 대량 감소 시 안내·경고를 표시한다. |
| 주간 회고 | 조회 시작일과 종료일, 요일별 스트레스·피로 막대(빈칸은 미기록), 날짜별 걸음·심박·수면과 확인된 기기 유형을 본다. |
| 설정 | HTTPS 주소와 토큰을 입력하고 읽기 권한을 요청하며 서버 기록을 삭제한다. 연결별 [초안과 회고 보존](../architecture/overview.md#모바일-초안과-회고-보존) 규칙을 따른다. |

두 앱 모두 상단 상태 바(작업 중 표시, `시연용 합성 자료` 배너, 안내·오류 메시지)와 하단 3개 탭(`오늘`, `회고`/`주간 회고`, `설정`)으로 구성된다. 서버 요청 처리 중(`busy`)에는 탭 전환과 입력이 잠긴다.

## 화면 전환 흐름

```mermaid
flowchart TD
    subgraph Tabs["하단 탭 전환"]
        Today["오늘 탭"]
        Weekly["주간 회고 탭"]
        Settings["설정 탭"]
        Today <--> Weekly
        Weekly <--> Settings
        Today <--> Settings
    end

    Today --> ConnCheck{"서버 연결 여부"}
    ConnCheck -- "미연결 (토큰 없음 · 기본 주소)" --> GoSettings["설정에서 서버 연결하기"]
    GoSettings --> Settings
    ConnCheck -- "연결됨" --> TodayLoad["주간 회고 불러오기"]
    TodayLoad --> TodaySummary["일일 건강 기록 갱신"]

    Today --> DraftCheck{"미확인 초안 여부"}
    DraftCheck -- "없음" --> InputScore["스트레스·피로 입력 (1~5)"]
    InputScore --> SaveToday["오늘 기록 저장"]
    InputScore --> OpenPrev["이전 날짜에 저장"]
    OpenPrev --> PrevDialog["이전 날짜 선택 대화상자 (직전 6일 · 취소)"]
    DraftCheck -- "응답 끊김으로 보존됨" --> Pending["재전송 대기 상태 (같은 기록 다시 보내기 · 새 응답 작성)"]

    Today --> ReadDevice["기기 기록 조회 (최근 7일 · Android 14 이상)"]
    ReadDevice --> Preview["항목별 건수 미리보기"]
    Preview --> Compare["전송 전 서버 기록과 비교"]
    Compare --> WarnCheck{"0건 또는 절반 이하 감소"}
    WarnCheck -- "예" --> LossDialog["교체 전송 경고 확인창 (취소 · 교체 전송)"]
    WarnCheck -- "아니오" --> Upload["서버 스냅샷 교체 전송"]
    LossDialog -- "교체 전송" --> Upload

    Weekly --> WeekLoad["주간 회고 불러오기"]
    WeekLoad --> WeekView["7일 기간 · 관측/기록 일수 · 요일별 막대 · 일별 상세 (미조회 시 연결 안내)"]

    Settings --> AuthInput["HTTPS 주소 · 토큰 입력"]
    AuthInput --> SettingsLoad["주간 회고 불러오기 (연결 확인 · 초안/회고 복원)"]
    Settings --> PermReq["건강 기록 읽기 권한 요청"]
    PermReq --> OsPerm["OS 권한 화면 (iOS HealthKit · Android Health Connect)"]
    Settings --> DeleteBtn["서버의 모든 기록 삭제"]
    DeleteBtn --> DeleteDialog["전체 삭제 확인창 (취소 · 모두 삭제)"]
```

## 주요 화면 와이어프레임

현재 저장소에 포함된 참고 이미지는 [초기 iOS 시제품 화면](assets/ios-simulator.png) 1장이며, 최신 화면 구성의 와이어프레임·캡처는 아래 규칙에 따라 `docs/features/assets/`에 추가한다.

| 파일 경로 | 대상 화면 | 포함할 핵심 요소 |
|---|---|---|
| `assets/screen-today.png` | 오늘 | 일일 건강 기록(미연결 시 설정 이동 버튼), 날짜별 자가 기록(정상 입력 · 재전송 대기 초안), 최근 7일 동기화(건수 미리보기 · 서버 비교 · 감소 경고) |
| `assets/screen-weekly.png` | 주간 회고 | 조회 기간과 관측/자가 기록 일수, 요일별 스트레스·피로 막대 그래프(미기록은 빈칸), 날짜별 걸음·심박·수면·기기 유형·스트레스 변화량·예측 보류 사유 |
| `assets/screen-settings.png` | 설정 | HTTPS 서버 주소·인증 토큰 입력, 건강 데이터 읽기 권한 요청, 서버의 모든 기록 삭제 |
| `assets/screen-dialogs.png` (선택) | 주요 확인창 | 이전 날짜 선택(직전 6일), 교체 전송 감소 경고, 전체 삭제 확인 |

- 실제 개인 건강 기록, 실서버 주소, 인증 토큰은 포함하지 않고 시연용 합성 자료나 더미 값만 사용한다.
- 미구현 화면은 현재 동작과 구분해 표기하거나 [장기 확장안](../architecture/future.md)에 분리한다.
- 이미지를 추가하거나 [초기 iOS 시제품 화면](assets/ios-simulator.png)을 대체할 때 [프로젝트 소개](../../README.md#주요-화면)와 [문서 목차](../README.md#기획-발표-자료)의 링크를 함께 갱신한다.

## 동기화와 자가 기록 흐름

요청 제한·상태 코드·충돌 규칙은 [API 동작 규칙](../api/README.md#요청-제한과-데이터-변경)을 따른다.

```mermaid
sequenceDiagram
    participant U as 사용자
    participant A as 모바일 앱
    participant S as 로컬 서버

    Note over U,S: 1. 스냅샷 동기화
    U->>A: 최근 7일 조회
    A->>A: 기기 기록 조회 (Android 전체 거절 시 중단)
    alt 건수 한도 초과
        A-->>U: 전송 불가 안내
    else 한도 이내
        A->>S: GET /summary (기존 건수 비교)
        S-->>A: 항목별 건수
        opt 0건 또는 기존 항목 절반 이하 감소
            A-->>U: 권한·기기 동기화 추가 경고
        end
        U->>A: 교체 승인
        alt 조회 후 권한 변경
            A-->>U: 전송 중단 · 재조회 안내
        else 권한 유지
            A->>S: PUT /snapshot
            S-->>A: 성공 / 오류 (API 규칙 참조)
        end
    end

    Note over U,S: 2. 자가 기록 저장 및 재전송
    U->>A: 피로·스트레스 저장 (submission_id 발급)
    A->>S: PUT /reports/{day}
    alt 응답 끊김
        U->>A: 같은 submission_id로 재전송
        A->>S: PUT /reports/{day}
        S-->>A: 성공 / 충돌 오류 (API 규칙 참조)
    else 정상 응답
        S-->>A: 저장 완료
    end
```

스트레스 변화량은 해당 날짜의 자가 점수에서 조회 기간 중 앞선 응답의 평균을 뺀 값이다. 비교에 사용한 응답 횟수를 함께 표시한다. 미응답일은 평균에서 제외하며 첫 응답에는 변화량을 표시하지 않는다.

오늘 탭의 일일 건강 기록은 마지막으로 불러온 회고의 종료일과 시간대를 기준으로 표시한다. 두 화면 모두 걸음 수가 0으로 관측되면 ‘0보’, 관측값이 없으면 ‘기록 없음’으로 표시한다.

전체 삭제를 승인하면 [저장 범위](../architecture/data.md#저장-범위)에 따라 서버 기록을 지우고, 성공 시 해당 연결의 [로컬 초안과 회고](../architecture/overview.md#모바일-초안과-회고-보존)도 비운다. 기기 건강 앱 원본은 유지한다. 확인창에서 취소하면 삭제 요청을 보내지 않는다.

iPhone에서는 서버에 연결하기 전에도 기기 조회 직후 걸음·심박·수면의 기록 건수를 확인할 수 있다. 걸음은 일별 집계 건수이므로 걸음 수가 0보로 집계된 날도 1건이다. 0건인 항목은 건강 앱의 기록, 기기 동기화 상태와 읽기 권한을 확인한다. 서버와 비교할 때는 기존 건수를 조회하고 교체를 승인한 뒤에만 기기 기록을 보낸다.

Android 14 이상에서는 Health Connect에서 허용한 항목만 조회한다. 서버 연결 전에도 항목별 건수를 확인할 수 있다. 허용한 항목에 기록이 없으면 ‘0건’, 권한이 없으면 ‘조회 제외’로 표시한다. 모두 거절하면 권한 설정을 안내하고 전송할 스냅샷을 만들지 않는다.

조회 후 권한이 달라지면 전송을 중단하고 재조회를 안내한다. 일부만 허용한 상태에서 교체하면 읽지 못한 항목도 조회 기간의 서버 기록에서 빠질 수 있다. 전송 전 항목별 건수와 감소 경고를 확인하고 취소할 수 있다.
