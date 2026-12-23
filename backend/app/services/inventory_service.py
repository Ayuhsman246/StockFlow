from decimal import Decimal

from sqlalchemy import update
from sqlalchemy.orm import Session

from backend.app.models import InventoryTransaction, Product
from backend.app.schemas.inventory_transaction import TransactionCreate, TransactionType
from backend.app.services.unit_of_work import write_transaction


class InventoryConflict(ValueError):
    """The product is unavailable or the requested stock change is invalid."""


def record_purchase(session: Session, data: TransactionCreate) -> InventoryTransaction:
    """Receive stock and record its purchase in the same transaction."""
    return _record_movement(session, data, "PURCHASE")


def record_sale(session: Session, data: TransactionCreate) -> InventoryTransaction:
    """Deduct available stock and record its sale in the same transaction."""
    return _record_movement(session, data, "SALE")


def record_transaction(session: Session, data: TransactionCreate) -> InventoryTransaction:
    """Dispatch a validated movement to the appropriate service."""
    if data.transaction_type == "PURCHASE":
        return record_purchase(session, data)
    return record_sale(session, data)


def _record_movement(session: Session, data: TransactionCreate, kind: TransactionType) -> InventoryTransaction:
    if data.transaction_type != kind:
        raise InventoryConflict("Transaction type does not match the requested movement")
    if type(data.quantity) is not int or not 0 < data.quantity <= 2147483647:
        raise InventoryConflict("Quantity must be a positive integer")
    if kind == "SALE" and data.supplier_id is not None:
        raise InventoryConflict("A supplier may only be recorded for a purchase")

    with write_transaction(session):
        statement = update(Product).where(Product.id == data.product_id, Product.archived_at.is_(None))
        if kind == "SALE":
            statement = statement.where(Product.current_stock >= data.quantity)
            new_stock = Product.current_stock - data.quantity
        else:
            statement = statement.where(Product.current_stock <= 2147483647 - data.quantity)
            new_stock = Product.current_stock + data.quantity

        result = session.execute(statement.values(current_stock=new_stock))
        if result.rowcount != 1:
            raise InventoryConflict("Product unavailable, insufficient stock, or stock limit exceeded")

        transaction = InventoryTransaction(
            product_id=data.product_id,
            user_id=data.user_id,
            supplier_id=data.supplier_id,
            transaction_type=data.transaction_type,
            quantity=data.quantity,
            unit_price=data.unit_price,
            total_amount=Decimal(data.quantity) * data.unit_price,
            notes=data.notes,
        )
        session.add(transaction)
        session.flush()
    return transaction
