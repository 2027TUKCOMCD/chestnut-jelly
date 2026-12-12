from collections import Counter
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import cast
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..domain.errors import Conflict, InvalidPeriod
from ..domain.models import DailySummary, Report, Snapshot, Summary, WeeklyReport
from ..domain.policies import morning_input, should_create_report_version, summarize, weekly_view
from ..domain.ports import UnitOfWorkFactory


def _utc_now() -> datetime:
    return datetime.now(UTC)


class LifelogService:
    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock

    def _now(self) -> datetime:
        return self._clock() if self._clock is not None else _utc_now()

    def replace_snapshot(self, owner: str, platform: str | None, snapshot: Snapshot) -> bool:
        platform_key = platform or 'legacy'
        with self._uow_factory(owner=owner) as uow:
            previous = uow.snapshots.get_for_platform(owner, platform_key)
            if previous is not None:
                if previous.end > snapshot.end:
                    raise Conflict('A newer snapshot has already been saved')
                if previous == snapshot:
                    return False
            daily = summarize(snapshot)
            now = self._now()
            uow.snapshots.upsert_snapshot(owner, platform_key, snapshot, now)
            uow.snapshots.upsert_daily_history(owner, platform_key, snapshot.timezone, daily, now)
            today = now.astimezone(ZoneInfo(snapshot.timezone)).date()
            prior = {row['day']: row for row in daily}
            inputs = morning_input(snapshot, prior, now)
            if inputs is not None:
                uow.snapshots.upsert_morning_input(owner, platform_key, snapshot.timezone, today, now, inputs)
            return previous is None

    def save_report(self, owner: str, report: Report, *, zone: str | None = None) -> bool:
        if zone is not None:
            try:
                ZoneInfo(zone)
            except (ZoneInfoNotFoundError, ValueError):
                raise InvalidPeriod('Unknown timezone') from None
        scores = (report.fatigue, report.stress)
        submission = str(report.submission_id) if report.submission_id else None
        with self._uow_factory(owner=owner) as uow:
            if submission:
                saved = uow.reports.find_submission(owner, submission)
                if saved is not None:
                    if (saved.day, saved.fatigue, saved.stress) != (report.day, *scores) or (
                        zone is not None and saved.timezone != zone
                    ):
                        raise Conflict('Submission already saved with different values')
                    return False
            previous = uow.reports.latest_version(owner, report.day)
            now = self._now()
            effective_zone = zone if zone is not None else (previous.timezone if previous else None)
            if should_create_report_version(previous, scores, effective_zone, now, report.day):
                version = uow.reports.insert_version(owner, report.day, *scores, now, effective_zone)
            else:
                assert previous is not None
                version = previous.version
            if submission:
                uow.reports.insert_submission(owner, submission, version)
            return previous is None

    def get_daily_summary(self, owner: str, platform: str | None) -> Summary:
        with self._uow_factory() as uow:
            _, snapshot, stored_at = uow.snapshots.latest_entry(owner, platform)
            if snapshot is None:
                return {
                    'days': [],
                    'record_count': 0,
                    'timezone': None,
                    'snapshot_stored_at': None,
                    'counts': {},
                }
            daily = summarize(snapshot)
            scores = uow.reports.by_day(owner, daily[0]['day'], daily[-1]['day'])
        days_out = [
            cast(DailySummary, {**row, 'report': scores.get(row['day'])})
            for row in daily
        ]
        return {
            'days': days_out,
            'record_count': len(snapshot.records),
            'timezone': snapshot.timezone,
            'snapshot_stored_at': stored_at,
            'counts': dict(Counter(r.kind for r in snapshot.records)),
        }

    def get_weekly_report(
        self,
        owner: str,
        requested_platform: str | None,
        end_day: date | None,
        timezone: str,
    ) -> WeeklyReport:
        with self._uow_factory() as uow:
            platform, snapshot, stored_at = uow.snapshots.latest_entry(owner, requested_platform)
            try:
                zone = ZoneInfo(snapshot.timezone if snapshot else timezone)
            except (ZoneInfoNotFoundError, ValueError):
                raise InvalidPeriod('Unknown timezone') from None
            now = self._now().astimezone(zone)
            end = end_day or now.date()
            if end < date.min + timedelta(days=12):
                raise InvalidPeriod('Date outside supported range')
            start = end - timedelta(days=6)
            scores = uow.reports.by_day(owner, start.isoformat(), end.isoformat())
            mornings = uow.snapshots.mornings(
                owner, platform, zone.key, start, end, include_legacy=True, fallback_timezone=True
            )
            sensor_days = uow.snapshots.days(
                owner, platform, zone.key, start - timedelta(days=6), end, fallback_timezone=True
            )
        return weekly_view(
            start=start,
            now=now,
            zone=zone,
            snapshot=snapshot,
            stored_at=stored_at,
            scores=scores,
            mornings=mornings,
            sensor_days=sensor_days,
        )

    def delete_owner_data(self, owner: str) -> None:
        with self._uow_factory(owner=owner) as uow:
            uow.snapshots.clear(owner)
            uow.reports.clear(owner)
