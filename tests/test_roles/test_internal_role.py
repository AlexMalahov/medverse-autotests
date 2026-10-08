"""
GET /medverse-auth/internal/roles/{role_uuid}

Внутренний метод: только x_api_key, Bearer не используется.
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_uuid


pytestmark = [pytest.mark.roles]


ENDPOINT = "/medverse-auth/internal/roles/{role_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_internal_get_specialist_role(internal_api):
    """Получить роль Специалист по x_api_key."""
    resp = internal_api.get(
        ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID),
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200, f"Ожидали 200, получили {resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["uuid"] == C.ROLE_SPECIALIST_UUID
    assert data["name"] == C.ROLE_SPECIALIST_NAME
    assert data["company_uuid"] == C.COMPANY_UUID
    assert data["is_active"] is True
    assert data["to_delete"] is False
    assert data["translations"] == {}  # include_translations=false


@pytest.mark.smoke
def test_internal_get_superadmin_role(internal_api):
    """Получить роль СуперАдминистратор."""
    resp = internal_api.get(
        ENDPOINT.format(role_uuid=C.ROLE_SUPERADMIN_UUID),
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["uuid"] == C.ROLE_SUPERADMIN_UUID
    assert data["name"] == C.ROLE_SUPERADMIN_NAME


def test_internal_include_translations_true(internal_api):
    """include_translations=true → поле translations — dict."""
    resp = internal_api.get(
        ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID),
        params={"include_translations": "true"},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["translations"], (dict, list))


def test_internal_lang_param_does_not_break(internal_api):
    """lang зарезервирован и не должен ломать ответ."""
    resp = internal_api.get(
        ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID),
        params={"lang": "ru"},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    assert resp.json()["uuid"] == C.ROLE_SPECIALIST_UUID


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_internal_without_api_key(internal_api):
    """Без x_api_key → 401."""
    resp = internal_api.get(
        ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID),
        use_bearer=False,
    )
    assert resp.status_code == 401


@pytest.mark.negative
def test_internal_with_invalid_api_key(internal_api):
    """Неверный x_api_key → 403."""
    resp = internal_api.get(
        ENDPOINT.format(role_uuid=C.ROLE_SPECIALIST_UUID),
        use_bearer=False,
        use_api_key=True,
        headers={"x_api_key": "totally-invalid-key-xyz"},
    )
    assert resp.status_code == 403


@pytest.mark.negative
def test_internal_nonexistent_uuid(internal_api):
    """Несуществующий UUID → 404."""
    resp = internal_api.get(
        ENDPOINT.format(role_uuid=random_uuid()),
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 404, f"Ожидали 404, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_internal_invalid_uuid_format(internal_api):
    """Невалидный формат UUID → 422."""
    resp = internal_api.get(
        ENDPOINT.format(role_uuid="not-a-uuid"),
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 422