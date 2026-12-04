import logging
import os
import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from pymongo.errors import DuplicateKeyError, PyMongoError

from core.config import CORS_ALLOW_HEADERS, CORS_ALLOW_METHODS, settings
from routes.auth import router as auth_router
from routes.analytics import router as analytics_router
from routes.inspections import router as inspections_router
from routes.inventory import router as inventory_router
from routes.notifications import router as notifications_router
from routes.reports import router as reports_router
from routes.users import router as users_router
from routes.warehouse import router as warehouse_router
from routes.health import router as health_router
from routes.workflow import router as workflow_router
from services.model_manager import model_manager

app = FastAPI(title='FreshGuard AI API', version='1.0.0')
logger = logging.getLogger(__name__)
_MONGODB_URI_RE = re.compile(r"mongodb(?:\+srv)?://[^\s'\"<>]+", re.IGNORECASE)
_SENSITIVE_VALUE_RE = re.compile(
    r"""(?ix)
    (["']?(?:password|passwd|pwd|username|token|secret|jwt[_-]?secret|
    api[_-]?key|gemini[_-]?api[_-]?key|mongodb[_-]?uri|authorization|
    credential)["']?\s*[:=]\s*)
    (?:Bearer\s+)?(?:"[^"]*"|'[^']*'|[^\s,;&}]+)
    """
)


def _redact_mongodb_log_text(value: str) -> str:
    value = _MONGODB_URI_RE.sub('<redacted MongoDB URI>', value)
    value = _SENSITIVE_VALUE_RE.sub(r'\1<redacted>', value)
    return value[:1500]


def _safe_mongodb_error_details(exc: PyMongoError) -> dict[str, object] | None:
    details = getattr(exc, 'details', None)
    if not isinstance(details, dict):
        return None

    safe_details: dict[str, object] = {}
    for key in ('code', 'codeName', 'errmsg', 'errorLabels'):
        value = details.get(key)
        if isinstance(value, str):
            safe_details[key] = _redact_mongodb_log_text(value)
        elif isinstance(value, (int, float, bool)):
            safe_details[key] = value
        elif key == 'errorLabels' and isinstance(value, (list, tuple)):
            safe_details[key] = [
                _redact_mongodb_log_text(label)
                for label in value
                if isinstance(label, str)
            ]
    return safe_details or None


app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=list(CORS_ALLOW_METHODS),
    allow_headers=list(CORS_ALLOW_HEADERS),
)
app.include_router(auth_router)
app.include_router(inspections_router)
app.include_router(analytics_router)
app.include_router(inventory_router)
app.include_router(notifications_router)
app.include_router(reports_router)
app.include_router(users_router)
app.include_router(warehouse_router)
app.include_router(health_router)
app.include_router(workflow_router)


@app.exception_handler(DuplicateKeyError)
async def handle_duplicate_record(request: Request, exc: DuplicateKeyError) -> JSONResponse:
    logger.info('MongoDB rejected a duplicate unique value')
    return JSONResponse(
        status_code=409,
        content={'detail': 'A record with one of those unique values already exists.'},
    )


@app.exception_handler(PyMongoError)
async def handle_database_unavailable(request: Request, exc: PyMongoError) -> JSONResponse:
    error_code = getattr(exc, 'code', None)
    code = error_code if isinstance(error_code, int) else None
    logger.error(
        'MongoDB operation failed: exception_class=%s code=%s message=%s details=%s',
        type(exc).__name__,
        code,
        _redact_mongodb_log_text(str(exc)),
        _safe_mongodb_error_details(exc),
    )
    return JSONResponse(
        status_code=503,
        content={'detail': 'Database unavailable. Check the backend MONGODB_URI and MongoDB service.'},
    )


@app.on_event('startup')
def load_models() -> None:
    model_manager.load()


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=int(os.environ.get('PORT', '8000')))
