import os
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.trace import TracerProvider
from scalar_fastapi import AgentScalarConfig, add_scalar_reference

from .application.use_cases import LifelogService
from .domain.ports import TokenAuthenticator, UnitOfWorkFactory
from .infrastructure.auth import EnvFileTokenAuthenticator
from .infrastructure.postgres import initialize, postgres_uow_factory
from .infrastructure.telemetry import configure_telemetry
from .presentation.http import register_http


def create_app(
    *,
    api_docs_enabled: bool | None = None,
    otlp_endpoint: str | None = None,
    tracer_provider: TracerProvider | None = None,
    meter_provider: MeterProvider | None = None,
    set_global_provider: bool = True,
    uow_factory: UnitOfWorkFactory | None = None,
    authenticator: TokenAuthenticator | None = None,
    clock: Callable[[], datetime] | None = None,
) -> FastAPI:
    docs_enabled = (
        os.environ.get('LIFELOG_API_DOCS') == '1' if api_docs_enabled is None else api_docs_enabled
    )
    resolved_uow = postgres_uow_factory if uow_factory is None else uow_factory
    resolved_auth = EnvFileTokenAuthenticator() if authenticator is None else authenticator
    use_postgres = uow_factory is None
    service = LifelogService(resolved_uow, clock=clock)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        resolved_auth.validate_configuration()
        if use_postgres:
            initialize()
        yield

    application = FastAPI(
        title='Lifelog',
        docs_url=None,
        redoc_url=None,
        openapi_url='/openapi.json' if docs_enabled else None,
        lifespan=lifespan,
    )
    if docs_enabled:
        add_scalar_reference(
            application,
            route='/docs',
            telemetry=False,
            agent=AgentScalarConfig(disabled=True),
            scalar_js_url='https://cdn.jsdelivr.net/npm/@scalar/api-reference@1.89.0',
        )

    register_http(application, service=service, authenticator=resolved_auth)
    configure_telemetry(
        application,
        endpoint=otlp_endpoint,
        tracer_provider=tracer_provider,
        meter_provider=meter_provider,
        set_global_provider=set_global_provider,
    )
    return application


api_docs_enabled = os.environ.get('LIFELOG_API_DOCS') == '1'
app = create_app(api_docs_enabled=api_docs_enabled)
