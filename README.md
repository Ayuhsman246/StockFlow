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

## Deploying to Render

The included `render.yaml` describes one FastAPI web service. It serves both the API and the frontend. It does not create a database. The Blueprint uses a paid Starter instance because Render's pre-deploy command is available for paid web services. Review costs before creating resources.

### Prerequisites

- A managed MySQL 8.0.16 or newer database with InnoDB and TLS support. Render's PostgreSQL service is not a MySQL replacement.
- Network access from the Render service to the MySQL host. Restrict database access to the service's outbound addresses where supported.
- A database account with the permissions needed for migrations and application writes, and a recent database backup.
- A Git repository containing the project, excluding `.env` and other secrets.

### Environment variables

Set these in Render's environment settings. Keep credentials in the secret settings and never commit them.

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | Set to `production` on Render. This disables loading the local `.env` file. |
| `DB_HOST`, `DB_PORT` | Managed MySQL hostname and port. Use the hostname covered by its TLS certificate. |
| `DB_USER`, `DB_PASSWORD`, `DB_NAME` | MySQL account, password and database name. |
| `DB_TLS` | Enable verified TLS for MySQL. Required in production. |
| `DB_SSL_CA` | Optional path to a provider CA certificate. Without it, the system trust store is used. |
| `JWT_SECRET` | Random signing secret of at least 32 characters. Use a password manager to generate and store it. |
| `TOKEN_MINUTES` | Token lifetime in minutes, at most 60 in production. |
| `CORS_ORIGINS` | JSON array of explicit HTTPS origins. Use an empty array for the same-origin frontend. |
| `ALLOW_REGISTRATION` | Keep disabled in production. Admins create staff accounts. |

The Blueprint supplies non-secret production settings and prompts for database settings and the JWT secret. If your provider uses a private CA, add its certificate as a Render secret file and set `DB_SSL_CA` to its mounted path. The certificate must validate the configured hostname.

### Deployment steps

1. Provision the managed MySQL database and restricted account separately. Enable TLS and configure its network rules. Confirm the provider supports the MySQL version and InnoDB constraints used by the migrations.
2. In Render, create a Blueprint from the repository and review `render.yaml` and its cost. Enter the environment variables above through Render's settings. Do not upload your local `.env`.
3. Render installs dependencies, then runs `python -m alembic upgrade head` as the pre-deploy command. Review migration output before continuing if it fails. MySQL DDL can commit implicitly, so back up first and investigate partial migrations before retrying.
4. The service starts Uvicorn on Render's `$PORT`. Check `/api/ready` on the service URL for database readiness and `/api/health` for process liveness. Open the service URL to see the frontend and `/docs` for Swagger.
5. Open the service's trusted Render shell and run `python -m backend.create_admin`. Enter the admin email and password at the prompts. Password entry is hidden. Do not put the password in a command or logs. If shell access is unavailable, run the command from a trusted machine with the same production environment settings and authorized database access.
6. Sign in over HTTPS, create a category and product, and test a purchase and sale. Confirm Staff cannot access admin-only reports or user management. Check the backup and monitoring configuration.

Render's [FastAPI guide](https://render.com/docs/deploy-fastapi), [Blueprint reference](https://render.com/docs/blueprint-spec) and [health-check guide](https://render.com/docs/health-checks) explain the platform settings.

### Production limitations

The login limiter is in memory and applies per process and client address. Behind a proxy, multiple users may share an address. Configure trusted proxy handling and edge rate limiting for the hosting environment before broader public access. Browser bearer tokens are stored in session storage and remain accessible to same-origin scripts. Use a dedicated demo database with non-sensitive data, monitor errors and keep dependencies updated.

## Further reading

- [API examples](docs/api.md)
- [Inventory movement workflow](docs/inventory-movements.md)
- [Reporting queries](docs/reporting.md)
- [Frontend walkthrough](docs/frontend.md)
- [Interview walkthrough](docs/project-review.md)

StockFlow is a learning project. The Render configuration is prepared for a limited portfolio demonstration. Review the production limitations and verify the managed MySQL connection before making it public.
