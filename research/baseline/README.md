# P1 학습과 추론

## 소개

P1은 기존 실험과 호환되는 오프라인 비교 모델이다. 이번 연구의 주 실험과 개발 검증은 [Data-centric AI 실험과 결과](../README.md)에 있다.

[시작하기](#시작하기) · [사용 방법](#사용-방법) · [테스트](#테스트) · [관련 문서](#관련-문서)

## 기술 스택

Python과 LightGBM을 사용한다. 버전은 [프로젝트 설정](../../pyproject.toml)에서 관리한다.

## 시작하기

### 입력

데이터셋별로 CSV를 준비한다. 한 행은 한 사용자의 현지 예측일이다. 필수 열은 다음과 같다.

```csv
user_id,day,steps,heart_rate,sleep_minutes,fatigue,stress
demo,2026-11-01,5200,72,405,0,1
```

- 걸음은 전날 총합, 심박은 전날 측정 평균(bpm), 수면은 기상일에 귀속한 고정 야간창의 수면 분이다. 준비 단계에서 예측 시각까지 확인 가능한 값만 집계한다. 주 실험은 오전 11시를 기준으로 종료된 세션만 포함한다.
- 빈 센서·라벨은 빈 칸으로 둔다. 관측된 걸음 0은 그대로 쓴다. 라벨은 데이터셋별로 방향과 고위험 기준을 정해 0/1로 변환한다.
- 앱의 7일 스냅샷에서 전날 전체를 확보할 수 있는 예측일은 최대 6일이다. 현재 값과 이전 최대 5일의 개인 평균 대비 변화량, 관측일 수, 당일 결측 여부, 마지막 관측 경과일을 만든다.

## 사용 방법

### 실행

저장소 루트에서 실행한다. macOS에서는 LightGBM에 OpenMP 런타임(libomp)이 필요하다.

```sh
uv sync --locked --extra ml
uv run --locked --extra ml python -m research.baseline.train research/data/pmdata_daily.csv .local/ml/pmdata-p1.json
```

이 명령은 최종 구간을 채점하므로 고정 평가 때 실행한다. 레이블이 있는 날을 사용자별 시간순 60/20/20으로 나눈다. 학습 구간으로 모델과 기준선을 적합하고 검증 구간에서 혼합 가중치를 선택한다. 출력은 테스트 구간의 B0·B0p·P1 Log-Loss다. 저장 파일에는 두 모델과 학습 사용자별 기준선이 포함되므로 비공개 경로에 보관한다.

학습 직후 표준 오류에 출력되는 `P1 SHA-256` 값을 모델과 별도로 안전하게 보관한다. 추론 전에 이 값을 환경 변수 `P1_SHA256`에 설정한다. [LightGBM 보안 권고](https://github.com/advisories/GHSA-fhjh-xqqj-cjf5)에 따라 직접 학습한 모델만 사용한다. 출처가 불분명한 파일에서 해시를 새로 계산해 승인하지 않는다.

추론 호출 예시에서 `rows`는 위와 같은 센서 행 목록이다. 라벨은 필요하지 않다. 신규 사용자에게는 학습 집단 기준선을 적용한다.

```python
import os

from research.baseline.features import daily_index
from research.baseline.model import load_models

models = load_models(".local/ml/pmdata-p1.json", expected_sha256=os.environ["P1_SHA256"])
index = daily_index(rows)
query = [{"user_id": "demo", "day": "2026-11-01"}]
probability = models["fatigue"].probabilities(index, query)[0]
```

## 테스트

저장소 루트에서 [개발 검증](../../docs/development/testing/checks.md#개발-검증)의 `research/baseline` 단위 테스트를 실행한다.

## 관련 문서

데이터셋별 최종 평가는 [평가 프로토콜](../../docs/research/protocol.md)을 따른다.
