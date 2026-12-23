from contextlib import contextmanager
from collections.abc import Iterator

from sqlalchemy.orm import Session


@contextmanager
def write_transaction(session: Session) -> Iterator[None]:
    """Commit the request's session, including any earlier authentication reads."""
    try:
        yield
        session.commit()
    except Exception:
        session.rollback()
        raise
