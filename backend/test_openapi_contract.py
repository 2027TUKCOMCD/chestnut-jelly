import json
import re
import unittest

from export_openapi import DEFAULT_OUTPUT, REPO_ROOT, render_openapi


def _extract_swift_struct_fields(source: str, struct_name: str) -> set[str]:
    match = re.search(rf'struct\s+{re.escape(struct_name)}\b[^{{]*\{{', source)
    if match is None:
        raise AssertionError(f'Swift struct {struct_name} not found')
    depth = 1
    pos = match.end()
    while pos < len(source) and depth > 0:
        if source[pos] == '{':
            depth += 1
        elif source[pos] == '}':
            depth -= 1
        pos += 1
    body = source[match.end():pos - 1]
    coding_keys = re.search(r'enum\s+CodingKeys\s*:[^{]*\{([^}]*)\}', body)
    if coding_keys:
        keys: set[str] = set()
        for line in coding_keys.group(1).splitlines():
            case_match = re.search(r'case\s+(.+)', line)
            if case_match:
                for token in case_match.group(1).split(','):
                    name = token.split('=')[0].strip()
                    if name:
                        keys.add(name)
        return keys

    fields: set[str] = set()
    for match_prop in re.finditer(r'(?:let|var)\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?::|=)', body):
        name = match_prop.group(1)
        # Skip computed properties like `var id: String { day }`.
        tail = body[match_prop.end():]
        line_tail = tail.splitlines()[0] if tail else ''
        if '{' in line_tail:
            continue
        fields.add(name)
    return fields


class OpenAPIContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rendered = render_openapi()
        cls.schema = json.loads(cls.rendered)
        cls.schemas = cls.schema['components']['schemas']
        cls.android_api = (
            REPO_ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'org' / 'capstone' / 'lifelog' / 'data' / 'LifelogApi.kt'
        ).read_text(encoding='utf-8')
        cls.android_health = (
            REPO_ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'org' / 'capstone' / 'lifelog' / 'data' / 'HealthReader.kt'
        ).read_text(encoding='utf-8')
        cls.android_vm = (
            REPO_ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'org' / 'capstone' / 'lifelog' / 'ui' / 'LifelogViewModel.kt'
        ).read_text(encoding='utf-8')
        cls.android_screen = (
            REPO_ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'org' / 'capstone' / 'lifelog' / 'ui' / 'LifelogScreen.kt'
        ).read_text(encoding='utf-8')
        cls.ios_api = (REPO_ROOT / 'ios' / 'Data' / 'LifelogAPI.swift').read_text(encoding='utf-8')
        cls.ios_models = (REPO_ROOT / 'ios' / 'Domain' / 'Models.swift').read_text(encoding='utf-8')
        cls.ios_model = (REPO_ROOT / 'ios' / 'App' / 'Model.swift').read_text(encoding='utf-8')

    def test_committed_openapi_snapshot_is_up_to_date(self):
        self.assertTrue(DEFAULT_OUTPUT.exists(), 'docs/api/openapi.json must exist')
        committed = DEFAULT_OUTPUT.read_text(encoding='utf-8')
        self.assertEqual(
            committed,
            self.rendered,
            'docs/api/openapi.json is out of date; run `mise run api:export`.',
        )

    def test_mobile_routes_match_openapi_paths_and_methods(self):
        expected = {
            'summary': ('GET', '/summary'),
            'weekly-report': ('GET', '/weekly-report'),
            'replace-snapshot': ('PUT', '/snapshot'),
            'save-report': ('PUT', '/reports/{day}'),
            'delete-data': ('DELETE', '/data'),
        }
        for relation, (method, path) in expected.items():
            self.assertIn(path, self.schema['paths'], f'Missing OpenAPI path for {relation}')
            self.assertIn(
                method.lower(),
                self.schema['paths'][path],
                f'Missing OpenAPI method {method} on {path} for {relation}',
            )
        for relation, (method, path) in expected.items():
            swift_path = path.replace('{day}', '\\(day)').lstrip('/')
            kotlin_path = path.replace('{day}', '$day').lstrip('/')
            self.assertIn(f'case "{relation}":', self.ios_api)
            self.assertIn(f'("{method}", "{swift_path}")', self.ios_api)
            self.assertIn(f'"{relation}" ->', self.android_api)
            self.assertIn(f'"{method}" to "{kotlin_path}"', self.android_api)

    def test_mobile_action_relations_and_headers_match_contract(self):
        expected_relations = {'summary', 'weekly-report', 'replace-snapshot', 'save-report', 'delete-data'}
        android_relations = set(re.findall(r'perform\(connection,\s*"([a-z-]+)"', self.android_api))
        ios_relations = set(re.findall(r'performRequest\([^,]+,\s*[^,]+,\s*"([a-z-]+)"', self.ios_api))
        self.assertEqual(android_relations, expected_relations)
        self.assertEqual(ios_relations, expected_relations)

        # Required headers and W3C traceparent propagation in both mobile clients.
        for source, platform in ((self.android_api, 'android'), (self.ios_api, 'ios')):
            self.assertIn('X-Platform', source)
            self.assertIn(f'"{platform}"', source)
            self.assertIn('X-Timezone', source)
            self.assertIn('Authorization', source)
            self.assertIn('traceparent', source)

        # Validate X-Platform enum in OpenAPI matches both mobile clients.
        summary_params = self.schema['paths']['/summary']['get']['parameters']
        platform_param = next(p for p in summary_params if p['name'] == 'X-Platform')
        platform_options = {
            option
            for branch in platform_param['schema'].get('anyOf', [])
            for option in branch.get('enum', [])
        }
        self.assertEqual(platform_options, {'ios', 'android'})

    def test_android_payload_and_response_fields_match_openapi(self):
        # PUT /snapshot -> Snapshot & Record fields built by HealthReader.kt
        snapshot_props = set(self.schemas['Snapshot']['properties'])
        snapshot_required = set(self.schemas['Snapshot'].get('required', []))
        record_props = set(self.schemas['Record']['properties'])
        record_required = set(self.schemas['Record'].get('required', []))

        android_put_keys = set(re.findall(r'\.put\("([a-z_]+)"', self.android_health))
        self.assertTrue(snapshot_required.issubset(android_put_keys))
        self.assertTrue(record_required.issubset(android_put_keys))
        self.assertTrue(android_put_keys.issubset(snapshot_props | record_props))

        # PUT /reports/{day} -> ReportInput fields built by LifelogApiGateway in LifelogApi.kt
        report_input_props = set(self.schemas['ReportInput']['properties'])
        report_input_required = set(self.schemas['ReportInput'].get('required', []))
        android_report_keys = set(re.findall(r'\.put\("([a-z_]+)"', self.android_api))
        self.assertTrue(report_input_required.issubset(android_report_keys))
        self.assertTrue(android_report_keys.issubset(report_input_props))

        # GET /summary -> Summary fields read by LifelogApiGateway in LifelogApi.kt
        summary_props = set(self.schemas['Summary']['properties'])
        self.assertIn('counts', summary_props)
        self.assertIn('.getJSONObject("counts")', self.android_api)

        # GET /weekly-report -> WeeklyReport, ReflectionDay, ReportScores fields read by LifelogScreen.kt
        weekly_allowed = (
            set(self.schemas['WeeklyReport']['properties'])
            | set(self.schemas['ReflectionDay']['properties'])
            | set(self.schemas['ReportScores']['properties'])
        )
        screen_keys = set(
            re.findall(
                r'(?:getString|getInt|getDouble|getJSONArray|getJSONObject|optJSONArray|optJSONObject|optBoolean|isNull|metric)\("([a-z_]+)"',
                self.android_screen,
            )
        )
        self.assertTrue(screen_keys, 'Expected LifelogScreen.kt to read weekly report fields')
        self.assertTrue(
            screen_keys.issubset(weekly_allowed),
            f'Unknown Android response fields not in OpenAPI: {sorted(screen_keys - weekly_allowed)}',
        )

    def test_ios_models_match_openapi_schemas(self):
        mappings = [
            ('Snapshot', 'Snapshot', True),
            ('Record', 'Record', True),
            ('Submission', 'ReportInput', True),
            ('ServerCounts', 'Summary', False),
            ('Summary', 'WeeklyReport', False),
            ('DaySummary', 'ReflectionDay', False),
            ('SelfReport', 'ReportScores', False),
        ]
        for swift_struct, openapi_name, is_request in mappings:
            swift_fields = _extract_swift_struct_fields(self.ios_models, swift_struct)
            schema_props = set(self.schemas[openapi_name]['properties'])
            self.assertTrue(
                swift_fields.issubset(schema_props),
                f'iOS {swift_struct} fields {sorted(swift_fields - schema_props)} missing from OpenAPI {openapi_name}',
            )
            if is_request:
                required = set(self.schemas[openapi_name].get('required', []))
                self.assertTrue(
                    required.issubset(swift_fields),
                    f'iOS {swift_struct} missing required OpenAPI {openapi_name} fields {sorted(required - swift_fields)}',
                )


if __name__ == '__main__':
    unittest.main()
