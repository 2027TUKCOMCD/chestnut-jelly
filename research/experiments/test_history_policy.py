import json
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from research.experiments.history_policy import (
    FEATURES,
    UNIFORM,
    add_history,
    choose_thresholds,
    evaluate,
)
from research.experiments.test_data_centric import sample


class HistoryPolicyTests(unittest.TestCase):
    def test_calendar_decay_ignores_future_other_user_and_missing_days(self):
        day = date(2026, 1, 16)
        rows: list[dict] = [
            dict(user_id='a', day=(day - timedelta(days=lag)).isoformat(), label=y)
            for lag, y in [(0, 1), (1, 1), (4, 0), (14, 0), (15, 1), (-1, 1)]
        ]
        rows.append(dict(rows[1], user_id='b'))
        add_history(rows)
        self.assertEqual(rows[0]['recent_count'], 2)
        self.assertAlmostEqual(rows[0]['weighted7'], (2 / 1.5 + 2.5) / 7)
        self.assertAlmostEqual(rows[0]['weighted14'], (3 / (1.5 + 2 ** (-13 / 3)) + 2.5) / 8)
        self.assertEqual(rows[-1]['weighted14'], .5)

    def test_inner_selection_respects_boundary_and_prefers_fixed_ties(self):
        rows = [dict(label=1, recent_count=2, D0=.1, D0_14=.9),
                dict(label=1, recent_count=3, D0=.8, D0_14=.2)]
        self.assertEqual(choose_thresholds(rows), (8, 3))
        self.assertEqual(choose_thresholds(rows[:1]), (8, 8))
        self.assertEqual(choose_thresholds([dict(rows[0], D0=.9)]), (0, 0))

    def test_selection_and_refit_exclude_target_user_and_test_tail(self):
        data = sample()
        calls = []

        def fit(train, held, versions, logistic):
            calls.append((len(train), len(held), versions))
            if versions is UNIFORM:
                self.assertLess(max(r['day'] for r in train), min(r['day'] for r in held))
                self.assertLess(max(r['day'] for r in held), '2026-01-19')
            else:
                self.assertTrue({r['user_id'] for r in train}.isdisjoint(r['user_id'] for r in held))
            for r in held:
                r.update(dict.fromkeys(versions, .5))

        with patch('research.experiments.history_policy.fit_versions', side_effect=fit):
            result = evaluate(data, unseen=True)
        self.assertEqual(calls, [(14, 4, UNIFORM), (18, 6, FEATURES)] * 2)
        self.assertEqual(result['threshold_folds'], {'0': 2})
        self.assertEqual(result['changed_days'], 0)
        self.assertEqual(set(result['gain_7_to_14_by_selected_window']), {'7'})
        self.assertEqual(result['users_using_both'], 0)
        self.assertNotIn('user_id', json.dumps(result, allow_nan=False))
        changed = [dict(r, stress='1') if r['day'] >= '2026-01-25' else r for r in data]
        self.assertEqual(evaluate(changed, logistic=True), evaluate(data, logistic=True))
