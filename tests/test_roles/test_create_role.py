"""
POST /v1/roles

Создание роли MedVerse.
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_role_name, random_string


pytestmark = [pytest.mark.roles]


ENDPOINT = "/v1/roles"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_create_role_minimal(api, role_factory):
    """Создание роли только с name."""
    role = role_factory(name=random_role_name("QA_Min"))
    assert role["name"].startswith("QA_Min")
    assert role["to_delete"] is False
    assert role["is_active"] is True
    assert role["company_uuid"] == C.COMPANY_UUID
    assert role["date_created"]


@pytest.mark.smoke
def test_create_role_with_description(api, role_factory):
    """Роль с описанием."""
    role = role_factory(description="Auto-generated QA role")
    assert role["description"] == "Auto-generated QA role"


def test_create_role_inactive(api, role_factory):
    """is_active=false при создании."""
    role = role_factory(is_active=False)
    assert role["is_active"] is False


def test_create_role_with_translations_en(api, role_factory):
    """Создание с локализацией en."""
    role = role_factory(
        name=random_role_name("QA_En"),
        translations={"en": {"name": "QA_EN_Translation", "description": "EN desc"}},
    )
    # Сервер может вернуть translations как dict по коду языка
    translations = role.get("translations") or {}
    assert "en" in translations, f"Локализация en не сохранена: {translations}"
    assert translations["en"]["name"] == "QA_EN_Translation"


def test_create_role_with_multiple_translations(api, role_factory):
    """Создание с локализациями en+de."""
    role = role_factory(
        name=random_role_name("QA_Multi"),
        translations={
            "en": {"name": "QA_Multi_EN", "description": "EN"},
            "de": {"name": "QA_Multi_DE", "description": "DE"},
        },
    )
    translations = role.get("translations") or {}
    assert "en" in translations
    assert "de" in translations


def test_create_role_system_fields_from_token(api, role_factory):
    """company_uuid/created_by_uuid берутся из токена, не из тела."""
    role = role_factory()
    assert role["company_uuid"] == C.COMPANY_UUID


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_create_role_empty_name(api):
    """Пустое имя → 400."""
    resp = api.post(ENDPOINT, json={"name": ""})
    assert resp.status_code in (400, 422), f"Получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_role_name_only_whitespace(api):
    """Имя из пробелов → 400/422."""
    resp = api.post(ENDPOINT, json={"name": "   "})
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_create_role_missing_name(api):
    """Без name → 422."""
    resp = api.post(ENDPOINT, json={"description": "no name"})
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_role_duplicate_name_same_case(api, role_factory):
    """Дубль имени в компании → 409."""
    role = role_factory(name=random_role_name("QA_Dup"))
    resp = api.post(ENDPOINT, json={"name": role["name"]})
    assert resp.status_code == 409, f"Ожидали 409, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_role_duplicate_name_case_insensitive(api, role_factory):
    """Дубль имени без учёта регистра → 409."""
    role = role_factory(name=random_role_name("QA_CaseDup"))
    resp = api.post(ENDPOINT, json={"name": role["name"].upper()})
    assert resp.status_code == 409, f"Ожидали 409, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_role_duplicate_name_with_whitespace(api, role_factory):
    """Дубль имени с пробелами по краям → 409."""
    role = role_factory(name=random_role_name("QA_WsDup"))
    resp = api.post(ENDPOINT, json={"name": f"   {role['name']}   "})
    assert resp.status_code == 409, f"Ожидали 409, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_role_forbidden_company_uuid(api):
    """Попытка передать company_uuid в теле → 422 (extra=forbid)."""
    resp = api.post(
        ENDPOINT,
        json={"name": random_role_name("QA_Fb"), "company_uuid": C.COMPANY_UUID},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_role_forbidden_to_delete(api):
    """to_delete в теле → 422."""
    resp = api.post(
        ENDPOINT,
        json={"name": random_role_name("QA_Fb2"), "to_delete": True},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_role_forbidden_created_by(api):
    """created_by_uuid в теле → 422."""
    resp = api.post(
        ENDPOINT,
        json={"name": random_role_name("QA_Fb3"), "created_by_uuid": C.COMPANY_UUID},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_role_with_unknown_language(api):
    """Неизвестный язык локализации → 404."""
    resp = api.post(
        ENDPOINT,
        json={
            "name": random_role_name("QA_BadLang"),
            "translations": {"xx": {"name": "XX"}},
        },
    )
    assert resp.status_code == 404, f"Ожидали 404, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_role_with_empty_translation_name(api):
    """Пустое name в локализации → 400/422."""
    resp = api.post(
        ENDPOINT,
        json={
            "name": random_role_name("QA_EmptyTr"),
            "translations": {"en": {"name": ""}},
        },
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_create_role_without_token(client):
    """Без Bearer-токена → 401/403."""
    resp = client.post(ENDPOINT, json={"name": random_role_name("QA_NoAuth")}, use_bearer=False)
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_create_role_wrong_type_name_int_coerced(api):
    """
    Фактическое поведение сервера: Pydantic не в strict-режиме коэрсит
    int → str. name=<random_int> превращается в name='<random_int>' и
    роль создаётся (201).

    Используем уникальное случайное число, чтобы тест не конфликтовал
    с предыдущими запусками (409 role_already_exists).
    """
    import random
    unique_num = random.randint(10**9, 10**10 - 1)  # 10-значное уникальное
    expected_name = str(unique_num)

    resp = api.post(ENDPOINT, json={"name": unique_num})
    assert resp.status_code == 201, (
        f"Сервер коэрсит int→str (Pydantic non-strict), ожидали 201, "
        f"получили {resp.status_code}: {resp.text}"
    )
    data = resp.json()
    assert data["name"] == expected_name, (
        f"name должен был стать строкой '{expected_name}', "
        f"получили {data['name']!r}"
    )

    # Cleanup
    api.delete(f"/medverse-auth/roles/{data['uuid']}")
    api.delete(f"/medverse-auth/roles/{data['uuid']}/hard")


@pytest.mark.negative
def test_create_role_wrong_type_name_list(api):
    """name как список → 422 (Pydantic не может коэрсить list → str)."""
    resp = api.post(ENDPOINT, json={"name": ["not", "a", "string"]})
    assert resp.status_code == 422, (
        f"Ожидали 422, получили {resp.status_code}: {resp.text}"
    )


@pytest.mark.negative
def test_create_role_wrong_type_name_dict(api):
    """name как объект → 422."""
    resp = api.post(ENDPOINT, json={"name": {"nested": "value"}})
    assert resp.status_code == 422, (
        f"Ожидали 422, получили {resp.status_code}: {resp.text}"
    )


@pytest.mark.negative
def test_create_role_wrong_type_name_bool(api):
    """
    name как bool → 201 с коэрсией в 'True' (Pydantic non-strict).

    ВАЖНО: на сервере уже может существовать роль с name='True'
    (от предыдущих запусков). Тогда будет 409 — это валидный сценарий,
    фиксируем его тоже.
    """
    resp = api.post(ENDPOINT, json={"name": True})

    if resp.status_code == 409:
        # Уже существует — тоже валидно, поведение подтверждено
        assert "role_already_exists" in resp.text or "already exists" in resp.text
        return

    assert resp.status_code == 201, f"Получили {resp.status_code}: {resp.text}"
    data = resp.json()
    uuid = data["uuid"]
    try:
        assert data["name"] in ("True", "true")
    finally:
        api.delete(f"/medverse-auth/roles/{uuid}")
        api.delete(f"/medverse-auth/roles/{uuid}/hard")