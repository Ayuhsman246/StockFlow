def test_authentication(api_client, auth):
    assert api_client.get("/api/products").status_code == 401
    assert api_client.get("/api/auth/me", headers=auth).json()["email"] == "test@example.com"
    assert api_client.get("/api/products", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert api_client.post("/api/auth/login", json={
        "email": "test@example.com", "password": "wrong"
    }).status_code == 401


def test_validation_does_not_echo_password(api_client):
    response = api_client.post("/api/auth/register", json={"email": "test@example.com", "password": "abc123"})
    assert response.status_code == 422
    assert "abc123" not in response.text


def test_product_crud_and_filters(api_client, auth, product_data):
    response = api_client.post("/api/products", headers=auth, json=product_data)
    assert response.status_code == 201
    product_id = response.json()["id"]
    assert api_client.delete(f"/api/categories/{product_data['category_id']}", headers=auth).status_code == 409
    assert api_client.post("/api/products", headers=auth, json=product_data).status_code == 409
    assert api_client.get(f"/api/products/{product_id}", headers=auth).status_code == 200
    listing = api_client.get("/api/products", headers=auth, params={
        "search": "pen", "category_id": product_data["category_id"], "size": 1, "low_stock": True
    }).json()
    assert listing["total"] == 1 and len(listing["items"]) == 1
    response = api_client.put(f"/api/products/{product_id}", headers=auth,
                              json={**product_data, "name": "Blue Pen"})
    assert response.status_code == 200 and response.json()["name"] == "Blue Pen"
    assert api_client.delete(f"/api/products/{product_id}", headers=auth).json()["action"] == "deleted"
    assert api_client.get(f"/api/products/{product_id}", headers=auth).status_code == 404


def test_stock_history_and_reports(api_client, auth, product_data):
    product_id = api_client.post("/api/products", headers=auth, json=product_data).json()["id"]
    data = {"product_id": product_id, "transaction_type": "PURCHASE", "quantity": 5, "unit_price": "1.25"}
    assert api_client.post("/api/transactions", headers=auth, json=data).status_code == 201
    sale = {**data, "transaction_type": "SALE", "quantity": 6, "unit_price": "2.50"}
    assert api_client.post("/api/transactions", headers=auth, json=sale).status_code == 409
    sale["quantity"] = 2
    assert api_client.post("/api/transactions", headers=auth, json=sale).status_code == 201
    assert api_client.get(f"/api/products/{product_id}", headers=auth).json()["current_stock"] == 3
    assert api_client.get("/api/dashboard", headers=auth).json()["total_units"] == 3
    report = api_client.get("/api/reports/transactions", headers=auth).json()
    assert report["purchases"] == 1 and report["sales"] == 1
    assert api_client.delete(f"/api/products/{product_id}", headers=auth).json()["action"] == "archived"
    assert api_client.get("/api/transactions", headers=auth).json()["total"] == 2
    assert api_client.get("/api/products", headers=auth).json()["total"] == 0


def test_movement_requires_integer_quantity_and_authenticated_user(api_client, auth, product_data):
    product_id = api_client.post("/api/products", headers=auth, json=product_data).json()["id"]
    data = {"product_id": product_id, "transaction_type": "PURCHASE", "quantity": 2, "unit_price": "1.25"}
    assert api_client.post("/api/transactions", json=data).status_code == 401
    for quantity in (0, -1, 1.5, True, "2"):
        assert api_client.post("/api/transactions", headers=auth,
                               json={**data, "quantity": quantity}).status_code == 422
    assert api_client.post("/api/transactions", headers=auth, json={**data, "user_id": 999}).status_code == 422
    response = api_client.post("/api/transactions", headers=auth, json=data)
    assert response.status_code == 201
    assert response.json()["user_id"] == api_client.get("/api/auth/me", headers=auth).json()["id"]


def test_validation_and_suppliers(api_client, auth, product_data):
    assert api_client.post("/api/products", headers=auth,
                           json={**product_data, "cost_price": "-1"}).status_code == 422
    assert api_client.post("/api/products", headers=auth,
                           json={**product_data, "category_id": 999}).status_code == 404
    supplier = api_client.post("/api/suppliers", headers=auth, json={"name": "Acme"})
    assert supplier.status_code == 201
    supplier_id = supplier.json()["id"]
    assert api_client.get(f"/api/suppliers/{supplier_id}", headers=auth).status_code == 200
    assert api_client.delete(f"/api/suppliers/{supplier_id}", headers=auth).status_code == 204
    assert api_client.get("/api/products?size=101", headers=auth).status_code == 422
    assert api_client.get("/docs").status_code == 200
    assert "/api/products" in api_client.get("/openapi.json").json()["paths"]
