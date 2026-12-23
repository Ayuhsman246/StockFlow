import pytest


@pytest.mark.parametrize("path", [
    "/", "/dashboard", "/products", "/categories", "/suppliers",
    "/stock-in", "/stock-out", "/history", "/reports", "/login",
])
def test_frontend_page(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert 'id="page-content"' in response.text
    assert "/static/js/app.js" in response.text


def test_frontend_assets(client):
    for path in ("/static/css/style.css", "/static/js/app.js", "/static/js/api.js",
                 "/static/vendor/bootstrap.min.css", "/static/vendor/bootstrap.bundle.min.js"):
        assert client.get(path).status_code == 200
    assert client.get("/unknown-page").status_code == 404
