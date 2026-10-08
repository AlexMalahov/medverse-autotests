"""
DELETE /v1/perms/{perm_uuid}/hard

Есть только hard delete (soft нет).
"""
import pytest

from tests.data.test_data import build_perm_payload
from utils.helpers import random_uuid
from utils.logger import log


pytestmark = [pytest.mark.perms]


ENDPOINT = "/v1/perms/{perm_uuid}/hard"


@pytest.fixture
def isolated_perm(api, role_and_service):
    """Право, которое тест сам создаёт и удаляет."""
    role, service = role_and_service
    payload = build_perm_payload(
        role_uuid=role["uuid"],
        service_uuid=service["uuid"],
        permission_level=2,
        url="/v1/isolated-delete-test",
    )
    resp = api.post("/v1/perms", json=payload)
    assert resp.status_code == 201, f"Setup fail: {resp.status_code} {resp.text}"
    perm = resp.json()

    yield perm

    try:
        api.delete(ENDPOINT.format(perm_uuid=perm["uuid"]))
    except Exception as e:
        log.warning("Cleanup perm %s: %s", perm["uuid"], e)


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_hard_delete_perm_success(api, isolated_perm):
    """Hard delete → 200."""
    resp = api.delete(ENDPOINT.format(perm_uuid=isolated_perm["uuid"]))
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"

    # После hard delete — 404 на GET
    r2 = api.get(f"/v1/perms/{isolated_perm['uuid']}")
    assert r2.status_code == 404


def test_hard_delete_then_list_not_contains(api, isolated_perm):
    """После hard delete право не в списке."""
    uuid = isolated_perm["uuid"]
    api.delete(ENDPOINT.format(perm_uuid=uuid))
    r = api.get("/v1/perms", params={"page_size": 100})
    assert r.status_code == 200
    assert uuid not in [p["uuid"] for p in r.json()["data"]]


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_hard_delete_twice(api, isolated_perm):
    """Повторный hard delete → 404."""
    uuid = isolated_perm["uuid"]
    r1 = api.delete(ENDPOINT.format(perm_uuid=uuid))
    assert r1.status_code == 200
    r2 = api.delete(ENDPOINT.format(perm_uuid=uuid))
    assert r2.status_code == 404


@pytest.mark.negative
def test_hard_delete_nonexistent(api):
    """Несуществующий UUID → 404."""
    resp = api.delete(ENDPOINT.format(perm_uuid=random_uuid()))
    assert resp.status_code == 404


@pytest.mark.negative
def test_hard_delete_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.delete(ENDPOINT.format(perm_uuid="not-a-uuid"))
    assert resp.status_code == 422


@pytest.mark.negative
def test_hard_delete_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.delete(ENDPOINT.format(perm_uuid=random_uuid()), use_bearer=False)
    assert resp.status_code in (401, 403)