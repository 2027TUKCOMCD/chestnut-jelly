import ast
import unittest
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from lifelog.application.use_cases import LifelogService
from lifelog.domain.errors import Conflict
from lifelog.domain.models import (
    Record,
    Report,
    ReportScores,
    Snapshot,
    StoredReportVersion,
    SubmissionRecord,
)

LIFELOG_DIR = Path(__file__).resolve().parent / 'lifelog'
FORBIDDEN_INFRA = {'fastapi', 'starlette', 'psycopg', 'opentelemetry', 'scalar_fastapi', 'uvicorn'}


def _resolved_imports(source: str, package_parts: tuple[str, ...], filename: str = '<memory>') -> set[str]:
    tree = ast.parse(source, filename=filename)
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                trim = node.level - 1
                base = package_parts[:-trim] if trim else package_parts
                mod_parts = tuple(node.module.split('.')) if node.module else ()
                prefix = '.'.join((*base, *mod_parts))
                if node.module:
                    found.add(prefix)
                for alias in node.names:
                    found.add(f'{prefix}.{alias.name}' if prefix else alias.name)
            elif node.module:
                found.add(node.module)
                for alias in node.names:
                    found.add(f'{node.module}.{alias.name}')
    return found


def _layer_violations(
    source: str,
    layer: str,
    *,
    forbidden_roots: set[str],
    forbidden_layers: set[str],
    filename: str = '<memory>',
) -> list[str]:
    violations: list[str] = []
    for target in sorted(_resolved_imports(source, ('lifelog', layer), filename=filename)):
        parts = target.split('.')
        root = parts[0]
        if root in forbidden_roots:
            violations.append(target)
        elif root == 'lifelog' and len(parts) >= 2 and parts[1] in forbidden_layers:
            violations.append(target)
        elif root in forbidden_layers:
            violations.append(target)
    return violations


class InMemorySnapshotRepository:
    def __init__(self) -> None:
        self.snapshots: dict[tuple[str, str], tuple[Snapshot, datetime, int]] = {}
        self.daily_rows: dict[tuple[str, str, str, date], tuple[dict[str, Any], datetime]] = {}
        self.morning_rows: dict[tuple[str, str, str, date], tuple[datetime, dict[str, Any]]] = {}
        self._seq = 0

    def get_for_platform(self, owner: str, platform: str) -> Snapshot | None:
        entry = self.snapshots.get((owner, platform))
        return entry[0] if entry else None

    def upsert_snapshot(self, owner: str, platform: str, snapshot: Snapshot, stored_at: datetime) -> None:
        self._seq += 1
        self.snapshots[(owner, platform)] = (snapshot, stored_at, self._seq)

    def upsert_daily_history(
        self, owner: str, platform: str, timezone: str, daily: list[dict[str, Any]], stored_at: datetime
    ) -> None:
        for row in daily:
            key = (owner, platform, timezone, date.fromisoformat(row['day']))
            self.daily_rows[key] = ({k: v for k, v in row.items() if k != 'day'}, stored_at)

    def upsert_morning_input(
        self, owner: str, platform: str, timezone: str, day: date, stored_at: datetime, inputs: dict[str, Any]
    ) -> None:
        self.morning_rows[(owner, platform, timezone, day)] = (stored_at, inputs)

    def latest_entry(self, owner: str, platform: str | None) -> tuple[str | None, Snapshot | None, str | None]:
        candidates = [
            (plat, snap, stamp, seq)
            for (own, plat), (snap, stamp, seq) in self.snapshots.items()
            if own == owner and (not platform or plat in (platform, 'legacy'))
        ]
        if not candidates:
            return (platform, None, None)
        candidates.sort(key=lambda item: (item[0] == platform if platform else False, item[3]), reverse=True)
        plat, snap, stamp, _ = candidates[0]
        return (plat, snap, stamp.astimezone(UTC).isoformat())

    def days(
        self, owner: str, platform: str | None, zone: str, start: date, end: date, *, fallback_timezone: bool = False
    ) -> dict[str, dict[str, Any]]:
        platform_key = platform or 'legacy'
        matched = [
            (day, body, plat == platform_key, tz == zone, stamp)
            for (own, plat, tz, day), (body, stamp) in self.daily_rows.items()
            if own == owner and plat in (platform_key, 'legacy') and start <= day <= end and (fallback_timezone or tz == zone)
        ]
        matched.sort(key=lambda item: (item[2], item[3], item[4]))
        return {day.isoformat(): {**body, 'day': day.isoformat()} for day, body, *_ in matched}

    def mornings(
        self,
        owner: str,
        platform: str | None,
        zone: str,
        first: date,
        last: date,
        *,
        include_legacy: bool = False,
        fallback_timezone: bool = False,
    ) -> dict[str, tuple[str, dict[str, Any]]]:
        platform_key = platform or 'legacy'
        allowed = {platform_key, 'legacy'} if include_legacy else {platform_key}
        matched = [
            (day, stamp, body, plat == platform_key, tz == zone)
            for (own, plat, tz, day), (stamp, body) in self.morning_rows.items()
            if own == owner and plat in allowed and first <= day <= last and (fallback_timezone or tz == zone)
        ]
        matched.sort(key=lambda item: (item[3], item[4], item[1]))
        return {day.isoformat(): (stamp.astimezone(UTC).isoformat(), body) for day, stamp, body, *_ in matched}

    def clear(self, owner: str) -> None:
        self.snapshots = {k: v for k, v in self.snapshots.items() if k[0] != owner}
        self.daily_rows = {k: v for k, v in self.daily_rows.items() if k[0] != owner}
        self.morning_rows = {k: v for k, v in self.morning_rows.items() if k[0] != owner}


