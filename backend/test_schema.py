from datetime import UTC, date, datetime
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

import psycopg
from lifelog.infrastructure.postgres import PostgresSnapshotRepository, db
from test_app import HEADERS, PILOT_TOKEN, client, payload, record

IOS = {**HEADERS, 'X-Platform': 'ios', 'X-Timezone': 'Asia/Seoul'}
DAY = date(2026, 11, 16)


class SchemaTransitionTests(TestCase):
    def setUp(self):
        client.delete('/data', headers=IOS)
        client.delete('/data', headers={'Authorization': 'Bearer ' + PILOT_TOKEN})

    def test_db_constraints_and_indexes(self):
        now = datetime(2026, 11, 16, 1, 0, tzinfo=UTC)
        later = datetime(2026, 11, 16, 2, 0, tzinfo=UTC)
        earlier = datetime(2026, 11, 16, 0, 0, tzinfo=UTC)

        with db(owner='local') as con:
            version = con.execute(
                '''INSERT INTO report_versions(owner, day, fatigue, stress, saved_at, timezone)
                   VALUES ('local', %s, 2, 3, %s, 'Asia/Seoul') RETURNING version''',
                (DAY, now),
            ).fetchone()[0]

            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with con.transaction():
                    con.execute(
                        "INSERT INTO report_submissions(owner, submission_id, version) VALUES ('pilot01', %s, %s)",
                        (str(uuid4()), version),
                    )

            for field, bad_score in (('fatigue', 0), ('fatigue', 6), ('stress', 0), ('stress', 6)):
                values = {'fatigue': 3, 'stress': 3, field: bad_score}
                with self.assertRaises(psycopg.errors.CheckViolation):
                    with con.transaction():
                        con.execute(
                            '''INSERT INTO report_versions(owner, day, fatigue, stress, saved_at, timezone)
                               VALUES ('local', %s, %s, %s, %s, 'Asia/Seoul')''',
                            (DAY, values['fatigue'], values['stress'], now),
                        )

            with self.assertRaises(psycopg.errors.CheckViolation):
                with con.transaction():
                    con.execute(
                        '''INSERT INTO snapshots(owner, platform, body, stored_at, snapshot_end)
                           VALUES ('local', 'web', '{}', %s, %s)''',
                        (now, later),
                    )

            with self.assertRaises(psycopg.errors.CheckViolation):
                with con.transaction():
                    con.execute(
                        '''INSERT INTO daily_history(owner, platform, timezone, day, body, stored_at)
                           VALUES ('local', 'web', 'UTC', %s, '{}', %s)''',
                        (DAY, now),
                    )

            with self.assertRaises(psycopg.errors.CheckViolation):
                with con.transaction():
                    con.execute(
                        '''INSERT INTO morning_inputs(owner, platform, timezone, day, stored_at, body)
                           VALUES ('local', 'web', 'UTC', %s, %s, '{}')''',
                        (DAY, now),
                    )

            # Orphan child rows without parent snapshot must fail FK.
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with con.transaction():
                    con.execute(
                        '''INSERT INTO daily_history(owner, platform, timezone, day, body, stored_at)
                           VALUES ('local', 'ios', 'Asia/Seoul', %s, '{}', %s)''',
                        (DAY, now),
                    )
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with con.transaction():
                    con.execute(
                        '''INSERT INTO morning_inputs(owner, platform, timezone, day, stored_at, body)
                           VALUES ('local', 'ios', 'Asia/Seoul', %s, %s, '{}')''',
                        (DAY, now),
                    )

            # Parent snapshot allows children and cascades deletes.
            con.execute(
                '''INSERT INTO snapshots(owner, platform, body, stored_at, snapshot_end)
                   VALUES ('local', 'ios', '{}', %s, %s)''',
                (now, later),
            )
            con.execute(
                '''INSERT INTO daily_history(owner, platform, timezone, day, body, stored_at)
                   VALUES ('local', 'ios', 'Asia/Seoul', %s, '{}', %s)''',
                (DAY, now),
            )
            con.execute(
                '''INSERT INTO morning_inputs(owner, platform, timezone, day, stored_at, body)
                   VALUES ('local', 'ios', 'Asia/Seoul', %s, %s, '{}')''',
                (DAY, now),
            )

            # Regressing snapshot_end is blocked by trigger; equal or later succeeds.
            with self.assertRaises(psycopg.errors.CheckViolation):
                with con.transaction():
                    con.execute(
                        "UPDATE snapshots SET snapshot_end = %s WHERE owner='local' AND platform='ios'",
                        (earlier,),
                    )
            con.execute(
                "UPDATE snapshots SET snapshot_end = %s WHERE owner='local' AND platform='ios'",
                (later,),
            )

            con.execute("DELETE FROM snapshots WHERE owner='local' AND platform='ios'")
            self.assertEqual(
                con.execute("SELECT count(*) FROM daily_history WHERE owner='local'").fetchone()[0], 0
            )
            self.assertEqual(
                con.execute("SELECT count(*) FROM morning_inputs WHERE owner='local'").fetchone()[0], 0
            )

            pk_cols = con.execute(
                '''SELECT array_agg(a.attname ORDER BY u.ord)
                   FROM pg_constraint c
                   CROSS JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS u(attnum, ord)
                   JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = u.attnum
                   WHERE c.conrelid = 'snapshots'::regclass AND c.contype = 'p' '''
            ).fetchone()[0]
            self.assertEqual(pk_cols, ['owner', 'platform'])

            idx_exists = con.execute(
                '''SELECT EXISTS (
                       SELECT 1 FROM pg_indexes
                       WHERE schemaname = current_schema()
                         AND tablename = 'report_submissions'
                         AND indexname = 'report_submissions_version'
                   )'''
            ).fetchone()[0]
            self.assertTrue(idx_exists)

    def test_timezone_change_fallback_and_strict_morning_lookup(self):
        seoul_now = datetime.fromisoformat('2026-11-16T10:00:00+09:00')
        seoul_body = dict(payload(), end=seoul_now.isoformat())
        with patch('lifelog.application.use_cases.datetime', wraps=datetime) as clock:
            clock.now.return_value = seoul_now.astimezone(UTC)
            self.assertEqual(client.put('/snapshot', json=seoul_body, headers=IOS).status_code, 201)

        ny_now = datetime.fromisoformat('2026-11-18T10:00:00-05:00')
        ny_body = {
            'timezone': 'America/New_York',
            'start': '2026-11-16T00:00:00-05:00',
            'end': ny_now.isoformat(),
            'records': [
                record('ny-steps', 'steps', '2026-11-16T00:00:00-05:00', '2026-11-17T00:00:00-05:00', 7777),
            ],
        }
        ny_headers = {**HEADERS, 'X-Platform': 'ios', 'X-Timezone': 'America/New_York'}
        with patch('lifelog.application.use_cases.datetime', wraps=datetime) as clock:
            clock.now.return_value = ny_now.astimezone(UTC)
            self.assertEqual(client.put('/snapshot', json=ny_body, headers=ny_headers).status_code, 200)

        week = client.get('/weekly-report?end_day=2026-11-18', headers=ny_headers).json()
        self.assertEqual(week['timezone'], 'America/New_York')
        by_day = {row['day']: row for row in week['days']}
        # Previous day from Seoul is retained via timezone fallback.
        self.assertEqual(by_day['2026-11-15']['steps'], 1234)
        # Overlapping day prefers current timezone (America/New_York).
        self.assertEqual(by_day['2026-11-16']['steps'], 7777)
        # Morning input from Seoul on 2026-11-16 is retained in weekly fallback.
        self.assertIsNotNone(by_day['2026-11-16']['morning_stored_at'])

        # Direct mornings() lookup keeps strict timezone filtering by default.
        with db() as con:
            snapshots = PostgresSnapshotRepository(con)
            self.assertFalse(snapshots.mornings('local', 'ios', 'America/New_York', DAY, DAY))
            self.assertIn(DAY.isoformat(), snapshots.mornings('local', 'ios', 'Asia/Seoul', DAY, DAY))

    def test_report_timezone_preservation_and_submission_conflict(self):
        first_id = str(uuid4())
        res = client.put(
            f'/reports/{DAY}',
            headers=IOS,
            json={'submission_id': first_id, 'fatigue': 2, 'stress': 3},
        )
        self.assertEqual(res.status_code, 201)

        # Same submission_id with a different X-Timezone returns 409.
        conflict = client.put(
            f'/reports/{DAY}',
            headers={**HEADERS, 'X-Platform': 'ios', 'X-Timezone': 'UTC'},
            json={'submission_id': first_id, 'fatigue': 2, 'stress': 3},
        )
        self.assertEqual(conflict.status_code, 409)

        # Same submission_id without X-Timezone is idempotent (200).
        retry = client.put(
            f'/reports/{DAY}',
            headers={**HEADERS, 'X-Platform': 'ios'},
            json={'submission_id': first_id, 'fatigue': 2, 'stress': 3},
        )
        self.assertEqual(retry.status_code, 200)

        # New submission_id with identical scores and omitted X-Timezone adds no version.
        no_zone_same = client.put(
            f'/reports/{DAY}',
            headers={**HEADERS, 'X-Platform': 'ios'},
            json={'submission_id': str(uuid4()), 'fatigue': 2, 'stress': 3},
        )
        self.assertEqual(no_zone_same.status_code, 200)
        with db() as con:
            self.assertEqual(
                con.execute("SELECT count(*) FROM report_versions WHERE owner='local'").fetchone()[0], 1
            )

        # New submission_id with changed scores and omitted X-Timezone preserves previous timezone.
        no_zone_edit = client.put(
            f'/reports/{DAY}',
            headers={**HEADERS, 'X-Platform': 'ios'},
            json={'submission_id': str(uuid4()), 'fatigue': 4, 'stress': 5},
        )
        self.assertEqual(no_zone_edit.status_code, 200)
        with db() as con:
            rows = con.execute(
                "SELECT fatigue, stress, timezone FROM report_versions WHERE owner='local' ORDER BY version"
            ).fetchall()
            self.assertEqual(rows, [(2, 3, 'Asia/Seoul'), (4, 5, 'Asia/Seoul')])
