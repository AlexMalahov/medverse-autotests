"""Pydantic-схемы для валидации ответов MedVerse."""
from typing import Any, Optional
from pydantic import BaseModel, Field


class TokensResponse(BaseModel):
    access_token: str
    refresh_token: str


class RoleCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    is_active: bool = True
    translations: Optional[dict[str, Any]] = None


class RoleResponse(BaseModel):
    uuid: str
    name: str
    description: Optional[str] = None
    to_delete: bool
    is_active: bool
    company_uuid: str
    date_created: str
    translations: Optional[dict[str, Any]] = {}


class RoleListResponse(BaseModel):
    current_page: int
    total_pages: int
    data: list[RoleResponse] = Field(default_factory=list)


class PermCreateRequest(BaseModel):
    permission_level: int = Field(..., ge=1, le=5)
    role_uuid: str
    service_uuid: str
    url: Optional[str] = None


class PermResponse(BaseModel):
    uuid: str
    permission_level: int
    role_uuid: str
    service_uuid: str
    service_name: Optional[str] = None
    url: Optional[str] = None
    company_uuid: str
    created_by_uuid: Optional[str] = None
    updated_by_uuid: Optional[str] = None
    date_created: str
    date_updated: Optional[str] = None


class PermListResponse(BaseModel):
    current_page: int
    total_pages: int
    total_count: int
    page_size: int
    data: list[PermResponse] = Field(default_factory=list)


class ServiceCreateRequest(BaseModel):
    name: str
    url: Optional[str] = None
    translations: Optional[dict[str, Any]] = None


class ServiceResponse(BaseModel):
    uuid: str
    name: str
    url: Optional[str] = None
    created_by_uuid: Optional[str] = None
    updated_by_uuid: Optional[str] = None
    date_created: str
    company_uuid: str
    translations: Optional[dict[str, Any]] = {}


class ServiceListResponse(BaseModel):
    current_page: int
    total_pages: int
    data: list[ServiceResponse] = Field(default_factory=list)


class IdentityCreateRequest(BaseModel):
    uuid: str
    login: str
    email: Optional[str] = None
    phone: Optional[str] = None
    password: str
    company_uuid: str
    role_uuid: str


class IdentityResponse(BaseModel):
    uuid: str
    user_uuid: str
    login: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company_uuid: str
    role_uuid: str
    last_login: Optional[str] = None
    reset_code: Optional[str] = None
    status: bool
    date_created: str
    date_updated: Optional[str] = None