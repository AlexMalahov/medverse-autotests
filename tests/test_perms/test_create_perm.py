"""
POST /v1/perms

Создание права доступа MedVerse.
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
def test_create_perm_minimal(api, role_and_service):
    """Создание права с обязательными полями (без url)."""
    role, service = role_and_service
    payload = {
        "permission_level": 2,
        "role_uuid": role["uuid"],
        "service_uuid": service["uuid"],
    }
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 201, f"Ожидали 201: {resp.status_code} {resp.text}"
    data = resp.json()
    assert data["permission_level"] == 2
    assert data["role_uuid"] == role["uuid"]
    assert data["service_uuid"] == service["uuid"]
    assert data["company_uuid"] == C.COMPANY_UUID
    assert data["date_created"]
    # url = None (не передан)

    # Cleanup
    api.delete(f"/v1/perms/{data['uuid']}/hard")


@pytest.mark.smoke
def test_create_perm_with_url(api, role_and_service):
    """Создание права с url."""
    role, service = role_and_service
    payload = {
        "permission_level": 3,
        "role_uuid": role["uuid"],
        "service_uuid": service["uuid"],
        "url": "/v1/some-route",
    }
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 201, f"{resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["url"] == "/v1/some-route"
    api.delete(f"/v1/perms/{data['uuid']}/hard")


@pytest.mark.smoke
def test_create_perm_levels_1_through_4(api, role_and_service):
    """Уровни 1..4 создаются успешно (5 — только суперадмин, у нас он и есть)."""
    role, service = role_and_service
    created = []
    try:
        for level in (1, 2, 3, 4):
            payload = {
                "permission_level": level,
                "role_uuid": role["uuid"],
                "service_uuid": service["uuid"],
                # уникальный url, чтобы не ловить 409
                "url": f"/v1/level-{level}",
            }
            resp = api.post(ENDPOINT, json=payload)
            assert resp.status_code == 201, (
                f"level={level}: {resp.status_code} {resp.text}"
            )
            data = resp.json()
            assert data["permission_level"] == level
            created.append(data["uuid"])
    finally:
        for u in created:
            api.delete(f"/v1/perms/{u}/hard")


@pytest.mark.smoke
def test_create_perm_level_5_as_superadmin(api, role_and_service):
    """Суперадмин может создать уровень 5."""
    role, service = role_and_service
    payload = {
        "permission_level": 5,
        "role_uuid": role["uuid"],
        "service_uuid": service["uuid"],
        "url": "/v1/level-5",
    }
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 201, f"{resp.status_code} {resp.text}"
    data = resp.json()
    assert data["permission_level"] == 5
    api.delete(f"/v1/perms/{data['uuid']}/hard")


def test_create_perm_service_name_from_server(api, role_and_service):
    """service_name берётся из services.name, не из тела."""
    role, service = role_and_service
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
            "service_name": "fake-ignored-name",
        },
    )
    assert resp.status_code in (201, 400), f"{resp.status_code} {resp.text}"
    if resp.status_code == 201:
        data = resp.json()
        assert data["service_name"] == service["name"]
        api.delete(f"/v1/perms/{data['uuid']}/hard")


def test_create_perm_company_from_token(api, role_and_service):
    """company_uuid заполняется из токена."""
    role, service = role_and_service
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 1,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
        },
    )
    assert resp.status_code == 201
    assert resp.json()["company_uuid"] == C.COMPANY_UUID
    api.delete(f"/v1/perms/{resp.json()['uuid']}/hard")


def test_create_perm_same_role_different_urls(api, role_and_service):
    """Разные url — два разных права."""
    role, service = role_and_service
    created = []
    try:
        for url in ("/v1/a", "/v1/b"):
            resp = api.post(
                ENDPOINT,
                json={
                    "permission_level": 1,
                    "role_uuid": role["uuid"],
                    "service_uuid": service["uuid"],
                    "url": url,
                },
            )
            assert resp.status_code == 201, f"{url}: {resp.status_code} {resp.text}"
            created.append(resp.json()["uuid"])
    finally:
        for u in created:
            api.delete(f"/v1/perms/{u}/hard")


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_create_perm_duplicate_same(api, role_and_service):
    """Дубль (тот же url, та же role+service) → 409."""
    role, service = role_and_service
    payload = {
        "permission_level": 2,
        "role_uuid": role["uuid"],
        "service_uuid": service["uuid"],
        "url": "/v1/dup",
    }
    r1 = api.post(ENDPOINT, json=payload)
    assert r1.status_code == 201
    uuid = r1.json()["uuid"]
    try:
        r2 = api.post(ENDPOINT, json=payload)
        assert r2.status_code == 409, f"{r2.status_code}: {r2.text}"
        assert (
            "perm_already_exists" in r2.text or "already exists" in r2.text
        )
    finally:
        api.delete(f"/v1/perms/{uuid}/hard")


@pytest.mark.negative
def test_create_perm_duplicate_empty_url_normalized(api, role_and_service):
    """
    Пустой url нормализуется в null → дубль ловится, даже если url
    не передан/передан как пустая строка.
    """
    role, service = role_and_service
    r1 = api.post(
        ENDPOINT,
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
            # url не передан
        },
    )
    assert r1.status_code == 201
    uuid = r1.json()["uuid"]
    try:
        r2 = api.post(
            ENDPOINT,
            json={
                "permission_level": 3,
                "role_uuid": role["uuid"],
                "service_uuid": service["uuid"],
                "url": "",
            },
        )
        assert r2.status_code == 409, f"Ожидали 409, {r2.status_code}: {r2.text}"
    finally:
        api.delete(f"/v1/perms/{uuid}/hard")


@pytest.mark.negative
def test_create_perm_level_zero(api, role_and_service):
    """level=0 → 400 invalid_permission_level (или 422)."""
    role, service = role_and_service
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 0,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
        },
    )
    assert resp.status_code in (400, 422), f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_perm_level_above_5(api, role_and_service):
    """level=6 → 400/422."""
    role, service = role_and_service
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 6,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
        },
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_create_perm_level_negative(api, role_and_service):
    """level=-1 → 400/422."""
    role, service = role_and_service
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": -1,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
        },
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_create_perm_nonexistent_role(api, service_factory):
    """Несуществующая role → 404."""
    service = service_factory()
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 2,
            "role_uuid": random_uuid(),
            "service_uuid": service["uuid"],
        },
    )
    assert resp.status_code == 404, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_perm_nonexistent_service(api, role_factory):
    """Несуществующий service → 404."""
    role = role_factory()
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": random_uuid(),
        },
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_create_perm_forbidden_company_uuid(api, role_and_service):
    """company_uuid в теле → 400 forbidden_fields."""
    role, service = role_and_service
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
            "company_uuid": C.COMPANY_UUID,
        },
    )
    assert resp.status_code in (400, 422), f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_perm_forbidden_created_by(api, role_and_service):
    """created_by_uuid в теле → 400/422."""
    role, service = role_and_service
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
            "created_by_uuid": C.COMPANY_UUID,
        },
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_create_perm_without_token(client, role_and_service):
    """Без Bearer → 401/403."""
    role, service = role_and_service
    resp = client.post(
        ENDPOINT,
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
        },
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)


@pytest.mark.negative
def test_create_perm_missing_required_fields(api):
    """Без обязательных полей → 422."""
    resp = api.post(ENDPOINT, json={"permission_level": 2})
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_perm_inactive_role_conflict(api, role_factory, service_factory):
    """
    Роль с is_active=false → 409 (роль неактивна) при создании права.
    """
    role = role_factory(is_active=False)
    service = service_factory()
    resp = api.post(
        ENDPOINT,
        json={
            "permission_level": 2,
            "role_uuid": role["uuid"],
            "service_uuid": service["uuid"],
        },
    )
    # Либо 409 (по доке), либо 404 — фиксируем оба
    assert resp.status_code in (404, 409), f"{resp.status_code}: {resp.text}"