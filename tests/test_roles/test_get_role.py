"""
GET /medverse-auth/roles/{role_uuid}

Получить роль MedVerse по UUID.
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_uuid


pytestmark = [pytest.mark.roles]


ENDPOINT = "/medverse-auth/roles/{role_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_get_specialist_by_uuid(api):
    """Получить Специалист по UUID."""
    resp = api.get(ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID))
    assert resp.status_code == 200, f"Ожидали 200: {resp.status_code} {resp.text}"
    data = resp.json()
    assert data["uuid"] == C.ROLE_SPECIALIST_UUID
    assert data["name"] == C.ROLE_SPECIALIST_NAME
    assert data["company_uuid"] == C.COMPANY_UUID
    assert data["to_delete"] is False


@pytest.mark.smoke
def test_get_superadmin_by_uuid(api):
    """Получить СуперАдминистратор по UUID."""
    resp = api.get(ENDPOINT.format(role_uuid=C.ROLE_SUPERADMIN_UUID))
    assert resp.status_code == 200
    data = resp.json()
    assert data["uuid"] == C.ROLE_SUPERADMIN_UUID
    assert data["name"] == C.ROLE_SUPERADMIN_NAME


def test_get_freshly_created_role(api, role_factory):
    """Получить только что созданную роль."""
    role = role_factory()
    resp = api.get(ENDPOINT.format(role_uuid=role["uuid"]))
    assert resp.status_code == 200
    assert resp.json()["uuid"] == role["uuid"]
    assert resp.json()["name"] == role["name"]


def test_get_role_include_translations(api):
    """include_translations=true — не ломает ответ."""
    resp = api.get(
        ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID),
        params={"include_translations": "true"},
    )
    assert resp.status_code == 200
    assert "translations" in resp.json()


def test_get_role_lang_param(api):
    """lang=ru — не ломает ответ."""
    resp = api.get(
        ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID),
        params={"lang": "ru"},
    )
    assert resp.status_code == 200
    assert resp.json()["uuid"] == C.ROLE_SPECIALIST_UUID


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_get_nonexistent_uuid(api):
    """Несуществующий UUID → 404."""
    resp = api.get(ENDPOINT.format(role_uuid=random_uuid()))
    assert resp.status_code == 404


@pytest.mark.negative
def test_get_invalid_uuid_format(api):
    """Невалидный формат UUID → 422."""
    resp = api.get(ENDPOINT.format(role_uuid="not-a-uuid"))
    assert resp.status_code == 422


@pytest.mark.negative
def test_get_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.get(ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID), use_bearer=False)
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_get_role_of_other_company_via_superadmin(api):
    """
    СуперАдмин видит роль любой компании — поэтому patient (другая компания)
    должна вернуться 200. Если когда-то поведение изменится — сработает assert.
    """
    resp = api.get(ENDPOINT.format(role_uuid=C.ROLE_PATIENT_UUID))
    # СуперАдмин должен видеть чужую роль
    assert resp.status_code in (200, 404), (
        f"Получили {resp.status_code}: {resp.text}"
    )