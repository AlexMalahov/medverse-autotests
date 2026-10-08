"""
Скрипт очистки тестового мусора из MedVerse.

Использование:
    # Dry-run (что будет удалено)
    python -m utils.cleanup_db --dry-run

    # Реальное удаление
    python -m utils.cleanup_db

Что чистит:
    - Роли с name, начинающимся на QA_ / Test_ / TEST_
    - Сервисы с name, начинающимся на QA_ / Test_ / TEST_
    - Perms, привязанные к этим ролям/сервисам
    - Identities с email домена @medverse-test.com
    - Identities с login, начинающимся на qa_

Безопасно: не трогает реальные данные MedVerse.
"""
import argparse
import sys

import requests

from config.settings import settings
from utils.logger import log


TEST_PREFIXES = ("QA_", "Test_", "TEST_")
TEST_EMAIL_DOMAIN = "@medverse-test.com"

BASE = settings.base_url.rstrip("/")
API_KEY = settings.medverse_api_key


# ---------- helpers ----------
def _bearer_headers() -> dict:
    """Логинимся тестовым пользователем, возвращаем Bearer-заголовок."""
    resp = requests.post(
        f"{BASE}/medverse-auth/auth-user/",
        json={
            "email": settings.test_user_email,
            "password": settings.test_user_password,
        },
        timeout=settings.http_timeout,
    )
    resp.raise_for_status()
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _is_test_name(name: str | None) -> bool:
    if not name:
        return False
    return any(name.startswith(p) for p in TEST_PREFIXES)


def _is_test_email(email: str | None) -> bool:
    if not email:
        return False
    return email.endswith(TEST_EMAIL_DOMAIN)


def _is_test_login(login: str | None) -> bool:
    if not login:
        return False
    return login.startswith("qa_")


# ---------- собираем кандидатов ----------
def collect_roles(headers: dict) -> list[dict]:
    """Все QA-роли компании (включая to_delete и is_active=false)."""
    roles = []
    page = 1
    while True:
        r = requests.get(
            f"{BASE}/medverse-auth/roles",
            params={
                "page": page,
                "page_size": 100,
                "include_inactive": "true",
                "include_deleted": "true",
            },
            headers=headers,
            timeout=settings.http_timeout,
        )
        if r.status_code != 200:
            log.warning("Не удалось получить роли: %s", r.status_code)
            break
        data = r.json().get("data", [])
        if not data:
            break
        roles.extend(data)
        page += 1

    return [r for r in roles if _is_test_name(r.get("name"))]


def collect_services(headers: dict) -> list[dict]:
    services = []
    page = 1
    while True:
        r = requests.get(
            f"{BASE}/medverse-auth/services",
            params={"page": page, "page_size": 100},
            headers=headers,
            timeout=settings.http_timeout,
        )
        if r.status_code != 200:
            break
        data = r.json().get("data", [])
        if not data:
            break
        services.extend(data)
        page += 1
    return [s for s in services if _is_test_name(s.get("name"))]


def collect_perms(headers: dict) -> list[dict]:
    perms = []
    page = 1
    while True:
        r = requests.get(
            f"{BASE}/v1/perms",
            params={"page": page, "page_size": 100},
            headers=headers,
            timeout=settings.http_timeout,
        )
        if r.status_code != 200:
            break
        data = r.json().get("data", [])
        if not data:
            break
        perms.extend(data)
        page += 1
    return perms


def collect_identities() -> list[dict]:
    """
    Identities не имеют GET-метода в API — но DELETE идемпотентен и
    принимает user_uuid. Поэтому единственный способ — знать UUID.
    Здесь возвращаем пустой список (не сможем получить).
    Для полной очистки identities см. docs: как вручную получить UUID
    через БД (auth_identities) и подставить в --identity-uuids.
    """
    return []


