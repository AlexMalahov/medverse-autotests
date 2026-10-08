"""
DELETE /medverse-auth/roles/{role_uuid}       — soft delete
DELETE /medverse-auth/roles/{role_uuid}/hard  — hard delete
"""
import pytest

from tests.data import constants as C
from tests.data.test_data import build_role_payload
from utils.helpers import random_uuid
from utils.logger import log


pytestmark = [pytest.mark.roles]


SOFT = "/medverse-auth/roles/{role_uuid}"
HARD = "/medverse-auth/roles/{role_uuid}/hard"


@pytest.fixture
def isolated_role(api):
    """Роль, которую тест создаёт и удаляет сам (без общего role_factory)."""
    payload = build_role_payload(description="Isolated for delete tests")
    resp = api.post("/v1/roles", json=payload)
    assert resp.status_code == 201, f"Setup fail: {resp.status_code} {resp.text}"
    role = resp.json()

    yield role

    # Чистим если осталось (best-effort)
    try:
        api.delete(SOFT.format(role_uuid=role["uuid"]))
        api.delete(HARD.format(role_uuid=role["uuid"]))
    except Exception as e:
        log.warning("Cleanup %s: %s", role["uuid"], e)


# ==================================================================
#                          SOFT DELETE
# ==================================================================

@pytest.mark.smoke
def test_soft_delete_role_success(api, isolated_role):
    """Soft delete → 200, роль помечается to_delete=true и is_active=false."""
    role_uuid = isolated_role["uuid"]
    resp = api.delete(SOFT.format(role_uuid=role_uuid))
    assert resp.status_code == 200, f"Ожидали 200: {resp.status_code} {resp.text}"

    # После soft delete роль скрывается из GET (404)
    r2 = api.get(SOFT.format(role_uuid=role_uuid))
    assert r2.status_code == 404


def test_soft_delete_role_not_in_list(api, isolated_role):
    """Удалённая роль не появляется в дефолтном списке."""
    role_uuid = isolated_role["uuid"]
    role_name = isolated_role["name"]
    api.delete(SOFT.format(role_uuid=role_uuid))

    r = api.get("/medverse-auth/roles", params={"search": role_name, "page_size": 100})
    assert r.status_code == 200
    uuids = [x["uuid"] for x in r.json()["data"]]
    assert role_uuid not in uuids


@pytest.mark.negative
def test_soft_delete_role_twice(api, isolated_role):
    """Повторный soft delete → 404."""
    role_uuid = isolated_role["uuid"]
    r1 = api.delete(SOFT.format(role_uuid=role_uuid))
    assert r1.status_code == 200
    r2 = api.delete(SOFT.format(role_uuid=role_uuid))
    assert r2.status_code == 404


@pytest.mark.negative
def test_soft_delete_nonexistent(api):
    """Несуществующий UUID → 404."""
    resp = api.delete(SOFT.format(role_uuid=random_uuid()))
    assert resp.status_code == 404


@pytest.mark.negative
def test_soft_delete_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.delete(SOFT.format(role_uuid="not-a-uuid"))
    assert resp.status_code == 422


@pytest.mark.negative
def test_soft_delete_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.delete(SOFT.format(role_uuid=random_uuid()), use_bearer=False)
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_soft_delete_role_with_perms_conflict(api, role_factory, service_factory):
    """
    Soft delete роли с активными perms → 409 (по документации).
    """
    role = role_factory()
    service = service_factory()

    perm_resp = api.post(
        "/v1/perms",
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
        },
    )
    assert perm_resp.status_code == 201
    perm_uuid = perm_resp.json()["uuid"]

    try:
        r = api.delete(SOFT.format(role_uuid=role["uuid"]))
        assert r.status_code == 409, (
            f"Ожидали 409 при наличии perms, получили {r.status_code}: {r.text}"
        )
    finally:
        # Убираем perm чтобы cleanup role_factory сработал
        api.delete(f"/v1/perms/{perm_uuid}/hard")


# ==================================================================
#                          HARD DELETE
# ==================================================================

@pytest.mark.smoke
def test_hard_delete_after_soft(api, isolated_role):
    """Hard delete после soft delete → 200."""
    role_uuid = isolated_role["uuid"]
    r1 = api.delete(SOFT.format(role_uuid=role_uuid))
    assert r1.status_code == 200

    r2 = api.delete(HARD.format(role_uuid=role_uuid))
    assert r2.status_code == 200, f"Ожидали 200: {r2.status_code} {r2.text}"


@pytest.mark.negative
def test_hard_delete_without_soft(api, isolated_role):
    """Hard delete без предварительного soft → 409."""
    role_uuid = isolated_role["uuid"]
    resp = api.delete(HARD.format(role_uuid=role_uuid))
    assert resp.status_code == 409, (
        f"Ожидали 409 (role_not_soft_deleted), получили {resp.status_code}: {resp.text}"
    )


@pytest.mark.negative
def test_hard_delete_twice(api, isolated_role):
    """Повторный hard delete → 404."""
    role_uuid = isolated_role["uuid"]
    api.delete(SOFT.format(role_uuid=role_uuid))
    r1 = api.delete(HARD.format(role_uuid=role_uuid))
    assert r1.status_code == 200
    r2 = api.delete(HARD.format(role_uuid=role_uuid))
    assert r2.status_code == 404


@pytest.mark.negative
def test_hard_delete_role_assigned_to_identity(api):
    """
    Роль Специалист назначена пользователю doctor → hard delete запрещён.
    Сначала soft delete (не должно пройти из-за perms или пройти),
    потом hard → должен быть 409 role_is_assigned.
    ВАЖНО: этот тест может быть flaky, если роль с perms → 409 на soft.
    """
    # Пробуем soft delete
    r1 = api.delete(SOFT.format(role_uuid=C.ROLE_SPECIALIST_UUID))
    # Если soft прошёл (200), проверяем hard
    if r1.status_code == 200:
        r2 = api.delete(HARD.format(role_uuid=C.ROLE_SPECIALIST_UUID))
        assert r2.status_code == 409, (
            f"Ожидали 409 role_is_assigned, получили {r2.status_code}: {r2.text}"
        )
        # Откатываем — делаем роль снова активной
        api.patch(SOFT.format(role_uuid=C.ROLE_SPECIALIST_UUID), json={"is_active": True})
    else:
        # soft не прошёл (409 из-за perms) — тоже валидный сценарий,
        # hard тогда тем более не пройдёт
        assert r1.status_code in (409, 404), f"Soft delete: {r1.status_code} {r1.text}"


@pytest.mark.negative
def test_hard_delete_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.delete(HARD.format(role_uuid="not-a-uuid"))
    assert resp.status_code == 422


@pytest.mark.negative
def test_hard_delete_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.delete(HARD.format(role_uuid=random_uuid()), use_bearer=False)
    assert resp.status_code in (401, 403)