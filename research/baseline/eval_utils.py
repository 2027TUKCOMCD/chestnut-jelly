"""Temporal splits, probability blending and uncertainty for offline evaluation."""
from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Mapping, Sequence
from itertools import product
from typing import Any

DEFAULT_EPS = 1e-4
DEFAULT_BLEND_GRID = (0.0, 0.15, 0.30, 0.50, 0.65, 0.80, 1.0)


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))


def honest_temporal_split(
    rows: Sequence[Mapping[str, Any]],
    holdout: float = 0.2,
    user_key: str = "user_id",
    date_key: str = "day",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Chronologically split each user's tail rows into holdout without leakage."""
    if not 0.0 < holdout < 1.0:
        raise ValueError("holdout must be strictly between 0 and 1")

    grouped: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row[user_key]].append(dict(row))

    train: list[dict[str, Any]] = []
    valid: list[dict[str, Any]] = []
    for user in sorted(grouped):
        ordered = sorted(grouped[user], key=lambda item: item[date_key])
        n_valid = max(1, int(round(len(ordered) * holdout)))
        split = len(ordered) - n_valid
        train.extend(ordered[:split])
        valid.extend(ordered[split:])
    return train, valid


def subject_prior_shrinkage(
    train_rows: Sequence[Mapping[str, Any]],
    label_key: str,
    user_key: str = "user_id",
    shrink: float = 5.0,
) -> tuple[dict[Any, float], float]:
    """Empirical-Bayes shrunk per-user positive rate using training labels only."""
    if shrink < 0:
        raise ValueError("shrink must be non-negative")

    counts: dict[Any, int] = defaultdict(int)
    positives: dict[Any, float] = defaultdict(float)
    total_count = 0
    total_pos = 0.0

    for row in train_rows:
        if _is_missing(row.get(label_key)):
            continue
        y_val = float(row[label_key])
        user = row[user_key]
        counts[user] += 1
        positives[user] += y_val
        total_count += 1
        total_pos += y_val

    if total_count == 0:
        raise ValueError("No non-missing labels found in training rows")

    global_prior = total_pos / total_count
    priors = {
        user: (positives[user] + shrink * global_prior) / (counts[user] + shrink)
        for user in counts
    }
    return priors, global_prior


def predict_subject_prior(
    rows: Sequence[Mapping[str, Any]],
    priors: Mapping[Any, float],
    global_prior: float,
    user_key: str = "user_id",
) -> list[float]:
    """Predict per-user baseline probabilities with global fallback for unseen users."""
    return [float(priors.get(row[user_key], global_prior)) for row in rows]


def binary_log_loss(
    y_true: Sequence[int],
    y_prob: Sequence[float],
    eps: float = DEFAULT_EPS,
) -> list[float]:
    """Per-sample binary cross-entropy loss with probability clipping."""
    if len(y_true) != len(y_prob):
        raise ValueError("y_true and y_prob must have identical length")
    losses: list[float] = []
    for y, p in zip(y_true, y_prob, strict=True):
        clipped = min(max(float(p), eps), 1.0 - eps)
        yi = int(y)
        losses.append(-(yi * math.log(clipped) + (1 - yi) * math.log(1.0 - clipped)))
    return losses


def mean_log_loss(
    y_true: Sequence[int],
    y_prob: Sequence[float],
    eps: float = DEFAULT_EPS,
) -> float:
    """Mean binary log-loss."""
    losses = binary_log_loss(y_true, y_prob, eps=eps)
    if not losses:
        raise ValueError("Cannot compute mean log-loss on empty input")
    return sum(losses) / len(losses)


def apply_convex_blend(
    base_probs: Sequence[float],
    model_probs: Sequence[float],
    weight: float,
    eps: float = DEFAULT_EPS,
) -> list[float]:
    """Compute (1 - weight) * base + weight * model, clipped to [eps, 1 - eps]."""
    if len(base_probs) != len(model_probs):
        raise ValueError("base_probs and model_probs must have identical length")
    return [
        min(max((1.0 - weight) * float(b) + weight * float(m), eps), 1.0 - eps)
        for b, m in zip(base_probs, model_probs, strict=True)
    ]


def select_convex_blend_weight(
    y_true: Sequence[int],
    base_probs: Sequence[float],
    model_probs: Sequence[float],
    grid: Sequence[float] = DEFAULT_BLEND_GRID,
    eps: float = DEFAULT_EPS,
) -> tuple[float, float]:
    """Select the convex blend weight minimizing inner-validation log-loss.

    Ties keep the earlier (more conservative) candidate weight.
    """
    best_weight = float(grid[0])
    best_loss = float("inf")
    for w in grid:
        blended = apply_convex_blend(base_probs, model_probs, float(w), eps=eps)
        loss = mean_log_loss(y_true, blended, eps=eps)
        if loss < best_loss - 1e-12:
            best_loss = loss
            best_weight = float(w)
    return best_weight, best_loss


def subject_cluster_bootstrap_ci(
    gains_by_user: Mapping[Any, Sequence[float]],
    n_bootstrap: int = 5000,
    seed: int = 2026,
    alpha: float = 0.05,
) -> tuple[float, float, float]:
    """Cluster-bootstrap 1-alpha interval by resampling users with replacement.

    Retains all days per sampled user and computes the observation-weighted mean gain.
    Returns (point_mean, ci_low, ci_high).
    """
    users = sorted(gains_by_user)
    if not users:
        raise ValueError("gains_by_user must not be empty")

    sums = [sum(float(x) for x in gains_by_user[u]) for u in users]
    counts = [len(gains_by_user[u]) for u in users]
    if any(c == 0 for c in counts):
        raise ValueError("Each user must have at least one observation")

    point_mean = sum(sums) / sum(counts)
    rng = random.Random(seed)
    n_users = len(users)
    draws: list[float] = []
    for _ in range(n_bootstrap):
        indices = [rng.randrange(n_users) for _ in range(n_users)]
        total_sum = sum(sums[i] for i in indices)
        total_cnt = sum(counts[i] for i in indices)
        draws.append(total_sum / total_cnt)

    draws.sort()
    lo_idx = max(0, min(n_bootstrap - 1, int(round((alpha / 2.0) * (n_bootstrap - 1)))))
    hi_idx = max(0, min(n_bootstrap - 1, int(round((1.0 - alpha / 2.0) * (n_bootstrap - 1)))))
    return point_mean, draws[lo_idx], draws[hi_idx]


def exact_signflip_p(user_means: Sequence[float]) -> float:
    """Two-sided exact sign-flip randomization p-value across users."""
    vals = [float(v) for v in user_means]
    n = len(vals)
    if n == 0:
        raise ValueError("user_means must not be empty")
    if n > 20:
        raise ValueError("Exact sign-flip enumeration is limited to <= 20 users")

    observed = abs(sum(vals) / n)
    extreme = 0
    total = 1 << n
    for signs in product((-1.0, 1.0), repeat=n):
        mean_val = sum(s * v for s, v in zip(signs, vals, strict=True)) / n
        if abs(mean_val) >= observed - 1e-12:
            extreme += 1
    return extreme / total


def holm_adjust(pvalues: Sequence[float]) -> list[float]:
    """Holm-Bonferroni step-down adjusted p-values."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda idx: pvalues[idx])
    adjusted = [0.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * float(pvalues[idx]))
        adjusted[idx] = min(1.0, running)
    return adjusted
