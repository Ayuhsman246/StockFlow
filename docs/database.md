# StockFlow database design

## Relationships

```mermaid
erDiagram
    CATEGORY ||--o{ PRODUCT : classifies
    SUPPLIER |o--o{ PRODUCT : supplies
    PRODUCT ||--o{ INVENTORY_TRANSACTION : records
    USER ||--o{ INVENTORY_TRANSACTION : records
    SUPPLIER |o--o{ INVENTORY_TRANSACTION : fulfills
    USER {
        int id PK
        string email UK
        string password_hash
        boolean is_active
        string role
        int token_version
        datetime created_at
    }
    CATEGORY {
        int id PK
        string name UK
    }
    SUPPLIER {
        int id PK
        string name
        string email
    }
    PRODUCT {
        int id PK
        string sku UK
        string name
        text description
        int category_id FK
        int supplier_id FK
        decimal cost_price
        decimal selling_price
        int current_stock
        int reorder_level
        datetime archived_at
        datetime created_at
        datetime updated_at
    }
    INVENTORY_TRANSACTION {
        int id PK
        int product_id FK
        int user_id FK
        int supplier_id FK
        string transaction_type
        int quantity
        decimal unit_price
        decimal total_amount
        text notes
        datetime created_at
    }
```

A product belongs to one category and may have one preferred supplier. Each transaction belongs to one product and one user. A purchase may also identify its actual supplier. This preserves the supplier reference even if the product's preferred supplier changes.

## Normalization

- First normal form keeps each field single-valued and stores repeating transactions in their own table.
- Second normal form keeps attributes dependent on the whole key. Each table uses a single-column primary key.
- Third normal form stores category and supplier details in their own tables. Products reference those records by ID, avoiding repeated names and contact details.

Two values are intentionally redundant. `current_stock` is a running balance for fast reads, and `total_amount` is the recorded quantity times unit price. The transaction service updates stock and inserts history in one database transaction. A check constraint verifies the total. Reconcile the stock balance against transaction history when investigating discrepancies. Opening stock should be recorded as a purchase.

## Integrity and sessions

- Monetary values use Python `Decimal` and MySQL `NUMERIC` columns with two decimal places. Pydantic rejects negative values and excess decimal places.
- SKU and email uniqueness are enforced by the database. MySQL's configured collation determines case sensitivity.
- Foreign keys restrict deletion of referenced records. Archive products by setting `archived_at`; transactions remain linked.
- ORM updates and deletes of transaction records are rejected by event listeners. Bulk SQL and direct database access bypass those listeners. Restrict database permissions and use audited corrections for production history.
- `get_db` closes each request's session. Services use `write_transaction` to commit or roll back the request session, including earlier authentication reads. Its conditional stock update prevents overselling under concurrent sales on InnoDB.
- Timestamps are UTC stored as timezone-naive MySQL DATETIME values. Interpret them as UTC when displaying them.
- User creation hashes passwords with scrypt and a random salt. Login issues expiring JWT bearer tokens. The role controls API permissions and the token version invalidates sessions after logout or account changes.

Use MySQL 8.0.16 or newer with InnoDB for enforced check constraints and transactional writes. See [MySQL check constraints](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html) and [SQLAlchemy transaction management](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html).
