"""Вспомогательные утилиты."""
import uuid
from typing import Any

from faker import Faker

fake = Faker("ru_RU")


def random_uuid() -> str:
    return str(uuid.uuid4())


def random_login() -> str:
    return f"qa_{fake.user_name()}_{uuid.uuid4().hex[:6]}"


def random_email() -> str:
    return f"qa_{uuid.uuid4().hex[:10]}@medverse-test.com"


def random_phone() -> str:
    return f"+79{uuid.uuid4().int % 10**9:09d}"


def random_role_name(prefix: str = "QA_Role") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def random_service_name(prefix: str = "QA_Service") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def random_string(length: int = 12) -> str:
    return uuid.uuid4().hex[:length]


def assert_keys(data: dict, keys: list[str]) -> None:
    missing = [k for k in keys if k not in data]
    assert not missing, f"В ответе отсутствуют поля: {missing}. Есть: {list(data.keys())}"


def deep_get(data: Any, path: str, default=None):
    cur = data
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur