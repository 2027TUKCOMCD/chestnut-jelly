"""Create the synthetic seven-day usability fixture in the local Scalar demo DB."""
import os
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


def example_week(end):
    from lifelog.domain.models import Record, Report, Snapshot

    start = datetime.combine(end.date() - timedelta(days=6), time(), end.tzinfo)
    records = []
    for offset, steps in ((0, 3200), (1, 0), (3, 4100), (4, 5200)):
        day = start + timedelta(days=offset)
        noon = day + timedelta(hours=12)
        records.extend([
            Record(id=f's{offset}', kind='steps', start=day, end=day + timedelta(days=1),
                   value=steps, source='시연용 합성 자료'),
            Record(id=f'h{offset}', kind='heart', start=noon, end=noon, value=70, source='시연용 합성 자료'),
            Record(id=f'sleep{offset}', kind='sleep', start=day, end=day + timedelta(hours=7),
                   value=1, source='시연용 합성 자료'),
        ])
    reports = [Report(day=(start + timedelta(days=i)).date(), fatigue=3, stress=score)
               for i, score in enumerate((2, 2, None, 3, 5, 2, 3)) if score is not None]
    return Snapshot(timezone=end.tzinfo.key, start=start, end=end, records=records), reports


def main():
    folder = Path(__file__).resolve().parent.parent / '.local'
    if not (folder / 'users' / 'weekly-demo.token').exists():
        raise SystemExit('First run: python backend/issue_token.py weekly-demo')
    os.environ['LIFELOG_API_DOCS'] = '1'
    from lifelog.application.use_cases import LifelogService
    from lifelog.infrastructure.postgres import initialize, postgres_uow_factory

    snapshot, scores = example_week(datetime.now(ZoneInfo('Asia/Seoul')))
    initialize()
    service = LifelogService(postgres_uow_factory)
    # Reset only the dedicated synthetic participant in the Scalar database.
    service.delete_owner_data('weekly-demo')
    service.replace_snapshot('weekly-demo', 'legacy', snapshot)
    for report in scores:
        service.save_report('weekly-demo', report, zone=snapshot.timezone)
    print('Synthetic week ready. Use the weekly-demo token with LIFELOG_API_DOCS=1.')


if __name__ == '__main__':
    main()
