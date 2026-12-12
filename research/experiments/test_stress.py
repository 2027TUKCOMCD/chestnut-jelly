import unittest
from datetime import date, timedelta
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

import duckdb

from research.experiments.compare_stress import (
    compare,
    history_probability,
    metrics,
    sleep_comparison,
    watch_group,
)


class StressTests(unittest.TestCase):
    def test_sleep_ablation_preserves_days_and_removes_all_sleep_features(self):
        start = date(2026, 1, 1)
        rng = Random(2026)
        labels = [rng.randrange(2) for _ in range(200)]
        rows = [dict(user_id='a', day=(start + timedelta(days=n)).isoformat(), stress=str(label),
                     steps=100, heart_rate=70, sleep_minutes=300 if label else None)
                for n, label in enumerate(labels)]
        full, _ = compare(rows)
        common, _ = compare(rows, include_sleep=False)
        changed, _ = compare([dict(r, sleep_minutes=100) for r in rows], include_sleep=False)
        self.assertEqual(common, changed)
        self.assertLess(sleep_comparison(full, common)['with_sleep'], metrics(common)['candidate'])
        self.assertEqual(len(full), 40)
        with self.assertRaises(ValueError):
            sleep_comparison(full, list(reversed(common)))

    def test_watch_use_requires_observations_and_nonzero_weight(self):
        row = dict(user_id='a', label=1, baseline=.5, candidate=.5, B0=.5, B0p=.5, ungated=.5)
        rows = [dict(row, group=group, weight=weight) for group, weight in
                [('sufficient', 0), ('sufficient', .5), ('limited', .5)]]
        result = metrics(rows)
        self.assertEqual((result['watch_used_days'], result['watch_used_fraction']), (1, 1 / 3))
        self.assertIsNone(metrics([])['watch_used_fraction'])

    def test_prediction_uses_prior_calendar_days_and_keeps_zero(self):
        day = date(2026, 12, 3)
        labels = {('a', day): 1, ('a', day - timedelta(days=1)): 0,
                  ('a', day - timedelta(days=8)): 1, ('b', day - timedelta(days=1)): 1}
        labels['a', day - timedelta(days=14)] = 1
        labels['a', day - timedelta(days=15)] = 0
        self.assertEqual(history_probability(labels, 'a', day), 2.5 / 6)
        self.assertEqual(history_probability(labels, 'a', day, days=14), 4.5 / 8)
        self.assertEqual(history_probability(labels, 'c', day, days=14), .5)
        index = {('a', day - timedelta(days=n)): {'steps': 0, 'heart_rate': 70} for n in [0, 1, 3]}
        self.assertEqual(watch_group(index, 'a', day), 'sufficient')
        self.assertEqual(watch_group(index, 'a', day + timedelta(days=1)), 'limited')
        self.assertEqual(watch_group(index, 'a', day + timedelta(days=2)), 'consecutive_gap')

    def test_sensor_only_day_survives_etri_join(self):
        query = Path(__file__).with_name('etri_daily.sql').read_text()
        with TemporaryDirectory() as tmp, duckdb.connect() as con:
            folder = Path(tmp) / 'ch2025_data_items'
            folder.mkdir()
            for name, column in [('wPedo', '0 AS step'), ('wHr', '[70] AS heart_rate')]:
                con.execute(f"""COPY (SELECT 'a' AS subject_id, TIMESTAMP '2026-12-01 12:00' AS timestamp,
                             {column}) TO '{folder}/ch2025_{name}.parquet' (FORMAT PARQUET)""")
            (Path(tmp) / 'ch2026_metrics_train.csv').write_text('subject_id,lifelog_date,Q2,Q3\na,2026-12-04,1,0\n')
            rows = con.execute(query.replace("'research/data/", f"'{tmp}/")).fetchall()
        self.assertEqual([r[1].day for r in rows], [2, 3, 4])
        self.assertEqual(rows[0][2:], (0, 70, None, None, None, 1, 1))
        self.assertEqual(rows[-1][5:], (0, 1, None, None))

    def test_unlabeled_dates_and_final_labels_do_not_change_validation_days(self):
        start = date(2026, 1, 1)
        rows = [dict(user_id=u, day=(start + timedelta(days=n)).isoformat(), stress=str(n % 2),
                     steps=str(100+n), heart_rate="70", sleep_minutes="")
                for u in ('a', 'b') for n in range(30)]
        original, _ = compare(rows)
        # Perturb held-out stress and insert sensor-only dates far outside every feature window.
        augmented = [dict(r, stress=str(1-int(r['stress']))) if r['day'] >= '2026-01-25' else r for r in rows]
        augmented.extend(dict(r, day=r['day'].replace('01-', '03-'), stress='') for r in rows)
        repeated, _ = compare(augmented)
        self.assertEqual(original, repeated)
        self.assertEqual({r['day'] for r in repeated},
                         {(start + timedelta(days=n)).isoformat() for n in range(18, 24)})

    def test_exploration_uses_only_validation_and_logs_private_results(self):
        import json
        from argparse import Namespace

        from research.experiments.compare_stress import MODEL, ROUNDS, explore
        from research.experiments.run_log import digest, save_run

        data = [dict(user_id='a', day=(date(2026, 1, 1) + timedelta(days=i)).isoformat(),
                     stress=str(i % 2), steps=100, heart_rate=70, sleep_minutes=None,
                     heart_hours=12 if i % 2 else 4, heart_samples=720) for i in range(30)]
        rows, _ = compare(data)
        summary, private = explore(data, rows)
        self.assertEqual(private['a']['days'], 6)
        self.assertEqual(summary['quality']['hours_12_plus']['days'], 3)
        self.assertEqual(set(summary['single_sensor']), {'steps', 'heart_rate'})
        self.assertTrue(all(r['days'] == 6 for r in summary['single_sensor'].values()))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input.csv'
            path.write_text('test')
            args = Namespace(csv=path, partition='validation', timezone='UTC')
            folder = save_run(args, summary, private, MODEL, ROUNDS, root=Path(tmp))
            manifest = json.loads((folder / 'manifest.json').read_text())
            self.assertEqual(manifest['input_sha256'], digest(path))
            self.assertEqual(manifest['summary_sha256'], digest(folder / 'summary.json'))
            self.assertEqual(json.loads((folder / 'users.json').read_text()), private)
