import json
import os
import threading
from contextlib import contextmanager
from datetime import UTC, date, datetime
from types import TracebackType
from typing import Any

import psycopg

from ..domain.models import ReportScores, Snapshot, StoredReportVersion, SubmissionRecord
from ..domain.policies import label_window_bounds, stress_label

_initialized: set[tuple[str | None, str | None, str]] = set()
_init_lock = threading.Lock()


def _db_name() -> str:
    return 'lifelog_demo' if os.environ.get('LIFELOG_API_DOCS') == '1' else 'lifelog'


def _db_key(name: str) -> tuple[str | None, str | None, str]:
    return (os.environ.get('PGHOST'), os.environ.get('PGPORT'), name)


def ensure_initialized(name: str | None = None) -> None:
    target = name or _db_name()
    key = _db_key(target)
    if key in _initialized:
        return
    with _init_lock:
        if key in _initialized:
            return
        initialize()


@contextmanager
def db(*, owner: str | None = None):
    name = _db_name()
    if owner != ':schema':
        ensure_initialized(name)
    with psycopg.connect(dbname=name, options='-c TimeZone=UTC') as con:
        if owner is None:
            con.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        else:
            # Serialize checks and writes even when this owner has no rows yet.
            con.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))', (owner,))
        yield con


def _apply_schema(con):
    con.execute('''CREATE TABLE IF NOT EXISTS snapshots (
        owner TEXT NOT NULL,
        platform TEXT NOT NULL CONSTRAINT snapshots_platform_check
            CHECK (platform IN ('ios', 'android', 'legacy')),
        body TEXT NOT NULL,
        sequence BIGINT GENERATED ALWAYS AS IDENTITY CONSTRAINT snapshots_sequence_key UNIQUE,
        stored_at TIMESTAMPTZ NOT NULL,
        snapshot_end TIMESTAMPTZ NOT NULL,
        PRIMARY KEY (owner, platform)
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS daily_history (
        owner TEXT NOT NULL,
        platform TEXT NOT NULL CONSTRAINT daily_history_platform_check
            CHECK (platform IN ('ios', 'android', 'legacy')),
        timezone TEXT NOT NULL,
        day DATE NOT NULL,
        body TEXT NOT NULL,
        stored_at TIMESTAMPTZ NOT NULL,
        PRIMARY KEY (owner, platform, timezone, day),
        CONSTRAINT daily_history_snapshot_fkey FOREIGN KEY (owner, platform)
            REFERENCES snapshots(owner, platform) ON DELETE CASCADE
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS morning_inputs (
        owner TEXT NOT NULL,
        platform TEXT NOT NULL CONSTRAINT morning_inputs_platform_check
            CHECK (platform IN ('ios', 'android', 'legacy')),
        timezone TEXT NOT NULL,
        day DATE NOT NULL,
        stored_at TIMESTAMPTZ NOT NULL,
        body TEXT NOT NULL,
        PRIMARY KEY (owner, platform, timezone, day),
        CONSTRAINT morning_inputs_snapshot_fkey FOREIGN KEY (owner, platform)
            REFERENCES snapshots(owner, platform) ON DELETE CASCADE
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS report_versions (
        version BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        owner TEXT NOT NULL,
        day DATE NOT NULL,
        fatigue INTEGER NOT NULL CONSTRAINT report_versions_fatigue_check CHECK (fatigue BETWEEN 1 AND 5),
        stress INTEGER NOT NULL CONSTRAINT report_versions_stress_check CHECK (stress BETWEEN 1 AND 5),
        saved_at TIMESTAMPTZ NOT NULL,
        timezone TEXT,
        CONSTRAINT report_versions_owner_version_key UNIQUE (owner, version)
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS report_submissions (
        owner TEXT NOT NULL,
        submission_id TEXT NOT NULL,
        version BIGINT NOT NULL,
        PRIMARY KEY (owner, submission_id),
        CONSTRAINT report_submissions_owner_version_fkey FOREIGN KEY (owner, version)
            REFERENCES report_versions(owner, version) ON DELETE CASCADE
    )''')
    con.execute('''CREATE OR REPLACE FUNCTION enforce_snapshot_end_monotonic()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.snapshot_end < OLD.snapshot_end THEN
                RAISE EXCEPTION 'snapshot_end cannot regress' USING ERRCODE = 'check_violation';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql''')
    con.execute('DROP TRIGGER IF EXISTS snapshots_end_monotonic ON snapshots')
    con.execute('''CREATE TRIGGER snapshots_end_monotonic
        BEFORE UPDATE ON snapshots
        FOR EACH ROW EXECUTE FUNCTION enforce_snapshot_end_monotonic()''')
    con.execute('CREATE INDEX IF NOT EXISTS report_lookup ON report_versions(owner, day, version)')
    con.execute('CREATE INDEX IF NOT EXISTS report_submissions_version ON report_submissions(owner, version)')


