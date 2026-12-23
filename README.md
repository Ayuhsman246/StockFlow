# StockFlow

StockFlow is a local inventory management system built to demonstrate a complete web application, from a responsive interface to transactional database writes. It manages a product catalog and records purchases and sales while keeping stock balances and movement history consistent.

## Features

- Manage products, categories and suppliers, with search, filters and pagination.
- Record Stock In and Stock Out with validation and insufficient-stock protection.
- Review transaction history and identify low-stock products.
- View dashboard metrics, inventory valuation and reports, with CSV exports.
- Sign in with JWT bearer authentication and role-based permissions.

## Technology stack

| Layer | Technology |
| --- | --- |
| Interface | HTML, CSS, vanilla JavaScript, Bootstrap 5, Chart.js |
| API | Python, FastAPI, Pydantic v2, Uvicorn |
| Data | MySQL, SQLAlchemy 2.0, Alembic |
| Tests | Pytest, FastAPI TestClient, isolated SQLite databases |

## Architecture

The browser calls FastAPI with `fetch()`. Routers validate requests and call services, which enforce business rules and use SQLAlchemy sessions to access MySQL. Security dependencies validate tokens and enforce roles. Alembic manages database schema changes.

See the [architecture diagram](docs/architecture.md) and [database design](docs/database.md).

## Project structure

~~~text
backend/
  app/
    config.py           Environment settings
    database.py         SQLAlchemy engine and session factory
    dependencies.py     Request-scoped database sessions
    security.py         JWT validation and role checks
    main.py             FastAPI setup and frontend serving
    models/             Database tables and relationships
    schemas/            API request and response validation
    routers/            HTTP endpoints
    services/           Inventory, catalog, account and reporting logic
  migrations/           Alembic configuration and schema revisions
  create_admin.py      Local administrator setup
frontend/
  index.html            Dashboard page
  pages/                Other HTML pages
  static/
    css/                Application styling
    js/                 API helpers, shared UI and page behavior
    vendor/             Bundled Bootstrap and Chart.js with notices
tests/                  Automated tests
docs/                   Architecture and learning guides
alembic.ini             Migration configuration
.env.example            Configuration template
requirements.txt        Python dependencies
~~~

## Database design

- **Users** store password hashes, roles and token versions.
- **Categories** group products. **Suppliers** can be linked to products and purchases.
- **Products** have a unique SKU, prices, a stock balance and a reorder level.
- **Inventory transactions** link a product and responsible user, and optionally a supplier for purchases. They retain quantity, price and timestamp.

Foreign keys preserve references. Prices use decimal columns. See the [ER diagram and normalization notes](docs/database.md).

## Windows setup

Prerequisites are Python 3.11 or newer and MySQL 8.0.16 or newer with InnoDB. Run the commands in PowerShell from the project root.

### 1. Create the virtual environment

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
~~~

### 2. Configure MySQL

Sign in to MySQL as an administrator. For a new local installation, replace the password placeholder before running this SQL. If the database and user already exist, keep them and verify their permissions.

~~~sql
CREATE DATABASE stockflow CHARACTER SET utf8mb4;
CREATE USER 'stockflow_user'@'localhost' IDENTIFIED BY '<choose-a-local-password>';
GRANT ALL PRIVILEGES ON stockflow.* TO 'stockflow_user'@'localhost';
~~~

Edit the new `.env` file locally. Set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` to match your MySQL setup. Generate a random secret and put it in `JWT_SECRET` as a value of at least 32 characters.

~~~powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

Keep `.env` private. The app and Alembic load it from the project root. Process environment variables take precedence. Public registration is disabled by default.

### 3. Apply migrations and create an administrator

Back up any existing database before applying migrations.

~~~powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m backend.create_admin
~~~

Enter an email and a password of at least 12 characters when prompted. Password entry is hidden. The command leaves an existing account unchanged.

### 4. Start the application

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
~~~

Open [StockFlow](http://127.0.0.1:8000/) and sign in. The same server serves the frontend and [Swagger UI](http://127.0.0.1:8000/docs). In Swagger, use **Authorize** with the account email and password.

## Access control

Login returns a short-lived JWT bearer token. Protected endpoints validate the token and active account. Signing out invalidates existing tokens for that account.

| Action | Admin | Staff |
| --- | --- | --- |
| View products, categories and suppliers | Yes | Yes |
| Record purchases and sales | Yes | Yes |
| View transaction history | Yes | Yes |
| Manage catalog records | Yes | No |
| View dashboard, reports and CSV exports | Yes | No |
| Manage users | Yes | No |

## Business rules and errors

- SKUs are unique and prices cannot be negative.
- Movement quantities must be positive integers. Purchases increase stock and sales decrease it.
- Sales cannot exceed available stock. A conditional database update and history insert succeed or roll back together.
- Products with transaction history are archived when removed. Other products can be deleted.
- Transaction history is read-only through the API.

API errors use a JSON `detail` field. Common responses include `401` for missing or invalid authentication, `403` for insufficient permissions, `404` for missing records, `409` for conflicts such as insufficient stock, `422` for invalid input and `503` for unavailable configuration or database access.

## Automated tests

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
~~~

Tests use isolated SQLite databases and do not modify MySQL. Verify migrations and stock concurrency against MySQL before a live demonstration.

## Further reading

- [API examples](docs/api.md)
- [Inventory movement workflow](docs/inventory-movements.md)
- [Reporting queries](docs/reporting.md)
- [Frontend walkthrough](docs/frontend.md)
- [Interview walkthrough](docs/project-review.md)

This is a local learning project. Public deployment would require HTTPS, rate limiting and additional operational security controls. Browser tokens in session storage are accessible to same-origin scripts.
