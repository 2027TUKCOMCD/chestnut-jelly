from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.responses import JSONResponse

from ..application.use_cases import LifelogService
from ..domain.errors import AuthenticationError, AuthenticationUnavailable, Conflict, InvalidPeriod
from ..domain.models import Report, ReportInput, Snapshot, Summary, WeeklyReport
from ..domain.ports import TokenAuthenticator

UNAUTHORIZED = {
    'description': 'Missing or invalid Bearer token',
    'headers': {'WWW-Authenticate': {'schema': {'type': 'string', 'example': 'Bearer'}}},
}
Platform = Annotated[Literal['ios', 'android'] | None, Header(alias='X-Platform')]


def prevent_caching(response: Response) -> None:
    response.headers['Cache-Control'] = 'no-store'


def register_http(
    application: FastAPI,
    *,
    service: LifelogService,
    authenticator: TokenAuthenticator,
) -> None:
    def authorize(
        bearer: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
    ) -> str:
        if bearer:
            try:
                return authenticator.authenticate(bearer.credentials)
            except AuthenticationUnavailable:
                raise HTTPException(503, 'Authentication unavailable') from None
            except AuthenticationError:
                pass
        raise HTTPException(401, 'Invalid token', headers={'WWW-Authenticate': 'Bearer'})

    Owner = Annotated[str, Depends(authorize)]

    @application.middleware('http')
    async def limit_body(request: Request, call_next):
        if request.method in ('POST', 'PUT'):
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 10 * 1024 * 1024:
                    return JSONResponse({'detail': 'Body exceeds 10 MB'}, status_code=413)
            request._body = bytes(body)
        return await call_next(request)

    @application.get('/health')
    def health():
        return {'status': 'ok'}

    @application.delete('/data', responses={
        401: UNAUTHORIZED,
        503: {'description': 'Authentication unavailable'},
    })
    def delete_data(owner: Owner):
        service.delete_owner_data(owner)
        return {'deleted': True}

    sync_router = APIRouter()

    @sync_router.put('/snapshot', responses={
        201: {'description': 'Snapshot created', 'model': dict[str, int]},
        401: UNAUTHORIZED,
        409: {'description': 'A newer snapshot has already been saved'},
        413: {'description': 'Body exceeds 10 MB'},
    })
    def upload(snapshot: Snapshot, owner: Owner, response: Response, x_platform: Platform = None) -> dict[str, int]:
        if service.replace_snapshot(owner, x_platform, snapshot):
            response.status_code = 201
        return {'received': len(snapshot.records)}

    reports_router = APIRouter(responses={
        401: UNAUTHORIZED,
        409: {'description': 'Submission ID already used with different values'},
        413: {'description': 'Body exceeds 10 MB'},
    })

    @reports_router.put('/reports/{day}', responses={
        201: {'description': 'Daily report created', 'model': dict[str, bool]},
    })
    def put_daily_report(
        day: date,
        body: ReportInput,
        owner: Owner,
        response: Response,
        x_timezone: str | None = Header(default=None),
    ) -> dict[str, bool]:
        try:
            created = service.save_report(owner, Report(day=day, **body.model_dump()), zone=x_timezone)
        except InvalidPeriod as error:
            raise HTTPException(422, str(error)) from None
        if created:
            response.status_code = 201
        return {'saved': True}

    summary_router = APIRouter(
        dependencies=[Depends(prevent_caching)],
        responses={
            200: {'headers': {'Cache-Control': {'schema': {'type': 'string', 'example': 'no-store'}}}},
            401: UNAUTHORIZED,
        },
    )

    @summary_router.get('/summary')
    def summary(owner: Owner, x_platform: Platform = None) -> Summary:
        return service.get_daily_summary(owner, x_platform)

    @summary_router.get('/weekly-report')
    def weekly_report(
        owner: Owner,
        x_platform: Platform = None,
        end_day: date | None = None,
        x_timezone: str = Header(default='UTC'),
    ) -> WeeklyReport:
        try:
            return service.get_weekly_report(owner, x_platform, end_day, x_timezone)
        except InvalidPeriod as error:
            raise HTTPException(422, str(error)) from None

    for router in (sync_router, reports_router, summary_router):
        application.include_router(router, responses={503: {'description': 'Authentication unavailable'}})

    @application.exception_handler(Conflict)
    async def conflict(_request: Request, error: Conflict):
        return JSONResponse({'detail': str(error)}, status_code=409)