def initialize():
    with db(owner=':schema') as con:
        _apply_schema(con)
    _initialized.add(_db_key(_db_name()))


class PostgresSnapshotRepository:
    def __init__(self, con) -> None:
        self._con = con

    def get_for_platform(self, owner: str, platform: str) -> Snapshot | None:
        row = self._con.execute(
            'SELECT body FROM snapshots WHERE owner=%s AND platform=%s',
            (owner, platform),
        ).fetchone()
        return Snapshot.model_validate_json(row[0]) if row else None

    def upsert_snapshot(self, owner: str, platform: str, snapshot: Snapshot, stored_at: datetime) -> None:
        self._con.execute(
            '''INSERT INTO snapshots(owner, platform, body, stored_at, snapshot_end)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (owner, platform) DO UPDATE
               SET body=excluded.body, stored_at=excluded.stored_at,
                   snapshot_end=excluded.snapshot_end, sequence=DEFAULT''',
            (owner, platform, snapshot.model_dump_json(), stored_at, snapshot.end.astimezone(UTC)),
        )

    def upsert_daily_history(
        self, owner: str, platform: str, timezone: str, daily: list[dict[str, Any]], stored_at: datetime
    ) -> None:
        with self._con.cursor() as cursor:
            cursor.executemany(
                '''INSERT INTO daily_history(owner, platform, timezone, day, body, stored_at)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT (owner, platform, timezone, day) DO UPDATE
                   SET body=excluded.body, stored_at=excluded.stored_at''',
                (
                    (
                        owner,
                        platform,
                        timezone,
                        date.fromisoformat(day['day']),
                        json.dumps({k: v for k, v in day.items() if k != 'day'}),
                        stored_at,
                    )
                    for day in daily
                ),
            )

    def upsert_morning_input(
        self, owner: str, platform: str, timezone: str, day: date, stored_at: datetime, inputs: dict[str, Any]
    ) -> None:
        self._con.execute(
            '''INSERT INTO morning_inputs(owner, platform, timezone, day, stored_at, body)
               VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (owner, platform, timezone, day) DO UPDATE
               SET stored_at=excluded.stored_at, body=excluded.body''',
            (owner, platform, timezone, day, stored_at, json.dumps(inputs)),
        )

    def latest_entry(self, owner: str, platform: str | None) -> tuple[str | None, Snapshot | None, str | None]:
        if platform:
            row = self._con.execute(
                """SELECT platform, body, stored_at FROM snapshots WHERE owner=%s AND platform IN (%s, 'legacy')
                   ORDER BY (platform=%s) DESC, sequence DESC LIMIT 1""",
                (owner, platform, platform),
            ).fetchone()
        else:
            row = self._con.execute(
                'SELECT platform, body, stored_at FROM snapshots WHERE owner=%s ORDER BY sequence DESC LIMIT 1',
                (owner,),
            ).fetchone()
        return (row[0], Snapshot.model_validate_json(row[1]), row[2].astimezone(UTC).isoformat()) if row else (platform, None, None)

    def days(
        self, owner: str, platform: str | None, zone: str, start: date, end: date, *, fallback_timezone: bool = False
    ) -> dict[str, dict[str, Any]]:
        platform_key = platform or 'legacy'
        if fallback_timezone:
            rows = self._con.execute(
                '''SELECT day, body FROM daily_history
                   WHERE owner=%s AND platform IN (%s, 'legacy')
                     AND day BETWEEN %s AND %s
                   ORDER BY (platform=%s), (timezone=%s), stored_at''',
                (owner, platform_key, start, end, platform_key, zone),
            )
        else:
            rows = self._con.execute(
                '''SELECT day, body FROM daily_history
                   WHERE owner=%s AND platform IN (%s, 'legacy')
                     AND timezone=%s AND day BETWEEN %s AND %s
                   ORDER BY (platform=%s)''',
                (owner, platform_key, zone, start, end, platform_key),
            )
        return {day.isoformat(): {**json.loads(body), 'day': day.isoformat()} for day, body in rows}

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
        other = 'legacy' if include_legacy else platform_key
        if fallback_timezone:
            rows = self._con.execute(
                '''SELECT day, stored_at, body FROM morning_inputs
                   WHERE owner=%s AND platform IN (%s, %s)
                     AND day BETWEEN %s AND %s
                   ORDER BY (platform=%s), (timezone=%s), stored_at''',
                (owner, platform_key, other, first, last, platform_key, zone),
            )
        else:
            rows = self._con.execute(
                '''SELECT day, stored_at, body FROM morning_inputs
                   WHERE owner=%s AND platform IN (%s, %s) AND timezone=%s
                     AND day BETWEEN %s AND %s
                   ORDER BY (platform=%s)''',
                (owner, platform_key, other, zone, first, last, platform_key),
            )
        return {day.isoformat(): (stamp.astimezone(UTC).isoformat(), json.loads(body)) for day, stamp, body in rows}

    def clear(self, owner: str) -> None:
        self._con.execute('DELETE FROM morning_inputs WHERE owner=%s', (owner,))
        self._con.execute('DELETE FROM daily_history WHERE owner=%s', (owner,))
        self._con.execute('DELETE FROM snapshots WHERE owner=%s', (owner,))


