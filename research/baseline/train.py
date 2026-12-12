"""Train and evaluate P1 on one dataset's normalized daily CSV."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

import lightgbm as lgb

from .eval_utils import (
    honest_temporal_split,
    mean_log_loss,
    predict_subject_prior,
    select_convex_blend_weight,
    subject_prior_shrinkage,
)
from .features import FEATURES, daily_index
from .model import Predictor, matrix, sensor_probabilities


def train(rows):
    index = daily_index(rows)
    targets, scores = {}, {}
    for target in ("fatigue", "stress"):
        labeled_rows = [r for r in rows if r[target] not in ("", None)]
        development, held = honest_temporal_split(labeled_rows)
        fit, valid = honest_temporal_split(development, holdout=0.25)
        if not all((fit, valid, held)) or any(str(r[target]) not in ("0", "1") for r in labeled_rows):
            raise ValueError(f"{target} requires binary labels in each partition")
        labels = [int(r[target]) for r in fit]
        if len(set(labels)) < 2:
            raise ValueError(f"{target} needs both classes in training")
        booster = lgb.train(dict(objective="binary", num_leaves=7, learning_rate=0.03,
                                 num_threads=1, verbosity=-1, seed=2026),
                            lgb.Dataset(matrix(index, fit), label=labels, feature_name=FEATURES),
                            num_boost_round=100)
        priors, overall = subject_prior_shrinkage(fit, target)
        weight, _ = select_convex_blend_weight(
            [int(r[target]) for r in valid], predict_subject_prior(valid, priors, overall),
            sensor_probabilities(booster, index, valid))
        model = Predictor(booster, priors, overall, weight)
        targets[target] = model.artifact()
        truth = [int(r[target]) for r in held]
        scores[target] = dict(n=len(held), weight=weight,
                              B0=mean_log_loss(truth, [overall] * len(held)),
                              B0p=mean_log_loss(truth, predict_subject_prior(held, priors, overall)),
                              P1=mean_log_loss(truth, model.probabilities(index, held)))
    return dict(version="p1-v1", features=FEATURES, targets=targets), scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("artifact", type=Path)
    args = parser.parse_args()
    with args.csv.open(newline="", encoding="utf-8") as stream:
        bundle, scores = train(list(csv.DictReader(stream)))
    args.artifact.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(bundle, allow_nan=False).encode()
    with NamedTemporaryFile(dir=args.artifact.parent, delete=False) as output:
        output.write(data)
    Path(output.name).replace(args.artifact)
    print(f"P1 SHA-256: {hashlib.sha256(data).hexdigest()}", file=sys.stderr)
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
