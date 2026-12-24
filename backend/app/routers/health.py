from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.config import get_settings
from backend.app.dependencies import DatabaseSession
from backend.app.schemas.health import HealthResponse
from backend.app.services.errors import ServiceError

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", application=get_settings().app_name)


@router.get("/ready", response_model=HealthResponse)
def ready(session: DatabaseSession) -> HealthResponse:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise ServiceError(503, "Database temporarily unavailable") from exc
    return HealthResponse(status="ok", application=get_settings().app_name)
