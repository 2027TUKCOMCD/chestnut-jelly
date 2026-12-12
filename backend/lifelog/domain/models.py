from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Literal, NotRequired
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, Field, model_validator
from typing_extensions import TypedDict


class Record(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    kind: Literal['steps', 'heart', 'sleep']
    start: AwareDatetime
    end: AwareDatetime
    value: float = Field(ge=0, allow_inf_nan=False)
    source: str = Field(min_length=1, max_length=300)
    device: Literal['watch', 'phone', 'unknown'] = 'unknown'
    session_end: AwareDatetime | None = None

    @model_validator(mode='after')
    def validate_record(self):
        if self.session_end is not None and (self.kind != 'sleep' or self.session_end < self.end):
            raise ValueError('Invalid sleep session end')
        if self.end < self.start or self.end - self.start > timedelta(days=2):
            raise ValueError('Invalid record interval')
        if self.kind == 'heart' and not 1 <= self.value <= 350:
            raise ValueError('Heart rate must be 1..350 bpm')
        if self.kind == 'sleep' and self.value not in (0, 1, 2, 3, 4, 5):
            raise ValueError('Unknown sleep category')
        if self.kind == 'steps' and self.value > 200000:
            raise ValueError('Invalid daily step total')
        return self


class Snapshot(BaseModel):
    timezone: str
    start: AwareDatetime
    end: AwareDatetime
    records: list[Record] = Field(max_length=50000)

    @model_validator(mode='after')
    def validate_snapshot(self):
        try:
            zone = ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError('Unknown timezone') from None
        if not timedelta(0) < self.end - self.start <= timedelta(days=8):
            raise ValueError('Snapshot must cover at most eight days')
        if self.start.astimezone(zone).time() != time():
            raise ValueError('Snapshot must begin at local midnight')
        ids = [r.id for r in self.records]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate record IDs')
        step_days = []
        for r in self.records:
            if r.end < self.start or r.start >= self.end:
                raise ValueError('Record outside snapshot window')
            if r.kind == 'steps':
                day = r.start.astimezone(zone)
                next_day = datetime.combine(day.date() + timedelta(days=1), time(), zone)
                if day.time() != time() or r.start < self.start or r.end > min(next_day, self.end):
                    raise ValueError('Steps must be daily aggregates')
                step_days.append(day.date())
        if len(step_days) != len(set(step_days)):
            raise ValueError('Multiple step aggregates on same day')
        return self


class ReportInput(BaseModel):
    submission_id: UUID | None = None
    fatigue: int = Field(ge=1, le=5, strict=True)
    stress: int = Field(ge=1, le=5, strict=True)


class Report(ReportInput):
    day: date


class ReportScores(TypedDict):
    fatigue: int
    stress: int
    recorded_at: str | None
    updated_at: str | None
    timezone: str | None


class DailySummary(TypedDict):
    day: str
    steps: float | None
    heart_mean: float | None
    heart_samples: int
    sleep_minutes: float | None
    sleep_stages: dict[str, float]
    devices: NotRequired[list[str]]
    sources: list[str]
    report: ReportScores | None


class Summary(TypedDict):
    days: list[DailySummary]
    record_count: int
    timezone: str | None
    snapshot_stored_at: str | None
    counts: dict[str, int]


class ReflectionDay(DailySummary):
    weekday: str
    stress_delta: float | None
    prior_report_days: int
    prediction_reason: str
    morning_stored_at: str | None


class WeeklyReport(TypedDict):
    snapshot_stored_at: str | None
    synthetic: bool
    days: list[ReflectionDay]
    record_count: int
    timezone: str
    observed_days: int
    report_days: int


@dataclass(frozen=True)
class StoredReportVersion:
    version: int
    fatigue: int
    stress: int
    saved_at: datetime
    timezone: str | None


@dataclass(frozen=True)
class SubmissionRecord:
    day: date
    fatigue: int
    stress: int
    timezone: str | None
