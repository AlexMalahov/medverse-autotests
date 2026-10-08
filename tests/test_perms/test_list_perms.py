"""
GET /v1/perms

Список прав MedVerse с фильтрами и пагинацией.
ВАЖНО: всегда ограничен компанией токена (даже для суперадмина).
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_uuid


pytestmark = [pytest.mark.perms]


ENDPOINT = "/v1/perms"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_list_perms_default(api):
    """Базовый вызов списка."""
    resp = api.get(ENDPOINT)
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    data = resp.json()
    assert "current_page" in data
    assert "total_pages" in data
    assert "total_count" in data
    assert "page_size" in data
    assert isinstance(data["data"], list)


@pytest.mark.smoke
def test_list_perms_only_own_company(api):
    """Все права в списке принадлежат компании токена."""
    resp = api.get(ENDPOINT, params={"page_size": 100})
    assert resp.status_code == 200
    for perm in resp.json()["data"]:
        assert perm["company_uuid"] == C.COMPANY_UUID


def test_list_perms_pagination_page_size_2(api):
    """page=1, page_size=2 → <=2 элемента."""
    resp = api.get(ENDPOINT, params={"page": 1, "page_size": 2})
    assert resp.status_code == 200
    assert len(resp.json()["data"]) <= 2


def test_list_perms_page_beyond_range(api):
    """Страница вне диапазона → пустой data."""
    resp = api.get(ENDPOINT, params={"page": 9999, "page_size": 10})
    assert resp.status_code == 200
    assert resp.json()["data"] == []


def test_list_perms_filter_by_role_uuid(api, perm_on_role):
    """Фильтр role_uuid возвращает только права этой роли."""
    role_uuid = perm_on_role["_role_uuid"]
    resp = api.get(ENDPOINT, params={"role_uuid": role_uuid, "page_size": 100})
    assert resp.status_code == 200
    for perm in resp.json()["data"]:
        assert perm["role_uuid"] == role_uuid


def test_list_perms_filter_by_service_uuid(api, perm_on_role):
    """Фильтр service_uuid."""
    service_uuid = perm_on_role["_service_uuid"]
    resp = api.get(ENDPOINT, params={"service_uuid": service_uuid, "page_size": 100})
    assert resp.status_code == 200
    for perm in resp.json()["data"]:
        assert perm["service_uuid"] == service_uuid


def test_list_perms_filter_min_level(api, role_and_service, perm_factory):
    """min_level=3 не возвращает права с уровнем <3."""
    role, service = role_and_service
    p1 = perm_factory(role_uuid=role["uuid"], service_uuid=service["uuid"], permission_level=1)
    p2 = perm_factory(
        role_uuid=role["uuid"], service_uuid=service["uuid"],
        permission_level=4, url="/v1/test-4",
    )

    resp = api.get(ENDPOINT, params={"min_level": 3, "page_size": 100})
    assert resp.status_code == 200
    for perm in resp.json()["data"]:
        assert perm["permission_level"] >= 3


def test_list_perms_search_by_service_name(api):
    """search по service_name (ILIKE)."""
    resp = api.get(ENDPOINT, params={"search": "analytic", "page_size": 100})
    assert resp.status_code == 200
    for perm in resp.json()["data"]:
        assert "analytic" in (perm.get("service_name") or "").lower()


def test_list_perms_search_no_matches(api):
    """Мусорный search → пустой data."""
    resp = api.get(ENDPOINT, params={"search": "ZZZ_no_such_service_9999", "page_size": 100})
    assert resp.status_code == 200
    assert resp.json()["data"] == []


def test_list_perms_contains_known(api):
    """Известное право 7448c4f9... (analytic для specialist) в списке."""
    resp = api.get(ENDPOINT, params={"page_size": 100})
    assert resp.status_code == 200
    uuids = [p["uuid"] for p in resp.json()["data"]]
    assert C.PERM_ANALYTIC_FOR_SPECIALIST_UUID in uuids


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_list_perms_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.get(ENDPOINT, use_bearer=False)
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_list_perms_page_zero(api):
    """page=0 → 422."""
    resp = api.get(ENDPOINT, params={"page": 0})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_perms_page_size_zero(api):
    """page_size=0 → 422."""
    resp = api.get(ENDPOINT, params={"page_size": 0})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_perms_page_size_over_max(api):
    """page_size=101 → 422."""
    resp = api.get(ENDPOINT, params={"page_size": 101})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_perms_min_level_zero(api):
    """min_level=0 → 422 (minimum=1)."""
    resp = api.get(ENDPOINT, params={"min_level": 0})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_perms_min_level_above_5(api):
    """min_level=6 → 422."""
    resp = api.get(ENDPOINT, params={"min_level": 6})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_perms_invalid_uuid_filter(api):
    """role_uuid невалидного формата → 422."""
    resp = api.get(ENDPOINT, params={"role_uuid": "not-a-uuid"})
    assert resp.status_code == 422