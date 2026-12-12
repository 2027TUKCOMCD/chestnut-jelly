# 문서 목차 — 라이프로그 기반 스트레스 예측과 주간 회고

[프로젝트 소개](../README.md) · [작업 지침](../AGENTS.md) · [작업 관리](../backlog/README.md)

## 문서 분류 기준

| 분류 | 문서 |
| --- | --- |
| [구조](architecture/) | [기술 구조](architecture/overview.md) · [저장과 집계](architecture/data.md) |
| [개발](development/) | [검증 계획](development/testing/plan.md) · [서버·앱 연결](development/setup.md) · [검사 명령](development/testing/checks.md) · [문서 작성과 관리](development/documentation.md) · [브랜치 전략](development/branch-strategy.md) |
| [연구](research/) | [평가 프로토콜](research/protocol.md) · [논문 준비](research/paper/README.md) |
| [기능](features/) | [요구사항](features/requirements.md) · [화면과 UX](features/ux.md) |
| [API](api/) | [API 동작 규칙](api/README.md) · [OpenAPI 스키마](api/openapi.json) |
| [설계 결정](../backlog/decisions/) | [결정 기록 목록](#설계-결정) |
| [운영](operations/) | [로컬 서버와 기기 점검](operations/README.md) |

## 작업별 안내

| 작업 | 먼저 읽을 문서 | 함께 확인할 내용 |
| --- | --- | --- |
| 설치·실행 | [로컬 서버와 앱](../README.md#시작하기) | [개발·문서 검증](../README.md#테스트) |
| 기능·화면 변경 | [요구사항·위험·참고문헌](features/requirements.md) | [화면과 UX](features/ux.md) |
| 서버·앱 연동 | [기술 구조](architecture/overview.md) | [API 동작 규칙](api/README.md) · [저장과 집계](architecture/data.md) |
| 예측 실험 | [Data-centric AI 평가·누수 방지 기준](research/protocol.md) | [주 실험 재현·결과](../research/README.md) · [기존 P1 모델](../research/baseline/README.md) |
| 선행연구 조사 | [외부 참고자료](#외부-참고자료) | [요구사항의 참고문헌](features/requirements.md#참고문헌) · [평가 방법의 근거](research/protocol.md#선행연구와-평가-방법) |
| 앱 검증·시연 | [수용 기준·실기기 대조](development/testing/plan.md) | [검증 결과](development/testing/results.md) · [5분 시연](development/testing/demo.md) |
| 브랜치·PR | [브랜치 전략](development/branch-strategy.md) | [PR 템플릿](../.github/PULL_REQUEST_TEMPLATE.md) · [검사 명령](development/testing/checks.md) |
| 향후 설계 검토 | [장기 확장안](architecture/future.md) | [남은 결정](features/requirements.md#팀과-남은-결정) |
| 학교 제출 | [별도 저장소 이용 안내](#외부-참고자료) | `references/univ/`에서 과제 정보·일정, 작성 안내, 서식과 제출 문서를 확인한다. |
| 논문 준비 | [2027년 논문경진대회](research/paper/README.md) | [연구 질문과 비교 기준](research/protocol.md) |

## 외부 참고자료

대학 제출 자료, 논문, 대회 안내, 공개 코드와 팀 연구 결과는 별도 비공개 Git 저장소에서 관리한다. 접근 권한이 있는 팀원은 프로젝트 루트에서 다음 명령으로 자료를 받는다. `references/`가 없어도 앱을 실행하고 실험을 재현할 수 있다.

```sh
git clone https://github.com/capstone-30/references.git references
```

`references/자료목록.md`에서 대학 자료(`univ/`), 대회·공개 코드(`competition/`, `code/`), 데이터셋 이용 조건(`datasets/`), 문헌(`literature/`), 팀 연구 결과(`findings/`)의 위치와 출처를 확인한다. 실험용 데이터 준비는 [연구 실행 안내](../research/README.md#시작하기)를 따른다.

## 설계 결정

[설계 결정 원문](../backlog/decisions/)과 [결정 기록 관리 방법](../backlog/README.md#설계-결정)을 참고한다.

## 기획 발표 자료

[발표 슬라이드](https://www.figma.com/slides/2GJuI6phvKueUXgSVV0ABU) 전체 32장으로 구성되어 있다. [초기 iOS 시제품 화면](features/assets/ios-simulator.png)과 현재 서비스의 [핵심 기능](../README.md#핵심-기능) 및 [시스템 구성](architecture/overview.md)을 함께 참고한다.
