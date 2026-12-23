# StockFlow

Build a professional, beginner-friendly inventory system for software engineering interviews. Explain important design decisions and code as development progresses.

## Stack and architecture

- FastAPI, MySQL, SQLAlchemy 2.x, Pydantic v2, Alembic and Pytest.
- HTML, CSS, vanilla JavaScript and Bootstrap 5. No Flask, Django, React or other frontend frameworks.
- Separate models, schemas, routers, services and dependencies. Use dependency injection for database sessions.
- Keep credentials in environment variables. Validate input and use appropriate HTTP status codes.
- Keep code typed, clear and simple. Test features as they are added.

## Planned features and rules

Manage products, purchases, sales, stock, low-stock alerts, search, reports and transaction history. SKUs must be unique, prices nonnegative and transaction quantities positive. Prevent insufficient-stock sales. Save stock changes and transaction records atomically. Archive products with history and allow deletion of products without history.

Develop incrementally according to the user's instructions.
