from fastapi import APIRouter, status
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated
from fastapi import Depends

from backend.app.config import get_settings
from backend.app.dependencies import DatabaseSession
from backend.app.rate_limit import limit_login_attempts
from backend.app.schemas.api import LoginRequest, TokenResponse
from backend.app.schemas.user import UserCreate, UserRead
from backend.app.security import CurrentUser, issue_token, signing_key
from backend.app.services.auth_service import authenticate, revoke_sessions
from backend.app.services.errors import ServiceError
from backend.app.services.user_service import create_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, session: DatabaseSession):
    if not get_settings().allow_registration:
        raise ServiceError(403, "Registration is disabled")
    return create_user(session, data)


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(limit_login_attempts)])
def login(data: LoginRequest, session: DatabaseSession):
    signing_key()
    user = authenticate(session, data)
    return TokenResponse(access_token=issue_token(user))


@router.post("/token", response_model=TokenResponse, dependencies=[Depends(limit_login_attempts)])
def token(session: DatabaseSession, form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    signing_key()
    try:
        data = LoginRequest(email=form.username, password=form.password)
    except ValueError as exc:
        raise ServiceError(401, "Invalid email or password") from exc
    return TokenResponse(access_token=issue_token(authenticate(session, data)))


@router.post("/logout", status_code=204)
def logout(session: DatabaseSession, user: CurrentUser):
    revoke_sessions(session, user.id)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    return user
