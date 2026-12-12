---
type: C4 Component
title: Data-centric Experiments
status: stable
groma:
  id: data-centric
  parent: research-pipeline
  code:
    - scanner: python
      file: research/experiments/data_centric.py
    - scanner: python
      file: research/experiments/compare_stress.py
    - scanner: python
      file: research/experiments/pmdata.py
    - scanner: python
      file: research/experiments/history_policy.py
    - scanner: python
      file: research/experiments/run_log.py
    - scanner: python
      file: research/experiments/plot_gains.py
      symbol: main
---

ETRI와 PMData에서 관측 정보, 개인별 변화량, 심박 집계 방식을 비교하고 실행 정보를 기록한다.
