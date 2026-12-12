"""Summarize private device-check worksheets locally without printing identifiers or scores."""

import argparse
import csv
import json
from collections import Counter
from datetime import date
from pathlib import Path

from lifelog.infrastructure.postgres import PostgresReportRepository, PostgresSnapshotRepository, db

METRICS = ('steps', 'heart_mean', 'heart_samples', 'sleep_minutes')


def device_checks(con, rows):
    counts = {metric: Counter() for metric in METRICS}
    seen = set()
    labels = 0
    snapshots = PostgresSnapshotRepository(con)
    reports = PostgresReportRepository(con)
    for r in rows:
        day = date.fromisoformat(r['day'])
        key = r['code'], r['platform'], r['timezone'], day
        if not key[0] or key[1] not in ('ios', 'android') or key in seen:
            raise ValueError('Invalid or duplicate device day')
        seen.add(key)
        entry = snapshots.mornings(*key, day).get(str(day))
        morning = entry[1] if entry else {}
        previous = morning.get('previous_days', [None])[0] or {}
        for metric, counter in counts.items():
            expected = r[metric].strip()
            actual = morning.get(metric) if metric == 'sleep_minutes' else previous.get(metric)
            if expected == '':
                counter['unknown'] += 1
            elif actual is not None and round(float(expected), 1) == round(actual, 1):
                counter['match'] += 1
            else:
                counter['mismatch'] += 1
        labels += reports.first_after_cutoff(key[0], day, key[2]) is not None
    if not seen:
        raise ValueError('Empty worksheet')
    metrics = {}
    for metric, counter in counts.items():
        known = counter['match'] + counter['mismatch']
        metrics[metric] = dict(
            match=counter['match'],
            mismatch=counter['mismatch'],
            unknown=counter['unknown'],
            match_rate=counter['match'] / known if known else None,
        )
    return dict(device_days=len(seen), days_with_label=labels, metrics=metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('device',))
    parser.add_argument('worksheet', type=Path)
    args = parser.parse_args()
    with args.worksheet.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.DictReader(stream)
        with db() as con:
            result = device_checks(con, rows)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
