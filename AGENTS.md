# 라이프로그 기반 스트레스 예측과 주간 회고 작업 지침

## 프로젝트 범위

루트의 모바일 앱(`android/`, `ios/`)과 로컬 서버(`backend/`)가 건강 기록을 수집하고 주간 회고를 제공한다. 주 실험은 `research/experiments/`, P1 비교 모델은 `research/baseline/`에서 관리한다.

## 작업별 참고 문서

[요구사항](docs/features/requirements.md)에서 개발 범위를, [기술 구조](docs/architecture/overview.md)에서 모듈별 책임을 확인한다.

[문서 목차](docs/README.md)에서 작업에 필요한 자료를 찾고, 문서를 수정할 때는 [작성·관리 기준](docs/development/documentation.md)을 따른다.

앱·서버 변경은 [API 규칙](docs/api/README.md), 실험 변경은 [평가 프로토콜](docs/research/protocol.md), 설계 근거는 [결정 기록](docs/README.md#설계-결정)을 확인한다.

연구를 설계하거나 선행연구를 조사할 때는 `references/자료목록.md`에서 [외부 참고자료](docs/README.md#외부-참고자료)를 찾는다. 별도 저장소가 없으면 요구사항과 평가 프로토콜에 연결된 원문을 확인한다.

## 변경 규칙

- 동작이 바뀌면 관련 문서와 테스트를 함께 갱신한다.
- 건강 기록·개인별 연구 결과·키·토큰은 Git에 올리지 않으며 로그와 텔레메트리 스팬에도 남기지 않는다. 대학 지정 서식과 그 서식으로 작성한 문서는 형식을 유지한다.

## 실행과 검증

루트에서 `mise tasks`로 [작업 목록](mise.toml)을 확인하고 `mise run check`로 기본 검사를 실행한다.

[시작하기](README.md#시작하기)와 [테스트](README.md#테스트)를 기준으로 변경 범위에 맞게 검증한다.

서버와 연구 코드는 `mise run test`, 문서는 `mise run docs`로 검사한다. API 스키마가 바뀌면 `mise run api:export`로 `docs/api/openapi.json`을 갱신하고 `mise run api:check`로 확인한다. 세부 명령은 [영역별 검사 명령](docs/development/testing/checks.md)을 따른다.

## 완료 기준

장기 확장안과 현재 동작을 구분하고 [실기기 시험](docs/development/testing/plan.md) 여부를 밝힌다. 실행한 검사와 결과, 확인하지 못한 항목을 보고한다.

<!-- BACKLOG.MD GUIDELINES START -->
<!-- backlog.md-instructions-version: 2.0.0 -->
## Backlog.md

[작업 관리 안내](backlog/README.md)에서 프로젝트별 규칙을 확인한다. 저장소 루트에서 `mise run backlog agent-instructions`를 실행하고, 안내의 `backlog` 명령은 `mise run backlog`로 실행한다. 하위 명령의 도움말은 `mise run backlog -- <명령> --help`로 확인한다.

계획이나 인수인계가 필요한 작업은 먼저 검색하고, 기존 작업이 없으면 완료 기준과 함께 등록한다. 작업 상태와 검증 결과는 CLI로 갱신한다. 요구사항은 `docs/`에서 관리하고 작업에 원문 경로를 남긴다. 설계 결정은 Backlog CLI로 관리하고 관련 작업에 결정 ID를 연결한다.
<!-- BACKLOG.MD GUIDELINES END -->

<!-- groma:start -->
<!-- groma-instructions-version: 2.0.0 -->
## Architecture map (Groma)

This map covers the project's parts, files, connections, and flows. It can be incomplete or out of date; then the code is right.

- Before searching code for structure, flows, or where changes go, run `mise run groma -- view --plain` alone.
- Open any listed system, container, group, part, or flow with `mise run groma -- view <id> --plain`.
- See a file's part and connections with `mise run groma -- view <path> --plain`.
- Skip it for local edits in known files or unrelated work.
- Change architecture records in `groma/` with the Groma CLI. Use `mise run groma -- agent-instructions` for guidance.
<!-- groma:end -->
