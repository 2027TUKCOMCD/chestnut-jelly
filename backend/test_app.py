import atexit
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import psycopg
from fastapi.testclient import TestClient

TEMP = tempfile.TemporaryDirectory()
for key in ('PGHOSTADDR', 'PGSERVICE'):
    os.environ.pop(key, None)
os.environ['PGUSER'] = 'lifelog_test'
if os.environ.get('GITHUB_ACTIONS') == 'true' and 'LIFELOG_TEST_PGPORT' in os.environ:
    os.environ.update(PGHOST='127.0.0.1', PGPORT=os.environ['LIFELOG_TEST_PGPORT'])
else:
    # Use a private socket and a fresh cluster, never the developer's service.
    data = Path(TEMP.name) / 'pgdata'
    os.environ.update(PGHOST=TEMP.name, PGPORT='5432')
    subprocess.run(['initdb', '-D', data, '-U', 'lifelog_test', '-A', 'trust', '--no-locale',
                    '-E', 'UTF8', '--no-sync'], check=True, stdout=subprocess.DEVNULL)
    pg_ctl = ['pg_ctl', '-D', data, '-s']
    subprocess.run([*pg_ctl, '-l', data / 'server.log', '-o',
                    f"-F -c listen_addresses='' -k {TEMP.name}", 'start'], check=True)
    atexit.register(subprocess.run, [*pg_ctl, '-m', 'fast', 'stop'], check=True)
with psycopg.connect(dbname='postgres', autocommit=True) as admin:
    if admin.info.server_version != 180007:
        raise RuntimeError(f"PostgreSQL 18.7 required, found {admin.info.parameter_status('server_version')}")
    admin.execute('CREATE DATABASE lifelog')
    admin.execute('CREATE DATABASE lifelog_demo')
os.environ['LIFELOG_TOKEN'] = 'test-token-' + 'x' * 32
os.environ['LIFELOG_USERS_DIR'] = TEMP.name
PILOT_TOKEN = 'pilot-token-' + 'y' * 32
(Path(TEMP.name) / 'pilot01.token').write_text(PILOT_TOKEN)


def _client():
    # Import the ASGI entry point after configuring the isolated test environment.
    from lifelog.main import app

    return TestClient(app)


client = _client()
HEADERS = {'Authorization': 'Bearer ' + os.environ['LIFELOG_TOKEN']}

def record(id, kind, start, end, value, source='watch'):
    return dict(id=id, kind=kind, start=start, end=end, value=value, source=source)

def payload():
    return {'timezone': 'Asia/Seoul', 'start': '2026-11-14T00:00:00+09:00',
            'end': '2026-11-16T12:00:00+09:00', 'records': [
        record('s', 'steps', '2026-11-15T00:00:00+09:00', '2026-11-16T00:00:00+09:00', 1234),
        record('h', 'heart', '2026-11-15T12:00:00+09:00', '2026-11-15T12:00:00+09:00', 60),
        record('sleep', 'sleep', '2026-11-14T23:00:00+09:00', '2026-11-15T07:00:00+09:00', 3),
        record('overlap', 'sleep', '2026-11-15T01:00:00+09:00', '2026-11-15T06:00:00+09:00', 1, 'phone'),
        record('bed', 'sleep', '2026-11-14T22:00:00+09:00', '2026-11-15T08:00:00+09:00', 0),
        record('empty', 'sleep', '2026-11-16T06:00:00+09:00', '2026-11-16T06:00:00+09:00', 4)]}

