from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2, allow_inf_nan=False)]
EmailText = Annotated[str, Field(min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CategoryCreate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class CategoryRead(ReadModel, CategoryCreate):
    id: int


class SupplierCreate(BaseModel):
    name: Name
    email: EmailText | None = None


class SupplierRead(ReadModel, SupplierCreate):
    id: int


class ProductCreate(BaseModel):
    sku: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    name: Name
    description: str | None = Field(default=None, max_length=5000)
    category_id: int = Field(gt=0)
    supplier_id: int | None = Field(default=None, gt=0)
    cost_price: Money
    selling_price: Money
    reorder_level: int = Field(default=0, ge=0, le=2147483647)


class ProductRead(ReadModel, ProductCreate):
    id: int
    current_stock: int
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime
