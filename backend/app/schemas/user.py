from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


UserRole = Literal["admin", "user", "super_admin", "contributor"]


class UserAdminSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    role: UserRole
    must_change_password: bool
    created_at: datetime


class UserListResponse(BaseModel):
    users: list[UserAdminSchema]
    total: int


class UpdateUserRoleRequest(BaseModel):
    role: UserRole = Field(..., description="New role to assign to the user")
