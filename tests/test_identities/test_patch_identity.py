"""
PATCH /medverse-auth/internal/identities/{user_uuid}
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_email, random_login, random_uuid


pytestmark = [pytest.mark.identities]


ENDPOINT = "/medverse-auth/internal/identities/{user_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_patch_identity_login(internal_api, identity_factory):
    """Изменить login."""
    ident = identity_factory()
    new_login = random_login()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"login": new_login},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    assert resp.json()["login"] == new_login


@pytest.mark.smoke
def test_patch_identity_email(internal_api, identity_factory):
    """Изменить email."""
    ident = identity_factory()
    new_email = random_email()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"email": new_email},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    assert resp.json()["email"] == new_email


def test_patch_identity_status_false(internal_api, identity_factory):
    """Деактивация identity через status=false."""
    ident = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"status": False},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] is False


def test_patch_identity_role_uuid(internal_api, identity_factory):
    """Сменить роль."""
    ident = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"role_uuid": C.ROLE_SUPERADMIN_UUID},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    assert resp.json()["role_uuid"] == C.ROLE_SUPERADMIN_UUID


def test_patch_identity_password(internal_api, identity_factory):
    """Сменить пароль."""
    ident = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"password": "NewPassword123"},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200


def test_patch_identity_phone(internal_api, identity_factory):
    """Сменить phone."""
    ident = identity_factory()
    new_phone = "+79990001122"
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"phone": new_phone},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    assert resp.json()["phone"] == new_phone


def test_patch_identity_updated_date(internal_api, identity_factory):
    """date_updated заполняется после PATCH."""
    ident = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"login": random_login()},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 200
    assert resp.json().get("date_updated")


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_patch_identity_nonexistent(internal_api):
    """Несуществующий UUID → 404."""
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=random_uuid()),
        json={"login": random_login()},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_patch_identity_without_api_key(internal_api, identity_factory):
    """Без x_api_key → 401."""
    ident = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"login": random_login()},
        use_bearer=False,
    )
    assert resp.status_code == 401


@pytest.mark.negative
def test_patch_identity_invalid_api_key(internal_api, identity_factory):
    """Неверный x_api_key → 403."""
    ident = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"login": random_login()},
        use_bearer=False,
        use_api_key=True,
        headers={"x_api_key": "bad-key"},
    )
    assert resp.status_code == 403


@pytest.mark.negative
def test_patch_identity_duplicate_login(internal_api, identity_factory):
    """Смена login на занятый → 409."""
    a = identity_factory()
    b = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=b["user_uuid"]),
        json={"login": a["login"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 409


@pytest.mark.negative
def test_patch_identity_duplicate_email(internal_api, identity_factory):
    """Смена email на занятый → 409."""
    a = identity_factory()
    b = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=b["user_uuid"]),
        json={"email": a["email"]},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 409


@pytest.mark.negative
def test_patch_identity_nonexistent_role(internal_api, identity_factory):
    """Смена role_uuid на несуществующий → 404."""
    ident = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"role_uuid": random_uuid()},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_patch_identity_short_password(internal_api, identity_factory):
    """Пароль < 6 символов → 422."""
    ident = identity_factory()
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid=ident["user_uuid"]),
        json={"password": "123"},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_identity_invalid_uuid(internal_api):
    """Невалидный UUID в пути → 422."""
    resp = internal_api.patch(
        ENDPOINT.format(user_uuid="not-a-uuid"),
        json={"login": random_login()},
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 422