class InMemoryReportRepository:
    def __init__(self) -> None:
        self.versions: list[tuple[str, StoredReportVersion, date]] = []
        self.submissions: dict[tuple[str, str], int] = {}
        self._next_version = 0

    def find_submission(self, owner: str, submission_id: str) -> SubmissionRecord | None:
        version = self.submissions.get((owner, submission_id))
        if version is None:
            return None
        for own, stored, day in self.versions:
            if own == owner and stored.version == version:
                return SubmissionRecord(day=day, fatigue=stored.fatigue, stress=stored.stress, timezone=stored.timezone)
        return None

    def latest_version(self, owner: str, day: date) -> StoredReportVersion | None:
        matches = [stored for own, stored, d in self.versions if own == owner and d == day]
        return matches[-1] if matches else None

    def insert_version(
        self, owner: str, day: date, fatigue: int, stress: int, saved_at: datetime, timezone: str | None
    ) -> int:
        self._next_version += 1
        self.versions.append(
            (owner, StoredReportVersion(self._next_version, fatigue, stress, saved_at, timezone), day)
        )
        return self._next_version

    def insert_submission(self, owner: str, submission_id: str, version: int) -> None:
        self.submissions[(owner, submission_id)] = version

    def by_day(
        self, owner: str, first: str | date, last: str | date, *, as_of: datetime | str | None = None
    ) -> dict[str, ReportScores]:
        start_day = date.fromisoformat(first) if isinstance(first, str) else first
        end_day = date.fromisoformat(last) if isinstance(last, str) else last
        result: dict[str, ReportScores] = {}
        for own, stored, day in self.versions:
            if own == owner and start_day <= day <= end_day:
                key = day.isoformat()
                stamp = stored.saved_at.astimezone(UTC).isoformat()
                recorded = result[key]['recorded_at'] if key in result else stamp
                result[key] = dict(
                    fatigue=stored.fatigue,
                    stress=stored.stress,
                    recorded_at=recorded,
                    updated_at=stamp,
                    timezone=stored.timezone,
                )
        return result

    def first_after_cutoff(self, owner: str, day: date, zone: str) -> dict[str, Any] | None:
        return None

    def clear(self, owner: str) -> None:
        self.versions = [item for item in self.versions if item[0] != owner]
        self.submissions = {k: v for k, v in self.submissions.items() if k[0] != owner}


class InMemoryUoW:
    def __init__(self, snapshots: InMemorySnapshotRepository, reports: InMemoryReportRepository) -> None:
        self.snapshots = snapshots
        self.reports = reports

    def __enter__(self) -> 'InMemoryUoW':
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        return None


