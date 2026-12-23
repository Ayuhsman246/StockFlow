from fastapi import APIRouter, Response

from backend.app.dependencies import DatabaseSession
from backend.app.models import User
from backend.app.routers.common import Pagination, RecordId
from backend.app.schemas.api import Page
from backend.app.schemas.user import AdminUserCreate, PasswordReset, UserRead, UserUpdate
from backend.app.security import AdminUser
from backend.app.services.catalog_service import get_record
from backend.app.services.user_service import create_user, list_users, reset_password, update_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=Page[UserRead])
def users(session: DatabaseSession, admin: AdminUser, paging: Pagination):
    return list_users(session, *paging)


@router.get("/{user_id}", response_model=UserRead)
def user(user_id: RecordId, session: DatabaseSession, admin: AdminUser):
    return get_record(session, User, user_id)


@router.post("", response_model=UserRead, status_code=201)
def add_user(data: AdminUserCreate, session: DatabaseSession, admin: AdminUser):
    return create_user(session, data, data.role)


@router.put("/{user_id}", response_model=UserRead)
def edit_user(user_id: RecordId, data: UserUpdate, session: DatabaseSession, admin: AdminUser):
    return update_user(session, user_id, data, admin.id)


@router.put("/{user_id}/password", status_code=204)
def change_password(user_id: RecordId, data: PasswordReset, session: DatabaseSession, admin: AdminUser):
    reset_password(session, user_id, data.password.get_secret_value())
    return Response(status_code=204)
