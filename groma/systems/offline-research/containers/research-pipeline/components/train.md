---
type: C4 Component
title: P1 Baseline
status: stable
groma:
  id: train
  parent: research-pipeline
  code:
    - scanner: python
      file: research/baseline/train.py
    - scanner: python
      file: research/baseline/model.py
    - scanner: python
      file: research/baseline/features.py
    - scanner: python
      file: research/baseline/eval_utils.py
---

센서 특징과 개인별 과거 기록을 사용한 기존 P1 모델의 오프라인 비교 경로다.
