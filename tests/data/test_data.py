"""Генераторы тестовых данных и payload-билдеры."""
from typing import Any

from tests.data import constants as C
from utils.helpers import (
    random_email,
    random_login,
    random_phone,
    random_role_name,
    random_service_name,
    random_uuid,
)


def build_role_payload(
    *,
    name: str | None = None,
    description: str | None = "Auto-test role",
    is_active: bool = True,
    translations: dict[str, Any] | None = None,
) -> dict:
    payload: dict[str, Any] = {
        "name": name or random_role_name(),
        "is_active": is_active,
    }
    if description is not None:
        payload["description"] = description
    if translations is not None:
        payload["translations"] = translations
    return payload


def build_service_payload(
    *,
    name: str | None = None,
    url: str | None = None,
    translations: dict[str, Any] | None = None,
) -> dict:
    payload: dict[str, Any] = {"name": name or random_service_name()}
    if url is not None:
        payload["url"] = url
    if translations is not None:
        payload["translations"] = translations
    return payload


def build_perm_payload(
    *,
    role_uuid: str,
    service_uuid: str,
    permission_level: int = 3,
    url: str | None = None,
) -> dict:
    payload: dict[str, Any] = {
        "permission_level": permission_level,
        "role_uuid": role_uuid,
        "service_uuid": service_uuid,
    }
    if url is not None:
        payload["url"] = url
    return payload


def build_identity_payload(
    *,
    user_uuid: str | None = None,
    login: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    password: str = "Test123456",
    company_uuid: str = C.COMPANY_UUID,
    role_uuid: str = C.ROLE_SPECIALIST_UUID,
) -> dict:
    return {
        "uuid": user_uuid or random_uuid(),
        "login": login or random_login(),
        "email": email or random_email(),
        "phone": phone or random_phone(),
        "password": password,
        "company_uuid": company_uuid,
        "role_uuid": role_uuid,
    }