"""Regression tests for temporal split, blending, and uncertainty helpers."""
import math
import unittest

from research.baseline.eval_utils import (
    apply_convex_blend,
    binary_log_loss,
    exact_signflip_p,
    holm_adjust,
    honest_temporal_split,
    mean_log_loss,
    predict_subject_prior,
    select_convex_blend_weight,
    subject_cluster_bootstrap_ci,
    subject_prior_shrinkage,
)


class EvalUtilsTests(unittest.TestCase):
    def test_temporal_split_preserves_chronological_order_per_user(self):
        rows = [
            {"user_id": "u1", "day": "2026-11-03", "y": 1},
            {"user_id": "u1", "day": "2026-11-01", "y": 0},
            {"user_id": "u1", "day": "2026-11-02", "y": 0},
            {"user_id": "u1", "day": "2026-11-04", "y": 1},
            {"user_id": "u2", "day": "2026-11-02", "y": 1},
            {"user_id": "u2", "day": "2026-11-01", "y": 0},
        ]
        train, valid = honest_temporal_split(rows, holdout=0.25)
        u1_train = [r["day"] for r in train if r["user_id"] == "u1"]
        u1_valid = [r["day"] for r in valid if r["user_id"] == "u1"]
        self.assertEqual(u1_train, ["2026-11-01", "2026-11-02", "2026-11-03"])
        self.assertEqual(u1_valid, ["2026-11-04"])
        self.assertLess(max(u1_train), min(u1_valid))

        u2_train = [r["day"] for r in train if r["user_id"] == "u2"]
        u2_valid = [r["day"] for r in valid if r["user_id"] == "u2"]
        self.assertEqual(u2_train, ["2026-11-01"])
        self.assertEqual(u2_valid, ["2026-11-02"])

    def test_subject_prior_uses_nonmissing_and_falls_back_for_unseen_user(self):
        train = [
            {"user_id": "a", "stress": 1},
            {"user_id": "a", "stress": None},
            {"user_id": "b", "stress": 0},
        ]
        priors, glob = subject_prior_shrinkage(train, "stress", shrink=5.0)
        self.assertAlmostEqual(glob, 0.5)
        self.assertAlmostEqual(priors["a"], 3.5 / 6.0)
        self.assertAlmostEqual(priors["b"], 2.5 / 6.0)

        preds = predict_subject_prior(
            [{"user_id": "a"}, {"user_id": "new_user"}], priors, glob
        )
        self.assertAlmostEqual(preds[0], 3.5 / 6.0)
        self.assertAlmostEqual(preds[1], 0.5)

    def test_convex_blend_prefers_conservative_tie_and_endpoints(self):
        y = [0, 1, 0, 1]
        half = [0.5, 0.5, 0.5, 0.5]
        w, loss = select_convex_blend_weight(y, half, half)
        self.assertEqual(w, 0.0)
        self.assertAlmostEqual(loss, math.log(2.0))

        good = [0.1, 0.9]
        bad = [0.9, 0.1]
        self.assertEqual(select_convex_blend_weight([0, 1], good, bad)[0], 0.0)
        self.assertEqual(select_convex_blend_weight([0, 1], bad, good)[0], 1.0)
        self.assertEqual(apply_convex_blend([0.2], [0.8], 0.5), [0.5])
        self.assertAlmostEqual(mean_log_loss([0, 1], [0.5, 0.5]), sum(binary_log_loss([0, 1], [0.5, 0.5])) / 2)

    def test_uncertainty_bootstrap_signflip_and_holm(self):
        gains = {f"u{i}": [0.02, 0.03] for i in range(10)}
        point, lo, hi = subject_cluster_bootstrap_ci(gains, n_bootstrap=200, seed=0)
        self.assertAlmostEqual(point, 0.025)
        self.assertAlmostEqual(lo, 0.025)
        self.assertAlmostEqual(hi, 0.025)

        # All 10 users positive -> exact two-sided p = 2 / 1024
        self.assertAlmostEqual(exact_signflip_p([0.02] * 10), 2 / 1024)
        # Holm step-down adjustment
        adjusted = holm_adjust([0.01, 0.04, 0.20])
        self.assertAlmostEqual(adjusted[0], 0.03)
        self.assertAlmostEqual(adjusted[1], 0.08)
        self.assertAlmostEqual(adjusted[2], 0.20)


if __name__ == "__main__":
    unittest.main()
