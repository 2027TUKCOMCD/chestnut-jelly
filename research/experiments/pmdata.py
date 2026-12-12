"""Read PMData Fitbit samples and timestamped PMSys reports for one participant."""
import csv
import json
from collections import defaultdict
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


def minute_stream(subject_dir: Path, stem: str):
    """Yield Fitbit local wall time and observed bpm or steps."""
    for path in sorted((subject_dir / "fitbit").glob(f"{stem}*.json")):
        for row in json.loads(path.read_text()):
            stamp = row["dateTime"]
            try:
                moment = datetime.fromisoformat(stamp)
            except ValueError:
                moment = datetime.strptime(stamp, "%m/%d/%y %H:%M:%S")
            value = row["value"]
            if isinstance(value, dict):
                value = value.get("bpm", value.get("value"))
            if value is not None:
                yield moment, float(value)


def wellness(subject_dir: Path, timezone: str):
    """Keep raw, nullable scores and convert UTC report time to Fitbit local time."""
    with (subject_dir / "pmsys" / "wellness.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            instant = datetime.fromisoformat(row["effective_time_frame"].strip().replace(" T", "T").replace(" Z", "Z").replace("Z", "+00:00"))
            if instant.tzinfo is None:
                raise ValueError("Expected a timestamp with a UTC offset")
            local = instant.astimezone(ZoneInfo(timezone)).replace(tzinfo=None)
            yield local, {k: float(row[k]) if row[k].strip() else None for k in ("fatigue", "stress")}


def high_label(score):
    if score in (None, 0):
        return None
    if score not in (1, 2, 3, 4, 5):
        raise ValueError('Expected a PMSys score from 1 to 5')
    return int(score <= 2)


def sleep_by_day(subject_dir):
    """Accumulate actual sleep before 11:00 from sessions already complete by then."""
    boundaries = defaultdict(list)
    for path in sorted((subject_dir / 'fitbit').glob('sleep*.json')):
        for session in json.loads(path.read_text()):
            finished = datetime.fromisoformat(session['endTime'])
            for level_group in ('data', 'shortData'):
                for segment in session['levels'].get(level_group, []):
                    level = segment['level']
                    if level_group == 'shortData' and level != 'wake':
                        continue
                    asleep = level in ('deep', 'light', 'rem', 'asleep')
                    if not asleep and level not in ('wake', 'awake', 'restless'):
                        continue
                    start = datetime.fromisoformat(segment['dateTime'])
                    end = min(finished, start + timedelta(seconds=segment['seconds']))
                    for day in (start.date(), start.date() + timedelta(days=1)):
                        cutoff = datetime.combine(day, time(11))
                        left = max(start, datetime.combine(day - timedelta(days=1), time(21)))
                        right = min(end, cutoff)
                        if left < right and finished <= cutoff:
                            # A short wake segment overrides an overlapping sleep stage.
                            a, w = (1, 0) if asleep else (0, 1)
                            boundaries[day].extend(((left, a, w), (right, -a, -w)))
    totals = {}
    for day, events in boundaries.items():
        asleep = awake = seconds = 0
        previous = min(events)[0]
        for instant, a, w in sorted(events):
            if asleep > 0 and awake == 0:
                seconds += (instant - previous).total_seconds()
            asleep += a
            awake += w
            previous = instant
        totals[day] = seconds / 60
    return totals


def daily_rows(subject_dir, timezone):
    readings = defaultdict(dict)
    for stamp, steps in minute_stream(subject_dir, 'steps'):
        if steps < 0:
            continue
        row = readings[stamp.date() + timedelta(days=1)]
        row['steps'] = row.get('steps', 0) + steps
    sums = defaultdict(float)
    counts = defaultdict(int)
    hours = defaultdict(set)
    for stamp, bpm in minute_stream(subject_dir, 'heart_rate'):
        if bpm <= 0:
            continue
        day = stamp.date() + timedelta(days=1)
        sums[day] += bpm
        counts[day] += 1
        hours[day].add(stamp.hour)
    for day, total in sums.items():
        readings[day].update(heart_rate=total / counts[day], heart_samples=counts[day],
                             heart_hours=len(hours[day]))
    for day, minutes in sleep_by_day(subject_dir).items():
        readings[day]['sleep_minutes'] = minutes
    for stamp, scores in sorted(wellness(subject_dir, timezone), key=lambda r: r[0]):
        # The first post-cutoff report defines the target. Same-day reports are never features.
        if stamp.time() >= time(11):
            for key, value in scores.items():
                label = high_label(value)
                if label is not None:
                    readings[stamp.date()].setdefault(key, label)
    if readings:
        day, last = min(readings), max(readings)
        while day <= last:
            yield dict(user_id=subject_dir.name, day=day.isoformat(), **readings.get(day, {}))
            day += timedelta(days=1)


def main():
    import argparse
    import sys

    parser = argparse.ArgumentParser(description='Write a cutoff-aligned PMData CSV to stdout')
    parser.add_argument('root', type=Path, help='Directory containing p01 … p16')
    parser.add_argument('--timezone', required=True, help='PMSys UTC to Fitbit wall-time assumption')
    args = parser.parse_args()
    subjects = sorted(args.root.glob('p[0-9][0-9]'))
    if not subjects:
        parser.error('No PMData participant directories')
    writer = csv.DictWriter(sys.stdout, fieldnames=['user_id', 'day', 'steps', 'heart_rate',
                                                   'sleep_minutes', 'fatigue', 'stress', 'heart_samples', 'heart_hours'])
    writer.writeheader()
    for subject in subjects:
        writer.writerows(daily_rows(subject, args.timezone))


if __name__ == '__main__':
    main()
