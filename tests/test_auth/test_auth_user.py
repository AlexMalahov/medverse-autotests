"""
POST /medverse-auth/auth-user/

Авторизация пользователя MedVerse по email и паролю.
Все тесты используют СВЕЖИЙ клиент, чтобы не портить session-фикстуры.
"""
import pytest

from config.settings import settings
from utils.helpers import assert_keys, random_email, random_string


pytestmark = [pytest.mark.auth]


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_login_success(fresh_client):
    """Успешный логин валидного пользователя возвращает пару токенов."""
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={
            "email": settings.test_user_email,
            "password": settings.test_user_password,
        },
        use_bearer=False,
    )
    assert resp.status_code == 200, f"Ожидали 200, получили {resp.status_code}: {resp.text}"

    data = resp.json()
    assert_keys(data, ["access_token", "refresh_token"])
    assert isinstance(data["access_token"], str) and data["access_token"]
    assert isinstance(data["refresh_token"], str) and data["refresh_token"]


@pytest.mark.smoke
def test_login_tokens_have_jwt_format(fresh_login):
    """Токены — корректные JWT (3 сегмента, разделённые точками)."""
    access = fresh_login["access_token"]
    refresh = fresh_login["refresh_token"]

    assert access.count(".") == 2, f"access_token не похож на JWT: {access[:60]}..."
    assert refresh.count(".") == 2, f"refresh_token не похож на JWT: {refresh[:60]}..."


def test_login_email_case_insensitive(fresh_client):
    """Email приводится к нижнему регистру сервером: EMAIL@x == email@x."""
    uppercase_email = settings.test_user_email.upper()
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={"email": uppercase_email, "password": settings.test_user_password},
        use_bearer=False,
    )
    assert resp.status_code == 200, (
        f"Логин с email в верхнем регистре должен работать: "
        f"{resp.status_code} {resp.text}"
    )


def test_login_email_trimmed(fresh_client):
    """Пробелы по краям email обрезаются сервером."""
    padded = f"   {settings.test_user_email}   "
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={"email": padded, "password": settings.test_user_password},
        use_bearer=False,
    )
    assert resp.status_code == 200, (
        f"Логин с email, обёрнутым в пробелы, должен работать: "
        f"{resp.status_code} {resp.text}"
    )


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_login_wrong_password(fresh_client):
    """Неверный пароль → 401 INVALID_CREDENTIALS."""
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={
            "email": settings.test_user_email,
            "password": random_string(20),
        },
        use_bearer=False,
    )
    assert resp.status_code == 401, f"Ожидали 401, получили {resp.status_code}: {resp.text}"

    detail = resp.json().get("detail", {})
    assert detail.get("code") == "INVALID_CREDENTIALS"


@pytest.mark.negative
def test_login_unknown_email(fresh_client):
    """
    Несуществующий email → 401 (не палим существование пользователя).
    Документация допускает 404; если сервер вернёт 404 — тест можно
    адаптировать, но безопаснее ожидать 401.
    """
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={"email": random_email(), "password": "AnyPassword123"},
        use_bearer=False,
    )
    assert resp.status_code in (401, 404), (
        f"Ожидали 401/404, получили {resp.status_code}: {resp.text}"
    )


@pytest.mark.negative
def test_login_empty_body(fresh_client):
    """Пустое тело → 422."""
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={},
        use_bearer=False,
    )
    assert resp.status_code == 422, f"Ожидали 422, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_login_missing_email(fresh_client):
    """Отсутствует email → 422."""
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={"password": "whatever"},
        use_bearer=False,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_login_missing_password(fresh_client):
    """Отсутствует password → 422."""
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={"email": settings.test_user_email},
        use_bearer=False,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_login_invalid_email_format(fresh_client):
    """Некорректный формат email → 422."""
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={"email": "not-an-email", "password": "whatever"},
        use_bearer=False,
    )
    assert resp.status_code == 422, f"Ожидали 422, получили {resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_login_empty_password(fresh_client):
    """Пустой пароль → 422 (minLength=1)."""
    resp = fresh_client.post(
        "/medverse-auth/auth-user/",
        json={"email": settings.test_user_email, "password": ""},
        use_bearer=False,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_login_wrong_method(fresh_client):
    """GET вместо POST → 405 Method Not Allowed."""
    resp = fresh_client.get("/medverse-auth/auth-user/", use_bearer=False)
    assert resp.status_code == 405