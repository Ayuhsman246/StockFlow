from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from backend.app.dependencies import DatabaseSession
from backend.app.models import Category
from backend.app.routers.common import Pagination, RecordId
from backend.app.schemas.api import Page
from backend.app.schemas.catalog import CategoryCreate, CategoryRead
from backend.app.security import get_current_user, require_admin
from backend.app.services.catalog_service import delete_catalog, get_record, list_catalog, save_catalog

router = APIRouter(prefix="/categories", tags=["Categories"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=Page[CategoryRead])
def categories(session: DatabaseSession, paging: Pagination,
               search: Annotated[str | None, Query(max_length=100)] = None):
    return list_catalog(session, Category, *paging, search)


@router.get("/{category_id}", response_model=CategoryRead)
def category(category_id: RecordId, session: DatabaseSession):
    return get_record(session, Category, category_id)


@router.post("", response_model=CategoryRead, status_code=201, dependencies=[Depends(require_admin)])
def create_category(data: CategoryCreate, session: DatabaseSession):
    return save_catalog(session, Category, data)


@router.put("/{category_id}", response_model=CategoryRead, dependencies=[Depends(require_admin)])
def update_category(category_id: RecordId, data: CategoryCreate, session: DatabaseSession):
    return save_catalog(session, Category, data, category_id)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def remove_category(category_id: RecordId, session: DatabaseSession):
    delete_catalog(session, Category, category_id)
    return Response(status_code=204)
