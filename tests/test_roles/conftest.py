"""Локальные фикстуры для тестов MedVerse Roles."""
import pytest

from tests.data import constants as C
from tests.data.test_data import build_perm_payload, build_role_payload
from utils.helpers import random_role_name
from utils.logger import log


@pytest.fixture
def any_role(role_factory):
    """Создаёт «одноразовую» роль, чистится автоматически после теста."""
    return role_factory()


@pytest.fixture
def role_with_perms(api, role_factory, service_factory):
    """
    Создаёт роль + даёт ей 1 право на сервис.
    Возвращает dict роли. Cleanup: perm удалится, потом роль.
    """
    role = role_factory()
    service = service_factory()

    resp = api.post(
        "/v1/perms",
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
        },
    )
    assert resp.status_code == 201, f"Не удалось создать perm: {resp.text}"
    perm_uuid = resp.json()["uuid"]

    yield role

    # Чистим perm, потом роль — perm_factory/role_factory сделают свою часть
    api.delete(f"/v1/perms/{perm_uuid}/hard")


@pytest.fixture
def superadmin_headers():
    """
    Заголовки для запросов, где нужен x_api_key (internal-эндпоинты).
    Bearer подставляется клиентом через фикстуру api.
    """
    return {}


@pytest.fixture
def existing_roles():
    """UUID стабильных ролей из БД (только для read-only проверок)."""
    return {
        "superadmin": C.ROLE_SUPERADMIN_UUID,
        "specialist": C.ROLE_SPECIALIST_UUID,
        "patient_other_company": C.ROLE_PATIENT_UUID,
    }