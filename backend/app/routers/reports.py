from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from backend.app.dependencies import DatabaseSession
from backend.app.routers.common import Pagination
from backend.app.schemas.api import Page, TransactionReport
from backend.app.schemas.reports import ActivityPoint, InventoryRow, MovementRow, ReportName, ValuationPage
from backend.app.security import AdminUser
from backend.app.services import report_service

router = APIRouter(prefix="/reports", tags=["Reports"])
CategoryFilter = Annotated[int | None, Query(gt=0)]


@router.get("/transactions", response_model=TransactionReport)
def transaction_totals(session: DatabaseSession, user: AdminUser, start: datetime | None = None,
                       end: datetime | None = None, category_id: CategoryFilter = None):
    return report_service.transaction_report(session, report_service.utc_naive(start),
                                             report_service.utc_naive(end), category_id)


@router.get("/activity", response_model=list[ActivityPoint])
def activity(session: DatabaseSession, user: AdminUser, start: datetime | None = None,
             end: datetime | None = None, category_id: CategoryFilter = None):
    return report_service.activity_report(session, report_service.utc_naive(start),
                                         report_service.utc_naive(end), category_id)


@router.get("/{name}/export", response_class=StreamingResponse,
            responses={200: {"content": {"text/csv": {}}}})
def export(name: ReportName, session: DatabaseSession, user: AdminUser, start: datetime | None = None,
           end: datetime | None = None, category_id: CategoryFilter = None):
    statement = report_service.report_statement(name, report_service.utc_naive(start),
                                               report_service.utc_naive(end), category_id)
    return StreamingResponse(report_service.csv_rows(session, statement), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="stockflow-{name}.csv"'})


def report_filters(start: datetime | None = None, end: datetime | None = None,
                   category_id: CategoryFilter = None):
    return report_service.utc_naive(start), report_service.utc_naive(end), category_id


ReportFilters = Annotated[tuple[datetime | None, datetime | None, int | None], Depends(report_filters)]


def get_page(session, name, filters, paging):
    return report_service.report_page(session, name, *filters, *paging)


@router.get("/inventory", response_model=Page[InventoryRow])
def inventory(session: DatabaseSession, user: AdminUser, filters: ReportFilters, paging: Pagination):
    return get_page(session, "inventory", filters, paging)


@router.get("/low-stock", response_model=Page[InventoryRow])
def low_stock(session: DatabaseSession, user: AdminUser, filters: ReportFilters, paging: Pagination):
    return get_page(session, "low-stock", filters, paging)


@router.get("/valuation", response_model=ValuationPage)
def valuation(session: DatabaseSession, user: AdminUser, filters: ReportFilters, paging: Pagination):
    return get_page(session, "valuation", filters, paging)


@router.get("/purchases", response_model=Page[MovementRow])
def purchases(session: DatabaseSession, user: AdminUser, filters: ReportFilters, paging: Pagination):
    return get_page(session, "purchases", filters, paging)


@router.get("/sales", response_model=Page[MovementRow])
def sales(session: DatabaseSession, user: AdminUser, filters: ReportFilters, paging: Pagination):
    return get_page(session, "sales", filters, paging)
