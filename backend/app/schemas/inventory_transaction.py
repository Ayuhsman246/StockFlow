from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from backend.app.schemas.catalog import Money, ReadModel

TransactionType = Literal["PURCHASE", "SALE"]
Quantity = Annotated[int, Field(strict=True, gt=0, le=2147483647)]


class TransactionCreate(BaseModel):
    product_id: int = Field(gt=0)
    user_id: int = Field(gt=0)
    supplier_id: int | None = Field(default=None, gt=0)
    transaction_type: TransactionType
    quantity: Quantity
    unit_price: Money
    notes: str | None = None

    @model_validator(mode="after")
    def validate_supplier(self) -> "TransactionCreate":
        if self.supplier_id is not None and self.transaction_type != "PURCHASE":
            raise ValueError("A supplier may only be recorded for a purchase")
        return self


class TransactionRead(ReadModel):
    id: int
    product_id: int
    user_id: int
    supplier_id: int | None
    transaction_type: TransactionType
    quantity: int
    unit_price: Decimal
    total_amount: Decimal
    notes: str | None
    created_at: datetime