class CleanArchitectureBoundaryTests(unittest.TestCase):
    def test_layer_dependencies_follow_inward_rule(self):
        rules = {
            'domain': (FORBIDDEN_INFRA, {'application', 'infrastructure', 'presentation', 'main'}),
            'application': (FORBIDDEN_INFRA, {'infrastructure', 'presentation', 'main'}),
            'presentation': ({'psycopg'}, {'infrastructure', 'main'}),
            'infrastructure': (set(), {'application', 'presentation', 'main'}),
        }
        for layer, (forbidden_roots, forbidden_layers) in rules.items():
            for path in (LIFELOG_DIR / layer).glob('*.py'):
                violations = _layer_violations(
                    path.read_text(encoding='utf-8'),
                    layer,
                    forbidden_roots=forbidden_roots,
                    forbidden_layers=forbidden_layers,
                    filename=str(path),
                )
                self.assertEqual(violations, [], f'{layer}/{path.name} violates boundary: {violations}')

    def test_boundary_checker_catches_absolute_and_relative_violations(self):
        cases = [
            ('domain', 'from lifelog.infrastructure.postgres import db\n', {'application', 'infrastructure', 'presentation', 'main'}),
            ('domain', 'import lifelog.presentation.http\n', {'application', 'infrastructure', 'presentation', 'main'}),
            ('domain', 'from .. import application\n', {'application', 'infrastructure', 'presentation', 'main'}),
            ('application', 'from .. import infrastructure\n', {'infrastructure', 'presentation', 'main'}),
            ('application', 'from lifelog.presentation.http import register_http\n', {'infrastructure', 'presentation', 'main'}),
            ('presentation', 'from lifelog.infrastructure import postgres\n', {'infrastructure', 'main'}),
        ]
        for layer, snippet, forbidden_layers in cases:
            violations = _layer_violations(
                snippet,
                layer,
                forbidden_roots=FORBIDDEN_INFRA,
                forbidden_layers=forbidden_layers,
            )
            self.assertTrue(violations, f'Expected violation for {layer}: {snippet.strip()}')

    def test_use_cases_run_without_postgres_or_fastapi(self):
        snapshots = InMemorySnapshotRepository()
        reports = InMemoryReportRepository()
        now = datetime(2026, 11, 16, 10, 0, tzinfo=ZoneInfo('Asia/Seoul')).astimezone(UTC)
        service = LifelogService(lambda *, owner=None: InMemoryUoW(snapshots, reports), clock=lambda: now)

        snapshot = Snapshot(
            timezone='Asia/Seoul',
            start=datetime.fromisoformat('2026-11-15T00:00:00+09:00'),
            end=datetime.fromisoformat('2026-11-16T09:00:00+09:00'),
            records=[
                Record(
                    id='steps-1',
                    kind='steps',
                    start=datetime.fromisoformat('2026-11-15T00:00:00+09:00'),
                    end=datetime.fromisoformat('2026-11-16T00:00:00+09:00'),
                    value=3456,
                    source='watch',
                )
            ],
        )
        self.assertTrue(service.replace_snapshot('owner1', 'ios', snapshot))
        self.assertFalse(service.replace_snapshot('owner1', 'ios', snapshot))

        older = snapshot.model_copy(update={'end': snapshot.end - timedelta(hours=1), 'records': []})
        with self.assertRaises(Conflict):
            service.replace_snapshot('owner1', 'ios', older)

        submission = uuid4()
        report = Report(day=date(2026, 11, 16), fatigue=2, stress=4, submission_id=submission)
        self.assertTrue(service.save_report('owner1', report, zone='Asia/Seoul'))
        self.assertFalse(service.save_report('owner1', report, zone='Asia/Seoul'))
        with self.assertRaises(Conflict):
            service.save_report('owner1', report.model_copy(update={'stress': 1}), zone='Asia/Seoul')

        week = service.get_weekly_report('owner1', 'ios', date(2026, 11, 16), 'Asia/Seoul')
        self.assertEqual(week['observed_days'], 1)
        self.assertEqual(week['report_days'], 1)
        self.assertEqual(week['days'][-2]['steps'], 3456)
        self.assertIn('오전 11시', week['days'][-1]['prediction_reason'])

        now = datetime(2026, 11, 16, 11, 30, tzinfo=ZoneInfo('Asia/Seoul')).astimezone(UTC)
        after_cutoff = service.get_weekly_report('owner1', 'ios', date(2026, 11, 16), 'Asia/Seoul')
        self.assertIn('걸음 또는 심박', after_cutoff['days'][-1]['prediction_reason'])

        service.delete_owner_data('owner1')
        empty = service.get_daily_summary('owner1', 'ios')
        self.assertEqual(empty['record_count'], 0)
        self.assertEqual(empty['days'], [])


if __name__ == '__main__':
    unittest.main()
