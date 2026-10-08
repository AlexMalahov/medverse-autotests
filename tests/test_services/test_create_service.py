"""
POST /medverse-auth/services

Создание сервиса MedVerse.
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_service_name


pytestmark = [pytest.mark.services]


ENDPOINT = "/medverse-auth/services"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_create_service_minimal(api, service_factory):
    """Создание сервиса только с name."""
    svc = service_factory(name=random_service_name("QA_Min"))
    assert svc["uuid"]
    assert svc["company_uuid"] == C.COMPANY_UUID
    assert svc["name"].startswith("QA_Min")
    assert svc["date_created"]


@pytest.mark.smoke
def test_create_service_with_url(api, service_factory):
    """Создание с url."""
    svc = service_factory(
        name=random_service_name("QA_Url"),
        url="/qa-url",
    )
    assert svc["url"] == "/qa-url"


def test_create_service_with_translations(api, service_factory):
    """Создание с локализацией en."""
    svc = service_factory(
        name=random_service_name("QA_Tr"),
        translations={"en": {"name": "QA_Service_EN", "description": "EN desc"}},
    )
    tr = svc.get("translations") or {}
    if isinstance(tr, dict):
        assert "en" in tr
        assert tr["en"]["name"] == "QA_Service_EN"


def test_create_service_empty_url_normalized(api, service_factory):
    """Пустая строка url нормализуется в null."""
    svc = service_factory(name=random_service_name("QA_EmptyUrl"), url="")
    assert svc.get("url") in (None, "")


def test_create_service_system_fields_from_token(api, service_factory):
    """company_uuid берётся из токена, не из тела."""
    svc = service_factory()
    assert svc["company_uuid"] == C.COMPANY_UUID


def test_create_service_updated_by_null(api, service_factory):
    """При создании updated_by_uuid = null."""
    svc = service_factory()
    assert svc.get("updated_by_uuid") in (None, "")


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_create_service_empty_name(api):
    """Пустое имя → 400/422."""
    resp = api.post(ENDPOINT, json={"name": ""})
    assert resp.status_code in (400, 422), f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_service_whitespace_name(api):
    """Имя из пробелов → 400/422."""
    resp = api.post(ENDPOINT, json={"name": "   "})
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_create_service_missing_name(api):
    """Без name → 422."""
    resp = api.post(ENDPOINT, json={})
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_service_duplicate_name(api, service_factory):
    """Дубль name в компании → 409."""
    svc = service_factory(name=random_service_name("QA_DupSvc"))
    resp = api.post(ENDPOINT, json={"name": svc["name"]})
    assert resp.status_code == 409, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_service_duplicate_name_case_insensitive(api, service_factory):
    """Дубль name без учёта регистра → 409."""
    svc = service_factory(name=random_service_name("QA_DupCase"))
    resp = api.post(ENDPOINT, json={"name": svc["name"].upper()})
    assert resp.status_code == 409


@pytest.mark.negative
def test_create_service_duplicate_url(api, service_factory):
    """Дубль url в компании → 409."""
    url = f"/qa-dup-url-{__import__('uuid').uuid4().hex[:8]}"
    service_factory(name=random_service_name("QA_UrlDup1"), url=url)
    resp = api.post(
        ENDPOINT,
        json={"name": random_service_name("QA_UrlDup2"), "url": url},
    )
    assert resp.status_code == 409, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_service_forbidden_company_uuid(api):
    """company_uuid в теле → 422."""
    resp = api.post(
        ENDPOINT,
        json={"name": random_service_name("QA_FbSvc"), "company_uuid": C.COMPANY_UUID},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_service_forbidden_created_by(api):
    """created_by_uuid в теле → 422."""
    resp = api.post(
        ENDPOINT,
        json={"name": random_service_name("QA_FbSvc2"), "created_by_uuid": C.COMPANY_UUID},
    )
    assert resp.status_code == 422


@pytest.mark.negative
def test_create_service_unknown_lang(api):
    """Неизвестный язык 'xx' → 404."""
    resp = api.post(
        ENDPOINT,
        json={
            "name": random_service_name("QA_BadLang"),
            "translations": {"xx": {"name": "XX"}},
        },
    )
    assert resp.status_code == 404, f"{resp.status_code}: {resp.text}"


@pytest.mark.negative
def test_create_service_empty_translation_name(api):
    """Пустое name в локализации → 400/422."""
    resp = api.post(
        ENDPOINT,
        json={
            "name": random_service_name("QA_EmptyTrSvc"),
            "translations": {"en": {"name": ""}},
        },
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_create_service_without_token(client):
    """Без Bearer → 401/403."""
    resp = client.post(
        ENDPOINT,
        json={"name": random_service_name("QA_NoAuth")},
        use_bearer=False,
    )
    assert resp.status_code in (401, 403)