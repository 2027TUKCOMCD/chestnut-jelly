import hashlib
import json
import math
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from research.baseline.features import daily_index, features
from research.baseline.model import load_models
from research.baseline.train import train


class FeatureTests(unittest.TestCase):
    def test_calendar_window_and_missing_sensor(self):
        rows = [dict(user_id=user, day=f"2026-11-{day:02}", steps=steps,
                     heart_rate=None, sleep_minutes=None)
                for user, day, steps in [("u", 1, 999), ("u", 2, 40),
                                         ("u", 7, 0), ("u", 8, 999), ("v", 6, 999)]]
        values = features(daily_index(rows), "u", date(2026, 11, 7))
        self.assertEqual(values[:5], [0, -40, 2, 0, 0])
        self.assertTrue(math.isnan(values[5]))
        self.assertEqual(values[7:9], [0, 1])

    def test_train_both_targets_on_chronological_partitions(self):
        rows = [dict(user_id="u", day=f"2026-11-{day:02}", steps=day,
                     heart_rate=None, sleep_minutes=None, fatigue=day % 2, stress=1 - day % 2)
                for day in range(1, 11)]
        bundle, scores = train(rows)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "model.json"
            data = json.dumps(bundle).encode()
            digest = hashlib.sha256(data).hexdigest()
            path.write_bytes(data)
            self.assertEqual(set(load_models(path, expected_sha256=digest)), set(scores))
            path.write_bytes(data + b" ")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                load_models(path, expected_sha256=digest)
        self.assertEqual({key: value["n"] for key, value in scores.items()}, {"fatigue": 2, "stress": 2})
        rows[-1]["stress"] = 2
        with self.assertRaisesRegex(ValueError, "binary labels"):
            train(rows)
