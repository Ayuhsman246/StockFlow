# StockFlow API

Start Uvicorn and open [Swagger UI](http://127.0.0.1:8000/docs). The interactive OpenAPI documentation lists request fields and response schemas.

## Authentication

Set a random `JWT_SECRET` of at least 32 characters in `.env`. Create the first administrator with `python -m backend.create_admin` after applying migrations. Administrators can create users through `POST /api/users`. Optional public registration is disabled by default and creates staff accounts only.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/auth/register` | Create an account when registration is enabled |
| POST | `/api/auth/login` | Obtain a bearer token |
| POST | `/api/auth/token` | OAuth2 password form with email as username |
| POST | `/api/auth/logout` | Revoke all existing tokens for this account |
| GET | `/api/auth/me` | Get the current account |

Register and login with JSON such as

```json
{"email":"student@example.com","password":"a-long-local-password"}
```

Login returns a response shaped like

```json
{"access_token":"<signed-token>","token_type":"bearer"}
```

Use Swagger's **Authorize** button and enter the email and password. Other clients send `Authorization: Bearer <signed-token>`. Admins manage the catalog, users and reports. Staff can read products, categories, suppliers and transaction history, and record purchases and sales.

## Products

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/products` | List products |
| GET | `/api/products/{product_id}` | Read one product |
| POST | `/api/products` | Create a product with zero stock |
| PUT | `/api/products/{product_id}` | Replace editable product details |
| DELETE | `/api/products/{product_id}` | Delete without history, or archive with history |

Create a category first. Example product body, using an existing category ID

```json
{
  "sku": "PEN-001",
  "name": "Blue Pen",
  "description": "Ballpoint pen",
  "category_id": 1,
  "supplier_id": null,
  "cost_price": "1.25",
  "selling_price": "2.50",
  "reorder_level": 5
}
```

The response includes `id`, `current_stock`, timestamps and `archived_at`. Prices are decimal strings in JSON. Stock changes go through transactions.

Example list request

```text
GET /api/products?search=pen&category_id=1&low_stock=true&page=1&size=20
```

Optional filters include `supplier_id` and `include_archived`. Low stock means stock at or below the reorder level. Lists return `items`, `total`, `page` and `size`. Page sizes range from 1 to 100. Deletion returns `{"action":"archived"}` or `{"action":"deleted"}`.

## Categories and suppliers

Both resources support GET and POST on the collection, and GET, PUT and DELETE on `/{id}`.

| Collection | Example POST or PUT body |
| --- | --- |
| `/api/categories` | `{"name":"Stationery"}` |
| `/api/suppliers` | `{"name":"Acme Supplies","email":"sales@example.com"}` |

Lists support `search`, `page` and `size`. Deleting a referenced category or supplier returns 409.

## Transactions

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/transactions` | Paginated history, newest first |
| GET | `/api/transactions/{transaction_id}` | Read a transaction |
| POST | `/api/transactions` | Record a purchase or sale |

Example purchase

```json
{"product_id":1,"transaction_type":"PURCHASE","quantity":10,"unit_price":"1.25","notes":"Opening stock"}
```

Example sale

```json
{"product_id":1,"transaction_type":"SALE","quantity":2,"unit_price":"2.50"}
```

The authenticated user is recorded automatically. Purchases may include `supplier_id`. The response includes `total_amount`, calculated by the server. History supports `product_id`, `transaction_type`, `page` and `size` filters.

## Dashboard and reports

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/dashboard` | Active product count, stock units, low-stock count and cost value |
| GET | `/api/reports/transactions` | Purchase and sale counts and amounts |

Example dashboard response

```json
{"active_products":1,"total_units":8,"low_stock_products":0,"inventory_cost":"10.00"}
```

The report accepts optional inclusive ISO datetime `start` and `end` query parameters. UTC is assumed for timestamps without an offset.

## Errors

| Status | Meaning |
| --- | --- |
| 201 | Record created |
| 204 | Category or supplier deleted |
| 401 | Missing, invalid or expired credentials |
| 403 | Administrator access required or registration disabled |
| 404 | Record not found |
| 409 | Duplicate SKU, referenced record, or insufficient stock |
| 422 | Request validation failed |
| 503 | Database unavailable or JWT secret not configured |

Errors use a JSON `detail` field. Database error messages and credentials are kept out of API responses.
