# StockFlow architecture

~~~mermaid
flowchart TD
    UI["HTML, CSS, JavaScript and Bootstrap"] -->|"fetch / JSON + bearer token"| API["FastAPI"]
    API --> ROUTES["Routers and Pydantic schemas"]
    ROUTES -->|"Protected routes"| AUTH["Authentication and authorization dependencies"]
    ROUTES --> SERVICES["Services and business rules"]
    SERVICES --> ORM["SQLAlchemy sessions and models"]
    ORM --> DB["MySQL / InnoDB"]
    MIG["Alembic migrations"] -->|"Schema changes"| DB
    AUTH --> ORM
~~~

FastAPI resolves security and database dependencies as part of handling protected routes. Authentication routes also provide login and token issuance. Admin-only routes use an additional role check.

Routers translate HTTP requests into service calls. Services apply rules such as stock availability and commit related writes together. SQLAlchemy maps Python models to MySQL tables. Alembic uses the same database configuration to apply versioned schema changes.

For the table relationships, see the [database design](database.md).
