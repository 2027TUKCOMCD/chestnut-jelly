# 5분 시연 — 라이프로그 기반 스트레스 예측과 주간 회고

[환경별 비교와 실행 경로](../../operations/README.md) · [합성 계정 준비](plan.md#7일-회고-시험) · [연구 결과](../../../research/README.md)

합성 계정과 실측 계정을 구분한다. 데모는 실측 DB(`lifelog`)와 분리된 `lifelog_demo` DB에서 실행하며, 삭제 시연에는 초기화해도 되는 별도 합성 계정(`delete-demo`)을 사용한다.

## 데모 환경 준비와 실행

```sh
# 1) 전용 합성 계정 발급 (최초 1회)
uv run --locked python backend/issue_token.py weekly-demo
uv run --locked python backend/issue_token.py delete-demo

# 2) weekly-demo 7일 회고 합성 자료 적재 (재실행 시 weekly-demo만 초기화)
uv run --locked python backend/weekly_demo.py

# 3) 데모·문서 모드 서버 실행 (lifelog_demo DB)
mise run demo
```

`mise run demo`는 `LIFELOG_API_DOCS=1 uv run --locked --isolated --no-dev python backend/run.py`와 같다. 직접 실행이 필요하면 `LIFELOG_API_DOCS=1 uv run --locked python backend/run.py`를 사용한다.

- **`weekly-demo`** — 서울 시간 기준 오늘에 맞춘 7일 회고·수면 누락일·자가 점수 시연용 계정.
- **`delete-demo`** — `DELETE /data` 삭제 시연 전용 계정. 시연 후에도 실측 계정과 `weekly-demo` 자료에 영향을 주지 않는다.

## 시연 순서

| 시간 | 시연 내용 |
| --- | --- |
| 0~1분 | 기기 기록을 동기화하고 일별 기록을 확인한다. |
| 1~3분 | 자가 기록을 입력·수정하고 7일 회고의 변화량을 설명한다. |
| 3~4분 | 재전송과 삭제 결과를 확인한다. |
| 4~5분 | 독립 벤치마크의 실제 손실과 워치 적용률을 제시한다. |
