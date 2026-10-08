"""
GET /medverse-auth/refresh-token

Обновление пары access/refresh токенов по действующему refresh_token.
Доступ — по x_api_key, авторизация Bearer не используется.
"""
import pytest

from tests.api.endpoints import MedVerseEndpoints
from utils.helpers import assert_keys, random_string


pytestmark = [pytest.mark.auth]


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_refresh_success(client, fresh_login):
    """Валидный refresh_token → 200 + новая пара токенов."""
    resp = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": fresh_login["refresh_token"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200, f"Ожидали 200, получили {resp.status_code}: {resp.text}"

    data = resp.json()
    assert_keys(data, ["access_token", "refresh_token"])
    assert data["access_token"] and data["refresh_token"]


def test_refresh_returns_new_tokens(client, fresh_login):
    """Новые токены отличаются от старых (ротация)."""
    old_access = fresh_login["access_token"]
    old_refresh = fresh_login["refresh_token"]

    resp = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": old_refresh},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    new = resp.json()

    assert new["access_token"] != old_access, "access_token должен обновиться"
    assert new["refresh_token"] != old_refresh, "refresh_token должен обновиться (ротация)"


def test_refresh_new_access_is_valid(client, fresh_login):
    """Новый access_token работает в confirm-access."""
    r = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": fresh_login["refresh_token"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert r.status_code == 200
    new_access = r.json()["access_token"]

    r2 = client.get(
        MedVerseEndpoints.CONFIRM_ACCESS,
        params={"access_token": new_access},
        use_bearer=False,
        use_api_key=True,
    )
    assert r2.status_code == 200, f"Новый access_token не работает: {r2.text}"


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_refresh_old_token_blacklisted(client, fresh_login):
    """Старый refresh_token после успешного refresh становится невалидным (blacklist)."""
    old_refresh = fresh_login["refresh_token"]

    # 1) успешный refresh
    r1 = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": old_refresh},
        use_bearer=False,
        use_api_key=True,
    )
    assert r1.status_code == 200

    # 2) повторный refresh тем же старым токеном → должен упасть
    r2 = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": old_refresh},
        use_bearer=False,
        use_api_key=True,
    )
    assert r2.status_code == 401, (
        f"Старый refresh_token должен быть в blacklist, получили {r2.status_code}"
    )


@pytest.mark.negative
def test_refresh_invalid_token(client):
    """Мусорный refresh_token → 401."""
    resp = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": "not.a.valid.jwt"},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401, f"Ожидали 401, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_refresh_random_garbage(client):
    """Случайная строка → 401."""
    resp = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": random_string(120)},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401


@pytest.mark.negative
def test_refresh_without_token(client):
    """Без query-параметра refresh_token → 401 REFRESH_TOKEN_MISSING."""
    resp = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401, f"Ожидали 401, получили {resp.status_code}: {resp.text}"
    detail = resp.json().get("detail", {})
    assert detail.get("code") == "REFRESH_TOKEN_MISSING", f"Код: {detail}"


@pytest.mark.negative
def test_refresh_without_api_key(client_without_api_key, fresh_login):
    """Без x_api_key → 401/403."""
    resp = client_without_api_key.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": fresh_login["refresh_token"]},
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_refresh_with_invalid_api_key(client, fresh_login):
    """Неверный x_api_key → 403."""
    resp = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": fresh_login["refresh_token"]},
        use_bearer=False,
        use_api_key=True,
        headers={"x_api_key": "invalid-key-12345"},
    )
    assert resp.status_code == 403


@pytest.mark.negative
def test_refresh_access_token_instead_of_refresh(client, fresh_login):
    """Передача access_token вместо refresh_token → 401."""
    resp = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": fresh_login["access_token"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401, (
        f"access_token не должен приниматься как refresh_token: {resp.status_code}"
    )