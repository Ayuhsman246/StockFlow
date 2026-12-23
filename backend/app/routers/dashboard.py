from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from backend.app.dependencies import DatabaseSession
from backend.app.schemas.reports import DashboardDetail
from backend.app.security import AdminUser
from backend.app.services.report_service import dashboard_summary, utc_naive

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardDetail)
def dashboard(session: DatabaseSession, user: AdminUser, start: datetime | None = None,
              end: datetime | None = None, category_id: Annotated[int | None, Query(gt=0)] = None):
    return dashboard_summary(session, utc_naive(start), utc_naive(end), category_id)
