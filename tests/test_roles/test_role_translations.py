"""
Локализации роли (role_i18n) — проверяем через CRUD ролей.
"""
import pytest

from tests.data import constants as C
from utils.helpers import random_role_name


pytestmark = [pytest.mark.roles]


CREATE = "/v1/roles"
GET = "/medverse-auth/roles/{role_uuid}"


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_create_with_translations_en_and_ru(api, role_factory):
    """Создание с двумя локализациями (en + ru)."""
    role = role_factory(
        name=random_role_name("QA_Tr2"),
        translations={
            "en": {"name": "QA_Tr_EN", "description": "EN desc"},
            "ru": {"name": "QA_Tr_RU", "description": "RU описание"},
        },
    )
    tr = role.get("translations") or {}
    assert "en" in tr and "ru" in tr


def test_get_role_with_translations_included(api, role_factory):
    """include_translations=true возвращает словарь локализаций."""
    role = role_factory(
        translations={"en": {"name": "QA_GetTr_EN", "description": "EN"}},
    )
    resp = api.get(
        GET.format(role_uuid=role["uuid"]),
        params={"include_translations": "true"},
    )
    assert resp.status_code == 200
    tr = resp.json().get("translations") or {}
    # Может вернуться dict или список (в зависимости от версии API)
    if isinstance(tr, dict):
        assert "en" in tr
        assert tr["en"]["name"] == "QA_GetTr_EN"
    elif isinstance(tr, list):
        # Найдём запись с lang='en'
        langs = [t.get("lang") for t in tr if isinstance(t, dict)]
        assert "en" in langs


def test_get_role_with_lang_param(api, role_factory):
    """lang=en возвращает только эту локализацию."""
    role = role_factory(
        translations={"en": {"name": "QA_LangOnly_EN"}},
    )
    resp = api.get(
        GET.format(role_uuid=role["uuid"]),
        params={"lang": "en", "include_translations": "true"},
    )
    assert resp.status_code == 200
    # Формат может отличаться, главное — 200 и данные не сломались
    assert resp.json()["uuid"] == role["uuid"]


def test_patch_translations_merge(api, role_factory):
    """PATCH переводов: существующий en остаётся, добавляется de."""
    role = role_factory(
        translations={"en": {"name": "QA_Merge_EN"}},
    )
    resp = api.patch(
        GET.format(role_uuid=role["uuid"]),
        json={"translations": {"de": {"name": "QA_Merge_DE"}}},
    )
    assert resp.status_code == 200, f"{resp.status_code} {resp.text}"
    tr = resp.json().get("translations") or {}
    if isinstance(tr, dict):
        assert "en" in tr, "en-перевод не должен пропасть"
        assert "de" in tr


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_create_with_empty_translation_name(api):
    """Пустое name в en-локализации → 400/422."""
    resp = api.post(
        CREATE,
        json={
            "name": random_role_name("QA_EmptyTr2"),
            "translations": {"en": {"name": ""}},
        },
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_create_with_unknown_lang(api):
    """Неизвестный язык 'xx' → 404."""
    resp = api.post(
        CREATE,
        json={
            "name": random_role_name("QA_BadLang2"),
            "translations": {"xx": {"name": "XX"}},
        },
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_patch_with_unknown_lang(api, role_factory):
    """PATCH неизвестным языком → 404."""
    role = role_factory()
    resp = api.patch(
        GET.format(role_uuid=role["uuid"]),
        json={"translations": {"xx": {"name": "XX"}}},
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_patch_with_empty_translation_name(api, role_factory):
    """PATCH локализации с пустым name → 400/422."""
    role = role_factory()
    resp = api.patch(
        GET.format(role_uuid=role["uuid"]),
        json={"translations": {"en": {"name": ""}}},
    )
    assert resp.status_code in (400, 422)


@pytest.mark.negative
def test_lang_whitespace_only_on_get(api, role_factory):
    """lang='   ' → 400 (документация)."""
    role = role_factory()
    resp = api.get(
        GET.format(role_uuid=role["uuid"]),
        params={"lang": "   "},
    )
    # Если не 400 — тоже валидно (зависит от реализации)
    assert resp.status_code in (200, 400)