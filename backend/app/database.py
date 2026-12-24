import ssl

from sqlalchemy import MetaData, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from backend.app.config import Settings, get_settings


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    })


def create_database_engine(settings: Settings) -> Engine:
    connect_args = {"connect_timeout": 5}
    if settings.db_tls:
        connect_args["ssl"] = ssl.create_default_context(cafile=settings.db_ssl_ca)

    pool_options = {"poolclass": NullPool} if settings.db_host.lower().endswith(".railway.internal") else {}
    return create_engine(settings.database_url, pool_pre_ping=True, pool_recycle=1800,
                         hide_parameters=True, connect_args=connect_args, **pool_options)


engine = create_database_engine(get_settings())

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
