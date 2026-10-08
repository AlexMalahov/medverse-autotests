"""Общие фикстуры для всех тестов MedVerse."""
import pytest

from config.settings import settings
from tests.api.client import MedVerseClient
from tests.data import constants as C
from utils.logger import log


@pytest.fixture(scope="session")
def client() -> MedVerseClient:
    return MedVerseClient()


@pytest.fixture(scope="session")
def auth_tokens(client: MedVerseClient) -> dict:
    resp = client.login(settings.test_user_email, settings.test_user_password)
    assert resp.status_code == 200, (
        f"Не удалось авторизоваться как {settings.test_user_email}: "
        f"{resp.status_code} {resp.text}"
    )
    tokens = resp.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    log.info("Авторизован как %s", settings.test_user_email)
    return tokens


@pytest.fixture(scope="session")
def access_token(auth_tokens: dict) -> str:
    return auth_tokens["access_token"]


@pytest.fixture(scope="session")
def refresh_token(auth_tokens: dict) -> str:
    return auth_tokens["refresh_token"]


@pytest.fixture(scope="session")
def api(auth_tokens: dict) -> MedVerseClient:
    c = MedVerseClient()
    c.set_access_token(auth_tokens["access_token"])
    return c


@pytest.fixture(scope="session")
def internal_api() -> MedVerseClient:
    c = MedVerseClient()
    c.set_access_token(None)
    return c


@pytest.fixture(scope="session")
def company_uuid() -> str:
    return C.COMPANY_UUID


@pytest.fixture
def role_factory(api: MedVerseClient):
    created: list[str] = []

    def _create(**payload_kwargs):
        from tests.data.test_data import build_role_payload
        payload = build_role_payload(**payload_kwargs)
        resp = api.post("/v1/roles", json=payload)
        assert resp.status_code == 201, f"Создание роли упало: {resp.status_code} {resp.text}"
        data = resp.json()
        created.append(data["uuid"])
        return data

    yield _create

    for role_uuid in created:
        try:
            api.delete(f"/medverse-auth/roles/{role_uuid}")
            api.delete(f"/medverse-auth/roles/{role_uuid}/hard")
        except Exception as e:
            log.warning("Cleanup роли %s не удался: %s", role_uuid, e)


@pytest.fixture
def service_factory(api: MedVerseClient):
    created: list[str] = []

    def _create(**payload_kwargs):
        from tests.data.test_data import build_service_payload
        payload = build_service_payload(**payload_kwargs)
        resp = api.post("/medverse-auth/services", json=payload)
        assert resp.status_code == 201, f"Создание сервиса упало: {resp.status_code} {resp.text}"
        data = resp.json()
        created.append(data["uuid"])
        return data

    yield _create

    for svc_uuid in created:
        try:
            api.delete(f"/medverse-auth/services/{svc_uuid}/hard")
        except Exception as e:
            log.warning("Cleanup сервиса %s не удался: %s", svc_uuid, e)


@pytest.fixture
def perm_factory(api: MedVerseClient):
    created: list[str] = []

    def _create(**payload_kwargs):
        from tests.data.test_data import build_perm_payload
        payload = build_perm_payload(**payload_kwargs)
        resp = api.post("/v1/perms", json=payload)
        assert resp.status_code == 201, f"Создание права упало: {resp.status_code} {resp.text}"
        data = resp.json()
        created.append(data["uuid"])
        return data

    yield _create

    for perm_uuid in created:
        try:
            api.delete(f"/v1/perms/{perm_uuid}/hard")
        except Exception as e:
            log.warning("Cleanup права %s не удался: %s", perm_uuid, e)

# ------------------------------------------------------------------
# Session-scoped cleanup (opt-in через env-флаг CLEANUP_AFTER_SESSION=1)
# ------------------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def _cleanup_after_session():
    """
    Автоматическая очистка QA-мусора после всего прогона.
    Включается переменной окружения CLEANUP_AFTER_SESSION=1.
    """
    import os
    yield
    if os.getenv("CLEANUP_AFTER_SESSION") != "1":
        return

    try:
        from utils.cleanup_db import (
            _bearer_headers,
            collect_perms,
            collect_roles,
            collect_services,
            delete_perm,
            delete_role,
            delete_service,
        )

        headers = _bearer_headers()
        roles = collect_roles(headers)
        services = collect_services(headers)
        perms = collect_perms(headers)
        role_uuids = {r["uuid"] for r in roles}
        service_uuids = {s["uuid"] for s in services}

        perms_to_delete = [
            p for p in perms
            if p.get("role_uuid") in role_uuids
            or p.get("service_uuid") in service_uuids
        ]

        log.info(
            "Session cleanup: %d perms, %d services, %d roles",
            len(perms_to_delete), len(services), len(roles),
        )
        for p in perms_to_delete:
            delete_perm(headers, p, dry_run=False)
        for s in services:
            delete_service(headers, s, dry_run=False)
        for r in roles:
            delete_role(headers, r, dry_run=False)
    except Exception as e:  # noqa: BLE001
        log.warning("Session cleanup упал: %s", e)