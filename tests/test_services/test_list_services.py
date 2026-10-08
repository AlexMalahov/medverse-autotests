"""
GET /medverse-auth/services

Список сервисов. Всегда ограничен компанией токена.
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_service_name


pytestmark = [pytest.mark.services]


ENDPOINT = "/medverse-auth/services"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_list_services_default(api):
    """Базовый вызов списка."""
    resp = api.get(ENDPOINT)
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    data = resp.json()
    assert "current_page" in data
    assert "total_pages" in data
    assert isinstance(data["data"], list)


@pytest.mark.smoke
def test_list_services_only_own_company(api):
    """Все сервисы принадлежат компании токена."""
    resp = api.get(ENDPOINT, params={"page_size": 100})
    assert resp.status_code == 200
    for svc in resp.json()["data"]:
        assert svc["company_uuid"] == C.COMPANY_UUID


def test_list_services_contains_known(api):
    """Известные сервисы из БД в списке."""
    resp = api.get(ENDPOINT, params={"page_size": 100})
    assert resp.status_code == 200
    uuids = [s["uuid"] for s in resp.json()["data"]]
    assert C.SERVICE_ANALYTIC_UUID in uuids
    assert C.SERVICE_USERS_UUID in uuids


def test_list_services_pagination(api):
    """Пагинация: page_size=2."""
    resp = api.get(ENDPOINT, params={"page": 1, "page_size": 2})
    assert resp.status_code == 200
    assert len(resp.json()["data"]) <= 2


def test_list_services_page_beyond_range(api):
    """Страница вне диапазона → 200 + пустой data."""
    resp = api.get(ENDPOINT, params={"page": 9999, "page_size": 10})
    assert resp.status_code == 200
    assert resp.json()["data"] == []


def test_list_services_search_existing(api):
    """search по 'analytic'."""
    resp = api.get(ENDPOINT, params={"search": "analytic", "page_size": 100})
    assert resp.status_code == 200
    names = [s["name"] for s in resp.json()["data"]]
    assert "analytic" in names


def test_list_services_search_case_insensitive(api):
    """search — ILIKE."""
    resp = api.get(ENDPOINT, params={"search": "ANALYTIC", "page_size": 100})
    assert resp.status_code == 200
    names = [s["name"].lower() for s in resp.json()["data"]]
    assert "analytic" in names


def test_list_services_search_no_matches(api):
    """Мусорный search → пустой data."""
    resp = api.get(
        ENDPOINT,
        params={"search": "ZZZ_no_such_service_9999", "page_size": 100},
    )
    assert resp.status_code == 200
    assert resp.json()["data"] == []


def test_list_services_include_translations(api):
    """include_translations=true — не ломает ответ."""
    resp = api.get(ENDPOINT, params={"include_translations": "true", "page_size": 5})
    assert resp.status_code == 200
    for svc in resp.json()["data"]:
        assert "translations" in svc


def test_list_services_created_visible(api, service_factory):
    """Свежесозданный сервис появляется в списке."""
    svc = service_factory(name=random_service_name("QA_Visible"))
    resp = api.get(ENDPOINT, params={"search": svc["name"], "page_size": 100})
    assert resp.status_code == 200
    uuids = [s["uuid"] for s in resp.json()["data"]]
    assert svc["uuid"] in uuids


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_list_services_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.get(ENDPOINT, use_bearer=False)
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_list_services_page_zero(api):
    """page=0 → 422."""
    resp = api.get(ENDPOINT, params={"page": 0})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_services_page_size_zero(api):
    """page_size=0 → 422."""
    resp = api.get(ENDPOINT, params={"page_size": 0})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_services_page_size_over_max(api):
    """page_size=101 → 422."""
    resp = api.get(ENDPOINT, params={"page_size": 101})
    assert resp.status_code == 422