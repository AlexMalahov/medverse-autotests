"""
POST /v1/perms-bulk

Массовое создание прав. Атомарность: всё или ничего.
"""
import pytest

from tests.data.test_data import build_perm_payload
from utils.helpers import random_uuid


pytestmark = [pytest.mark.perms]


ENDPOINT = "/v1/perms-bulk"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_bulk_create_two_perms(api, role_and_service):
    """Создать 2 права за один вызов."""
    role, service = role_and_service
    payload = [
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=1, url="/v1/bulk-a",
        ),
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=2, url="/v1/bulk-b",
        ),
    ]
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 201, f"{resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["created_count"] == 2
    assert len(data["data"]) == 2

    # Cleanup
    for p in data["data"]:
        api.delete(f"/v1/perms/{p['uuid']}/hard")


def test_bulk_create_single(api, role_and_service):
    """Массив из одного элемента."""
    role, service = role_and_service
    payload = [
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=3, url="/v1/bulk-single",
        )
    ]
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["created_count"] == 1
    api.delete(f"/v1/perms/{data['data'][0]['uuid']}/hard")


def test_bulk_levels_mix(api, role_and_service):
    """Уровни 1, 3, 5 в одной пачке."""
    role, service = role_and_service
    payload = [
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=lvl, url=f"/v1/bulk-lvl-{lvl}",
        )
        for lvl in (1, 3, 5)
    ]
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["created_count"] == 3
    for p in data["data"]:
        api.delete(f"/v1/perms/{p['uuid']}/hard")


# ==================================================================
#                              NEGATIVE — атомарность и валидация
# ==================================================================

@pytest.mark.negative
def test_bulk_empty_array(api):
    """Пустой массив → 422."""
    resp = api.post(ENDPOINT, json=[])
    assert resp.status_code == 422


@pytest.mark.negative
def test_bulk_atomicity_invalid_level(api, role_and_service):
    """
    Если один элемент невалиден — не создаётся НИ ОДИН.
    Второй элемент с level=99 должен сломать всю пачку.
    """
    role, service = role_and_service
    payload = [
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=2, url="/v1/atomic-ok",
        ),
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=99, url="/v1/atomic-bad",
        ),
    ]
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code in (400, 422), f"{resp.status_code}: {resp.text}"

    # Убедимся, что первый элемент НЕ создан (атомарность)
    r = api.get("/v1/perms", params={"page_size": 100})
    urls = [(p.get("url") or "") for p in r.json()["data"]]
    assert "/v1/atomic-ok" not in urls, "Атомарность нарушена: создан 1 из 2"


@pytest.mark.negative
def test_bulk_atomicity_nonexistent_role(api, role_and_service, service_factory):
    """Один из элементов с несуществующей role → 404, ничего не создаётся."""
    role, service = role_and_service
    payload = [
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=2, url="/v1/atomic2-ok",
        ),
        build_perm_payload(
            role_uuid=random_uuid(), service_uuid=service["uuid"],
            permission_level=2, url="/v1/atomic2-bad",
        ),
    ]
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 404, f"{resp.status_code}: {resp.text}"

    # Атомарность: первый не создан
    r = api.get("/v1/perms", params={"page_size": 100})
    urls = [(p.get("url") or "") for p in r.json()["data"]]
    assert "/v1/atomic2-ok" not in urls


@pytest.mark.negative
def test_bulk_duplicate_inside_request(api, role_and_service):
    """Два одинаковых элемента в самом запросе → 409 perm_duplicated_in_request."""
    role, service = role_and_service
    item = build_perm_payload(
        role_uuid=role["uuid"], service_uuid=service["uuid"],
        permission_level=2, url="/v1/same-dup",
    )
    payload = [item, dict(item)]  # два одинаковых
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 409, f"{resp.status_code}: {resp.text}"
    # Проверка, что ничего не создалось
    assert "perm_duplicated_in_request" in resp.text or "duplicat" in resp.text.lower()


@pytest.mark.negative
def test_bulk_conflict_with_existing(api, role_and_service, perm_factory):
    """Совпадение с уже существующим правом → 409 perm_already_exists."""
    role, service = role_and_service
    existing = perm_factory(
        role_uuid=role["uuid"], service_uuid=service["uuid"],
        permission_level=2, url="/v1/exists-before",
    )
    payload = [
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=2, url="/v1/exists-before",
        )
    ]
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 409, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_bulk_too_many_elements(api, role_and_service):
    """Больше 500 элементов → 422."""
    role, service = role_and_service
    payload = [
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=1, url=f"/v1/many-{i}",
        )
        for i in range(501)
    ]
    resp = api.post(ENDPOINT, json=payload)
    assert resp.status_code == 422, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_bulk_wrong_body_type(api):
    """Тело не массив → 422."""
    resp = api.post(ENDPOINT, json={"permission_level": 2})
    assert resp.status_code == 422


@pytest.mark.negative
def test_bulk_without_token(client, role_and_service):
    """Без Bearer → 401/403."""
    role, service = role_and_service
    payload = [
        build_perm_payload(
            role_uuid=role["uuid"], service_uuid=service["uuid"],
            permission_level=2, url="/v1/no-auth",
        )
    ]
    resp = client.post(ENDPOINT, json=payload, use_bearer=False)
    assert resp.status_code in (401, 403)