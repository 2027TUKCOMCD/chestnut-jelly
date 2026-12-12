# Data-centric AI 실험 — 라이프로그 기반 스트레스 예측과 주간 회고

## 소개

[예측 시각·라벨·비교 방법](../docs/research/protocol.md)에 따라 ETRI 2026과 PMData에서 동일한 학습 설정으로 데이터 구성별 예측 손실을 비교한다. 정규화 CSV·개인별 예측·실행 출력은 Git 제외 경로인 `.local/ml/`에 둔다.

ETRI 예비실험과 두 자료의 집계 결과·해석은 [팀 참고자료 안내](../docs/README.md#외부-참고자료)에 따라 `references/findings/`에서 확인한다.

[시작하기](#시작하기) · [사용 방법](#사용-방법) · [테스트](#테스트) · [관련 문서](#관련-문서)

## 기술 스택

Python과 DuckDB로 입력을 정리하고 LightGBM으로 예측한다. 모델 민감도 분석에는 SciPy, 시각화에는 Matplotlib을 쓴다.

## 시작하기

저장소 루트에서 실행한다. ETRI 배포 파일은 `research/data/`에 두고, PMData 경로는 공식 압축을 풀어 `p01`~`p16`이 보이는 디렉터리로 바꾼다. macOS의 LightGBM은 libomp를 사용한다. [PMData 배포처](https://datasets.simula.no/pmdata/)

기존 체크아웃에 루트 `data/`가 있고 `research/data/`가 없으면 `mv data research/data`로 옮긴다. 두 경로가 모두 있으면 먼저 내용을 대조한다. 기존 실행 결과는 루트 `.local/ml/`에 그대로 둔다.

연구 환경은 [Pillow 공식 수정 커밋](https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08)을 소스에서 빌드한다. 최초 설치에는 C 컴파일러와 JPEG·zlib 개발 라이브러리가 필요하다. 수정된 정식 버전이 나오면 [프로젝트 설정](../pyproject.toml)의 소스 고정을 해제하고 잠금 파일을 갱신한다.

```sh
uv sync --locked --extra research
mkdir -p .local/ml
```

## 사용 방법

### 입력 준비

아래 명령은 최초 생성용이다. 이미 검증한 입력이 있으면 그대로 사용한다. 다시 생성할 때는 출력 경로를 바꿔 기존 파일을 보존하고 팀 참고자료의 입력 대조 기록에서 SHA-256을 확인한다.

```sh
uv run --locked --extra research python -c "from pathlib import Path; import duckdb; duckdb.sql(Path('research/experiments/etri_daily.sql').read_text()).write_csv('.local/ml/etri-coverage.csv', header=True)"
uv run --locked --extra research python -m research.experiments.pmdata /path/to/pmdata --timezone Europe/Oslo > .local/ml/pmdata-coverage.csv
```

### 데이터 구성별 비교

기존 CSV에 심박 관측 시간대 수(`heart_hours`)가 없으면 위 절차로 다시 만든다. `--timezone`은 전처리에 사용한 시간대를 기록한다. 입력 시각을 다시 변환하지 않는다.

```sh
uv run --locked --extra research python -m research.experiments.data_centric .local/ml/etri-coverage.csv --timezone Asia/Seoul
uv run --locked --extra research python -m research.experiments.data_centric .local/ml/pmdata-coverage.csv --timezone Europe/Oslo
```

기본값은 기존 사용자의 개발 검증이다. `--unseen`을 추가하면 평가 대상자를 학습에서 제외한다. 현재 입력의 고정 테스트는 완료했다. 같은 구간에 `--partition test`를 다시 실행하지 않는다.

매 실행의 `.local/ml/runs/<UTC 시각>/`에 다음 파일을 저장한다.

- `manifest.json`은 입력·소스·결과의 해시, 시간대, 분할, 환경, 특징 목록과 모델 설정을 기록한다.
- `summary.json`의 `training_pool`은 사용자 제외 전 학습 후보군의 품질을, `all`과 `groups`는 전체 및 관측 조건별 평가 결과를 담는다. `comparisons`의 `gain_ci`는 손실 감소량, 95% 구간 하한과 상한 순이다. 주 비교는 `D1_to_D4`다. 개인별 예측은 저장하지 않는다.

모델 민감도 분석은 위 명령에 `--logistic`을 추가한다. 사용자 제외 조건은 `--logistic --unseen`으로 실행한다. 두 경우 모두 개발 검증만 허용한다. `summary.json`의 `model`에 로지스틱 회귀 설정을, `logistic_minus_lightgbm`에 비교용 LightGBM 설정과 주 비교 이득의 모델 간 차이(`primary_gain_difference_ci`)를 기록한다.

[7일·14일 자가 기록과 센서별 기여도](experiments/history_sensors.md)는 `--history-sensors`로 실행한다.

[응답 빈도별 이력 선택과 시간 감쇠](experiments/history_policy.md)는 `research.experiments.history_policy`에서 자가 기록만으로 비교한다.

## 테스트

코드 변경 후에는 [개발 검증](../docs/development/testing/checks.md#개발-검증)의 `research/experiments` 단위 테스트를 실행한다.

## 기존 혼합 모델 재현

기존 실험은 혼합 가중치를 내부 검증으로 선택한다. 위의 데이터 구성별 비교는 모든 구성에 같은 LightGBM 설정을 적용하고 확률을 혼합하지 않는다.

```sh
uv run --locked --extra research python -m research.experiments.compare_stress .local/ml/etri-coverage.csv --timezone Asia/Seoul --explore
uv run --locked --extra research python -m research.experiments.compare_stress .local/ml/pmdata-coverage.csv --timezone Europe/Oslo --compare-sleep --explore
```

`--explore`는 개발 검증에서만 개인별 비공개 결과와 센서별 비교를 추가한다. `--predictions .local/ml/predictions.csv`로 개인별 예측을 저장하고 `research.experiments.plot_gains`로 시각화할 수 있다.

기존 혼합 모델과 PMData 수면 추가 비교 집계 결과는 [팀 참고자료 안내](../docs/README.md#외부-참고자료)에 따라 `references/findings/results.md`에서 확인한다.

## 관련 문서

[프로젝트 문서](../docs/README.md) · [선행연구와 평가 방법](../docs/research/protocol.md#선행연구와-평가-방법) · [기존 P1 모델](baseline/README.md)
