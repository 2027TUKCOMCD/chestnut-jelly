# 응답 빈도별 이력 선택과 시간 감쇠 — 라이프로그 기반 스트레스 예측과 주간 회고

2026-12-27 개발 검증 · [평가 방법](../../docs/research/protocol.md#응답-빈도별-이력-선택과-시간-감쇠) · [7일·14일 고정 기간 실험](history_sensors.md)

집계 결과와 해석은 [팀 참고자료 안내](../../docs/README.md#외부-참고자료)에 따라 `references/findings/`에서 확인한다.

## 재현

[입력 준비](../README.md#입력-준비) 후 루트에서 실행한다. 기본은 기존 사용자 LGB다. LR에는 `--logistic`, 사용자 제외에는 `--unseen`, 두 조건을 함께 적용할 때는 두 옵션을 모두 붙인다. 고정 테스트 실행 옵션은 없다.

```sh
uv run --locked --extra research python -m research.experiments.history_policy .local/ml/etri-coverage.csv --timezone Asia/Seoul
uv run --locked --extra research python -m research.experiments.history_policy .local/ml/pmdata-coverage.csv --timezone Europe/Oslo
```

`.local/ml/runs/`의 각 실행 폴더에서 `manifest.json`은 입력·코드 해시, 학습 설정과 선택 규칙을 기록한다. `summary.json`의 `scores`는 Log-Loss와 Brier 점수, `comparisons`는 쌍별 손실 감소량·개선 인원·95% 구간, `threshold_folds`는 기준별 선택 횟수를 담는다.