class API(unittest.TestCase):
    def setUp(self):
        client.delete('/data', headers=HEADERS)
    def test_authentication(self):
        for headers in ({}, {'Authorization': 'Bearer incorrect'}):
            response = client.get('/summary', headers=headers)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.headers['WWW-Authenticate'], 'Bearer')
        self.assertEqual(client.put('/snapshot', json=payload()).status_code, 401)
        self.assertEqual(client.delete('/data').status_code, 401)
        self.assertEqual(client.get('/summary', headers={
            'Authorization': 'bearer  ' + os.environ['LIFELOG_TOKEN'],
        }).status_code, 200)

    def test_participant_token_rotation_and_revocation(self):
        path = Path(TEMP.name) / 'rotation.token'
        self.addCleanup(path.unlink, missing_ok=True)
        old = {'Authorization': 'Bearer ' + 'a' * 32}
        new = {'Authorization': 'Bearer ' + 'b' * 32}
        path.write_text('a' * 32)
        self.assertEqual(client.get('/summary', headers=old).status_code, 200)
        path.write_text('b' * 32)
        self.assertEqual(client.get('/summary', headers=old).status_code, 401)
        self.assertEqual(client.get('/summary', headers=new).status_code, 200)
        path.write_text('invalid')
        self.assertEqual(client.get('/summary', headers=new).status_code, 503)
        path.unlink()
        self.assertEqual(client.get('/summary', headers=new).status_code, 401)

    def test_scalar_docs(self):
        docs = client.get('/docs')
        spec = client.get('/openapi.json')
        if os.environ.get('LIFELOG_API_DOCS') != '1':
            self.assertEqual((docs.status_code, spec.status_code), (404, 404))
            return
        self.assertEqual((docs.status_code, spec.status_code), (200, 200))
        self.assertIn('Scalar.createApiReference', docs.text)
        self.assertIn('/openapi.json', docs.text)
        schema = spec.json()
        self.assertEqual(schema['components']['securitySchemes']['HTTPBearer']['scheme'], 'bearer')
        self.assertNotIn('security', schema['paths']['/health']['get'])
        summary = schema['paths']['/summary']['get']
        self.assertEqual(summary['security'], [{'HTTPBearer': []}])
        self.assertEqual(summary['responses']['200']['content']['application/json']['schema'],
                         {'$ref': '#/components/schemas/Summary'})
        self.assertIn('Cache-Control', summary['responses']['200']['headers'])
        self.assertIn('WWW-Authenticate', summary['responses']['401']['headers'])
        for path in ('/snapshot', '/reports/{day}'):
            self.assertEqual(set(schema['paths'][path]['put']['responses']),
                             {'200', '201', '401', '409', '413', '422', '503'})
        self.assertIn('401', schema['paths']['/data']['delete']['responses'])

    def test_endpoints_authentication_and_cache_policy(self):
        def call(method, path, **kwargs):
            response = client.request(method, path, headers=HEADERS, **kwargs)
            anonymous = client.request(method, path, **kwargs)
            self.assertEqual(anonymous.status_code, 401, path)
            self.assertEqual(anonymous.headers['WWW-Authenticate'], 'Bearer', path)
            return response

        for status in (201, 200):
            self.assertEqual(call('PUT', '/snapshot', json=payload()).status_code, status)
            self.assertEqual(call('PUT', '/reports/2026-11-15', json={'fatigue': 2, 'stress': 3}).status_code, status)
        self.assertEqual(call('PUT', '/reports/2026-11-15', json={'fatigue': 4, 'stress': 3}).status_code, 200)
        for path in ('/summary', '/weekly-report'):
            response = call('GET', path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(call('GET', '/summary').json()['days'][1]['report']['fatigue'], 4)
        self.assertEqual(call('DELETE', '/data').status_code, 200)

    def test_snapshot_idempotency_and_sleep_union(self):
        for status in (201, 200):
            self.assertEqual(client.put('/snapshot', json=payload(), headers=HEADERS).status_code, status)
        result = client.get('/summary', headers=HEADERS).json()
        self.assertEqual(result['record_count'], 6)
        days = result['days']
        self.assertEqual(days[0]['sleep_minutes'], 60)
        self.assertEqual(days[0]['sleep_stages'], {'3': 60})
        self.assertEqual(days[1]['sleep_minutes'], 420)
        self.assertEqual(days[1]['sleep_stages'], {'1': 300, '3': 420})
        self.assertEqual(days[1]['steps'], 1234)
        self.assertEqual(days[1]['heart_mean'], 60)
        self.assertIsNone(days[2]['steps'])
        self.assertIsNone(days[2]['sleep_minutes'])
        self.assertEqual(days[2]['sleep_stages'], {})

    def test_zero_steps_and_heart_samples_across_seoul_midnight(self):
        import json

        from lifelog.infrastructure.postgres import PostgresSnapshotRepository, db

        body = payload()
        steps, heart = body['records'][:2]
        body['records'] = [
            dict(steps, id='zero', start=body['start'], end=steps['start'], value=0),
            steps, heart,
            record('before', 'heart', '2026-11-15T14:59:59Z', '2026-11-15T14:59:59Z', 75),
            record('after', 'heart', '2026-11-15T15:00:00Z', '2026-11-15T15:00:00Z', 90),
        ]
        self.assertEqual(client.put('/snapshot', json=body, headers=HEADERS).status_code, 201)
        summary = client.get('/summary', headers=HEADERS).json()
        week = client.get('/weekly-report?end_day=2026-11-16', headers=HEADERS).json()
        self.assertEqual(week['observed_days'], 3)
        for days in (summary['days'], week['days'][-3:]):
            self.assertEqual([d['day'] for d in days], ['2026-11-14', '2026-11-15', '2026-11-16'])
            self.assertEqual([d['steps'] for d in days], [0, 1234, None])
            self.assertEqual([(d['heart_samples'], d['heart_mean']) for d in days],
                             [(0, None), (2, 67.5), (1, 90)])
            self.assertEqual(days[0]['devices'], ['unknown'])
        from datetime import date
        with db() as con:
            raw_bodies = [json.loads(row[0]) for row in con.execute(
                "SELECT body FROM daily_history WHERE owner='local'")]
            self.assertTrue(raw_bodies)
            self.assertTrue(all('day' not in row for row in raw_bodies))
            loaded = PostgresSnapshotRepository(con).days(
                'local', 'legacy', 'Asia/Seoul', date(2026, 11, 14), date(2026, 11, 16)
            )
            self.assertEqual([loaded[k]['day'] for k in sorted(loaded)],
                             ['2026-11-14', '2026-11-15', '2026-11-16'])

    def test_snapshot_retry_keeps_latest_platform_selection(self):
        ios = dict(HEADERS, **{'X-Platform': 'ios'})
        android = dict(HEADERS, **{'X-Platform': 'android'})
        self.assertEqual(client.put('/snapshot', json=payload(), headers=ios).status_code, 201)
        self.assertEqual(client.put('/snapshot', json=dict(payload(), records=[]), headers=android).status_code, 201)
        self.assertEqual(client.put('/snapshot', json=payload(), headers=ios).status_code, 200)
        self.assertEqual(client.get('/summary', headers=HEADERS).json()['record_count'], 0)
        self.assertEqual(client.get('/summary', headers=ios).json()['record_count'], 6)

    def test_summary_dates_the_stored_version_for_cutoff_checks(self):
        from datetime import datetime, timedelta
        self.assertIsNone(client.get('/summary', headers=HEADERS).json()['snapshot_stored_at'])
        client.put('/snapshot', json=payload(), headers=HEADERS)
        stamp = client.get('/summary', headers=HEADERS).json()['snapshot_stored_at']
        self.assertEqual(datetime.fromisoformat(stamp).utcoffset(), timedelta(0))
        client.put('/snapshot', json=payload(), headers=HEADERS)
        self.assertEqual(client.get('/summary', headers=HEADERS).json()['snapshot_stored_at'], stamp)
        client.put('/snapshot', json=dict(payload(), records=[]), headers=HEADERS)
        self.assertGreater(client.get('/summary', headers=HEADERS).json()['snapshot_stored_at'], stamp)

    def test_replacement_updates_only_days_in_window(self):
        original = payload()
        self.assertEqual(client.put('/snapshot', json=original, headers=HEADERS).status_code, 201)
        steps = dict(original['records'][0], value=4321)
        edited = dict(original, start=steps['start'], records=[steps])
        self.assertEqual(client.put('/snapshot', json=edited, headers=HEADERS).status_code, 200)
        week = client.get('/weekly-report?end_day=2026-11-16', headers=HEADERS).json()
        previous, changed = week['days'][-3:-1]
        self.assertEqual(previous['sleep_minutes'], 60)
        self.assertEqual(changed['steps'], 4321)
        self.assertIsNone(changed['heart_mean'])
        self.assertIsNone(changed['sleep_minutes'])
        self.assertEqual(client.put('/snapshot', json=dict(edited, records=[]), headers=HEADERS).status_code, 200)
        self.assertEqual(client.get('/summary', headers=HEADERS).json()['record_count'], 0)

    def test_failed_replacement_preserves_snapshot_and_daily_history(self):
        from unittest.mock import patch

        self.assertEqual(client.put('/snapshot', json=payload(), headers=HEADERS).status_code, 201)
        week = '/weekly-report?end_day=2026-11-16'
        summary = client.get('/summary', headers=HEADERS).json()
        history = client.get(week, headers=HEADERS).json()['days']
        # Morning input is computed after both the snapshot and daily rows are written.
        with patch('lifelog.application.use_cases.morning_input', side_effect=RuntimeError('rollback')):
            with self.assertRaisesRegex(RuntimeError, 'rollback'):
                client.put('/snapshot', json=dict(payload(), records=[]), headers=HEADERS)
        self.assertEqual(client.get('/summary', headers=HEADERS).json(), summary)
        self.assertEqual(client.get(week, headers=HEADERS).json()['days'], history)

    def test_report_update_and_delete(self):
        client.put('/snapshot', json=payload(), headers=HEADERS)
        for score, status in ((2, 201), (4, 200)):
            response = client.put('/reports/2026-11-15', json={'fatigue': score, 'stress': 3}, headers=HEADERS)
            self.assertEqual(response.status_code, status)
        day = client.get('/summary', headers=HEADERS).json()['days'][1]
        self.assertEqual(day['report']['fatigue'], 4)
        client.delete('/data', headers=HEADERS)
        self.assertEqual(client.get('/summary', headers=HEADERS).json()['days'], [])
    def test_user_and_platform_weekly_isolation(self):
        pilot = {'Authorization': 'Bearer ' + PILOT_TOKEN, 'X-Platform': 'ios'}
        android = dict(HEADERS, **{'X-Platform': 'android'})
        ios = dict(HEADERS, **{'X-Platform': 'ios'})
        report = {'fatigue': 3, 'stress': 2}
        week = '/weekly-report?end_day=2026-11-16'
        client.delete('/data', headers=pilot)
        self.assertEqual(client.get(week).status_code, 401)
        self.assertEqual(client.put('/snapshot', json=payload(), headers=ios).status_code, 201)
        client.put('/snapshot', json=dict(payload(), records=[]), headers=android)
        client.put('/reports/2026-11-15', json=report, headers=ios)
        client.put('/reports/2026-11-16', json=dict(report, stress=5), headers=android)
        result = client.get(week, headers=ios).json()
        self.assertEqual((len(result['days']), result['report_days'], result['observed_days']), (7, 2, 2))
        self.assertEqual(result['days'][-1]['stress_delta'], 3)
        self.assertIn('오전 11시까지', result['days'][-1]['prediction_reason'])
        self.assertEqual(client.get(week, headers=android).json()['observed_days'], 0)
        self.assertEqual(client.get(week, headers=pilot).json()['report_days'], 0)
        client.put('/reports/2026-11-15', json=dict(report, stress=1), headers=pilot)
        client.delete('/data', headers=HEADERS)
        self.assertEqual(client.get(week, headers=ios).json()['observed_days'], 0)
        other = client.get(week, headers=pilot).json()
        self.assertEqual((other['observed_days'], other['report_days']), (0, 1))
        self.assertEqual(other['days'][-2]['report']['stress'], 1)

    def test_distinct_submissions_and_idempotent_retry(self):
        from uuid import uuid4

        from lifelog.infrastructure.postgres import db
        body = dict(fatigue=2, stress=4, submission_id=str(uuid4()))
        for status in (201, 200):
            self.assertEqual(client.put('/reports/2026-11-15', json=body, headers=HEADERS).status_code, status)
        self.assertEqual(client.put('/reports/2026-11-15', json=dict(body, stress=1), headers=HEADERS).status_code, 409)
        second = dict(body, submission_id=str(uuid4()))
        self.assertEqual(client.put('/reports/2026-11-15', json=second, headers=HEADERS).status_code, 200)
        with db() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM report_versions WHERE owner='local'").fetchone()[0], 1)
            self.assertEqual(con.execute("SELECT count(*) FROM report_submissions WHERE owner='local'").fetchone()[0], 2)
        self.assertEqual(client.put('/reports/2026-11-15', json=dict(second, stress=1), headers=HEADERS).status_code, 409)
        third = dict(body, stress=1, submission_id=str(uuid4()))
        self.assertEqual(client.put('/reports/2026-11-15', json=third, headers=HEADERS).status_code, 200)
        with db() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM report_versions WHERE owner='local'").fetchone()[0], 2)
            self.assertEqual(con.execute("SELECT count(*) FROM report_submissions WHERE owner='local'").fetchone()[0], 3)

    def test_weekly_usability_answers(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        from weekly_demo import example_week
        snapshot, reports = example_week(datetime(2026, 12, 3, 15, tzinfo=ZoneInfo('Asia/Seoul')))
        client.put('/snapshot', json=snapshot.model_dump(mode='json'), headers=HEADERS)
        for report in reports:
            client.put(f'/reports/{report.day}', json=report.model_dump(mode='json', exclude={'day'}), headers=HEADERS)
        path = '/weekly-report?end_day=2026-12-03'
        week = client.get(path, headers=HEADERS).json()
        for platform in ('ios', 'android'):
            self.assertEqual(client.get(path, headers={**HEADERS, 'X-Platform': platform}).json(), week)
        self.assertTrue(week['synthetic'])
        self.assertEqual((week['observed_days'], week['report_days']), (4, 6))
        days = week['days']
        self.assertEqual((len(days), days[0]['day'], days[-1]['day']), (7, '2026-11-27', '2026-12-03'))
        self.assertIsNone(days[0]['stress_delta'])
        self.assertEqual(days[1]['steps'], 0)
        self.assertIsNone(days[2]['steps'])
        self.assertIsNone(days[2]['report'])
        self.assertIsNone(days[2]['stress_delta'])
        self.assertEqual(days[3]['report']['stress'], 3)
        self.assertIn('전날 걸음 또는 심박', days[3]['prediction_reason'])
        peak = max((d for d in days if d['stress_delta'] is not None), key=lambda d: d['stress_delta'])
        self.assertEqual((peak['day'], peak['prior_report_days'], peak['stress_delta']), ('2026-12-01', 3, 2.7))
        self.assertEqual((peak['report']['stress'], peak['report']['fatigue']), (5, 3))
        self.assertEqual((peak['steps'], peak['heart_mean'], peak['sleep_minutes']), (5200, 70, 420))

    def test_archive_and_revisions(self):
        from lifelog.infrastructure.postgres import PostgresReportRepository, db

        week = '/weekly-report?end_day=2026-11-16'
        day = '2026-11-15'
        body = {'fatigue': 3, 'stress': 2}
        self.assertEqual(client.put(f'/reports/{day}', json=body, headers=dict(HEADERS, **{'X-Timezone': 'bad'})).status_code, 422)
        for stress in (2, 2, 5):
            client.put(f'/reports/{day}', json=dict(body, stress=stress), headers=dict(HEADERS, **{'X-Timezone': 'Asia/Seoul'}))
        with db() as con:
            times = list(con.execute("SELECT saved_at FROM report_versions WHERE owner='local' ORDER BY version"))
            self.assertEqual(len(times), 2)
            before_edit = PostgresReportRepository(con).by_day('local', day, day, as_of=times[1][0])
            self.assertEqual(before_edit[day]['stress'], 2)
            from datetime import UTC
            from zoneinfo import ZoneInfo
            local = times[1][0].astimezone(ZoneInfo('Asia/Seoul'))
            self.assertEqual(PostgresReportRepository(con).by_day('local', day, day, as_of=local), before_edit)
        current = client.get(week, headers=HEADERS).json()['days'][-2]['report']
        self.assertEqual(current['timezone'], 'Asia/Seoul')
        self.assertEqual(
            (current['recorded_at'], current['updated_at']),
            (times[0][0].astimezone(UTC).isoformat(), times[1][0].astimezone(UTC).isoformat()),
        )
        client.put('/snapshot', json=payload(), headers=HEADERS)
        later = dict(payload(), start='2026-11-20T00:00:00+09:00', end='2026-11-26T17:00:00+09:00', records=[])
        client.put('/snapshot', json=later, headers=HEADERS)
        self.assertEqual(client.get(week, headers=HEADERS).json()['days'][-2]['steps'], 1234)
        client.put('/snapshot', json=later, headers=dict(HEADERS, **{'X-Platform': 'ios'}))
        old = client.get(week, headers=dict(HEADERS, **{'X-Platform': 'ios'})).json()
        self.assertEqual(old['days'][-2]['steps'], 1234)
        self.assertEqual(client.put('/snapshot', json=payload(), headers=HEADERS).status_code, 409)
        self.assertEqual(client.get('/summary', headers=HEADERS).json()['record_count'], 0)

    def test_demo_database_isolation(self):
        from unittest.mock import patch

        from lifelog.infrastructure.postgres import db, initialize

        with patch.dict(os.environ, LIFELOG_API_DOCS='1'):
            initialize()
            with db() as con:
                self.assertEqual(con.info.dbname, 'lifelog_demo')
                self.assertEqual(con.execute('SHOW transaction_read_only').fetchone(), ('on',))
        with patch.dict(os.environ, LIFELOG_API_DOCS='0'), db() as con:
            self.assertEqual(con.info.dbname, 'lifelog')

    def test_reinitialize_and_rollback(self):
        from lifelog.infrastructure.postgres import PostgresSnapshotRepository, db, initialize

        client.put('/snapshot', json=payload(), headers=HEADERS)
        initialize()
        with self.assertRaises(RuntimeError), db(owner='local') as con:
            PostgresSnapshotRepository(con).clear('local')
            raise RuntimeError('aborted')
        self.assertEqual(client.get('/summary', headers=HEADERS).json()['record_count'], 6)

    def test_concurrent_retries(self):
        from concurrent.futures import ThreadPoolExecutor
        from uuid import uuid4

        body = dict(fatigue=3, stress=2, submission_id=str(uuid4()))
        with ThreadPoolExecutor(max_workers=4) as pool:
            codes = pool.map(lambda _: client.put('/reports/2026-11-15', json=body, headers=HEADERS).status_code, range(4))
            self.assertEqual(sorted(codes), [200, 200, 200, 201])

    def test_invalid_data(self):
        for mutate in (
            lambda p: p.update(timezone='wrong'),
            lambda p: p['records'].append(p['records'][0]),
            lambda p: p['records'][1].update(value=900),
            lambda p: p.update(start='2026-11-14T00:00:00'),
            lambda p: p['records'][0].update(end='2026-11-14T00:00:00+09:00'),
        ):
            p = payload()
            mutate(p)
            self.assertEqual(client.put('/snapshot', json=p, headers=HEADERS).status_code, 422)
        self.assertEqual(client.put('/reports/2026-11-15', json={'fatigue': 6, 'stress': 3}, headers=HEADERS).status_code, 422)

    def test_daily_report_rejects_out_of_range_scores(self):
        for field in ('fatigue', 'stress'):
            for score in (0, 6):
                with self.subTest(field=field, score=score):
                    body = {'fatigue': 3, 'stress': 3, field: score}
                    self.assertEqual(client.put('/reports/2026-11-15', json=body, headers=HEADERS).status_code, 422)

    def test_size_limit(self):
        self.assertEqual(client.put('/snapshot', content=b'x' * (10 * 1024 * 1024 + 1), headers=HEADERS).status_code, 413)

if __name__ == '__main__':
    unittest.main()
