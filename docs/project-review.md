# Project review and interview walkthrough

## What was already here

The project already had FastAPI routes, SQLAlchemy models, migrations, a Bootstrap frontend, inventory services, reporting, tests and JWT login. The folder boundaries already matched the requested structure, so they were retained.

## What changed in the review

- Completed the missing first-admin setup command. Existing users and transaction history are preserved.
- Corrected the test setup to create an administrator for tests that manage inventory.
- Made the frontend load the current account before showing navigation. Staff see product, stock and history pages, and admins also see management and reporting pages.
- Connected sign-out to the token-revocation endpoint.
- Added tests for staff permissions, logout and role changes.
- Removed the obsolete empty migration-directory placeholder and refreshed setup instructions.

## Explain a stock sale

1. The Stock Out form sends product ID, quantity and unit price to `POST /api/transactions`.
2. The router identifies the signed-in user and validates the request.
3. The inventory service updates stock only if enough units remain.
4. The service inserts a sale record and commits both changes together.
5. If either write fails, the session rolls back. The frontend displays the API error.

## Remaining verification

Run the migration and a complete demonstration against your MySQL instance. Tests use SQLite, so they cannot establish MySQL-specific locking behavior or confirm your server credentials. Verify the dashboard chart and CSV download in the browser after signing in.

For a placement interview, explain the model, schema, router and service using one product. Then demonstrate an insufficient-stock sale and show that the balance and history remain unchanged.
