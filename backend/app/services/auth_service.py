from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.app.models import User
from backend.app.schemas.api import LoginRequest
from backend.app.services.errors import ServiceError
from backend.app.services.user_service import hash_password, verify_password
from backend.app.services.unit_of_work import write_transaction


def authenticate(session: Session, data: LoginRequest) -> User:
    user = session.scalar(select(User).where(User.email == data.email.strip().lower()))
    password = data.password.get_secret_value()
    dummy_hash = "scrypt$131072$8$1$" + "00" * 16 + "$" + "00" * 64
    valid = verify_password(password, user.password_hash if user else dummy_hash)
    if user is None or not valid or not user.is_active:
        raise ServiceError(401, "Invalid email or password")
    if user.password_hash.startswith("scrypt$16384$"):
        with write_transaction(session):
            result = session.execute(update(User).where(
                User.id == user.id, User.password_hash == user.password_hash
            ).values(password_hash=hash_password(password)))
            if result.rowcount != 1:
                raise ServiceError(401, "Account changed. Please sign in again.")
    return user


def revoke_sessions(session: Session, user_id: int) -> None:
    with write_transaction(session):
        session.execute(update(User).where(User.id == user_id).values(token_version=User.token_version + 1))
