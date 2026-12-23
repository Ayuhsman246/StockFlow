from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.app.dependencies import DatabaseSession
from backend.app.models import Product
from backend.app.routers.common import Pagination, RecordId
from backend.app.schemas.api import DeleteResult, Page
from backend.app.schemas.catalog import ProductCreate, ProductRead
from backend.app.security import get_current_user, require_admin
from backend.app.services.catalog_service import delete_product, get_record, list_products, save_product

router = APIRouter(prefix="/products", tags=["Products"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=Page[ProductRead])
def products(session: DatabaseSession, paging: Pagination,
             search: Annotated[str | None, Query(max_length=150)] = None,
             category_id: Annotated[int | None, Query(gt=0)] = None,
             supplier_id: Annotated[int | None, Query(gt=0)] = None,
             low_stock: bool = False, include_archived: bool = False):
    return list_products(session, *paging, search, category_id, supplier_id, low_stock, include_archived)


@router.get("/{product_id}", response_model=ProductRead)
def product(product_id: RecordId, session: DatabaseSession):
    return get_record(session, Product, product_id)


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_product(data: ProductCreate, session: DatabaseSession):
    return save_product(session, data)


@router.put("/{product_id}", response_model=ProductRead, dependencies=[Depends(require_admin)])
def update_product(product_id: RecordId, data: ProductCreate, session: DatabaseSession):
    return save_product(session, data, product_id)


@router.delete("/{product_id}", response_model=DeleteResult, dependencies=[Depends(require_admin)])
def remove_product(product_id: RecordId, session: DatabaseSession):
    return DeleteResult(action=delete_product(session, product_id))
