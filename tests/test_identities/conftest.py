"""Локальные фикстуры для тестов Identities."""
import pytest

from tests.data import constants as C
from tests.data.test_data import build_identity_payload
from utils.helpers import random_uuid
from utils.logger import log


@pytest.fixture
def identity_factory(internal_api):
    """
    Фабрика идентичностей с автоматическим удалением после теста.
    Использование:
        ident = identity_factory()
    """
    created: list[str] = []

    def _create(**payload_kwargs):
        payload = build_identity_payload(**payload_kwargs)
        resp = internal_api.post(
            "/medverse-auth/internal/identities",
            json=payload,
            use_bearer=False,
            use_api_key=True,
        )
        assert resp.status_code == 201, (
            f"Создание identity упало: {resp.status_code} {resp.text}"
        )
        data = resp.json()
        created.append(data["user_uuid"])
        return data

    yield _create

    for user_uuid in created:
        try:
            internal_api.delete(
                f"/medverse-auth/internal/identities/{user_uuid}",
                use_bearer=False,
                use_api_key=True,
            )
        except Exception as e:
            log.warning("Cleanup identity %s: %s", user_uuid, e)


@pytest.fixture
def existing_identity():
    """Известные данные существующей identity (doctor)."""
    return {
        "user_uuid": C.USER_DOCTOR_UUID,
        "login": C.USER_DOCTOR_LOGIN,
        "email": C.USER_DOCTOR_EMAIL,
        "phone": C.USER_DOCTOR_PHONE,
    }