"""
PATCH /medverse-auth/services/{service_uuid}
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_service_name, random_uuid


pytestmark = [pytest.mark.services]


ENDPOINT = "/medverse-auth/services/{service_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_patch_service_name(api, service_factory):
    """Изменить name."""
    svc = service_factory()
    new_name = random_service_name("QA_PatchedSvc")
    resp = api.patch(ENDPOINT.format(service_uuid=svc["uuid"]), json={"name": new_name})
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    assert resp.json()["name"] == new_name


@pytest.mark.smoke
def test_patch_service_url(api, service_factory):
    """Изменить url."""
    svc = service_factory()
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc["uuid"]),
        json={"url": "/qa-new-url"},
    )
    assert resp.status_code == 200
    assert resp.json()["url"] == "/qa-new-url"


def test_patch_service_url_null_clears(api, service_factory):
    """url=null очищает url."""
    svc = service_factory(url="/qa-to-clear")
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc["uuid"]),
        json={"url": None},
    )
    assert resp.status_code == 200
    assert resp.json().get("url") in (None, "")


def test_patch_service_updated_by_filled(api, service_factory):
    """После PATCH updated_by_uuid заполняется."""
    svc = service_factory()
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc["uuid"]),
        json={"url": "/qa-updated-by"},
    )
    assert resp.status_code == 200
    assert resp.json().get("updated_by_uuid")


def test_patch_service_translations_add_en(api, service_factory):
    """Добавить локализацию en."""
    svc = service_factory()
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc["uuid"]),
        json={"translations": {"en": {"name": "QA_PatchTr_EN", "description": "EN"}}},
    )
    assert resp.status_code == 200, f"{resp.status_code}: {resp.text}"
    tr = resp.json().get("translations") or {}
    if isinstance(tr, dict):
        assert "en" in tr


def test_patch_service_only_name_does_not_change_company(api, service_factory):
    """PATCH не меняет company_uuid."""
    svc = service_factory()
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc["uuid"]),
        json={"name": random_service_name("QA_NoCompChSvc")},
    )
    assert resp.status_code == 200
    assert resp.json()["company_uuid"] == C.COMPANY_UUID


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_patch_service_empty_body(api, service_factory):
    """Пустое тело {} → 400."""
    svc = service_factory()
    resp = api.patch(ENDPOINT.format(service_uuid=svc["uuid"]), json={})
    assert resp.status_code == 400, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_patch_service_empty_name(api, service_factory):
    """name='' → 400/422."""
    svc = service_factory()
    resp = api.patch(ENDPOINT.format(service_uuid=svc["uuid"]), json={"name": ""})
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_patch_service_name_null(api, service_factory):
    """name=null → 400/422."""
    svc = service_factory()
    resp = api.patch(ENDPOINT.format(service_uuid=svc["uuid"]), json={"name": None})
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_patch_service_duplicate_name(api, service_factory):
    """Смена name на существующее → 409."""
    svc1 = service_factory()
    svc2 = service_factory()
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc2["uuid"]),
        json={"name": svc1["name"]},
    )
    assert resp.status_code == 409


@pytest.mark.negative
def test_patch_service_duplicate_url(api, service_factory):
    """Смена url на существующий → 409."""
    import uuid as _uuid
    svc1 = service_factory(url=f"/qa-url-a-{_uuid.uuid4().hex[:8]}")
    svc2 = service_factory(url=f"/qa-url-b-{_uuid.uuid4().hex[:8]}")
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc2["uuid"]),
        json={"url": svc1["url"]},
    )
    assert resp.status_code == 409


@pytest.mark.negative
def test_patch_service_forbidden_company_uuid(api, service_factory):
    """company_uuid в теле → 422."""
    svc = service_factory()
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc["uuid"]),
        json={"company_uuid": C.COMPANY_UUID},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_service_unknown_lang(api, service_factory):
    """Неизвестный язык → 404."""
    svc = service_factory()
    resp = api.patch(
        ENDPOINT.format(service_uuid=svc["uuid"]),
        json={"translations": {"xx": {"name": "XX"}}},
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_patch_service_nonexistent(api):
    """Несуществующий UUID → 404."""
    resp = api.patch(
        ENDPOINT.format(service_uuid=random_uuid()),
        json={"name": random_service_name("QA_NotExistSvc")},
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_patch_service_invalid_uuid(api):
    """Невалидный UUID → 422."""
    resp = api.patch(
        ENDPOINT.format(service_uuid="not-a-uuid"),
        json={"name": random_service_name("QA_BadUuidSvc")},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_patch_service_without_token(client, service_factory):
    """Без Bearer → 401/403."""
    svc = service_factory()
    resp = client.patch(
        ENDPOINT.format(service_uuid=svc["uuid"]),
        json={"name": random_service_name("QA_NoAuthSvc")},
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)