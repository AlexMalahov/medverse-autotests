"""Локальные фикстуры для тестов MedVerse Perms."""
import pytest

from tests.data import constants as C


@pytest.fixture
def role_and_service(role_factory, service_factory):
    """
    Пара (role, service) в одной компании — базис для создания права.
    Обе сущности чистятся автоматически.
    """
    role = role_factory()
    service = service_factory()
    return role, service


@pytest.fixture
def perm_on_role(api, role_and_service, perm_factory):
    """
    Готовое право на паре (role, service).
    Возвращает dict с полями perm + role_uuid + service_uuid.
    """
    role, service = role_and_service
    perm = perm_factory(
        role_uuid=role["uuid"],
        service_uuid=service["uuid"],
        permission_level=2,
    )
    perm["_role_uuid"] = role["uuid"]
    perm["_service_uuid"] = service["uuid"]
    return perm


@pytest.fixture
def known_perm_uuid():
    """UUID существующего права из БД (read-only)."""
    return C.PERM_ANALYTIC_FOR_SPECIALIST_UUID


@pytest.fixture
def known_perm_uuid_superadmin():
    """UUID существующего права СуперАдминистратора."""
    return C.PERM_USERS_FOR_SUPERADMIN_UUID