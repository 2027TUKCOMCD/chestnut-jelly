import os
import re
import time

from fastapi import FastAPI, Request
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

TRACEPARENT_RE = re.compile(r'^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$')
ZERO_TRACE_ID = '0' * 32
ZERO_SPAN_ID = '0' * 16


def is_valid_traceparent(value: str | None) -> bool:
    if not value:
        return False
    match = TRACEPARENT_RE.fullmatch(value.strip())
    if match is None:
        return False
    trace_id, span_id, _ = match.groups()
    return trace_id != ZERO_TRACE_ID and span_id != ZERO_SPAN_ID


def format_traceparent(trace_id: int, span_id: int, trace_flags: int) -> str:
    return f'00-{trace_id:032x}-{span_id:016x}-{trace_flags:02x}'


def otlp_endpoint() -> str | None:
    for key in ('OTEL_EXPORTER_OTLP_TRACES_ENDPOINT', 'OTEL_EXPORTER_OTLP_ENDPOINT'):
        value = os.environ.get(key, '').strip()
        if value:
            return value
    return None


def otlp_metrics_enabled() -> bool:
    return os.environ.get('OTEL_METRICS_EXPORT_ENABLED', '').strip().lower() == 'true'


def otlp_metrics_endpoint() -> str | None:
    for key in ('OTEL_EXPORTER_OTLP_METRICS_ENDPOINT', 'OTEL_EXPORTER_OTLP_ENDPOINT'):
        value = os.environ.get(key, '').strip()
        if value:
            return value
    return None


def _derive_metrics_endpoint(endpoint: str) -> str:
    base = endpoint.strip().rstrip('/')
    for suffix in ('/v1/traces', '/v1/metrics', '/v1/logs'):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
            break
    return f'{base}/v1/metrics'


def configure_telemetry(
    app: FastAPI,
    *,
    endpoint: str | None = None,
    service_name: str | None = None,
    tracer_provider: TracerProvider | None = None,
    meter_provider: MeterProvider | None = None,
    set_global_provider: bool = True,
) -> TracerProvider | None:
    """Enable W3C traceparent propagation and opt-in OTLP tracing/metrics without PII."""
    if hasattr(app.state, 'lifelog_tracer_provider'):
        return app.state.lifelog_tracer_provider

    @app.middleware('http')
    async def propagate_traceparent(request: Request, call_next):
        incoming = request.headers.get('traceparent')
        start = time.perf_counter() if duration_histogram is not None else None
        status_code = 500
        try:
            if tracer is None:
                response = await call_next(request)
                status_code = response.status_code
                if incoming and is_valid_traceparent(incoming):
                    response.headers['traceparent'] = incoming.strip()
                return response

            # Only propagate trace IDs. Raw URLs, tracestate and exceptions can contain private data.
            context = TraceContextTextMapPropagator().extract({'traceparent': incoming or ''})
            with tracer.start_as_current_span(
                'HTTP', context=context, kind=trace.SpanKind.SERVER,
                record_exception=False, set_status_on_exception=False,
            ) as span:
                try:
                    response = await call_next(request)
                except Exception:
                    span.set_status(trace.StatusCode.ERROR)
                    raise
                status_code = response.status_code
                route = request.scope.get('route')
                if route and request.method in ('GET', 'PUT', 'DELETE'):
                    span.update_name(f'{request.method} {route.path}')
                    span.set_attribute('http.route', route.path)
                    span.set_attribute('http.request.method', request.method)
                span.set_attribute('http.response.status_code', response.status_code)
                if response.status_code >= 500:
                    span.set_status(trace.StatusCode.ERROR)
                ctx = span.get_span_context()
                response.headers['traceparent'] = format_traceparent(
                    ctx.trace_id, ctx.span_id, int(ctx.trace_flags),
                )
                return response
        finally:
            if duration_histogram is not None and start is not None:
                route = request.scope.get('route')
                if route and request.method in ('GET', 'PUT', 'DELETE'):
                    duration_histogram.record(
                        time.perf_counter() - start,
                        {
                            'http.request.method': request.method,
                            'http.route': route.path,
                            'http.response.status_code': status_code,
                        },
                    )

    tracer = None
    duration_histogram = None
    app.state.lifelog_tracer_provider = None
    app.state.lifelog_meter_provider = None
    resource = Resource.create({
        'service.name': service_name or os.environ.get('OTEL_SERVICE_NAME', 'lifelog-backend'),
    })

    configured_endpoint = endpoint.strip() if endpoint is not None else otlp_endpoint()
    provider = tracer_provider
    if provider is None and configured_endpoint:
        provider = TracerProvider(resource=resource)
        exporter = OTLPSpanExporter(endpoint=endpoint) if endpoint else OTLPSpanExporter()
        provider.add_span_processor(BatchSpanProcessor(exporter))
        if set_global_provider:
            trace.set_tracer_provider(provider)

    if provider is not None:
        tracer = provider.get_tracer(__name__)
        app.state.lifelog_tracer_provider = provider

    configured_metrics_endpoint = (
        endpoint.strip() if endpoint is not None else otlp_metrics_endpoint()
    )
    resolved_meter_provider = meter_provider
    if resolved_meter_provider is None and otlp_metrics_enabled() and configured_metrics_endpoint:
        metric_exporter = (
            OTLPMetricExporter(endpoint=_derive_metrics_endpoint(endpoint))
            if endpoint
            else OTLPMetricExporter()
        )
        reader = PeriodicExportingMetricReader(metric_exporter)
        resolved_meter_provider = MeterProvider(resource=resource, metric_readers=[reader])
        if set_global_provider:
            metrics.set_meter_provider(resolved_meter_provider)

    if resolved_meter_provider is not None:
        meter = resolved_meter_provider.get_meter(__name__)
        duration_histogram = meter.create_histogram(
            'http.server.request.duration',
            unit='s',
            description='HTTP server request duration for registered routes',
        )
        app.state.lifelog_meter_provider = resolved_meter_provider

    return provider
