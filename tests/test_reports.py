import csv
from io import StringIO


def seed_movements(client, auth, product_data):
    first = client.post("/api/products", headers=auth, json=product_data).json()
    category = client.post("/api/categories", headers=auth, json={"name": "Hardware"}).json()
    second = client.post("/api/products", headers=auth, json={
        **product_data, "sku": "H-001", "name": "Hammer", "category_id": category["id"],
        "cost_price": "10.00", "selling_price": "15.00"
    }).json()
    for product_id, kind, quantity, price in [
        (first["id"], "PURCHASE", 10, "1.25"),
        (first["id"], "SALE", 8, "2.50"),
        (second["id"], "PURCHASE", 3, "10.00"),
    ]:
        response = client.post("/api/transactions", headers=auth, json={
            "product_id": product_id, "transaction_type": kind, "quantity": quantity, "unit_price": price
        })
        assert response.status_code == 201
    return first, second


def test_dashboard_metrics_and_category_filter(api_client, auth, product_data):
    first, second = seed_movements(api_client, auth, product_data)
    response = api_client.get("/api/dashboard", headers=auth)
    assert response.status_code == 200
    data = response.json()
    assert data["total_products"] == 2
    assert data["total_units"] == 5
    assert float(data["inventory_cost"]) == 32.5
    assert float(data["total_purchases"]) == 42.5
    assert float(data["total_sales"]) == 20
    assert data["low_stock_products"] == 1
    assert len(data["recent_transactions"]) == 3
    filtered = api_client.get("/api/dashboard", headers=auth,
                              params={"category_id": first["category_id"]}).json()
    assert filtered["total_products"] == 1
    assert filtered["purchases"] == 1 and filtered["sales"] == 1
    assert all(t["product_id"] == first["id"] for t in filtered["recent_transactions"])


def test_report_pages_and_valuation(api_client, auth, product_data):
    first, _ = seed_movements(api_client, auth, product_data)
    for name, count in (("inventory", 2), ("low-stock", 1), ("purchases", 2), ("sales", 1)):
        response = api_client.get("/api/reports/" + name, headers=auth, params={"size": 1})
        assert response.status_code == 200
        assert response.json()["total"] == count
        assert len(response.json()["items"]) == 1
    valuation = api_client.get("/api/reports/valuation", headers=auth, params={
        "category_id": first["category_id"]
    }).json()
    assert float(valuation["total_cost"]) == 2.5
    assert float(valuation["total_retail"]) == 5
    assert valuation["items"][0]["category_name"] == "Office"


def test_date_filters_and_activity(api_client, auth, product_data):
    seed_movements(api_client, auth, product_data)
    old = {"start": "2000-01-01T00:00:00Z", "end": "2001-01-01T00:00:00Z"}
    assert api_client.get("/api/reports/purchases", headers=auth, params=old).json()["total"] == 0
    assert api_client.get("/api/reports/transactions", headers=auth, params=old).json()["sales"] == 0
    invalid = {"start": "2025-02-01T00:00:00", "end": "2025-01-01T00:00:00"}
    assert api_client.get("/api/dashboard", headers=auth, params=invalid).status_code == 422
    assert api_client.get("/api/reports/inventory", headers=auth, params=old).status_code == 422
    activity = api_client.get("/api/reports/activity", headers=auth)
    assert activity.status_code == 200
    assert sum(float(p["purchase_amount"]) for p in activity.json()) == 42.5
    assert sum(float(p["sales_amount"]) for p in activity.json()) == 20


def test_csv_export_and_authentication(api_client, auth, product_data):
    seed_movements(api_client, auth, {**product_data, "name": "=SUM(1,2)"})
    assert api_client.get("/api/reports/inventory/export").status_code == 401
    response = api_client.get("/api/reports/inventory/export", headers=auth)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(StringIO(response.text)))
    assert len(rows) == 2
    assert rows[0]["product_name"] == "'=SUM(1,2)"
    sales = api_client.get("/api/reports/sales/export", headers=auth)
    assert len(list(csv.DictReader(StringIO(sales.text)))) == 1
