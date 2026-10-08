"""
POST /medverse-auth/internal/identities

Создать внутреннюю учётную запись. Доступ — x_api_key.
"""
import pytest

from tests.data import constants as C
from tests.data.test_data import build_identity_payload
from utils.helpers import random_email, random_login, random_phone, random_uuid


pytestmark = [pytest.mark.identities]


ENDPOINT = "/medverse-auth/internal/identities"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_create_identity_minimal(internal_api, identity_factory):
    """Создание identity с минимальными полями."""
    ident = identity_factory()
    assert ident["user_uuid"]
    assert ident["uuid"]  # UUID auth-записи
    assert ident["company_uuid"] == C.COMPANY_UUID
    assert ident["role_uuid"] == C.ROLE_SPECIALIST_UUID
    assert ident["status"] is True
    assert ident["date_created"]


@pytest.mark.smoke
def test_create_identity_with_custom_login(internal_api, identity_factory):
    """Создание с явным login."""
    login = random_login()
    ident = identity_factory(login=login)
    assert ident["login"] == login


def test_create_identity_with_custom_email(internal_api, identity_factory):
    """Создание с явным email."""
    email = random_email()
    ident = identity_factory(email=email)
    assert ident["email"] == email


def test_create_identity_with_superadmin_role(internal_api, identity_factory):
    """Создание с ролью СуперАдминистратора."""
    ident = identity_factory(role_uuid=C.ROLE_SUPERADMIN_UUID)
    assert ident["role_uuid"] == C.ROLE_SUPERADMIN_UUID


def test_create_identity_without_email_phone(internal_api):
    """Создание без email и phone — оба поля optional."""
    payload = {
        "uuid": random_uuid(),
        "login": random_login(),
        "password": "TestPass123",
        "company_uuid": C.COMPANY_UUID,
        "role_uuid": C.ROLE_SPECIALIST_UUID,
    }
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 201, f"{resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["login"] == payload["login"]

    # Cleanup
    internal_api.delete(
        f"/medverse-auth/internal/identities/{data['user_uuid']}",
        use_bearer=False,
        use_api_key=True,
    )


def test_create_identity_returns_status_true(internal_api, identity_factory):
    """По умолчанию status=true."""
    ident = identity_factory()
    assert ident["status"] is True


def test_create_identity_returns_date_created(internal_api, identity_factory):
    """date_created заполняется."""
    ident = identity_factory()
    assert ident["date_created"]


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_create_identity_without_api_key(internal_api):
    """Без x_api_key → 401."""
    payload = build_identity_payload()
    resp = internal_api.post(ENDPOINT, json=payload, use_bearer=False)
    assert resp.status_code == 401, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_identity_with_invalid_api_key(internal_api):
    """Неверный x_api_key → 403."""
    payload = build_identity_payload()
    resp = internal_api.post(
        ENDPOINT,
        json=payload,
        use_bearer=False,
        use_api_key=True,
        headers={"x_api_key": "totally-invalid-key-xyz"},
    )
    assert resp.status_code == 403


@pytest.mark.negative
def test_create_identity_duplicate_login(internal_api, identity_factory):
    """Дубль login → 409."""
    first = identity_factory()
    payload = build_identity_payload(login=first["login"])
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 409, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_identity_duplicate_email(internal_api, identity_factory):
    """Дубль email → 409."""
    first = identity_factory()
    payload = build_identity_payload(email=first["email"])
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 409


@pytest.mark.negative
def test_create_identity_duplicate_uuid(internal_api, identity_factory):
    """Дубль uuid → 409."""
    first = identity_factory()
    payload = build_identity_payload(user_uuid=first["user_uuid"])
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 409


@pytest.mark.negative
def test_create_identity_nonexistent_role(internal_api):
    """Несуществующая role_uuid → 404."""
    payload = build_identity_payload(role_uuid=random_uuid())
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 404, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_identity_nonexistent_company_accepted(internal_api):
    """
    НАЙДЕННЫЙ БАГ (расхождение с докой):
    POST /internal/identities НЕ валидирует существование company_uuid.
    Даже если company_uuid=<случайный>, сервер возвращает 201 и создаёт
    identity с этим company_uuid.

    По документации: «role_uuid не найден → 404»; логически сервер
    должен проверять, что role принадлежит этой company. Он не проверяет.

    Тест фиксирует фактическое поведение и делает cleanup.
    """
    fake_company = random_uuid()
    payload = build_identity_payload(company_uuid=fake_company)
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )

    # Фиксируем текущий факт
    assert resp.status_code == 201, (
        f"Ожидали 201 (текущее поведение сервера), получили {resp.status_code}: "
        f"{resp.text}"
    )
    data = resp.json()
    assert data["company_uuid"] == fake_company, (
        "Сервер должен был сохранить переданный company_uuid (коэрсия)"
    )

    # ОБЯЗАТЕЛЬНО чистим — иначе засоряем БД
    internal_api.delete(
        f"/medverse-auth/internal/identities/{data['user_uuid']}",
        use_bearer=False,
        use_api_key=True,
    )


@pytest.mark.negative
def test_create_identity_cross_company_role_mismatch(internal_api):
    """
    НАЙДЕННЫЙ БАГ: role_uuid из компании A + company_uuid из компании B
    принимаются без ошибки (201).

    Создаём identity с role=Специалист (компания MedVerse) и
    company_uuid=<случайный UUID>. Сервер не проверяет связку.
    """
    fake_company = random_uuid()
    payload = build_identity_payload(
        company_uuid=fake_company,
        role_uuid=C.ROLE_SPECIALIST_UUID,  # роль из MedVerse
    )
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 201, f"{resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["company_uuid"] == fake_company
    assert data["role_uuid"] == C.ROLE_SPECIALIST_UUID

    # Cleanup
    internal_api.delete(
        f"/medverse-auth/internal/identities/{data['user_uuid']}",
        use_bearer=False,
        use_api_key=True,
    )


@pytest.mark.negative
def test_create_identity_short_password(internal_api):
    """Пароль < 6 символов → 422."""
    payload = build_identity_payload(password="123")
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_identity_missing_uuid(internal_api):
    """Без uuid → 422."""
    payload = build_identity_payload()
    del payload["uuid"]
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_identity_missing_login(internal_api):
    """Без login → 422."""
    payload = build_identity_payload()
    del payload["login"]
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_identity_missing_password(internal_api):
    """Без password → 422."""
    payload = build_identity_payload()
    del payload["password"]
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_identity_missing_role_uuid(internal_api):
    """Без role_uuid → 422."""
    payload = build_identity_payload()
    del payload["role_uuid"]
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_identity_invalid_uuid_format(internal_api):
    """uuid не UUID → 422."""
    payload = build_identity_payload()
    payload["uuid"] = "not-a-uuid"
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_identity_invalid_email_format(internal_api):
    """email невалидный → 422."""
    payload = build_identity_payload()
    payload["email"] = "not-an-email"
    resp = internal_api.post(
        ENDPOINT, json=payload, use_bearer=False, use_api_key=True,
    )
    assert resp.status_code == 422