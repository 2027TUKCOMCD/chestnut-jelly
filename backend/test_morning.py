from datetime import UTC, date, datetime
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from lifelog.domain.policies import prediction_reason
from lifelog.infrastructure.postgres import PostgresReportRepository, PostgresSnapshotRepository, db
from pilot_check import device_checks
from test_app import HEADERS, PILOT_TOKEN, client, payload, record

IOS = {**HEADERS, 'X-Platform': 'ios', 'X-Timezone': 'Asia/Seoul'}
DAY = date(2026, 11, 16)


class MorningTests(TestCase):
    def setUp(self):
        client.delete('/data', headers=IOS)

    def upload(self, hour, minute, rows, headers=IOS):
        now = datetime.fromisoformat(f'{DAY}T{hour:02}:{minute:02}:00+09:00')
        body = dict(payload(), end=now.isoformat(), records=rows)
        with patch('lifelog.application.use_cases.datetime', wraps=datetime) as clock:
            clock.now.return_value = now.astimezone(UTC)
            response = client.put('/snapshot', json=body, headers=headers)
            self.assertIn(response.status_code, (200, 201))

    def week(self, platform='ios'):
        return client.get(
            f'/weekly-report?end_day={DAY}', headers={**IOS, 'X-Platform': platform}
        ).json()

    def test_erasure_is_atomic_across_platforms_and_scoped_to_owner(self):
        pilot = {**IOS, 'Authorization': 'Bearer ' + PILOT_TOKEN}
        client.delete('/data', headers=pilot)
        empty = self.week()
        for headers in (IOS, {**IOS, 'X-Platform': 'android'}, pilot):
            self.upload(10, 0, payload()['records'], headers)
        for headers in (IOS, pilot):
            response = client.put(f'/reports/{DAY}', headers=headers, json={'fatigue': 2, 'stress': 3})
            self.assertEqual(response.status_code, 201)
        before = {platform: self.week(platform) for platform in ('ios', 'android')}
        for week in before.values():
            self.assertIsNotNone(week['days'][-1]['morning_stored_at'])
            self.assertEqual(week['record_count'], len(payload()['records']))
            self.assertEqual((week['observed_days'], week['report_days']), (2, 1))
        other = client.get(f'/weekly-report?end_day={DAY}', headers=pilot).json()

        original_clear = PostgresReportRepository.clear

        def fail_after_clear(self, owner):
            original_clear(self, owner)
            raise RuntimeError('rollback')

        with patch('lifelog.infrastructure.postgres.PostgresReportRepository.clear', fail_after_clear):
            with self.assertRaisesRegex(RuntimeError, 'rollback'):
                client.delete('/data', headers=IOS)
        for platform, week in before.items():
            self.assertEqual(self.week(platform), week)

        self.assertEqual(client.delete('/data', headers=IOS).status_code, 200)
        for platform in before:
            self.assertEqual(self.week(platform), empty)
        self.assertEqual(client.get(f'/weekly-report?end_day={DAY}', headers=pilot).json(), other)

    def test_week_preserves_legacy_morning_until_platform_input_exists(self):
        self.upload(9, 0, payload()['records'], HEADERS)
        original = self.week()['days'][-1]
        self.assertIsNotNone(original['morning_stored_at'])
        later = dict(payload(), start='2026-11-20T00:00:00+09:00',
                     end='2026-11-26T17:00:00+09:00', records=[])
        self.assertEqual(client.put('/snapshot', headers=IOS, json=later).status_code, 201)
        self.assertEqual(self.week()['days'][-1], original)
        with db() as con:
            self.assertFalse(PostgresSnapshotRepository(con).mornings('local', 'ios', 'Asia/Seoul', DAY, DAY))
        self.upload(10, 0, [], {**IOS, 'X-Platform': 'android'})
        native = self.week('android')['days'][-1]
        self.assertNotEqual(native['morning_stored_at'], original['morning_stored_at'])
        self.assertIn('걸음 또는 심박', native['prediction_reason'])

    def test_prediction_reasons(self):
        paired = dict(steps=0, heart_mean=70)
        for rows, message in [
            ([None], '동기화 기록이 없습니다'),
            ([dict(steps=0, heart_mean=None)], '걸음 또는 심박'),
            ([paired] * 2, '3일 미만'),
            ([paired] * 3, '모델을 준비 중'),
        ]:
            self.assertIn(message, prediction_reason(rows + [None] * (6 - len(rows))))

    def test_late_sync_does_not_change_reason_or_sleep(self):
        rows = payload()['records']
        rows[1]['device'] = 'watch'
        rows.append(
            dict(
                record('nap', 'sleep', '2026-11-15T23:00:00+09:00', '2026-11-16T07:00:00+09:00', 3),
                session_end='2026-11-16T07:30:00+09:00',
            )
        )
        self.upload(10, 15, [])
        self.upload(10, 59, rows)
        self.assertEqual(
            client.get('/summary', headers=IOS).json()['counts'],
            {'heart': 1, 'steps': 1, 'sleep': 5},
        )
        before = self.week()['days']
        self.assertIn('watch', before[-2]['devices'])
        self.assertIn('3일 미만', before[-1]['prediction_reason'])
        self.upload(11, 1, [])
        after = self.week()['days']
        self.assertIsNone(after[-2]['steps'])
        self.assertEqual(before[-1]['prediction_reason'], after[-1]['prediction_reason'])
        self.assertIsNone(self.week('android')['days'][-1]['morning_stored_at'])
        with db() as con:
            stamp, inputs = PostgresSnapshotRepository(con).mornings('local', 'ios', 'Asia/Seoul', DAY, DAY)[str(DAY)]
            self.assertEqual(stamp, after[-1]['morning_stored_at'])
            self.assertEqual(inputs['sleep_minutes'], 480)
            self.assertEqual(inputs['previous_days'][0]['steps'], 1234)
            sheet = [
                dict(
                    code='local',
                    platform='ios',
                    timezone='Asia/Seoul',
                    day=str(DAY),
                    steps='1234',
                    heart_mean='62',
                    heart_samples='',
                    sleep_minutes='480',
                )
            ]
            checks = device_checks(con, sheet)['metrics']
            self.assertEqual(checks['steps']['match'], 1)
            self.assertEqual(checks['heart_mean']['mismatch'], 1)
            self.assertEqual(checks['heart_samples']['unknown'], 1)
            self.assertEqual(checks['sleep_minutes']['match'], 1)
            sheet[0]['day'] = '2026-11-14'
            self.assertEqual(device_checks(con, sheet)['metrics']['steps']['mismatch'], 1)
        client.delete('/data', headers=IOS)
        with db() as con:
            self.assertFalse(PostgresSnapshotRepository(con).mornings('local', 'ios', 'Asia/Seoul', DAY, DAY))

    def test_morning_preserves_distinct_local_heart_hours(self):
        rows = payload()['records']
        for instant in ['2026-11-15T03:30:00Z', '2026-11-14T15:00:00Z']:
            rows.append(record(instant, 'heart', instant, instant, 65))
        self.upload(10, 30, rows)
        self.upload(11, 15, [])
        with db() as con:
            _, inputs = PostgresSnapshotRepository(con).mornings('local', 'ios', 'Asia/Seoul', DAY, DAY)[str(DAY)]
        previous = inputs['previous_days']
        self.assertEqual(previous[0]['heart_samples'], 3)
        self.assertEqual(previous[0]['heart_hours'], 2)
        self.assertEqual(previous[1]['heart_hours'], 0)
        self.assertIsNone(previous[2])

    def test_cutoff_boundary_and_unknown_session(self):
        rows = payload()['records']
        rows.append(
            record('night', 'sleep', '2026-11-15T22:00:00+09:00', '2026-11-16T07:00:00+09:00', 3)
        )
        self.upload(11, 0, rows)
        with db() as con:
            _, inputs = PostgresSnapshotRepository(con).mornings('local', 'ios', 'Asia/Seoul', DAY, DAY)[str(DAY)]
            self.assertIsNone(inputs['sleep_minutes'])
        self.upload(12, 0, [])
        self.assertIsNotNone(self.week()['days'][-1]['morning_stored_at'])

    def test_first_response_includes_exact_cutoff_but_not_retries(self):
        retry = str(uuid4())
        for instant, score, key in [
            ('01:59', 2, retry),
            ('02:00', 2, retry),
            ('02:00', 4, str(uuid4())),
            ('02:01', 1, str(uuid4())),
        ]:
            with patch('lifelog.application.use_cases.datetime') as clock:
                clock.now.return_value = datetime.fromisoformat(f'{DAY}T{instant}:00Z')
                saved = client.put(
                    f'/reports/{DAY}',
                    headers=IOS,
                    json=dict(submission_id=key, stress=score, fatigue=2),
                )
                self.assertIn(saved.status_code, (201, 200))
        with db() as con:
            label = PostgresReportRepository(con).first_after_cutoff('local', DAY, 'Asia/Seoul')
            assert label is not None
            self.assertEqual(label['label'], 1)
        self.assertEqual(self.week()['days'][-1]['report']['stress'], 1)

    def test_same_score_crossing_cutoff_creates_label_version_once(self):
        for instant, status in [('01:59', 201), ('02:00', 200), ('02:05', 200)]:
            with patch('lifelog.application.use_cases.datetime') as clock:
                clock.now.return_value = datetime.fromisoformat(f'{DAY}T{instant}:00Z')
                saved = client.put(
                    f'/reports/{DAY}',
                    headers=IOS,
                    json=dict(submission_id=str(uuid4()), stress=4, fatigue=2),
                )
                self.assertEqual(saved.status_code, status)
        with db() as con:
            self.assertEqual(
                con.execute("SELECT count(*) FROM report_versions WHERE owner='local' AND day=%s",
                            (DAY.isoformat(),)).fetchone()[0],
                2,
            )
            self.assertEqual(
                con.execute("SELECT count(*) FROM report_submissions WHERE owner='local'").fetchone()[0],
                3,
            )
            label = PostgresReportRepository(con).first_after_cutoff('local', DAY, 'Asia/Seoul')
            assert label is not None
            self.assertEqual((label['stress'], label['saved_at'], label['label']),
                             (4, f'{DAY}T02:00:00+00:00', 1))

    def test_backdated_edit_updates_both_platforms_without_creating_label(self):
        yesterday = date(2026, 11, 15)
        android = {**IOS, 'X-Platform': 'android'}
        original = datetime.fromisoformat(f'{DAY}T04:00:00Z')
        edited = datetime.fromisoformat(f'{DAY}T04:05:00Z')
        with patch('lifelog.application.use_cases.datetime') as clock:
            for day, headers, fatigue, stress, received, status in [
                (DAY, IOS, 2, 3, original, 201),
                (yesterday, IOS, 1, 5, original, 201),
                (yesterday, android, 5, 1, edited, 200),
            ]:
                clock.now.return_value = received
                response = client.put(f'/reports/{day}', headers=headers,
                                      json=dict(submission_id=str(uuid4()), stress=stress, fatigue=fatigue))
                self.assertEqual(response.status_code, status)
        for platform in ('ios', 'android'):
            previous, today = [row['report'] for row in self.week(platform)['days'][-2:]]
            self.assertEqual((today['fatigue'], today['stress']), (2, 3))
            self.assertEqual((previous['fatigue'], previous['stress']), (5, 1))
            self.assertEqual(previous['recorded_at'], original.isoformat())
            self.assertEqual(previous['updated_at'], edited.isoformat())
        with db() as con:
            versions = con.execute('''SELECT fatigue, stress, saved_at FROM report_versions
                                      WHERE owner='local' AND day=%s ORDER BY version''', (yesterday.isoformat(),))
            self.assertEqual(versions.fetchall(), [(1, 5, original), (5, 1, edited)])
            self.assertIsNone(PostgresReportRepository(con).first_after_cutoff('local', yesterday, 'Asia/Seoul'))
