import hashlib
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import User
from backend.app.schemas.user import Role, UserCreate, UserUpdate
from backend.app.services.errors import ServiceError
from backend.app.services.catalog_service import paginate
from backend.app.services.unit_of_work import write_transaction


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=131072, r=8, p=1, maxmem=256 * 1024 * 1024)
    return "$".join(("scrypt", "131072", "8", "1", salt.hex(), digest.hex()))


def create_user(session: Session, data: UserCreate, role: Role = "staff") -> User:
    password_hash = hash_password(data.password.get_secret_value())
    with write_transaction(session):
        user = User(email=data.email.strip().lower(), password_hash=password_hash, role=role)
        session.add(user)
        session.flush()
    return user


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, n, r, p, salt, expected = stored_hash.split("$")
        if algorithm != "scrypt" or (n, r, p) not in (("16384", "8", "1"), ("131072", "8", "1")):
            return False
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=8, p=1,
                                 maxmem=256 * 1024 * 1024)
        return secrets.compare_digest(digest, bytes.fromhex(expected))
    except (ValueError, TypeError):
        return False


def list_users(session: Session, page: int, size: int):
    return paginate(session, select(User).order_by(User.id), page, size)


def lock_user(session: Session, user_id: int) -> User:
    user = session.scalar(select(User).where(User.id == user_id).with_for_update()
                          .execution_options(populate_existing=True))
    if user is None:
        raise ServiceError(404, "User not found")
    return user


def update_user(session: Session, user_id: int, data: UserUpdate, actor_id: int) -> User:
    with write_transaction(session):
        user = lock_user(session, user_id)
        if user_id == actor_id and (data.role != "admin" or not data.is_active):
            raise ServiceError(409, "You cannot remove your own administrator access")
        if user.role != data.role or user.is_active != data.is_active:
            user.role = data.role
            user.is_active = data.is_active
            user.token_version += 1
        session.flush()
    return user


def reset_password(session: Session, user_id: int, password: str) -> None:
    hashed = hash_password(password)
    with write_transaction(session):
        user = lock_user(session, user_id)
        user.password_hash = hashed
        user.token_version += 1
