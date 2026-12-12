"""Shared batch and server-side P1 inference."""
import hashlib
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import lightgbm as lgb
import numpy as np

from .eval_utils import apply_convex_blend, predict_subject_prior
from .features import FEATURES, features


def matrix(index, rows):
    return np.asarray([features(index, row["user_id"], date.fromisoformat(row["day"]))
                       for row in rows], dtype=float)


def sensor_probabilities(booster: lgb.Booster, index, rows) -> list[float]:
    predictions = booster.predict(matrix(index, rows), num_threads=1)
    if not isinstance(predictions, np.ndarray) or predictions.ndim != 1:
        raise ValueError("Expected one probability per row")
    return predictions.tolist()


@dataclass
class Predictor:
    booster: lgb.Booster
    priors: dict
    global_prior: float
    weight: float

    def probabilities(self, index, rows):
        base = predict_subject_prior(rows, self.priors, self.global_prior)
        sensor = sensor_probabilities(self.booster, index, rows)
        return apply_convex_blend(base, sensor, self.weight)

    def artifact(self):
        return dict(model=self.booster.model_to_string(), priors=self.priors,
                    global_prior=self.global_prior, weight=self.weight)


def load_models(path, *, expected_sha256: str):
    # Verify the exact bytes passed to LightGBM against a trusted training digest.
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_sha256:
        raise ValueError("P1 artifact SHA-256 mismatch")
    bundle = json.loads(data)
    if bundle["version"] != "p1-v1" or bundle["features"] != FEATURES:
        raise ValueError("Incompatible P1 artifact")
    return {target: Predictor(lgb.Booster(model_str=params["model"]), params["priors"],
                              params["global_prior"], params["weight"])
            for target, params in bundle["targets"].items()}
