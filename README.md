# 라이프로그 기반 스트레스 예측에서 워치 데이터의 추가 가치 평가와 스트레스·피로 주간 회고 서비스

## 소개

데이터 중심 인공지능(Data-centric AI) 방법론으로 오전 11시까지 수집한 라이프로그의 결측 처리와 개인별 변화량이 당일 스트레스 예측에 미치는 영향을 평가합니다. [같은 사람과 날짜에서 데이터 구성별 결과](research/README.md)를 비교합니다. iOS·Android 앱에서는 걸음·심박·수면과 스트레스·피로 자가 점수를 7일 단위로 돌아볼 수 있습니다.

[시작하기](#시작하기) · [사용 방법](#사용-방법) · [테스트](#테스트) · [관련 문서](#관련-문서)

### 핵심 기능

- iOS와 Android에서 동기화할 걸음·심박·수면 기록을 확인한 뒤 서버로 전송합니다.
- 날짜별로 스트레스와 피로 점수를 기록하고 건강 기록과 함께 7일 그래프로 비교합니다.
- [예측 연구](research/README.md)에서는 같은 사람과 날짜를 기준으로 워치 데이터 유무에 따른 예측 오차를 비교합니다.

[요구사항과 위험 관리](docs/features/requirements.md)

### 주요 화면

[iOS 시제품 화면](docs/features/assets/ios-simulator.png) · [화면과 UX](docs/features/ux.md) · [5분 시연](docs/development/testing/demo.md)

## 기술 스택

| 영역 | 구성 |
| --- | --- |
| 로컬 서버 | Python · FastAPI · PostgreSQL · uv |
| 모바일 앱 | iOS · HealthKit / Android · Health Connect |
| 예측 연구 | DuckDB · LightGBM · Matplotlib |

### 아키텍처

두 앱이 HTTPS로 로컬 서버에 기록을 전송합니다. [현재 구조](docs/architecture/overview.md) · [저장과 집계](docs/architecture/data.md)

서비스는 [Android](android/), [iOS](ios/), [서버](backend/)로 구성됩니다. [연구](research/README.md)는 [주 실험](research/experiments/)과 [P1 비교 모델](research/baseline/)로 나뉩니다.

## 시작하기

저장소 루트에서 `mise install`과 `mise run setup`을 순서대로 실행합니다. [작업 목록](mise.toml)은 `mise tasks`로 확인하고 기본 검사는 `mise run check`로 실행합니다. [모바일 개발 환경](docs/development/setup.md)을 준비한 뒤 `mise run test:android`, `mise run test:ios`로 각 영역을 검사합니다.

### 작업 관리

저장소 루트에서 `mise run backlog browser`로 보드를 엽니다. 준비 사항과 작업 등록·공유 방법은 [Backlog.md 작업 관리 안내](backlog/README.md)를 참고하세요.

### 사전 요구사항

Mac과 휴대폰을 같은 신뢰할 수 있는 Wi-Fi에 연결합니다. 필요한 도구와 버전은 [로컬 개발 환경](docs/development/setup.md#로컬-서버-실행)과 [의존성](pyproject.toml)을 기준으로 준비합니다. 건강 기록과 키, 토큰은 Git에 올리지 않습니다.

### 설치 및 실행

[로컬 서버 실행](docs/development/setup.md#로컬-서버-실행) 절차에 따라 PostgreSQL 데이터베이스, 인증서, 로컬 서버를 준비합니다.

공개 인증서를 설치하고 `https://MAC_IP:8443/health`에서 `{"status":"ok"}`를 확인합니다. [iPhone 연결](docs/development/setup.md#iphone-앱-실행) · [Android 연결](docs/development/setup.md#android-앱-실행)

## 사용 방법

오늘 탭에서 기기 기록을 조회해 건수를 확인한 뒤 전송합니다. 자가 점수를 저장하면 주간 회고에 날짜별 기록과 7일 그래프가 표시됩니다.

[API 확인](docs/api/README.md#api-확인) · [연구 재현과 결과](research/README.md) · [P1 학습과 추론](research/baseline/README.md)

## 테스트

기본 검사는 저장소 루트에서 `mise run check`로 실행합니다. 백엔드 테스트용 임시 PostgreSQL 요구사항과 [영역별 검사 명령](docs/development/testing/checks.md#개발-검증), [실기기 시험 계획](docs/development/testing/plan.md)은 해당 문서를 참고합니다.

## 관련 문서

[프로젝트 문서 목차](docs/README.md)에서 설계, 개발과 검증, 기능, API, 설계 결정, 운영 자료를 찾을 수 있습니다. 논문과 대회 자료는 [외부 참고자료](docs/README.md#외부-참고자료)에서 안내합니다.

[작업 지침](AGENTS.md) · [설계 결정](docs/README.md#설계-결정) · [학교 제출 자료](docs/README.md#작업별-안내) · [의존성](pyproject.toml)

## 제3자 라이선스

- Gradle Wrapper (`android/gradlew`, `android/gradlew.bat`, `android/gradle/wrapper/gradle-wrapper.jar`)는 [Apache License 2.0](android/LICENSE-APACHE-2.0.txt)을 따릅니다.
- 논문 작성에 사용하는 [IEEEtran 클래스](docs/research/paper/IEEEtran.cls)는 [LaTeX Project Public License 1.3](https://www.latex-project.org/lppl/lppl-1-3/)을 따릅니다.