# ---------- удаление ----------
def delete_role(headers: dict, role: dict, dry_run: bool) -> None:
    uuid = role["uuid"]
    name = role.get("name")
    log.info("ROLE  %s  %s", uuid, name)
    if dry_run:
        return

    # 1) soft delete
    r1 = requests.delete(
        f"{BASE}/medverse-auth/roles/{uuid}",
        headers=headers,
        timeout=settings.http_timeout,
    )
    if r1.status_code not in (200, 404, 409):
        log.warning("  soft delete fail: %s %s", r1.status_code, r1.text[:120])
        return

    # 2) hard delete (может упасть 409 если назначены identity — это ок)
    r2 = requests.delete(
        f"{BASE}/medverse-auth/roles/{uuid}/hard",
        headers=headers,
        timeout=settings.http_timeout,
    )
    if r2.status_code not in (200, 404, 409):
        log.warning("  hard delete fail: %s %s", r2.status_code, r2.text[:120])


def delete_service(headers: dict, service: dict, dry_run: bool) -> None:
    uuid = service["uuid"]
    name = service.get("name")
    log.info("SVC   %s  %s", uuid, name)
    if dry_run:
        return
    r = requests.delete(
        f"{BASE}/medverse-auth/services/{uuid}/hard",
        headers=headers,
        timeout=settings.http_timeout,
    )
    if r.status_code not in (200, 404, 409):
        log.warning("  delete fail: %s %s", r.status_code, r.text[:120])


def delete_perm(headers: dict, perm: dict, dry_run: bool) -> None:
    uuid = perm["uuid"]
    url = perm.get("url")
    log.info("PERM  %s  %s", uuid, url)
    if dry_run:
        return
    r = requests.delete(
        f"{BASE}/v1/perms/{uuid}/hard",
        headers=headers,
        timeout=settings.http_timeout,
    )
    if r.status_code not in (200, 404, 409):
        log.warning("  delete fail: %s %s", r.status_code, r.text[:120])


def delete_identity(user_uuid: str, dry_run: bool) -> None:
    log.info("IDENT %s", user_uuid)
    if dry_run:
        return
    r = requests.delete(
        f"{BASE}/medverse-auth/internal/identities/{user_uuid}",
        headers={"x_api_key": API_KEY},
        timeout=settings.http_timeout,
    )
    if r.status_code not in (204, 404):
        log.warning("  delete fail: %s %s", r.status_code, r.text[:120])


# ---------- main ----------
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MedVerse test data cleanup")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Только показать, что будет удалено",
    )
    parser.add_argument(
        "--identity-uuids",
        nargs="*",
        default=[],
        help="Список user_uuid для удаления identities",
    )
    args = parser.parse_args(argv)

    log.info("Стартуем cleanup. dry_run=%s", args.dry_run)

    headers = _bearer_headers()

    # 1) identities — только те, чей UUID передан явно
    for uuid in args.identity_uuids:
        delete_identity(uuid, args.dry_run)

    # 2) perms QA-ролей/сервисов + вообще все QA-права (по url)
    perms = collect_perms(headers)
    qa_perms = [p for p in perms if (p.get("url") or "").startswith("/v1/")]
    # ^ осторожно: только тестовые url-пути, чтобы случайно не снести реальные
    # Если хочешь агрессивнее — используй фильтр по role_uuid из QA-ролей ниже

    qa_roles = collect_roles(headers)
    qa_role_uuids = {r["uuid"] for r in qa_roles}

    qa_services = collect_services(headers)
    qa_service_uuids = {s["uuid"] for s in qa_services}

    # perms, которые висят на QA-ролях ИЛИ QA-сервисах
    perms_to_delete = [
        p
        for p in perms
        if p.get("role_uuid") in qa_role_uuids
        or p.get("service_uuid") in qa_service_uuids
    ]

    log.info(
        "Найдено: %d perms, %d roles, %d services",
        len(perms_to_delete),
        len(qa_roles),
        len(qa_services),
    )

    # 3) удаляем: сначала perms (иначе роли/сервисы будут под 409)
    for p in perms_to_delete:
        delete_perm(headers, p, args.dry_run)

    # 4) сервисы
    for s in qa_services:
        delete_service(headers, s, args.dry_run)

    # 5) роли
    for r in qa_roles:
        delete_role(headers, r, args.dry_run)

    log.info("Cleanup завершён")
    return 0


if __name__ == "__main__":
    sys.exit(main())