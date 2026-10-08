"""
DELETE /medverse-auth/services/{service_uuid}/hard

Только hard delete. Soft delete у сервисов нет.
"""
import pytest

from tests.data import constants as C
from tests.data.test_data import build_service_payload
from utils.helpers import random_uuid
from utils.logger import log


pytestmark = [pytest.mark.services]


ENDPOINT = "/medverse-auth/services/{service_uuid}/hard"


@pytest.fixture
def isolated_service(api):
    """Сервис, который тест создаёт сам и удаляет после."""
    payload = build_service_payload(name=f"QA_IsolatedSvc_{random_uuid()[:8]}")
    resp = api.post("/medverse-auth/services", json=payload)
    assert resp.status_code == 201, f"Setup fail: {resp.status_code} {resp.text}"
    svc = resp.json()

    yield svc

    try:
        api.delete(ENDPOINT.format(service_uuid=svc["uuid"]))
    except Exception as e:
        log.warning("Cleanup service %s: %s", svc["uuid"], e)


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_hard_delete_service_success(api, isolated_service):
    """Hard delete без perms → 200."""
    resp = api.delete(ENDPOINT.format(service_uuid=isolated_service["uuid"]))
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"

    # После удаления → 404
    r2 = api.get(f"/medverse-auth/services/{isolated_service['uuid']}")
    assert r2.status_code == 404


def test_hard_delete_not_in_list(api, isolated_service):
    """После hard delete сервис не в списке."""
    uuid = isolated_service["uuid"]
    api.delete(ENDPOINT.format(service_uuid=uuid))
    r = api.get("/medverse-auth/services", params={"page_size": 100})
    assert r.status_code == 200
    assert uuid not in [s["uuid"] for s in r.json()["data"]]


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.smoke
@pytest.mark.negative
def test_hard_delete_service_with_perms_conflict(api, existing_service_with_perms):
    """
    Сервис analytic имеет настроенные perms → hard delete = 409
    service_has_permissions.
    """
    resp = api.delete(ENDPOINT.format(service_uuid=existing_service_with_perms))
    assert resp.status_code == 409, f"{resp.status_code}: {resp.text}"
    assert (
        "service_has_permissions" in resp.text
        or "permissions" in resp.text.lower()
    )


@pytest.mark.negative
def test_hard_delete_service_fresh_perms_conflict(api, service_factory, role_factory):
    """Создали сервис, повесили perm, пробуем удалить → 409."""
    svc = service_factory()
    role = role_factory()

    perm_resp = api.post(
        "/v1/perms",
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": svc["uuid"],
        },
    )
    assert perm_resp.status_code == 201
    perm_uuid = perm_resp.json()["uuid"]

    try:
        resp = api.delete(ENDPOINT.format(service_uuid=svc["uuid"]))
        assert resp.status_code == 409, f"{resp.status_code}: {resp.text}"
    finally:
        # Убираем perm, чтобы cleanup мог удалить сервис
        api.delete(f"/v1/perms/{perm_uuid}/hard")


@pytest.mark.negative
def test_hard_delete_service_twice(api, isolated_service):
    """Повторный hard delete → 404."""
    uuid = isolated_service["uuid"]
    r1 = api.delete(ENDPOINT.format(service_uuid=uuid))
    assert r1.status_code == 200
    r2 = api.delete(ENDPOINT.format(service_uuid=uuid))
    assert r2.status_code == 404


@pytest.mark.negative
def test_hard_delete_service_nonexistent(api):
    """Несуществующий UUID → 404."""
    resp = api.delete(ENDPOINT.format(service_uuid=random_uuid()))
    assert resp.status_code == 404


@pytest.mark.negative
def test_hard_delete_service_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.delete(ENDPOINT.format(service_uuid="not-a-uuid"))
    assert resp.status_code == 422


@pytest.mark.negative
def test_hard_delete_service_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.delete(ENDPOINT.format(service_uuid=random_uuid()), use_bearer=False)
    assert resp.status_code in (401, 403)