"""
GET /medverse-auth/logout

Завершение refresh-сессии пользователя. Доступ по x_api_key.
"""
import pytest

from config.settings import settings

from tests.api.endpoints import MedVerseEndpoints


pytestmark = [pytest.mark.auth]


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_logout_success(client, fresh_login):
    """Успешный logout → 204."""
    resp = client.get(
        MedVerseEndpoints.LOGOUT,
        params={
            "access_token": fresh_login["access_token"],
            "refresh_token": fresh_login["refresh_token"],
        },
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 204, f"Ожидали 204, получили {resp.status_code}: {resp.text}"


def test_refresh_after_logout_fails(client, fresh_login):
    """После logout refresh_token больше не работает (401)."""
    # 1) logout
    r1 = client.get(
        MedVerseEndpoints.LOGOUT,
        params={
            "access_token": fresh_login["access_token"],
            "refresh_token": fresh_login["refresh_token"],
        },
        use_bearer=False,
        use_api_key=True,
    )
    assert r1.status_code == 204

    # 2) пытаемся обновить — должно упасть
    r2 = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": fresh_login["refresh_token"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert r2.status_code == 401, (
        f"После logout refresh должен падать 401, получили {r2.status_code}"
    )


def test_logout_is_idempotent_returns_401(client, fresh_login):
    """Повторный logout тем же refresh_token → 401 (сессия уже отозвана)."""
    tokens = {
        "access_token": fresh_login["access_token"],
        "refresh_token": fresh_login["refresh_token"],
    }

    r1 = client.get(
        MedVerseEndpoints.LOGOUT,
        params=tokens,
        use_bearer=False,
        use_api_key=True,
    )
    assert r1.status_code == 204

    r2 = client.get(
        MedVerseEndpoints.LOGOUT,
        params=tokens,
        use_bearer=False,
        use_api_key=True,
    )
    assert r2.status_code == 401


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_logout_without_tokens(client):
    """Без query-параметров → 401 ACCESS_TOKEN_MISSING."""
    resp = client.get(
        MedVerseEndpoints.LOGOUT,
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401, f"Ожидали 401, получили {resp.status_code}: {resp.text}"
    detail = resp.json().get("detail", {})
    assert detail.get("code") == "ACCESS_TOKEN_MISSING", f"Код: {detail}"


@pytest.mark.negative
def test_logout_only_access_token(client, fresh_login):
    """
    Только access_token без refresh_token → 401 REFRESH_TOKEN_MISSING.
    (Сервер использует свою схему валидации — не Pydantic-422.)
    """
    resp = client.get(
        MedVerseEndpoints.LOGOUT,
        params={"access_token": fresh_login["access_token"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401, f"Ожидали 401, получили {resp.status_code}: {resp.text}"
    detail = resp.json().get("detail", {})
    assert detail.get("code") == "REFRESH_TOKEN_MISSING", f"Код: {detail}"


@pytest.mark.negative
def test_logout_only_refresh_token(client, fresh_login):
    """
    Только refresh_token без access_token → 401 ACCESS_TOKEN_MISSING.
    """
    resp = client.get(
        MedVerseEndpoints.LOGOUT,
        params={"refresh_token": fresh_login["refresh_token"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 401, f"Ожидали 401, получили {resp.status_code}: {resp.text}"
    detail = resp.json().get("detail", {})
    assert detail.get("code") == "ACCESS_TOKEN_MISSING", f"Код: {detail}"


@pytest.mark.negative
def test_logout_without_api_key(client_without_api_key, fresh_login):
    """Без x_api_key → 401/403."""
    resp = client_without_api_key.get(
        MedVerseEndpoints.LOGOUT,
        params={
            "access_token": fresh_login["access_token"],
            "refresh_token": fresh_login["refresh_token"],
        },
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_logout_with_invalid_api_key(client, fresh_login):
    """Неверный x_api_key → 403."""
    resp = client.get(
        MedVerseEndpoints.LOGOUT,
        params={
            "access_token": fresh_login["access_token"],
            "refresh_token": fresh_login["refresh_token"],
        },
        use_bearer=False,
        use_api_key=True,
        headers={"x_api_key": "invalid-key-xyz"},
    )
    assert resp.status_code == 403


@pytest.mark.negative
def test_logout_mixed_session_tokens(client, fresh_login, fresh_client):
    """
    Фактическое поведение сервера: проверяется только совпадение sub
    (пользователя), а не связка access↔refresh из одной сессии.

    Если смешать access из сессии A и refresh из сессии B того же пользователя,
    logout возвращает 204 и отзывает сессию B. Фиксируем это как контракт.
    """
    # 1) Делаем второй логин тем же пользователем (другой клиент / другая сессия)
    resp2 = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={
            "email": settings.test_user_email,
            "password": settings.test_user_password,
        },
        use_bearer=False,
    )
    assert resp2.status_code == 200
    other_tokens = resp2.json()
    assert other_tokens["refresh_token"] != fresh_login["refresh_token"]

    # 2) Смешиваем: access от fresh_login, refresh от other_tokens
    r = client.get(
        MedVerseEndpoints.LOGOUT,
        params={
            "access_token": fresh_login["access_token"],
            "refresh_token": other_tokens["refresh_token"],
        },
        use_bearer=False,
        use_api_key=True,
    )
    assert r.status_code == 204, (
        f"Сервер принимает смешивание (sub совпадает), ожидали 204, "
        f"получили {r.status_code}: {r.text}"
    )

    # 3) Refresh из other_tokens должен быть отозван
    r2 = client.get(
        MedVerseEndpoints.REFRESH_TOKEN,
        params={"refresh_token": other_tokens["refresh_token"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert r2.status_code == 401, (
        f"После logout refresh второй сессии должен быть отозван, "
        f"получили {r2.status_code}: {r2.text}"
    )