def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_home(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "StockFlow" in response.text


def test_swagger(client):
    assert client.get("/docs").status_code == 200
