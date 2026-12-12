import os
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from lifelog.infrastructure.telemetry import configure_telemetry, is_valid_traceparent
from lifelog.main import create_app
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


class TelemetryTests(unittest.TestCase):
    def test_noop_when_otlp_endpoint_unset(self):
        with patch.dict(
            os.environ,
            {'OTEL_EXPORTER_OTLP_ENDPOINT': '', 'OTEL_EXPORTER_OTLP_TRACES_ENDPOINT': ''},
        ):
            app = create_app(api_docs_enabled=False)
        self.assertFalse(app.state.lifelog_tracer_provider)
        client = TestClient(app)

        valid_tp = '00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01'
        response = client.get('/health', headers={'traceparent': valid_tp})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get('traceparent'), valid_tp)

        for invalid_tp in (
            'invalid-header',
            '00-00000000000000000000000000000000-00f067aa0ba902b7-01',
            '00-4bf92f3577b34da6a3ce929d0e0e4736-0000000000000000-01',
        ):
            invalid_res = client.get('/health', headers={'traceparent': invalid_tp})
            self.assertEqual(invalid_res.status_code, 200)
            self.assertNotIn('traceparent', invalid_res.headers)

    def test_span_creation_and_traceparent_propagation(self):
        exporter = InMemorySpanExporter()
        provider = TracerProvider()
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        app = create_app(
            api_docs_enabled=False,
            tracer_provider=provider,
            set_global_provider=False,
        )
        self.assertTrue(app.state.lifelog_tracer_provider)
        client = TestClient(app)

        incoming_trace = '4bf92f3577b34da6a3ce929d0e0e4736'
        incoming_span = '00f067aa0ba902b7'
        incoming_tp = f'00-{incoming_trace}-{incoming_span}-01'

        response = client.get('/health', headers={'traceparent': incoming_tp})
        self.assertEqual(response.status_code, 200)
        spans = exporter.get_finished_spans()
        self.assertEqual(len(spans), 1)

        span = spans[0]
        span_ctx = span.get_span_context()
        self.assertIsNotNone(span_ctx)
        assert span_ctx is not None
        self.assertEqual(f'{span_ctx.trace_id:032x}', incoming_trace)
        self.assertIsNotNone(span.parent)
        assert span.parent is not None
        self.assertEqual(f'{span.parent.span_id:016x}', incoming_span)

        response_tp = response.headers.get('traceparent')
        self.assertTrue(is_valid_traceparent(response_tp))
        assert response_tp is not None
        parts = response_tp.split('-')
        self.assertEqual(parts[1], incoming_trace)
        self.assertEqual(parts[2], f'{span_ctx.span_id:016x}')

        # Requests without an incoming traceparent still generate a valid trace and span.
        exporter.clear()
        fresh = client.get('/health')
        self.assertEqual(fresh.status_code, 200)
        fresh_spans = exporter.get_finished_spans()
        self.assertEqual(len(fresh_spans), 1)
        fresh_tp = fresh.headers.get('traceparent')
        self.assertTrue(is_valid_traceparent(fresh_tp))
        fresh_ctx = fresh_spans[0].get_span_context()
        assert fresh_ctx is not None and fresh_tp is not None
        self.assertEqual(fresh_tp.split('-')[1], f'{fresh_ctx.trace_id:032x}')

    def test_spans_exclude_sensitive_headers_and_health_payload(self):
        exporter = InMemorySpanExporter()
        provider = TracerProvider()
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        app = create_app(
            api_docs_enabled=False,
            tracer_provider=provider,
            set_global_provider=False,
        )
        client = TestClient(app)

        from test_app import HEADERS, payload

        headers = {**HEADERS, 'X-Platform': 'ios', 'X-Timezone': 'Asia/Seoul'}
        body = payload()
        body['records'][0]['id'] = 'synthetic-private-record'
        with patch('lifelog.application.use_cases.LifelogService.replace_snapshot', return_value=True):
            response = client.put('/snapshot', headers=headers, json=body)
        self.assertEqual(response.status_code, 201)

        spans = exporter.get_finished_spans()
        self.assertEqual(len(spans), 1)
        serialized = spans[0].to_json().lower()
        self.assertNotIn(HEADERS['Authorization'].split()[1].lower(), serialized)
        self.assertNotIn('synthetic-private-record', serialized)
        self.assertNotIn('authorization', serialized)
        for forbidden_key in ('fatigue', 'stress', 'records', 'sleep_minutes', 'heart_mean', 'token'):
            self.assertNotIn(forbidden_key, serialized)

    def test_span_excludes_raw_request_and_exception(self):
        exporter = InMemorySpanExporter()
        provider = TracerProvider()
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        app = create_app(tracer_provider=provider, set_global_provider=False)

        @app.get('/example/{item}')
        def example():
            raise ValueError('private-exception')

        client = TestClient(app, raise_server_exceptions=False)
        response = client.get('/example/private-path?q=private-query', headers={
            'User-Agent': 'private-agent', 'tracestate': 'vendor=private-state',
            'traceparent': '00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01',
        })
        self.assertEqual(response.status_code, 500)
        span, = exporter.get_finished_spans()
        self.assertNotIn('private-', span.to_json())
        self.assertFalse(span.status.is_ok)

    def test_endpoint_enables_otlp_exporter(self):
        with (
            patch.dict(os.environ, {'OTEL_EXPORTER_OTLP_ENDPOINT': 'http://127.0.0.1:4318'}),
            patch('lifelog.infrastructure.telemetry.OTLPSpanExporter') as exporter_cls,
            patch('lifelog.infrastructure.telemetry.BatchSpanProcessor') as processor_cls,
        ):
            exporter_cls.return_value = MagicMock()
            processor_cls.return_value = MagicMock()
            app = create_app(api_docs_enabled=False, set_global_provider=False)
            self.assertTrue(app.state.lifelog_tracer_provider)
            exporter_cls.assert_called_once_with()
            processor_cls.assert_called_once_with(exporter_cls.return_value)

            # Calling configure_telemetry directly with empty endpoint stays no-op.
            noop_app = create_app(api_docs_enabled=False, otlp_endpoint='')
            self.assertIsNone(configure_telemetry(noop_app, endpoint='', set_global_provider=False))


    def test_metrics_disabled_when_flag_unset_or_false(self):
        with (
            patch.dict(
                os.environ,
                {
                    'OTEL_EXPORTER_OTLP_ENDPOINT': 'http://127.0.0.1:5080/api/default',
                    'OTEL_METRICS_EXPORT_ENABLED': '',
                },
            ),
            patch('lifelog.infrastructure.telemetry.OTLPSpanExporter'),
            patch('lifelog.infrastructure.telemetry.BatchSpanProcessor'),
            patch('lifelog.infrastructure.telemetry.OTLPMetricExporter') as metric_exporter_cls,
        ):
            app = create_app(api_docs_enabled=False, set_global_provider=False)
            self.assertIsNone(app.state.lifelog_meter_provider)
            metric_exporter_cls.assert_not_called()

        with (
            patch.dict(
                os.environ,
                {
                    'OTEL_EXPORTER_OTLP_ENDPOINT': 'http://127.0.0.1:5080/api/default',
                    'OTEL_METRICS_EXPORT_ENABLED': 'false',
                },
            ),
            patch('lifelog.infrastructure.telemetry.OTLPSpanExporter'),
            patch('lifelog.infrastructure.telemetry.BatchSpanProcessor'),
            patch('lifelog.infrastructure.telemetry.OTLPMetricExporter') as metric_exporter_cls,
        ):
            app = create_app(api_docs_enabled=False, set_global_provider=False)
            self.assertIsNone(app.state.lifelog_meter_provider)
            metric_exporter_cls.assert_not_called()

    def test_metrics_enabled_creates_otlp_exporter_from_env(self):
        with (
            patch.dict(
                os.environ,
                {
                    'OTEL_EXPORTER_OTLP_ENDPOINT': 'http://127.0.0.1:5080/api/default',
                    'OTEL_METRICS_EXPORT_ENABLED': 'true',
                },
            ),
            patch('lifelog.infrastructure.telemetry.OTLPSpanExporter'),
            patch('lifelog.infrastructure.telemetry.BatchSpanProcessor'),
            patch('lifelog.infrastructure.telemetry.OTLPMetricExporter') as metric_exporter_cls,
            patch(
                'lifelog.infrastructure.telemetry.PeriodicExportingMetricReader'
            ) as metric_reader_cls,
        ):
            metric_exporter_cls.return_value = MagicMock()
            app = create_app(api_docs_enabled=False, set_global_provider=False)
            self.assertIsNotNone(app.state.lifelog_meter_provider)
            metric_exporter_cls.assert_called_once_with()
            metric_reader_cls.assert_called_once_with(metric_exporter_cls.return_value)

    def test_metrics_record_only_pii_free_route_attributes(self):
        reader = InMemoryMetricReader()
        meter_provider = MeterProvider(metric_readers=[reader])
        app = create_app(
            api_docs_enabled=False,
            meter_provider=meter_provider,
            set_global_provider=False,
        )
        client = TestClient(app)

        from test_app import HEADERS, payload

        headers = {**HEADERS, 'X-Platform': 'ios', 'X-Timezone': 'Asia/Seoul'}
        body = payload()
        body['records'][0]['id'] = 'synthetic-private-record'
        with patch('lifelog.application.use_cases.LifelogService.replace_snapshot', return_value=True):
            response = client.put('/snapshot?q=private-query', headers=headers, json=body)
        self.assertEqual(response.status_code, 201)

        data = reader.get_metrics_data()
        assert data is not None
        metrics = [
            metric
            for resource_metrics in data.resource_metrics
            for scope_metrics in resource_metrics.scope_metrics
            for metric in scope_metrics.metrics
            if metric.name == 'http.server.request.duration'
        ]
        self.assertEqual(len(metrics), 1)
        data_point = metrics[0].data.data_points[0]
        assert data_point.attributes is not None
        self.assertEqual(
            dict(data_point.attributes),
            {
                'http.request.method': 'PUT',
                'http.route': '/snapshot',
                'http.response.status_code': 201,
            },
        )
        serialized = str(metrics[0]).lower()
        self.assertNotIn(HEADERS['Authorization'].split()[1].lower(), serialized)
        self.assertNotIn('private-query', serialized)
        self.assertNotIn('synthetic-private-record', serialized)
        for forbidden_key in ('fatigue', 'stress', 'records', 'sleep_minutes', 'heart_mean', 'token'):
            self.assertNotIn(forbidden_key, serialized)


if __name__ == '__main__':
    unittest.main()
