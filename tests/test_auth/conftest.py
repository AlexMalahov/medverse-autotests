"""Локальные фикстуры для тестов авторизации MedVerse."""
import pytest

from config.settings import settings
from tests.api.client import MedVerseClient


@pytest.fixture
def fresh_client() -> MedVerseClient:
    """Свежий неавторизованный клиент (с api_key по умолчанию)."""
    return MedVerseClient()


@pytest.fixture
def fresh_login(fresh_client: MedVerseClient) -> dict:
    """
    Выполняет свежий логин — НЕ трогает session-scoped `auth_tokens`
    (кроме перезаписи refresh_token_hash в БД, что нормально).
    """
    resp = fresh_client.login(settings.test_user_email, settings.test_user_password)
    assert resp.status_code == 200, (
        f"Свежий логин не удался: {resp.status_code} {resp.text}"
    )
    return resp.json()


@pytest.fixture
def client_without_api_key() -> MedVerseClient:
    """Клиент без x_api_key (для проверки 401/403 на internal-эндпоинтах)."""
    c = MedVerseClient()
    c.set_api_key(None)
    return c