class PostgresReportRepository:
    def __init__(self, con) -> None:
        self._con = con

    def find_submission(self, owner: str, submission_id: str) -> SubmissionRecord | None:
        row = self._con.execute(
            '''SELECT r.day, r.fatigue, r.stress, r.timezone FROM report_submissions s
               JOIN report_versions r ON r.owner = s.owner AND r.version = s.version
               WHERE s.owner=%s AND s.submission_id=%s''',
            (owner, submission_id),
        ).fetchone()
        return SubmissionRecord(day=row[0], fatigue=row[1], stress=row[2], timezone=row[3]) if row else None

    def latest_version(self, owner: str, day: date) -> StoredReportVersion | None:
        row = self._con.execute(
            '''SELECT version, fatigue, stress, saved_at, timezone FROM report_versions
               WHERE owner=%s AND day=%s ORDER BY version DESC LIMIT 1''',
            (owner, day),
        ).fetchone()
        return (
            StoredReportVersion(version=row[0], fatigue=row[1], stress=row[2], saved_at=row[3], timezone=row[4])
            if row
            else None
        )

    def insert_version(
        self, owner: str, day: date, fatigue: int, stress: int, saved_at: datetime, timezone: str | None
    ) -> int:
        return self._con.execute(
            '''INSERT INTO report_versions(owner,day,fatigue,stress,saved_at,timezone)
               VALUES (%s,%s,%s,%s,%s,%s) RETURNING version''',
            (owner, day, fatigue, stress, saved_at, timezone),
        ).fetchone()[0]

    def insert_submission(self, owner: str, submission_id: str, version: int) -> None:
        self._con.execute(
            'INSERT INTO report_submissions(owner,submission_id,version) VALUES (%s,%s,%s)',
            (owner, submission_id, version),
        )

    def by_day(
        self, owner: str, first: str | date, last: str | date, *, as_of: datetime | str | None = None
    ) -> dict[str, ReportScores]:
        cutoff = None
        if as_of is not None:
            cutoff = datetime.fromisoformat(as_of) if isinstance(as_of, str) else as_of
            if cutoff.utcoffset() is None:
                raise ValueError('A report cutoff must include its UTC offset')
            cutoff = cutoff.astimezone(UTC)
        rows = self._con.execute(
            '''SELECT day, fatigue, stress, saved_at, timezone FROM report_versions
               WHERE owner=%s AND day BETWEEN %s AND %s AND (%s::timestamptz IS NULL OR saved_at < %s)
               ORDER BY version''',
            (owner, first, last, cutoff, cutoff),
        )
        result: dict[str, ReportScores] = {}
        for day, fatigue, stress, saved_at, zone in rows:
            key = day.isoformat()
            stamp = saved_at.astimezone(UTC).isoformat()
            recorded_at = result[key]['recorded_at'] if key in result else stamp
            result[key] = dict(fatigue=fatigue, stress=stress, recorded_at=recorded_at, updated_at=stamp, timezone=zone)
        return result

    def first_after_cutoff(self, owner: str, day: date, zone: str) -> dict[str, Any] | None:
        """Use the first server receipt on that local day, ignoring later edits."""
        start, end = label_window_bounds(day, zone)
        row = self._con.execute(
            '''SELECT stress, fatigue, saved_at FROM report_versions
               WHERE owner=%s AND day=%s AND timezone=%s AND saved_at>=%s AND saved_at<%s
               ORDER BY saved_at, version LIMIT 1''',
            (owner, day, zone, start.astimezone(UTC), end.astimezone(UTC)),
        ).fetchone()
        if row:
            return dict(
                stress=row[0],
                fatigue=row[1],
                saved_at=row[2].astimezone(UTC).isoformat(),
                label=stress_label(row[0]),
            )
        return None

    def clear(self, owner: str) -> None:
        self._con.execute('DELETE FROM report_submissions WHERE owner=%s', (owner,))
        self._con.execute('DELETE FROM report_versions WHERE owner=%s', (owner,))


class PostgresUnitOfWork:
    def __init__(self, *, owner: str | None = None) -> None:
        self._ctx = db(owner=owner)
        self.snapshots: PostgresSnapshotRepository
        self.reports: PostgresReportRepository

    def __enter__(self) -> 'PostgresUnitOfWork':
        con = self._ctx.__enter__()
        self.snapshots = PostgresSnapshotRepository(con)
        self.reports = PostgresReportRepository(con)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool | None:
        return self._ctx.__exit__(exc_type, exc_val, exc_tb)


def postgres_uow_factory(*, owner: str | None = None) -> PostgresUnitOfWork:
    return PostgresUnitOfWork(owner=owner)
