import json
import unittest
from argparse import Namespace
from datetime import date, timedelta
from math import isnan, log, nan
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from research.baseline.features import SENSORS
from research.experiments.compare_stress import MODEL, ROUNDS, model_inputs, prepare
from research.experiments.data_centric import (
    VERSIONS,
    add_weighted_delta,
    evaluate,
    logistic_predict,
    predict_versions,
    weighted_delta,
)
from research.experiments.run_log import save_run


def sample():
    return [dict(user_id=u, day=(date(2026, 1, 1) + timedelta(days=i)).isoformat(),
                 steps=0, heart_rate=60 + i, heart_hours=12, stress=str(i % 2), sleep_minutes='')
            for u in ('a', 'b') for i in range(30)]


class DataCentricTests(unittest.TestCase):
    def test_model_inputs_follow_requested_column_order(self):
        data = sample()
        training, held = prepare(data, 'validation', SENSORS)
        x, labels, evaluation = model_inputs(training, held, ['heart_rate_value', 'steps_value'])
        self.assertEqual(x[:2].tolist(), [[60, 0], [61, 0]])
        self.assertEqual(labels[:2].tolist(), [0, 1])
        self.assertEqual(evaluation[0].tolist(), [78, 0])
        self.assertNotIn('heart_rate_value', data[0])

    def test_history_sensor_ablation_uses_paired_days_and_same_gate(self):
        with self.assertRaisesRegex(ValueError, 'validation-only'):
            evaluate([], 'test', history_sensors=True)
        data = sample()
        data[18].update(heart_rate='', heart_hours='')
        report = evaluate(data, history_sensors=True, logistic=True, unseen=True)
        versions = report['features']
        self.assertNotIn('D4_without_sleep_minutes', versions)
        self.assertEqual(versions['D4_14'], ['history_14', *VERSIONS['D4'][1:]])
        for group, version in [('limited', 'D0_14'), ('sufficient', 'D4_14')]:
            scores = report['groups'][group]['scores']
            self.assertEqual(scores['D5_14'], scores[version])
        self.assertEqual(report['all']['n'], 12)
        self.assertEqual(report['all']['D5_watch_days'], 11)
        self.assertNotIn('D4_14', VERSIONS)

        data[0]['sleep_minutes'] = 300
        report = evaluate(data, history_sensors=True)
        for full in ('D4', 'D4_14'):
            for sensor in SENSORS:
                reduced = f'{full}_without_{sensor}'
                self.assertEqual(report['features'][reduced],
                                 [k for k in report['features'][full] if not k.startswith(sensor + '_')])
                scores = report['all']['scores']
                gain = report['comparisons'][f'{reduced}_to_{full}']['gain_ci'][0]
                self.assertAlmostEqual(gain, scores[reduced]['log_loss'] - scores[full]['log_loss'])
        changed = [dict(r, stress='1', steps=999) if r['day'] >= '2026-01-25' else r for r in data]
        self.assertEqual(evaluate(changed, history_sensors=True), report)

    def test_logistic_scaling_uses_only_observed_training_values(self):
        train = [dict(label=i, x=10 + 4 * i, constant=5, absent=nan) for i in (0, 1)]
        held = [dict(x=x, constant=100, absent=50) for x in (14, 12, nan, 1000)]
        names = ['x', 'constant', 'absent']
        p, center, missing, _ = logistic_predict(train, held, names)
        # At the optimum for standardized inputs -1, +1 the L2 gradient is zero.
        self.assertAlmostEqual(log(p / (1 - p)), 2 * (1 - p), places=5)
        self.assertAlmostEqual(center, .5)
        self.assertEqual(missing, center)
        self.assertAlmostEqual(logistic_predict(train, held[:1], names)[0], p)
        with self.assertRaisesRegex(ValueError, 'Both classes'):
            logistic_predict(train[:1], held, names)

    def test_logistic_is_validation_only_and_preserves_watch_policy(self):
        with self.assertRaisesRegex(ValueError, 'validation-only'):
            evaluate([], 'test', logistic=True)
        data = sample()
        for row in data:
            if row['day'] >= '2026-01-19':
                row.update(heart_rate='', heart_hours='')
        report = evaluate(data, unseen=True, logistic=True)
        self.assertEqual(report['model']['objective'], 'logistic')
        self.assertEqual(report['all']['D5_fallback_days'], 12)
        self.assertEqual(report['all']['scores']['D5'], report['all']['scores']['D0'])
        reference = evaluate(data, unseen=True)
        change = report['logistic_minus_lightgbm']['primary_gain_difference_ci']
        self.assertAlmostEqual(change[0], report['comparisons']['D1_to_D4']['gain_ci'][0]
                               - reference['comparisons']['D1_to_D4']['gain_ci'][0])
        self.assertNotIn('user_id', json.dumps(report, allow_nan=False))

    def test_split_and_history_follow_each_users_labeled_calendar(self):
        data = sample()
        for row in data:
            if row['user_id'] == 'b' and (row['day'] == '2026-01-06' or row['day'] > '2026-01-11'):
                row['stress'] = ''
        training, validation = prepare(data[::-1], 'validation', SENSORS)
        self.assertEqual([sum(r['user_id'] == u for r in training) for u in ('a', 'b')], [18, 6])
        self.assertEqual([r['day'] for r in validation if r['user_id'] == 'a'],
                         [f'2026-01-{day}' for day in range(19, 25)])
        held = [r for r in validation if r['user_id'] == 'b']
        self.assertEqual([r['day'] for r in held], ['2026-01-08', '2026-01-09'])
        # Jan 6 is missing. Jan 8's positive response enters history only on Jan 9.
        self.assertEqual([r['history'] for r in held], [4.5 / 11, 5.5 / 11])

    def test_weighted_history_respects_user_calendar_and_missing_days(self):
        day = date(2026, 1, 10)
        calendar = {('a', day - timedelta(days=lag)): dict(heart_rate=bpm, heart_hours=h)
                    for lag, bpm, h in [(0, 80, 8), (1, 60, 3), (2, '', ''), (5, 100, 1),
                                        (6, 120, 20), (-1, 120, 24)]}
        calendar['b', day - timedelta(days=1)] = dict(heart_rate=100, heart_hours=12)
        self.assertEqual(weighted_delta(calendar, 'a', day), 10)
        self.assertTrue(isnan(weighted_delta(calendar, 'a', day - timedelta(days=2))))
        self.assertTrue(isnan(weighted_delta(calendar, 'b', day - timedelta(days=1))))

    def test_feature_ablation_and_coverage_validation(self):
        self.assertEqual(VERSIONS['D0'], ['history'])
        self.assertEqual(VERSIONS['D1'], ['history', 'steps_value', 'heart_rate_value', 'sleep_minutes_value'])
        deltas = {f'{s}_delta' for s in SENSORS}
        self.assertEqual(set(VERSIONS['D3']) - set(VERSIONS['D2']), deltas)
        self.assertEqual(set(VERSIONS['D3_no_quality']), set(VERSIONS['D1']) | deltas)
        self.assertEqual(set(VERSIONS['D4']) ^ set(VERSIONS['D3']),
                         {'heart_rate_delta', 'heart_rate_weighted_delta'})
        data = sample()
        for hours in ('', 0, 25, 2.5):
            with self.subTest(hours=hours), self.assertRaises(ValueError):
                evaluate([dict(data[0], heart_hours=hours), *data[1:]])

    def test_same_days_unseen_folds_and_fallback_without_refitting(self):
        data = sample()
        for i in (18, 19):
            data[i].update(heart_rate='', heart_hours='')
        training, held = prepare(data, 'validation', SENSORS)
        add_weighted_delta(data, training + held)

        def predict(train, test, names):
            self.assertTrue({r['user_id'] for r in train}.isdisjoint(r['user_id'] for r in test))
            self.assertTrue(all(name in train[0] for name in names))
            return [.2 if names == VERSIONS['D0'] else .8] * len(test)

        with patch('research.experiments.data_centric.fit_predict', side_effect=predict) as fit:
            predict_versions(training, held, unseen=True)
            self.assertEqual(fit.call_count, 2 * len(VERSIONS))
        self.assertEqual(len(held), 12)
        self.assertEqual([r['D5'] for r in held], [.2, .2] + [.8] * 10)
        self.assertEqual({r['group'] for r in held}, {'limited', 'consecutive_gap', 'sufficient'})

    def test_validation_excludes_test_tail_and_manifest_tracks_versions(self):
        data = sample()
        report = evaluate(data)
        changed = [dict(r, stress='1', heart_rate=90, heart_hours=1) if r['day'] >= '2026-01-25'
                   else r for r in data]
        self.assertEqual(evaluate(changed), report)
        self.assertEqual(report['primary'], 'D1_to_D4')
        self.assertEqual(report['training_pool']['n'], 36)
        self.assertEqual(report['all']['missing_fraction'], dict(steps=0, heart_rate=0, sleep_minutes=1))
        self.assertEqual(report['all']['D5_watch_days'], 12)
        self.assertEqual(report['all']['scores']['D0']['brier'], .25)
        self.assertEqual(sum(g['n'] for g in report['groups'].values()), 12)
        self.assertNotIn('user_id', json.dumps(report))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input.csv'
            path.write_text('synthetic')
            args = Namespace(csv=path, partition='validation', timezone='UTC')
            folder = save_run(args, report, None, MODEL, ROUNDS, root=Path(tmp))
            manifest = json.loads((folder / 'manifest.json').read_text())
            self.assertEqual(manifest['features'], VERSIONS)
            self.assertIsNone(manifest['blend_grid'])
            self.assertIn('research/experiments/data_centric.py', manifest['source_sha256'])
            self.assertFalse((folder / 'users.json').exists())
