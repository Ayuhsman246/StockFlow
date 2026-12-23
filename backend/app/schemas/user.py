from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, SecretStr

from backend.app.schemas.catalog import EmailText, ReadModel

Role = Literal["admin", "staff"]


class UserCreate(BaseModel):
    email: EmailText
    password: SecretStr = Field(min_length=12, max_length=128)


class UserRead(ReadModel):
    id: int
    email: str
    is_active: bool
    role: Role
    created_at: datetime


class AdminUserCreate(UserCreate):
    role: Role = "staff"


class UserUpdate(BaseModel):
    role: Role
    is_active: bool


class PasswordReset(BaseModel):
    password: SecretStr = Field(min_length=12, max_length=128)
