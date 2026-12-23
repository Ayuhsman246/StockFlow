import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import StringIO

from sqlalchemy import Date, case, func, select, type_coerce
from sqlalchemy.orm import Session

from backend.app.models import Category, InventoryTransaction, Product
from backend.app.schemas.reports import ReportName
from backend.app.services.errors import ServiceError


def utc_naive(value: datetime | None) -> datetime | None:
    if value is None or value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def validate_range(start: datetime | None, end: datetime | None) -> None:
    if start and end and start > end:
        raise ServiceError(422, "start must be before or equal to end")


def inventory_statement(category_id: int | None = None, low_stock: bool = False):
    statement = select(
        Product.id.label("product_id"), Product.sku, Product.name.label("product_name"),
        Product.category_id, Category.name.label("category_name"), Product.current_stock,
        Product.reorder_level, Product.cost_price, Product.selling_price,
        (Product.current_stock * Product.cost_price).label("cost_value"),
        (Product.current_stock * Product.selling_price).label("retail_value"),
    ).select_from(Product).join(Category, Product.category_id == Category.id).where(Product.archived_at.is_(None))
    if category_id is not None:
        statement = statement.where(Product.category_id == category_id)
    if low_stock:
        statement = statement.where(Product.current_stock <= Product.reorder_level)
    return statement


def movement_statement(start: datetime | None, end: datetime | None,
                       category_id: int | None = None, kind: str | None = None):
    validate_range(start, end)
    statement = select(
        InventoryTransaction.id, InventoryTransaction.product_id, Product.sku,
        Product.name.label("product_name"), Product.category_id, Category.name.label("category_name"),
        InventoryTransaction.user_id, InventoryTransaction.transaction_type,
        InventoryTransaction.quantity, InventoryTransaction.unit_price,
        InventoryTransaction.total_amount, InventoryTransaction.created_at,
    ).select_from(InventoryTransaction).join(Product, InventoryTransaction.product_id == Product.id).join(
        Category, Product.category_id == Category.id)
    if start:
        statement = statement.where(InventoryTransaction.created_at >= start)
    if end:
        statement = statement.where(InventoryTransaction.created_at <= end)
    if category_id is not None:
        statement = statement.where(Product.category_id == category_id)
    if kind:
        statement = statement.where(InventoryTransaction.transaction_type == kind)
    return statement


def transaction_report(session: Session, start: datetime | None, end: datetime | None,
                       category_id: int | None = None):
    validate_range(start, end)
    statement = select(InventoryTransaction.transaction_type, func.count(),
                       func.coalesce(func.sum(InventoryTransaction.total_amount), 0)).group_by(
                           InventoryTransaction.transaction_type)
    if category_id is not None:
        statement = statement.join(Product, InventoryTransaction.product_id == Product.id).where(
            Product.category_id == category_id)
    if start:
        statement = statement.where(InventoryTransaction.created_at >= start)
    if end:
        statement = statement.where(InventoryTransaction.created_at <= end)
    result = {"purchases": 0, "sales": 0, "purchase_amount": Decimal(0), "sales_amount": Decimal(0)}
    for kind, count, amount in session.execute(statement):
        if kind == "PURCHASE":
            result.update(purchases=count, purchase_amount=amount)
        else:
            result.update(sales=count, sales_amount=amount)
    return result


def valuation_totals(session: Session, category_id: int | None = None):
    statement = select(
        func.coalesce(func.sum(Product.current_stock * Product.cost_price), 0),
        func.coalesce(func.sum(Product.current_stock * Product.selling_price), 0),
    ).where(Product.archived_at.is_(None))
    if category_id is not None:
        statement = statement.where(Product.category_id == category_id)
    cost, retail = session.execute(statement).one()
    return {"total_cost": cost, "total_retail": retail}


def dashboard_summary(session: Session, start: datetime | None = None, end: datetime | None = None,
                      category_id: int | None = None):
    validate_range(start, end)
    statement = select(
        func.count(Product.id), func.coalesce(func.sum(Product.current_stock), 0),
        func.coalesce(func.sum(case((Product.current_stock <= Product.reorder_level, 1), else_=0)), 0),
        func.coalesce(func.sum(Product.current_stock * Product.cost_price), 0),
    ).where(Product.archived_at.is_(None))
    if category_id is not None:
        statement = statement.where(Product.category_id == category_id)
    count, units, low_count, cost = session.execute(statement).one()
    movements = transaction_report(session, start, end, category_id)
    recent = session.execute(movement_statement(start, end, category_id)
                             .order_by(InventoryTransaction.id.desc()).limit(5)).mappings().all()
    low = session.execute(inventory_statement(category_id, True)
                          .order_by(Product.current_stock, Product.id).limit(5)).mappings().all()
    return {
        "active_products": count, "total_products": count, "total_units": units,
        "low_stock_products": low_count, "inventory_cost": cost,
        **movements, "total_purchases": movements["purchase_amount"], "total_sales": movements["sales_amount"],
        "recent_transactions": recent, "low_stock_items": low,
    }


def report_statement(name: ReportName, start: datetime | None, end: datetime | None,
                     category_id: int | None):
    validate_range(start, end)
    if name in ("inventory", "low-stock", "valuation"):
        if start or end:
            raise ServiceError(422, "Date filters apply only to purchase and sales history")
        return inventory_statement(category_id, name == "low-stock").order_by(Product.id)
    kind = "PURCHASE" if name == "purchases" else "SALE"
    return movement_statement(start, end, category_id, kind).order_by(InventoryTransaction.id.desc())


def report_page(session: Session, name: ReportName, start: datetime | None, end: datetime | None,
                category_id: int | None, page: int, size: int):
    statement = report_statement(name, start, end, category_id)
    total = session.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    items = session.execute(statement.offset((page - 1) * size).limit(size)).mappings().all()
    result = {"items": items, "total": total, "page": page, "size": size}
    if name == "valuation":
        result.update(valuation_totals(session, category_id))
    return result


def activity_report(session: Session, start: datetime | None, end: datetime | None,
                    category_id: int | None):
    end = end or datetime.now(timezone.utc).replace(tzinfo=None)
    start = start or end - timedelta(days=30)
    validate_range(start, end)
    if end - start > timedelta(days=366):
        raise ServiceError(422, "Activity range cannot exceed 366 days")
    day = type_coerce(func.date(InventoryTransaction.created_at), Date)
    statement = select(
        day.label("day"),
        func.coalesce(func.sum(case((InventoryTransaction.transaction_type == "PURCHASE",
                                     InventoryTransaction.total_amount), else_=0)), 0).label("purchase_amount"),
        func.coalesce(func.sum(case((InventoryTransaction.transaction_type == "SALE",
                                     InventoryTransaction.total_amount), else_=0)), 0).label("sales_amount"),
    ).where(InventoryTransaction.created_at >= start, InventoryTransaction.created_at <= end).group_by(day).order_by(day)
    if category_id is not None:
        statement = statement.join(Product, InventoryTransaction.product_id == Product.id).where(
            Product.category_id == category_id)
    return session.execute(statement).mappings().all()


def csv_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value.isoformat() if isinstance(value, datetime) else value


def csv_rows(session: Session, statement):
    buffer = StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(statement.selected_columns.keys())
    yield buffer.getvalue()
    buffer.seek(0)
    buffer.truncate(0)
    result = session.execute(statement.execution_options(yield_per=500)).mappings()
    try:
        for row in result:
            writer.writerow([csv_cell(value) for value in row.values()])
            yield buffer.getvalue()
            buffer.seek(0)
            buffer.truncate(0)
    finally:
        result.close()
        buffer.close()
