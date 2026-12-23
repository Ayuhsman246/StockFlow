from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from backend.app.schemas.api import DashboardSummary, Page, TransactionReport

ReportName = Literal["inventory", "low-stock", "purchases", "sales", "valuation"]


class InventoryRow(BaseModel):
    product_id: int
    sku: str
    product_name: str
    category_id: int
    category_name: str
    current_stock: int
    reorder_level: int
    cost_price: Decimal
    selling_price: Decimal
    cost_value: Decimal
    retail_value: Decimal


class MovementRow(BaseModel):
    id: int
    product_id: int
    sku: str
    product_name: str
    category_id: int
    category_name: str
    user_id: int
    transaction_type: Literal["PURCHASE", "SALE"]
    quantity: int
    unit_price: Decimal
    total_amount: Decimal
    created_at: datetime


class ValuationPage(Page[InventoryRow]):
    total_cost: Decimal
    total_retail: Decimal


class DashboardDetail(DashboardSummary, TransactionReport):
    total_products: int
    total_purchases: Decimal
    total_sales: Decimal
    recent_transactions: list[MovementRow]
    low_stock_items: list[InventoryRow]


class ActivityPoint(BaseModel):
    day: date
    purchase_amount: Decimal
    sales_amount: Decimal
