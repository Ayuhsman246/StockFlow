from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select

from backend.app.config import get_settings
from backend.app.dependencies import DatabaseSession
from backend.app.models import User
from backend.app.services.errors import ServiceError

bearer = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)


def signing_key() -> str:
    key = get_settings().jwt_secret
    if not key or len(key) < 32 or key.startswith("replace-with-"):
        raise ServiceError(503, "Configure a secure JWT_SECRET before using authentication")
    return key


def issue_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=get_settings().token_minutes)
    return jwt.encode({"sub": str(user.id), "ver": user.token_version, "iat": now, "exp": expires},
                      signing_key(), algorithm="HS256")


def get_current_user(session: DatabaseSession, token: Annotated[str | None, Depends(bearer)]) -> User:
    if not token:
        raise ServiceError(401, "Bearer token required")
    key = signing_key()
    try:
        payload = jwt.decode(token, key, algorithms=["HS256"], options={"require": ["sub", "ver", "iat", "exp"]})
        user_id = int(payload["sub"])
        if not 0 < user_id <= 2147483647 or type(payload["ver"]) is not int:
            raise ValueError("Invalid token claims")
    except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
        raise ServiceError(401, "Invalid or expired token") from exc
    user = session.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if user is None or user.token_version != payload["ver"]:
        raise ServiceError(401, "Session is no longer valid")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise ServiceError(403, "Administrator access required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]
