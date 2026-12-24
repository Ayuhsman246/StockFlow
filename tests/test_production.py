import pytest
from sqlalchemy.exc import OperationalError

from backend.app.config import Settings, validate_production_settings
from backend.app.rate_limit import LoginLimiter
from backend.app.services.errors import ServiceError


def production_settings(**overrides):
    values = dict(app_env="production", db_host="db.example.com", db_user="test-user",
                  db_name="test-db", db_password="test-only-password", db_tls=True,
                  jwt_secret="test-only-random-looking-key-for-validation", cors_origins=[])
    return Settings(_env_file=None, **(values | overrides))


def test_production_configuration():
    validate_production_settings(production_settings())


def test_railway_private_host_allows_disabled_tls():
    validate_production_settings(production_settings(db_host="mysql.railway.internal", db_tls=False))


@pytest.mark.parametrize("host", ["db.example.com", "mysql.railway.internal.example.com", "evilrailway.internal"])
def test_external_host_requires_tls(host):
    with pytest.raises(RuntimeError, match="DB_TLS"):
        validate_production_settings(production_settings(db_host=host, db_tls=False))

@pytest.mark.parametrize("overrides", [
    {"db_password": ""}, {"db_tls": False}, {"jwt_secret": "short"},
    {"jwt_secret": "replace-with-a-long-placeholder-value"}, {"jwt_secret": "a" * 32},
    {"cors_origins": ["*"]}, {"cors_origins": ["http://example.com"]},
    {"allow_registration": True}, {"token_minutes": 61},
])
def test_production_rejects_unsafe_settings(overrides):
    with pytest.raises(RuntimeError):
        validate_production_settings(production_settings(**overrides))


def test_login_limiter_rejects_excess_attempts():
    limiter = LoginLimiter(limit=2)
    limiter.check("test-client")
    limiter.check("test-client")
    with pytest.raises(ServiceError) as error:
        limiter.check("test-client")
    assert error.value.status_code == 429


def test_readiness_checks_database(api_client):
    assert api_client.get("/api/ready").status_code == 200


def test_readiness_hides_database_errors(api_client, monkeypatch):
    from backend.app.dependencies import get_db

    class FailingSession:
        def execute(self, statement):
            raise OperationalError("test SQL", {}, Exception("private test detail"))

    api_client.app.dependency_overrides[get_db] = lambda: FailingSession()
    response = api_client.get("/api/ready")
    assert response.status_code == 503
    assert "private test detail" not in response.text
