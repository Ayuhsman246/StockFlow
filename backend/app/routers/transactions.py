from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from backend.app.dependencies import DatabaseSession
from backend.app.models import InventoryTransaction, Product, Supplier
from backend.app.routers.common import Pagination, RecordId
from backend.app.schemas.api import Page, TransactionRequest
from backend.app.schemas.inventory_transaction import TransactionCreate, TransactionRead, TransactionType
from backend.app.security import CurrentUser
from backend.app.services.catalog_service import get_record, paginate
from backend.app.services.inventory_service import record_transaction

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("", response_model=Page[TransactionRead])
def transactions(session: DatabaseSession, user: CurrentUser, paging: Pagination,
                 product_id: Annotated[int | None, Query(gt=0)] = None,
                 transaction_type: TransactionType | None = None):
    statement = select(InventoryTransaction)
    if product_id is not None:
        statement = statement.where(InventoryTransaction.product_id == product_id)
    if transaction_type is not None:
        statement = statement.where(InventoryTransaction.transaction_type == transaction_type)
    return paginate(session, statement.order_by(InventoryTransaction.id.desc()), *paging)


@router.get("/{transaction_id}", response_model=TransactionRead)
def transaction(transaction_id: RecordId, session: DatabaseSession, user: CurrentUser):
    return get_record(session, InventoryTransaction, transaction_id)


@router.post("", response_model=TransactionRead, status_code=201)
def create_transaction(data: TransactionRequest, session: DatabaseSession, user: CurrentUser):
    get_record(session, Product, data.product_id)
    if data.supplier_id is not None:
        get_record(session, Supplier, data.supplier_id)
    return record_transaction(session, TransactionCreate(**data.model_dump(), user_id=user.id))
