import json
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from research.experiments.pmdata import daily_rows, wellness


class PMDataTests(unittest.TestCase):
    def test_previous_day_steps_keep_zero_and_exclude_morning_report(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pmsys").mkdir()
            (root / "fitbit").mkdir()
            (root / "pmsys/wellness.csv").write_text(
                "effective_time_frame,fatigue,stress\n2020-01-02T06:00:00Z,,3\n")
            (root / "fitbit/steps.json").write_text(
                '[{"dateTime":"01/01/20 21:00:00","value":"0"},'
                '{"dateTime":"01/01/20 22:00:00","value":"-1"},'
                '{"dateTime":"01/02/20 00:00:00","value":"2"},'
                '{"dateTime":"01/02/20 07:00:00","value":"8"}]')
            report, scores = next(wellness(root, "Europe/Oslo"))
            self.assertEqual(report, datetime(2020, 1, 2, 7))
            self.assertEqual(scores, {"fatigue": None, "stress": 3})
            self.assertEqual(list(daily_rows(root, "Europe/Oslo")), [
                dict(user_id=root.name, day="2020-01-02", steps=0),
                dict(user_id=root.name, day="2020-01-03", steps=10),
            ])

    def test_fixed_cutoff_sleep_wake_overlap_and_score_direction(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'fitbit').mkdir()
            (root / 'pmsys').mkdir()
            (root / 'pmsys/wellness.csv').write_text(
                'effective_time_frame,fatigue,stress\n'
                '2020-01-02T07:00:00Z,1,5\n2020-01-02T10:00:00Z,0,1\n2020-01-02T11:00:00Z,5,4\n')
            session = dict(endTime='2020-01-02T11:00:00', levels=dict(
                data=[dict(dateTime='2020-01-01T20:50:00', seconds=1200, level='deep'),
                      dict(dateTime='2020-01-02T10:59:00', seconds=60, level='light')],
                shortData=[dict(dateTime='2020-01-01T21:05:00', seconds=60, level='wake')]))
            (root / 'fitbit/sleep.json').write_text(json.dumps([session, dict(session, endTime='2020-01-02T12:00:00',
                levels={'data':[dict(dateTime='2020-01-02T09:00:00', seconds=3600, level='light')]})]))
            (root / 'fitbit/heart_rate.json').write_text(json.dumps([
                dict(dateTime='2020-01-01T22:15:00', value={'bpm': 70}),
                dict(dateTime='2020-01-01T22:16:00', value={'bpm': 72}),
                dict(dateTime='2020-01-01T23:00:00', value={'bpm': 74})]))
            row, = daily_rows(root, 'Europe/Oslo')
            self.assertEqual((row['heart_rate'], row['heart_samples'], row['heart_hours']), (72, 3, 2))
            self.assertEqual((row['stress'], row['fatigue'], row['sleep_minutes']), (1, 0, 10))
