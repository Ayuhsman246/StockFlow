from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models import Category, InventoryTransaction, Product, Supplier
from backend.app.models.common import utc_now
from backend.app.schemas.catalog import CategoryCreate, ProductCreate, SupplierCreate
from backend.app.services.errors import ServiceError
from backend.app.services.unit_of_work import write_transaction


def get_record(session: Session, model, record_id: int):
    record = session.get(model, record_id)
    if record is None:
        raise ServiceError(404, f"{model.__name__} not found")
    return record


def paginate(session: Session, statement, page: int, size: int):
    total = session.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    items = session.scalars(statement.offset((page - 1) * size).limit(size)).all()
    return {"items": items, "total": total, "page": page, "size": size}


def list_products(session: Session, page: int, size: int, search: str | None,
                  category_id: int | None, supplier_id: int | None,
                  low_stock: bool, include_archived: bool):
    statement = select(Product)
    if not include_archived:
        statement = statement.where(Product.archived_at.is_(None))
    if search:
        statement = statement.where(or_(Product.name.icontains(search, autoescape=True),
                                         Product.sku.icontains(search, autoescape=True)))
    if category_id is not None:
        statement = statement.where(Product.category_id == category_id)
    if supplier_id is not None:
        statement = statement.where(Product.supplier_id == supplier_id)
    if low_stock:
        statement = statement.where(Product.current_stock <= Product.reorder_level)
    return paginate(session, statement.order_by(Product.id), page, size)


def _validate_product(session: Session, data: ProductCreate, product_id: int | None):
    get_record(session, Category, data.category_id)
    if data.supplier_id is not None:
        get_record(session, Supplier, data.supplier_id)
    query = select(Product.id).where(Product.sku == data.sku)
    if product_id is not None:
        query = query.where(Product.id != product_id)
    if session.scalar(query) is not None:
        raise ServiceError(409, "SKU already exists")


def save_product(session: Session, data: ProductCreate, product_id: int | None = None) -> Product:
    try:
        with write_transaction(session):
            product = get_record(session, Product, product_id) if product_id is not None else Product()
            if product.archived_at is not None:
                raise ServiceError(409, "Archived products cannot be updated")
            _validate_product(session, data, product_id)
            for key, value in data.model_dump().items():
                setattr(product, key, value)
            session.add(product)
            session.flush()
    except IntegrityError as exc:
        if "sku" in str(exc.orig).lower():
            raise ServiceError(409, "SKU already exists") from exc
        raise
    return product


def delete_product(session: Session, product_id: int) -> str:
    with write_transaction(session):
        product = session.scalar(select(Product).where(Product.id == product_id).with_for_update())
        if product is None:
            raise ServiceError(404, "Product not found")
        history = session.scalar(select(InventoryTransaction.id)
                                 .where(InventoryTransaction.product_id == product_id)
                                 .limit(1).with_for_update())
        if history is not None:
            if product.archived_at is None:
                product.archived_at = utc_now()
            return "archived"
        session.delete(product)
        return "deleted"


def list_catalog(session: Session, model, page: int, size: int, search: str | None):
    statement = select(model)
    if search:
        statement = statement.where(model.name.icontains(search, autoescape=True))
    return paginate(session, statement.order_by(model.id), page, size)


def save_catalog(session: Session, model, data: CategoryCreate | SupplierCreate, record_id: int | None = None):
    with write_transaction(session):
        record = get_record(session, model, record_id) if record_id is not None else model()
        for key, value in data.model_dump().items():
            setattr(record, key, value)
        session.add(record)
        session.flush()
    return record


def delete_catalog(session: Session, model, record_id: int) -> None:
    with write_transaction(session):
        session.delete(get_record(session, model, record_id))
