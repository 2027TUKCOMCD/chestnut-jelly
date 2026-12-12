# 7일·14일 자가 기록과 센서별 기여도 — 라이프로그 기반 스트레스 예측과 주간 회고

2026-12-27 개발 검증 · [평가 방법](../../docs/research/protocol.md#자가-기록-기간과-센서별-기여도)

집계 결과와 해석은 [팀 참고자료 안내](../../docs/README.md#외부-참고자료)에 따라 `references/findings/`에서 확인한다.

## 재현

[연구 환경과 정규화 CSV](../README.md#시작하기)를 준비하고 저장소 루트에서 실행한다. 아래 명령은 각 자료의 기존 사용자 LightGBM 조건이다. 사용자 제외에는 `--unseen`, 로지스틱 회귀에는 `--logistic`, 두 조건을 함께 적용할 때는 두 옵션을 모두 붙인다.

```sh
uv run --locked --extra research python -m research.experiments.data_centric .local/ml/etri-coverage.csv --timezone Asia/Seoul --history-sensors
uv run --locked --extra research python -m research.experiments.data_centric .local/ml/pmdata-coverage.csv --timezone Europe/Oslo --history-sensors
```

`summary.json`에서 `all.scores`는 절대 손실과 Brier 점수, `comparisons`는 같은 날의 손실 감소량과 개선 사용자 수를 담는다. `D0_to_D0_14`는 자가 기록 이력 연장, `D4_14_without_steps_to_D4_14`는 14일 이력에서 걸음을 추가한 비교다. 실행 폴더는 `.local/ml/runs/` 아래에 있다.
