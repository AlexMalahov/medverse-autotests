"""
GET /medverse-auth/roles

Список ролей MedVerse с фильтрами и пагинацией.
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_role_name


pytestmark = [pytest.mark.roles]


ENDPOINT = "/medverse-auth/roles"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_list_roles_default(api):
    """Базовый вызов списка."""
    resp = api.get(ENDPOINT)
    assert resp.status_code == 200, f"Ожидали 200, получили {resp.status_code}: {resp.text}"
    data = resp.json()
    assert "current_page" in data
    assert "total_pages" in data
    assert "data" in data
    assert isinstance(data["data"], list)
    assert data["current_page"] == 1


@pytest.mark.smoke
def test_list_roles_contains_known_roles(api):
    """В списке (СуперАдмин) есть СуперАдминистратор и Специалист."""
    resp = api.get(ENDPOINT, params={"page_size": 100})
    assert resp.status_code == 200
    uuids = [r["uuid"] for r in resp.json()["data"]]
    assert C.ROLE_SUPERADMIN_UUID in uuids
    assert C.ROLE_SPECIALIST_UUID in uuids


def test_list_roles_pagination(api):
    """page=1, page_size=2 → не больше 2 элементов."""
    resp = api.get(ENDPOINT, params={"page": 1, "page_size": 2})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["data"]) <= 2


def test_list_roles_page_beyond_range(api):
    """Страница вне диапазона → 200 и пустой data."""
    resp = api.get(ENDPOINT, params={"page": 9999, "page_size": 10})
    assert resp.status_code == 200
    assert resp.json()["data"] == []


def test_list_roles_search_existing(api):
    """search по 'Специалист' находит роль."""
    resp = api.get(ENDPOINT, params={"search": "Специалист", "page_size": 100})
    assert resp.status_code == 200
    names = [r["name"] for r in resp.json()["data"]]
    assert C.ROLE_SPECIALIST_NAME in names


def test_list_roles_search_case_insensitive(api):
    """search — ILIKE (регистронезависимо)."""
    resp = api.get(ENDPOINT, params={"search": "специалист", "page_size": 100})
    assert resp.status_code == 200
    names = [r["name"] for r in resp.json()["data"]]
    assert C.ROLE_SPECIALIST_NAME in names


def test_list_roles_search_no_matches(api):
    """search с заведомо мусорной строкой → пустой список."""
    resp = api.get(ENDPOINT, params={"search": "ZZZ_No_Such_Role_XYZ_999", "page_size": 100})
    assert resp.status_code == 200
    assert resp.json()["data"] == []


def test_list_roles_include_translations(api):
    """include_translations=true — не ломает ответ."""
    resp = api.get(ENDPOINT, params={"include_translations": "true", "page_size": 5})
    assert resp.status_code == 200
    for role in resp.json()["data"]:
        assert "translations" in role


def test_list_roles_include_inactive(api):
    """include_inactive=true — возвращает также неактивные роли."""
    resp = api.get(ENDPOINT, params={"include_inactive": "true", "page_size": 100})
    assert resp.status_code == 200
    assert isinstance(resp.json()["data"], list)


@pytest.mark.smoke
def test_list_roles_created_role_visible(api, role_factory):
    """Свежесозданная роль появляется в списке."""
    role = role_factory(name=random_role_name("QA_Visible"))
    resp = api.get(ENDPOINT, params={"search": role["name"], "page_size": 100})
    assert resp.status_code == 200
    uuids = [r["uuid"] for r in resp.json()["data"]]
    assert role["uuid"] in uuids


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_list_roles_without_token(client):
    """Без Bearer-токена → 401/403."""
    resp = client.get(ENDPOINT, use_bearer=False)
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_list_roles_page_zero(api):
    """page=0 → 422 (minimum=1)."""
    resp = api.get(ENDPOINT, params={"page": 0})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_roles_page_size_zero(api):
    """page_size=0 → 422."""
    resp = api.get(ENDPOINT, params={"page_size": 0})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_roles_page_size_over_max(api):
    """page_size=101 → 422 (maximum=100)."""
    resp = api.get(ENDPOINT, params={"page_size": 101})
    assert resp.status_code == 422


@pytest.mark.negative
def test_list_roles_page_size_negative(api):
    """page_size=-1 → 422."""
    resp = api.get(ENDPOINT, params={"page_size": -1})
    assert resp.status_code == 422