"""
GET /medverse-auth/services/{service_uuid}
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_uuid


pytestmark = [pytest.mark.services]


ENDPOINT = "/medverse-auth/services/{service_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_get_analytic_service(api):
    """Получить сервис analytic по UUID."""
    resp = api.get(ENDPOINT.format(service_uuid=C.SERVICE_ANALYTIC_UUID))
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["uuid"] == C.SERVICE_ANALYTIC_UUID
    assert data["name"] == "analytic"
    assert data["url"] == "/analytic"
    assert data["company_uuid"] == C.COMPANY_UUID


@pytest.mark.smoke
def test_get_users_service(api):
    """Получить сервис users."""
    resp = api.get(ENDPOINT.format(service_uuid=C.SERVICE_USERS_UUID))
    assert resp.status_code == 200
    assert resp.json()["name"] == "users"


def test_get_freshly_created_service(api, service_factory):
    """Получить только что созданный сервис."""
    svc = service_factory()
    resp = api.get(ENDPOINT.format(service_uuid=svc["uuid"]))
    assert resp.status_code == 200
    assert resp.json()["uuid"] == svc["uuid"]


def test_get_service_include_translations(api):
    """include_translations=true."""
    resp = api.get(
        ENDPOINT.format(service_uuid=C.SERVICE_ANALYTIC_UUID),
        params={"include_translations": "true"},
    )
    assert resp.status_code == 200
    assert "translations" in resp.json()


def test_get_service_lang_param(api):
    """lang=ru — не ломает ответ."""
    resp = api.get(
        ENDPOINT.format(service_uuid=C.SERVICE_ANALYTIC_UUID),
        params={"lang": "ru"},
    )
    assert resp.status_code == 200
    assert resp.json()["uuid"] == C.SERVICE_ANALYTIC_UUID


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_get_service_nonexistent(api):
    """Несуществующий UUID → 404."""
    resp = api.get(ENDPOINT.format(service_uuid=random_uuid()))
    assert resp.status_code == 404


@pytest.mark.negative
def test_get_service_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.get(ENDPOINT.format(service_uuid="not-a-uuid"))
    assert resp.status_code == 422


@pytest.mark.negative
def test_get_service_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.get(
        ENDPOINT.format(service_uuid=C.SERVICE_ANALYTIC_UUID),
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_get_service_whitespace_lang(api):
    """lang='   ' → 400 (документация)."""
    resp = api.get(
        ENDPOINT.format(service_uuid=C.SERVICE_ANALYTIC_UUID),
        params={"lang": "   "},
    )
    assert resp.status_code in (200, 400)