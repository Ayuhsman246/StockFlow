from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.database import Base
from backend.app.models import Category, InventoryTransaction, Product, User
from backend.app.schemas.inventory_transaction import TransactionCreate
from backend.app.schemas.user import UserCreate
from backend.app.services.inventory_service import InventoryConflict, record_transaction
from backend.app.services.user_service import create_user


@pytest.fixture
def db_session():
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session
    engine.dispose()


@pytest.fixture
def records(db_session):
    with db_session.begin():
        category = Category(name="Office")
        user = User(email="student@example.com", password_hash="test-only")
        db_session.add_all([category, user])
        db_session.flush()
        product = Product(
            sku="P-001", name="Pen", category_id=category.id,
            cost_price=Decimal("1.25"), selling_price=Decimal("2.50"),
        )
        db_session.add(product)
        db_session.flush()
        return product.id, user.id


def transaction_data(product_id, user_id, kind, quantity):
    return TransactionCreate(
        product_id=product_id, user_id=user_id, transaction_type=kind,
        quantity=quantity, unit_price=Decimal("1.25"),
    )


def test_purchase_and_sale(db_session, records):
    product_id, user_id = records
    record_transaction(db_session, transaction_data(product_id, user_id, "PURCHASE", 10))
    sale = record_transaction(db_session, transaction_data(product_id, user_id, "SALE", 3))
    assert sale.total_amount == Decimal("3.75")
    assert db_session.get(Product, product_id).current_stock == 7
    assert len(db_session.scalars(select(InventoryTransaction)).all()) == 2


def test_insufficient_stock_rolls_back(db_session, records):
    product_id, user_id = records
    with pytest.raises(InventoryConflict):
        record_transaction(db_session, transaction_data(product_id, user_id, "SALE", 1))
    assert db_session.get(Product, product_id).current_stock == 0
    assert db_session.scalars(select(InventoryTransaction)).all() == []


def test_failed_insert_rolls_back_stock(db_session, records):
    product_id, _ = records
    with pytest.raises(IntegrityError):
        record_transaction(db_session, transaction_data(product_id, 9999, "PURCHASE", 4))
    assert db_session.get(Product, product_id).current_stock == 0


def test_history_blocks_product_deletion(db_session, records):
    product_id, user_id = records
    record_transaction(db_session, transaction_data(product_id, user_id, "PURCHASE", 2))
    with pytest.raises(IntegrityError):
        with db_session.begin():
            db_session.delete(db_session.get(Product, product_id))


def test_history_cannot_be_edited(db_session, records):
    product_id, user_id = records
    entry = record_transaction(db_session, transaction_data(product_id, user_id, "PURCHASE", 2))
    with pytest.raises(ValueError, match="cannot be modified"):
        with db_session.begin():
            entry.notes = "Changed"
            db_session.flush()


def test_duplicate_sku_is_rejected(db_session, records):
    product_id, _ = records
    with pytest.raises(IntegrityError):
        with db_session.begin():
            original = db_session.get(Product, product_id)
            db_session.add(Product(
                sku=original.sku, name="Duplicate", category_id=original.category_id,
                cost_price=Decimal("1.00"), selling_price=Decimal("2.00"),
            ))


def test_schema_rejects_invalid_quantity_and_price():
    with pytest.raises(ValidationError):
        TransactionCreate(product_id=1, user_id=1, transaction_type="SALE", quantity=0, unit_price="-1")


def test_password_is_hashed(db_session):
    user = create_user(db_session, UserCreate(email="student@example.com", password="long-test-password"))
    assert user.password_hash.startswith("scrypt$")
    assert "long-test-password" not in user.password_hash
