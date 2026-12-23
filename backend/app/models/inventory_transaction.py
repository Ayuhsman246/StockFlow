from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base
from backend.app.models.common import utc_now

if TYPE_CHECKING:
    from backend.app.models.product import Product
    from backend.app.models.user import User
    from backend.app.models.supplier import Supplier


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"
    __table_args__ = (
        CheckConstraint("transaction_type IN ('PURCHASE', 'SALE')", name="ck_transactions_type"),
        CheckConstraint("quantity > 0", name="ck_transactions_quantity"),
        CheckConstraint("unit_price >= 0", name="ck_transactions_price"),
        CheckConstraint("total_amount = quantity * unit_price", name="ck_transactions_total"),
        Index("ix_transactions_created_at", "created_at"),
        Index("ix_transactions_type_created_at", "transaction_type", "created_at"),
        {"mysql_engine": "InnoDB"},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id", ondelete="RESTRICT"), index=True)
    transaction_type: Mapped[str] = mapped_column(String(8))
    quantity: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(22, 2))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    product: Mapped[Product] = relationship(back_populates="transactions")
    user: Mapped[User] = relationship(back_populates="transactions")
    supplier: Mapped[Supplier | None] = relationship(back_populates="transactions")


@event.listens_for(InventoryTransaction, "before_update")
@event.listens_for(InventoryTransaction, "before_delete")
def protect_history(mapper, connection, target) -> None:
    raise ValueError("Inventory transaction history cannot be modified or deleted")
