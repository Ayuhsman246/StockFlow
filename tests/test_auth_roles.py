from backend.app.schemas.user import UserCreate
from backend.app.services.user_service import create_user


def test_staff_can_read_and_record_but_cannot_manage(api_client, auth, product_data):
    product = api_client.post("/api/products", headers=auth, json=product_data).json()
    response = api_client.post("/api/users", headers=auth, json={
        "email": "staff@example.com", "password": "a-long-staff-password", "role": "staff"
    })
    assert response.status_code == 201
    login = api_client.post("/api/auth/token", data={
        "username": "staff@example.com", "password": "a-long-staff-password"
    })
    assert login.status_code == 200
    staff = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert api_client.get("/api/products", headers=staff).status_code == 200
    assert api_client.get("/api/categories", headers=staff).status_code == 200
    assert api_client.post("/api/products", headers=staff, json=product_data).status_code == 403
    for path in ("/api/users", "/api/dashboard", "/api/reports/inventory", "/api/reports/valuation",
                 "/api/reports/sales", "/api/reports/sales/export"):
        assert api_client.get(path, headers=staff).status_code == 403
    movement = {"product_id": product["id"], "transaction_type": "PURCHASE", "quantity": 3, "unit_price": "1.25"}
    purchase = api_client.post("/api/transactions", headers=staff, json=movement)
    assert purchase.status_code == 201
    transaction_id = purchase.json()["id"]
    for path in ("/api/transactions", f"/api/transactions/{transaction_id}"):
        assert api_client.get(path, headers=staff).status_code == 200
        assert api_client.get(path, headers=auth).status_code == 200
        assert api_client.get(path).status_code == 401
    assert api_client.post("/api/transactions", headers=staff,
                           json={**movement, "transaction_type": "SALE", "quantity": 1}).status_code == 201
    assert api_client.post("/api/transactions", headers=staff,
                           json={**movement, "transaction_type": "SALE", "quantity": 3}).status_code == 409


def test_logout_revokes_all_tokens(api_client, auth):
    assert api_client.get("/api/auth/me", headers=auth).status_code == 200
    assert api_client.post("/api/auth/logout", headers=auth).status_code == 204
    assert api_client.get("/api/auth/me", headers=auth).status_code == 401


def test_role_change_revokes_existing_token(api_client, auth):
    with api_client.app.state.test_session_factory() as session:
        user = create_user(session, UserCreate(email="staff@example.com", password="a-long-staff-password"))
        user_id = user.id
    login = api_client.post("/api/auth/login", json={"email": "staff@example.com", "password": "a-long-staff-password"})
    staff = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert api_client.put(f"/api/users/{user_id}", headers=auth,
                          json={"role": "admin", "is_active": True}).status_code == 200
    assert api_client.get("/api/auth/me", headers=staff).status_code == 401
