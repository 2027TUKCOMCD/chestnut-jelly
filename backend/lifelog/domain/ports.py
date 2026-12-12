from datetime import date, datetime
from types import TracebackType
from typing import Any, Protocol

from .models import ReportScores, Snapshot, StoredReportVersion, SubmissionRecord


class SnapshotRepository(Protocol):
    def get_for_platform(self, owner: str, platform: str) -> Snapshot | None: ...

    def upsert_snapshot(self, owner: str, platform: str, snapshot: Snapshot, stored_at: datetime) -> None: ...

    def upsert_daily_history(
        self, owner: str, platform: str, timezone: str, daily: list[dict[str, Any]], stored_at: datetime
    ) -> None: ...

    def upsert_morning_input(
        self, owner: str, platform: str, timezone: str, day: date, stored_at: datetime, inputs: dict[str, Any]
    ) -> None: ...

    def latest_entry(self, owner: str, platform: str | None) -> tuple[str | None, Snapshot | None, str | None]: ...

    def days(
        self, owner: str, platform: str | None, zone: str, start: date, end: date, *, fallback_timezone: bool = False
    ) -> dict[str, dict[str, Any]]: ...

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
    ) -> dict[str, tuple[str, dict[str, Any]]]: ...

    def clear(self, owner: str) -> None: ...


class ReportRepository(Protocol):
    def find_submission(self, owner: str, submission_id: str) -> SubmissionRecord | None: ...

    def latest_version(self, owner: str, day: date) -> StoredReportVersion | None: ...

    def insert_version(
        self, owner: str, day: date, fatigue: int, stress: int, saved_at: datetime, timezone: str | None
    ) -> int: ...

    def insert_submission(self, owner: str, submission_id: str, version: int) -> None: ...

    def by_day(
        self, owner: str, first: str | date, last: str | date, *, as_of: datetime | str | None = None
    ) -> dict[str, ReportScores]: ...

    def first_after_cutoff(self, owner: str, day: date, zone: str) -> dict[str, Any] | None: ...

    def clear(self, owner: str) -> None: ...


class UnitOfWork(Protocol):
    @property
    def snapshots(self) -> SnapshotRepository: ...

    @property
    def reports(self) -> ReportRepository: ...

    def __enter__(self) -> 'UnitOfWork': ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool | None: ...


class UnitOfWorkFactory(Protocol):
    def __call__(self, *, owner: str | None = None) -> UnitOfWork: ...


class TokenAuthenticator(Protocol):
    def validate_configuration(self) -> None: ...

    def authenticate(self, token: str) -> str: ...
