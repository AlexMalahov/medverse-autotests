"""
PATCH /v1/perms/{perm_uuid}

Разрешено менять только permission_level и/или url.
"""
import pytest

from utils.helpers import random_uuid


pytestmark = [pytest.mark.perms]


ENDPOINT = "/v1/perms/{perm_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_patch_perm_level(api, perm_on_role):
    """Изменить permission_level."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"permission_level": 4},
    )
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    assert resp.json()["permission_level"] == 4


@pytest.mark.smoke
def test_patch_perm_url(api, perm_on_role):
    """Изменить url."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"url": "/v1/new-route"},
    )
    assert resp.status_code == 200
    assert resp.json()["url"] == "/v1/new-route"


def test_patch_perm_level_and_url(api, perm_on_role):
    """Изменить оба поля сразу."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"permission_level": 3, "url": "/v1/both-changed"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["permission_level"] == 3
    assert data["url"] == "/v1/both-changed"


def test_patch_perm_sets_updated_by(api, perm_on_role):
    """updated_by_uuid заполняется после PATCH."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"permission_level": 2},
    )
    assert resp.status_code == 200
    assert resp.json().get("updated_by_uuid"), "updated_by_uuid должен заполниться"


def test_patch_perm_url_null_clears(api, perm_on_role):
    """url=null очищает url."""
    # сначала выставим url
    api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"url": "/v1/will-be-cleared"},
    )
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"url": None},
    )
    assert resp.status_code == 200
    assert resp.json().get("url") in (None, "")


def test_patch_perm_level_5_as_superadmin(api, perm_on_role):
    """Суперадмин может выставить level=5."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"permission_level": 5},
    )
    assert resp.status_code == 200
    assert resp.json()["permission_level"] == 5


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_patch_perm_empty_body(api, perm_on_role):
    """Пустое тело {} → 400 empty_request_body."""
    resp = api.patch(ENDPOINT.format(perm_uuid=perm_on_role["uuid"]), json={})
    assert resp.status_code == 400, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_patch_perm_level_zero(api, perm_on_role):
    """level=0 → 422."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"permission_level": 0},
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_patch_perm_level_6(api, perm_on_role):
    """level=6 → 422."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"permission_level": 6},
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_patch_perm_level_null(api, perm_on_role):
    """permission_level=null → 422."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"permission_level": None},
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_patch_perm_forbidden_field_role_uuid(api, perm_on_role):
    """role_uuid в теле → 422 (extra=forbid)."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"role_uuid": perm_on_role["_role_uuid"]},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_perm_forbidden_field_service_uuid(api, perm_on_role):
    """service_uuid в теле → 422."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"service_uuid": perm_on_role["_service_uuid"]},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_perm_forbidden_field_company_uuid(api, perm_on_role):
    """company_uuid в теле → 422."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"company_uuid": perm_on_role["company_uuid"]},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_perm_nonexistent(api):
    """Несуществующий UUID → 404."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid=random_uuid()),
        json={"permission_level": 3},
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_patch_perm_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.patch(
        ENDPOINT.format(perm_uuid="not-a-uuid"),
        json={"permission_level": 3},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_perm_duplicate_url(api, role_and_service, perm_factory):
    """Смена url на уже существующий у той же роли/сервиса → 409."""
    role, service = role_and_service
    p1 = perm_factory(role_uuid=role["uuid"], service_uuid=service["uuid"], url="/v1/one")
    p2 = perm_factory(role_uuid=role["uuid"], service_uuid=service["uuid"], url="/v1/two")
    resp = api.patch(
        ENDPOINT.format(perm_uuid=p2["uuid"]),
        json={"url": "/v1/one"},
    )
    assert resp.status_code == 409, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_patch_perm_without_token(client, perm_on_role):
    """Без Bearer → 401/403."""
    resp = client.patch(
        ENDPOINT.format(perm_uuid=perm_on_role["uuid"]),
        json={"permission_level": 3},
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)