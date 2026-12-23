from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from backend.app.dependencies import DatabaseSession
from backend.app.models import Supplier
from backend.app.routers.common import Pagination, RecordId
from backend.app.schemas.api import Page
from backend.app.schemas.catalog import SupplierCreate, SupplierRead
from backend.app.security import get_current_user, require_admin
from backend.app.services.catalog_service import delete_catalog, get_record, list_catalog, save_catalog

router = APIRouter(prefix="/suppliers", tags=["Suppliers"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=Page[SupplierRead])
def suppliers(session: DatabaseSession, paging: Pagination,
              search: Annotated[str | None, Query(max_length=150)] = None):
    return list_catalog(session, Supplier, *paging, search)


@router.get("/{supplier_id}", response_model=SupplierRead)
def supplier(supplier_id: RecordId, session: DatabaseSession):
    return get_record(session, Supplier, supplier_id)


@router.post("", response_model=SupplierRead, status_code=201, dependencies=[Depends(require_admin)])
def create_supplier(data: SupplierCreate, session: DatabaseSession):
    return save_catalog(session, Supplier, data)


@router.put("/{supplier_id}", response_model=SupplierRead, dependencies=[Depends(require_admin)])
def update_supplier(supplier_id: RecordId, data: SupplierCreate, session: DatabaseSession):
    return save_catalog(session, Supplier, data, supplier_id)


@router.delete("/{supplier_id}", status_code=204, dependencies=[Depends(require_admin)])
def remove_supplier(supplier_id: RecordId, session: DatabaseSession):
    delete_catalog(session, Supplier, supplier_id)
    return Response(status_code=204)
