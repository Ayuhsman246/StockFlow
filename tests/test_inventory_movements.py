from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.database import Base
from backend.app.models import Category, InventoryTransaction, Product, User
from backend.app.models.common import utc_now
from backend.app.schemas.api import TransactionRequest
from backend.app.schemas.inventory_transaction import TransactionCreate
from backend.app.services.inventory_service import InventoryConflict, record_purchase, record_sale


@pytest.fixture
def inventory_db(tmp_path):
    engine = create_engine("sqlite:///" + (tmp_path / "inventory.db").as_posix(),
                           connect_args={"timeout": 15})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        category = Category(name="Test category")
        user = User(email="inventory@example.com", password_hash="test-only")
        session.add_all([category, user])
        session.flush()
        product = Product(sku="TEST-1", name="Test item", category_id=category.id,
                          cost_price=Decimal("1.25"), selling_price=Decimal("2.50"))
        session.add(product)
        session.flush()
        ids = product.id, user.id
    yield engine, *ids
    engine.dispose()


def movement(product_id, user_id, kind, quantity):
    return TransactionCreate(product_id=product_id, user_id=user_id, transaction_type=kind,
                             quantity=quantity, unit_price=Decimal("1.25"))


@pytest.mark.parametrize("quantity", [0, -1, 1.5, 1.0, True, "2", 2147483648])
def test_quantity_must_be_a_positive_integer(quantity):
    with pytest.raises(ValidationError):
        TransactionRequest(product_id=1, transaction_type="SALE", quantity=quantity, unit_price="1.25")
    with pytest.raises(ValidationError):
        movement(1, 1, "SALE", quantity)


def test_purchase_sale_and_responsible_user(inventory_db):
    engine, product_id, user_id = inventory_db
    with Session(engine, expire_on_commit=False) as session:
        purchase = record_purchase(session, movement(product_id, user_id, "PURCHASE", 8))
        sale = record_sale(session, movement(product_id, user_id, "SALE", 3))
        assert purchase.user_id == sale.user_id == user_id
        assert sale.total_amount == Decimal("3.75")
    with Session(engine) as session:
        assert session.get(Product, product_id).current_stock == 5
        assert session.scalar(select(func.count()).select_from(InventoryTransaction)) == 2


def test_sale_insert_failure_rolls_back_deduction(inventory_db):
    engine, product_id, user_id = inventory_db
    with Session(engine) as session:
        record_purchase(session, movement(product_id, user_id, "PURCHASE", 5))
        with pytest.raises(IntegrityError):
            record_sale(session, movement(product_id, 999999, "SALE", 4))
    with Session(engine) as session:
        assert session.get(Product, product_id).current_stock == 5
        assert session.scalar(select(func.count()).select_from(InventoryTransaction)) == 1


def test_exact_stock_sale_and_history_protection(inventory_db):
    engine, product_id, user_id = inventory_db
    with Session(engine, expire_on_commit=False) as session:
        record_purchase(session, movement(product_id, user_id, "PURCHASE", 2))
        sale = record_sale(session, movement(product_id, user_id, "SALE", 2))
        sale_id = sale.id
    with Session(engine) as session:
        assert session.get(Product, product_id).current_stock == 0
        with pytest.raises(ValueError, match="cannot be modified or deleted"):
            session.delete(session.get(InventoryTransaction, sale_id))
            session.commit()
        session.rollback()
        assert session.get(InventoryTransaction, sale_id) is not None


def test_purchase_cannot_overflow_stock(inventory_db):
    engine, product_id, user_id = inventory_db
    with Session(engine) as session:
        record_purchase(session, movement(product_id, user_id, "PURCHASE", 2147483647))
        with pytest.raises(InventoryConflict):
            record_purchase(session, movement(product_id, user_id, "PURCHASE", 1))
    with Session(engine) as session:
        assert session.get(Product, product_id).current_stock == 2147483647
        assert session.scalar(select(func.count()).select_from(InventoryTransaction)) == 1


def test_wrong_service_and_archived_product_are_rejected(inventory_db):
    engine, product_id, user_id = inventory_db
    with Session(engine) as session:
        with pytest.raises(InventoryConflict):
            record_purchase(session, movement(product_id, user_id, "SALE", 1))
        with session.begin():
            session.get(Product, product_id).archived_at = utc_now()
        for operation, kind in ((record_purchase, "PURCHASE"), (record_sale, "SALE")):
            with pytest.raises(InventoryConflict):
                operation(session, movement(product_id, user_id, kind, 1))
    with Session(engine) as session:
        assert session.get(Product, product_id).current_stock == 0
        assert session.scalar(select(func.count()).select_from(InventoryTransaction)) == 0


def test_concurrent_sales_cannot_oversell(inventory_db):
    engine, product_id, user_id = inventory_db
    with Session(engine) as session:
        record_purchase(session, movement(product_id, user_id, "PURCHASE", 10))
    barrier = Barrier(2)

    def sell():
        with Session(engine) as session:
            barrier.wait(timeout=10)
            try:
                record_sale(session, movement(product_id, user_id, "SALE", 7))
                return True
            except InventoryConflict:
                return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: sell(), range(2)))
    assert sorted(results) == [False, True]
    with Session(engine) as session:
        assert session.get(Product, product_id).current_stock == 3
        assert session.scalar(select(func.count()).select_from(InventoryTransaction)) == 2


def test_concurrent_purchases_do_not_lose_updates(inventory_db):
    engine, product_id, user_id = inventory_db
    barrier = Barrier(4)

    def purchase():
        with Session(engine) as session:
            barrier.wait(timeout=10)
            record_purchase(session, movement(product_id, user_id, "PURCHASE", 3))

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda _: purchase(), range(4)))
    with Session(engine) as session:
        assert session.get(Product, product_id).current_stock == 12
        assert session.scalar(select(func.count()).select_from(InventoryTransaction)) == 4
