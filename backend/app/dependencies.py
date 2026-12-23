from collections.abc import Generator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from backend.app.database import SessionLocal
from backend.app.config import require_database_password
from backend.app.services.errors import ServiceError


def get_db() -> Generator[Session, None, None]:
    try:
        require_database_password()
    except RuntimeError as exc:
        raise ServiceError(503, str(exc)) from exc
    with SessionLocal() as session:
        yield session


DatabaseSession = Annotated[Session, Depends(get_db)]
