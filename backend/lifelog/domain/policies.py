from datetime import UTC, date, datetime, time, timedelta
from typing import Any, cast
from zoneinfo import ZoneInfo

from .models import ReflectionDay, ReportScores, Snapshot, StoredReportVersion, WeeklyReport


def union_minutes(intervals):
    total = 0
    end = None
    for start, stop in sorted(intervals):
        if end is None or start > end:
            total += (stop - start).total_seconds()
        elif stop > end:
            total += (stop - end).total_seconds()
        end = max(end, stop) if end else stop
    return round(total / 60, 1)


def summarize(snapshot: Snapshot) -> list[dict[str, Any]]:
    zone = ZoneInfo(snapshot.timezone)
    days_out = []
    day = snapshot.start.astimezone(zone).date()
    while datetime.combine(day, time(), zone) < snapshot.end:
        start = datetime.combine(day, time(), zone)
        end = min(datetime.combine(day + timedelta(days=1), time(), zone), snapshot.end)
        records = [r for r in snapshot.records if r.start < end and (r.end > start or r.start == start)]
        steps = [r.value for r in records if r.kind == 'steps' and r.start >= start]
        heart = [r.value for r in records if r.kind == 'heart' and start <= r.start < end]
        sleeps = [r for r in records if r.kind == 'sleep' and r.value in (1, 3, 4, 5)
                  and r.end > max(r.start, start)]
        # Union all asleep intervals: overlapping watch/phone sources never double sleep duration.
        intervals = [(max(r.start, start), min(r.end, end)) for r in sleeps]
        stages = {}
        for stage in (1, 3, 4, 5):
            stage_intervals = [(max(r.start, start), min(r.end, end))
                               for r in sleeps if r.value == stage]
            if stage_intervals:
                stages[str(stage)] = union_minutes(stage_intervals)
        days_out.append({'day': day.isoformat(), 'steps': sum(steps) if steps else None,
                         'heart_mean': round(sum(heart) / len(heart), 1) if heart else None,
                         'heart_samples': len(heart),
                         'sleep_minutes': union_minutes(intervals) if intervals else None,
                         'sleep_stages': stages,
                         'devices': sorted({r.device for r in records}),
                         'sources': sorted(set(r.source for r in records))})
        day += timedelta(days=1)
    return days_out


def prediction_reason(previous_days) -> str:
    """Newest first, with missing calendar days represented by None."""
    def paired(row):
        return row is not None and row['steps'] is not None and row['heart_mean'] is not None

    if not previous_days[0]:
        return '전날 동기화 기록이 없습니다.'
    if not paired(previous_days[0]):
        return '전날 걸음 또는 심박 기록이 부족합니다.'
    if sum(map(paired, previous_days)) < 3:
        return '최근 6일 중 걸음과 심박이 함께 기록된 날이 3일 미만입니다.'
    return '앱의 자가 기록 척도로 검증된 예측 모델을 준비 중입니다.'


def morning_input(snapshot: Snapshot, rows: dict[str, dict[str, Any]], stored_at: datetime):
    zone = ZoneInfo(snapshot.timezone)
    local = stored_at.astimezone(zone)
    day = local.date()
    cutoff = datetime.combine(day, time(11), zone)
    if local > cutoff or snapshot.end > cutoff or snapshot.end.astimezone(zone).date() != day:
        return None
    hours: dict[date, set[int]] = {}
    for record in snapshot.records:
        if record.kind == 'heart':
            local_start = record.start.astimezone(zone)
            hours.setdefault(local_start.date(), set()).add(local_start.hour)
    prior = []
    for n in range(1, 7):
        previous = day - timedelta(days=n)
        row = rows.get(previous.isoformat())
        if row:
            values = {key: row[key] for key in ('day', 'steps', 'heart_mean', 'heart_samples')}
            values['heart_hours'] = len(hours.get(previous, ()))
            prior.append(values)
        else:
            prior.append(None)
    start = datetime.combine(day - timedelta(days=1), time(21), zone)
    # A sleep stage's end alone does not establish that the session was complete.
    intervals = [(max(r.start, start), r.end) for r in snapshot.records
                 if r.kind == 'sleep' and r.value in (1, 3, 4, 5)
                 and r.session_end is not None and r.session_end <= min(snapshot.end, cutoff)
                 and r.end > max(start, r.start)]
    return dict(cutoff=cutoff.isoformat(), previous_days=prior,
                sleep_minutes=union_minutes(intervals) if intervals else None,
                reason=prediction_reason(prior))


def label_window_bounds(day: date, zone: str) -> tuple[datetime, datetime]:
    tz = ZoneInfo(zone)
    return (
        datetime.combine(day, time(11), tz),
        datetime.combine(day + timedelta(days=1), time(), tz),
    )


def in_label_window(instant: datetime, day: date, zone: str) -> bool:
    start, end = label_window_bounds(day, zone)
    return start.astimezone(UTC) <= instant.astimezone(UTC) < end.astimezone(UTC)


def stress_label(stress: int) -> int:
    return int(stress >= 4)


def should_create_report_version(
    previous: StoredReportVersion | None,
    scores: tuple[int, int],
    effective_zone: str | None,
    now: datetime,
    day: date,
) -> bool:
    return (
        previous is None
        or (previous.fatigue, previous.stress) != scores
        or previous.timezone != effective_zone
        or (
            effective_zone is not None
            and in_label_window(now, day, effective_zone)
            and not in_label_window(previous.saved_at, day, effective_zone)
        )
    )


def weekly_view(
    *,
    start: date,
    now: datetime,
    zone: ZoneInfo,
    snapshot: Snapshot | None,
    stored_at: str | None,
    scores: dict[str, ReportScores],
    mornings: dict[str, tuple[str, dict[str, Any]]],
    sensor_days: dict[str, dict[str, Any]],
) -> WeeklyReport:
    sources = {s for key, row in sensor_days.items() if key >= start.isoformat() for s in row['sources']}
    synthetic = '시연용 합성 자료' in sources
    days: list[ReflectionDay] = []
    history: list[int] = []
    observed = 0
    for offset in range(7):
        day = start + timedelta(days=offset)
        key = day.isoformat()
        row = sensor_days.get(key, dict(day=key, steps=None, heart_mean=None, heart_samples=0,
                                        sleep_minutes=None, sleep_stages={}, sources=[]))
        observed += any(row[k] is not None for k in ('steps', 'heart_mean', 'sleep_minutes'))
        report = scores.get(key)
        delta = None
        count = len(history)
        if report:
            if history:
                delta = round(report['stress'] - sum(history) / count, 1)
            history.append(report['stress'])
        stamp, morning = mornings.get(key, (None, None))
        if sources == {'시연용 합성 자료'}:
            reason = prediction_reason([sensor_days.get((day - timedelta(days=n)).isoformat())
                                        for n in range(1, 7)])
        elif day > now.date() or (day == now.date() and now.hour < 11):
            reason = '오전 11시에 동기화 기록을 기준으로 확인합니다.'
        elif morning:
            reason = morning['reason']
        else:
            reason = '오전 11시까지 접수된 당일 동기화 자료가 없습니다.'
        days.append(
            cast(
                ReflectionDay,
                dict(
                    row,
                    weekday='월화수목금토일'[day.weekday()],
                    report=report,
                    stress_delta=delta,
                    prior_report_days=count,
                    morning_stored_at=stamp,
                    prediction_reason=reason,
                ),
            )
        )
    return dict(days=days, snapshot_stored_at=stored_at, synthetic=synthetic, timezone=zone.key,
                observed_days=observed, record_count=len(snapshot.records) if snapshot else 0,
                report_days=len(history))
