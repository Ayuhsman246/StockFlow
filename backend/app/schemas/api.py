from decimal import Decimal
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from backend.app.schemas.catalog import EmailText, Money
from backend.app.schemas.inventory_transaction import Quantity, TransactionType

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int


class DeleteResult(BaseModel):
    action: str


class LoginRequest(BaseModel):
    email: EmailText
    password: SecretStr = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TransactionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: int = Field(gt=0)
    supplier_id: int | None = Field(default=None, gt=0)
    transaction_type: TransactionType
    quantity: Quantity
    unit_price: Money
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def validate_supplier(self) -> "TransactionRequest":
        if self.supplier_id is not None and self.transaction_type != "PURCHASE":
            raise ValueError("A supplier may only be recorded for a purchase")
        return self


class DashboardSummary(BaseModel):
    active_products: int
    total_units: int
    low_stock_products: int
    inventory_cost: Decimal


class TransactionReport(BaseModel):
    purchases: int
    sales: int
    purchase_amount: Decimal
    sales_amount: Decimal
