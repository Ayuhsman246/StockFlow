import pytest
from sqlalchemy.pool import NullPool, QueuePool

from backend.app.config import Settings
from backend.app.database import create_database_engine


@pytest.mark.parametrize(("host", "pool_type"), [
    ("mysql.railway.internal", NullPool),
    ("MYSQL.railway.internal", NullPool),
    ("db.example.com", QueuePool),
    ("mysql.railway.internal.example.com", QueuePool),
])
def test_database_pool_selection(host, pool_type):
    settings = Settings(_env_file=None, db_host=host, db_tls=False)
    engine = create_database_engine(settings)
    try:
        assert isinstance(engine.pool, pool_type)
    finally:
        engine.dispose()
