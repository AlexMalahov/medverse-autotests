"""
GET /v1/perms/{perm_uuid}
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_uuid


pytestmark = [pytest.mark.perms]


ENDPOINT = "/v1/perms/{perm_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_get_known_perm(api):
    """Известное право 7448c4f9 (analytic для specialist)."""
    resp = api.get(ENDPOINT.format(perm_uuid=C.PERM_ANALYTIC_FOR_SPECIALIST_UUID))
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["uuid"] == C.PERM_ANALYTIC_FOR_SPECIALIST_UUID
    assert data["permission_level"] == 4
    assert data["role_uuid"] == C.ROLE_SPECIALIST_UUID
    assert data["service_name"] == "analytic"
    assert data["company_uuid"] == C.COMPANY_UUID


def test_get_freshly_created_perm(api, perm_on_role):
    """Получить только что созданное право."""
    uuid = perm_on_role["uuid"]
    resp = api.get(ENDPOINT.format(perm_uuid=uuid))
    assert resp.status_code == 200
    data = resp.json()
    assert data["uuid"] == uuid
    assert data["permission_level"] == 2


def test_get_perm_returns_created_by(api, perm_on_role):
    """Созданное право содержит created_by_uuid."""
    resp = api.get(ENDPOINT.format(perm_uuid=perm_on_role["uuid"]))
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("created_by_uuid"), "created_by_uuid должен быть заполнен"


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_get_perm_nonexistent(api):
    """Несуществующий UUID → 404."""
    resp = api.get(ENDPOINT.format(perm_uuid=random_uuid()))
    assert resp.status_code == 404


@pytest.mark.negative
def test_get_perm_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.get(ENDPOINT.format(perm_uuid="not-a-uuid"))
    assert resp.status_code == 422


@pytest.mark.negative
def test_get_perm_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.get(
        ENDPOINT.format(perm_uuid=C.PERM_ANALYTIC_FOR_SPECIALIST_UUID),
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)