"""
GET /medverse-auth/confirm-access

Подтверждение access token MedVerse. Доступ — по заголовку x_api_key.
Возвращает актуальные данные доступа пользователя.
"""
import pytest

from tests.api.endpoints import MedVerseEndpoints
from tests.data import constants as C
from utils.helpers import assert_keys, random_string


pytestmark = [pytest.mark.auth]


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_confirm_access_success(client, access_token):
    """Валидный access_token → 200 + расшифровка JWT."""
    resp = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": access_token},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200, f"Ожидали 200, получили {resp.status_code}: {resp.text}"

    data = resp.json()
    assert_keys(data, ["sub", "exp", "company_uuid", "role_uuid", "role_name"])


@pytest.mark.smoke
def test_confirm_access_returns_actual_company(client, access_token):
    """company_uuid из confirm-access должен совпадать с компанией токена."""
    resp = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": access_token},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    assert resp.json()["company_uuid"] == C.COMPANY_UUID


def test_confirm_access_returns_superadmin_role(client, access_token):
    """
    Роль в токене — СуперАдминистратор.
    Сравнение регистронезависимое: сервер нормализует role_name
    (в JWT-пейлоаде приходит в lowercase: 'суперадминистратор').
    """
    resp = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": access_token},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["role_uuid"] == C.ROLE_SUPERADMIN_UUID
    assert data["role_name"].lower() == C.ROLE_SUPERADMIN_NAME.lower(), (
        f"role_name: сервер отдал '{data['role_name']}', "
        f"ожидали '{C.ROLE_SUPERADMIN_NAME}' (без учёта регистра)"
    )


def test_confirm_access_permissions_is_dict(client, access_token):
    """permissions — словарь {service_name: level}."""
    resp = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": access_token},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    perms = resp.json().get("permissions")
    if perms is not None:
        assert isinstance(perms, dict)
        for k, v in perms.items():
            assert isinstance(k, str)
            assert isinstance(v, int)


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_confirm_access_without_api_key(client_without_api_key, access_token):
    """Без x_api_key → 401/403."""
    resp = client_without_api_key.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": access_token},
        use_bearer=False,
    )
    assert resp.status_code in (401, 403), (
        f"Ожидали 401/403, получили {resp.status_code}: {resp.text}"
    )


@pytest.mark.negative
def test_confirm_access_invalid_api_key(client, access_token):
    """Некорректный x_api_key → 403."""
    resp = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": access_token},
        use_bearer=False,
        use_api_key=True,
        headers={"x_api_key": "totally-invalid-key"},
    )
    assert resp.status_code == 403, f"Ожидали 403, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_confirm_access_invalid_token(client):
    """Невалидный access_token → 401."""
    resp = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": "not.a.valid.jwt"},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401, f"Ожидали 401, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_confirm_access_without_token(client):
    """
    Без query-параметра access_token → 401 ACCESS_TOKEN_MISSING.
    (Сервер использует свою схему валидации, а не Pydantic-422.)
    """
    resp = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401, f"Ожидали 401, получили {resp.status_code}: {resp.text}"
    detail = resp.json().get("detail", {})
    assert detail.get("code") == "ACCESS_TOKEN_MISSING", (
        f"Ожидали код ACCESS_TOKEN_MISSING, получили: {detail}"
    )


@pytest.mark.negative
def test_confirm_access_random_garbage(client):
    """Мусорный токен → 401."""
    resp = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": random_string(80)},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401