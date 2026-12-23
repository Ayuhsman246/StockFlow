# StockFlow

StockFlow is a local inventory management project for learning software engineering. It manages products, categories and suppliers, records stock movements, and displays dashboards and reports.

The backend uses FastAPI, synchronous SQLAlchemy 2.0 and Pydantic v2 with MySQL. The frontend uses HTML, CSS, vanilla JavaScript and Bootstrap 5. Chart.js supplies the dashboard chart.

## Start locally

Use Python 3.11 or newer and MySQL 8.0.16 or newer with InnoDB. Run these commands from the project root in PowerShell.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
~~~

### Configure MySQL

Sign in to MySQL as an administrator. For a new local setup, replace the password placeholder in the following SQL with a password you choose. If the database and user already exist, keep them and verify that the user has access to the database.

~~~sql
CREATE DATABASE stockflow CHARACTER SET utf8mb4;
CREATE USER 'stockflow_user'@'localhost' IDENTIFIED BY '<choose-a-local-password>';
GRANT ALL PRIVILEGES ON stockflow.* TO 'stockflow_user'@'localhost';
~~~

Edit `.env` with your local database settings, including `DB_PASSWORD`. The application and Alembic both read this file from the project root. Keep `.env` private and never commit it. Generate a random JWT secret with the following command and put the result in `JWT_SECRET`.

~~~powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

Apply migrations and create the first admin. The command prompts for an email and password without displaying the password.

~~~powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m backend.create_admin
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
~~~

Open [StockFlow](http://127.0.0.1:8000/) and sign in. [Swagger UI](http://127.0.0.1:8000/docs) provides interactive API documentation. In Swagger, use **Authorize** with the account email as the username.

If an account already exists, the admin command leaves it unchanged. Create a new admin email or use an existing administrator to manage accounts through the users API. Existing users receive the staff role when migration 0003 is applied.

## Project map

~~~text
backend/
  create_admin.py            Local first-admin setup
  app/
    main.py                  FastAPI setup, routes, errors and frontend serving
    config.py                Environment settings
    database.py              SQLAlchemy engine, base and session factory
    dependencies.py          Request database sessions
    security.py              Token validation and admin checks
    models/                  Database tables and relationships
    schemas/                 Pydantic request and response validation
    routers/                 HTTP endpoints grouped by feature
    services/                Inventory, catalog, reporting and account logic
  migrations/
    env.py                   Alembic database configuration
    versions/                Ordered database changes
frontend/
  index.html                 Dashboard page
  pages/                     Other HTML pages
  static/
    css/style.css            StockFlow styling
    js/                      Shared API and UI helpers
    js/pages/                Page-specific behavior
    vendor/                  Local Bootstrap and Chart.js bundles
tests/                       Pytest database, API and frontend checks
docs/                        Detailed learning guides
alembic.ini                  Migration configuration
requirements.txt             Python dependencies
.env.example                 Safe configuration template
AGENTS.md                    Project development instructions
~~~

## How the code fits together

1. A page calls `fetch()` through `frontend/static/js/api.js`.
2. A router in `backend/app/routers/` receives the HTTP request.
3. A Pydantic schema checks the input. Security dependencies check the user and role.
4. A service applies the business rules using a SQLAlchemy session.
5. MySQL stores the data and the API returns JSON to the page.

Products belong to categories and can have a preferred supplier. Each inventory transaction links a product to the responsible user. Prices use Decimal values. Stock In and Stock Out update the balance and insert history in one transaction. Products with history are archived when removed.

Admins manage the catalog, users and reports. Staff can view products, categories, suppliers and transaction history, and record stock movements. Tokens expire and signing out revokes the account's existing tokens.

## Verify the project

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m alembic current
~~~

Tests use isolated SQLite databases and do not modify MySQL. To demonstrate the live system, sign in as admin, create a category and product, record a purchase, then record a sale. Check the stock balance, history and dashboard. Attempt a sale larger than the remaining stock and confirm it is rejected.

The automated suite does not verify a live MySQL connection. Configure `.env` and run migrations before the live demonstration. Back up an existing database before applying migrations.

## Development phases

| Phase | Status | What to verify |
| --- | --- | --- |
| 1. Setup and database | Implemented | Apply migrations to your MySQL instance |
| 2. Catalog APIs | Implemented | Create and edit categories, suppliers and products |
| 3. Frontend | Implemented | Sign in and navigate according to role |
| 4. Stock movements | Implemented | Test purchases, sales, rollback and insufficient stock |
| 5. Dashboard and reports | Implemented | Check filters, charts and CSV exports |
| 6. Testing and documentation | Implemented | Run Pytest and rehearse the demonstration |

The next practical phase is a live MySQL verification. It needs a running MySQL instance and your local `.env` configuration. Keep credentials and JWT secrets private.

## Learning guides

- [Database design and ER diagram](docs/database.md)
- [API endpoints and JSON examples](docs/api.md)
- [Inventory movement logic](docs/inventory-movements.md)
- [Frontend and JavaScript walkthrough](docs/frontend.md)
- [Reporting SQL and responses](docs/reporting.md)
- [Review and interview walkthrough](docs/project-review.md)

This is a local learning project. Before public deployment, add HTTPS, login rate limiting, operational monitoring and a reviewed deployment security configuration. Browser tokens in session storage are accessible to same-origin scripts.
