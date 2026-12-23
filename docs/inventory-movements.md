# Purchase and sale workflow

## Service functions

In `backend/app/services/inventory_service.py`, `record_purchase()` and `record_sale()` call a shared movement helper. The API dispatcher selects the appropriate function from the validated transaction type.

The helper updates the product using a single SQL statement. A purchase adds the quantity while checking the integer stock limit. A sale subtracts the quantity only when the current stock is sufficient. Both operations exclude archived products.

The database evaluates the condition while updating the row. If no row is updated, the service raises a conflict. With MySQL InnoDB, concurrent updates to the same product are serialized by row locks and the condition is checked against the current row.

The service then inserts the transaction with its quantity, unit price, total and responsible user. `write_transaction()` commits both writes together and rolls them back if either fails.

## API and browser

`POST /api/transactions` requires a bearer token. The server obtains the user ID from the authenticated account. The request accepts `PURCHASE` or `SALE` and a positive JSON integer quantity. Fractional numbers, strings and booleans are rejected.

The Stock In and Stock Out pages in `frontend/static/js/pages/stock.js` collect the form values, validate the quantity and send JSON through the shared `fetch()` helper. A stale stock value in the browser cannot authorize a sale. The database makes the final decision.

## History and tests

Transaction records cannot be edited or deleted through the API. ORM event listeners also reject ordinary ORM updates and deletes. Direct SQL and bulk operations bypass these listeners, so production deployments should restrict database permissions.

`tests/test_inventory_movements.py` covers positive integer validation, purchase and sale balances, rollback, archived products and simultaneous movements. API tests verify authenticated attribution and reject client-supplied user IDs. Concurrency tests use separate sessions against a temporary SQLite file. They exercise the atomic update logic. MySQL-specific locking still needs verification against a live InnoDB instance.
