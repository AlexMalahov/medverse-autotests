"""
PATCH /medverse-auth/roles/{role_uuid}

Частичное обновление роли MedVerse.
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_role_name, random_uuid


pytestmark = [pytest.mark.roles]


ENDPOINT = "/medverse-auth/roles/{role_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_patch_role_name(api, role_factory):
    """Обновить имя роли."""
    role = role_factory()
    new_name = random_role_name("QA_Patched")
    resp = api.patch(ENDPOINT.format(role_uuid=role["uuid"]), json={"name": new_name})
    assert resp.status_code == 200, f"Ожидали 200: {resp.status_code} {resp.text}"
    assert resp.json()["name"] == new_name


@pytest.mark.smoke
def test_patch_role_description(api, role_factory):
    """Обновить описание."""
    role = role_factory()
    resp = api.patch(
        ENDPOINT.format(role_uuid=role["uuid"]),
        json={"description": "Updated description"},
    )
    assert resp.status_code == 200
    assert resp.json()["description"] == "Updated description"


def test_patch_role_description_null_clears(api, role_factory):
    """description=null очищает описание."""
    role = role_factory(description="Will be cleared")
    resp = api.patch(ENDPOINT.format(role_uuid=role["uuid"]), json={"description": None})
    assert resp.status_code == 200
    assert resp.json().get("description") in (None, "")


def test_patch_role_is_active(api, role_factory):
    """Деактивация роли через is_active=false."""
    role = role_factory(is_active=True)
    resp = api.patch(ENDPOINT.format(role_uuid=role["uuid"]), json={"is_active": False})
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False


def test_patch_role_only_name_does_not_change_company(api, role_factory):
    """PATCH не меняет company_uuid."""
    role = role_factory()
    resp = api.patch(
        ENDPOINT.format(role_uuid=role["uuid"]),
        json={"name": random_role_name("QA_NoCompChange")},
    )
    assert resp.status_code == 200
    assert resp.json()["company_uuid"] == role["company_uuid"] == C.COMPANY_UUID


def test_patch_role_translations_add_en(api, role_factory):
    """Добавление локализации en через PATCH."""
    role = role_factory()
    resp = api.patch(
        ENDPOINT.format(role_uuid=role["uuid"]),
        json={"translations": {"en": {"name": "QA_EN_Add", "description": "EN"}}},
    )
    assert resp.status_code == 200, f"Ожидали 200: {resp.status_code} {resp.text}"
    tr = resp.json().get("translations") or {}
    assert "en" in tr
    assert tr["en"]["name"] == "QA_EN_Add"


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_patch_role_empty_body(api, role_factory):
    """Пустое тело → 400."""
    role = role_factory()
    resp = api.patch(ENDPOINT.format(role_uuid=role["uuid"]), json={})
    assert resp.status_code == 400, f"Ожидали 400, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_patch_role_empty_name(api, role_factory):
    """name='' → 400/422."""
    role = role_factory()
    resp = api.patch(ENDPOINT.format(role_uuid=role["uuid"]), json={"name": ""})
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_patch_role_name_null(api, role_factory):
    """name=null → 400/422."""
    role = role_factory()
    resp = api.patch(ENDPOINT.format(role_uuid=role["uuid"]), json={"name": None})
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_patch_role_is_active_null(api, role_factory):
    """is_active=null → 422."""
    role = role_factory()
    resp = api.patch(ENDPOINT.format(role_uuid=role["uuid"]), json={"is_active": None})
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_role_forbidden_company_uuid(api, role_factory):
    """company_uuid в теле → 422."""
    role = role_factory()
    resp = api.patch(
        ENDPOINT.format(role_uuid=role["uuid"]),
        json={"company_uuid": C.COMPANY_UUID},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_role_duplicate_name(api, role_factory):
    """Смена name на уже существующее → 409."""
    role1 = role_factory()
    role2 = role_factory()
    resp = api.patch(
        ENDPOINT.format(role_uuid=role2["uuid"]),
        json={"name": role1["name"]},
    )
    assert resp.status_code == 409


@pytest.mark.negative
def test_patch_role_nonexistent(api):
    """Несуществующий UUID → 404."""
    resp = api.patch(
        ENDPOINT.format(role_uuid=random_uuid()),
        json={"name": random_role_name("QA_NotFound")},
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_patch_role_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.patch(
        ENDPOINT.format(role_uuid="not-a-uuid"),
        json={"name": random_role_name("QA_BadUuid")},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_role_without_token(client, role_factory):
    """Без Bearer → 401/403."""
    role = role_factory()
    resp = client.patch(
        ENDPOINT.format(role_uuid=role["uuid"]),
        json={"name": random_role_name("QA_NoAuth")},
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_patch_role_unknown_language(api, role_factory):
    """Неизвестный язык → 404."""
    role = role_factory()
    resp = api.patch(
        ENDPOINT.format(role_uuid=role["uuid"]),
        json={"translations": {"xx": {"name": "XX"}}},
    )
    assert resp.status_code == 404