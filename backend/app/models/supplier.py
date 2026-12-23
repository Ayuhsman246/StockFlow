from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base

if TYPE_CHECKING:
    from backend.app.models.product import Product
    from backend.app.models.inventory_transaction import InventoryTransaction


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = {"mysql_engine": "InnoDB"}

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str | None] = mapped_column(String(254))
    products: Mapped[list[Product]] = relationship(back_populates="supplier", passive_deletes="all")
    transactions: Mapped[list[InventoryTransaction]] = relationship(
        back_populates="supplier", passive_deletes="all"
    )
