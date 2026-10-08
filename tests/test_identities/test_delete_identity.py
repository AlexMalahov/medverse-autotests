"""
DELETE /medverse-auth/internal/identities/{user_uuid}

Идемпотентное удаление. Возвращает 204 даже если записи нет.
"""
import pytest

from tests.data.test_data import build_identity_payload
from utils.helpers import random_uuid
from utils.logger import log


pytestmark = [pytest.mark.identities]


ENDPOINT = "/medverse-auth/internal/identities/{user_uuid}"


@pytest.fixture
def isolated_identity(internal_api):
    """Identity, которую тест создаёт и удаляет сам."""
    payload = build_identity_payload()
    resp = internal_api.post(
        "/medverse-auth/internal/identities",
        json=payload,
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 201, f"Setup fail: {resp.status_code} {resp.text}"
    ident = resp.json()

    yield ident

    try:
        internal_api.delete(
            ENDPOINT.format(user_uuid=ident["user_uuid"]),
            use_bearer=False,
            use_api_key=True,
        )
    except Exception as e:
        log.warning("Cleanup identity %s: %s", ident["user_uuid"], e)


# ==================================================================
#                              POSITIVE
# ==================================================================

@pytest.mark.smoke
def test_delete_identity_success(internal_api, isolated_identity):
    """Удаление identity → 204."""
    resp = internal_api.delete(
        ENDPOINT.format(user_uuid=isolated_identity["user_uuid"]),
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 204, f"{resp.status_code}: {resp.text}"


@pytest.mark.smoke
def test_delete_identity_idempotent(internal_api, isolated_identity):
    """
    Идемпотентность: повторное удаление → 204 (не 404).
    """
    uuid = isolated_identity["user_uuid"]
    r1 = internal_api.delete(
        ENDPOINT.format(user_uuid=uuid),
        use_bearer=False,
        use_api_key=True,
    )
    assert r1.status_code == 204

    r2 = internal_api.delete(
        ENDPOINT.format(user_uuid=uuid),
        use_bearer=False,
        use_api_key=True,
    )
    assert r2.status_code == 204, (
        f"DELETE должен быть идемпотентным, получили {r2.status_code}"
    )


def test_delete_identity_unknown_uuid_still_204(internal_api):
    """
    Удаление несуществующего UUID → 204 (идемпотентность).
    """
    resp = internal_api.delete(
        ENDPOINT.format(user_uuid=random_uuid()),
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 204, (
        f"Ожидали 204 (идемпотентно), получили {resp.status_code}: {resp.text}"
    )


# ==================================================================
#                              NEGATIVE
# ==================================================================

@pytest.mark.negative
def test_delete_identity_without_api_key(internal_api, isolated_identity):
    """Без x_api_key → 401."""
    resp = internal_api.delete(
        ENDPOINT.format(user_uuid=isolated_identity["user_uuid"]),
        use_bearer=False,
    )
    assert resp.status_code == 401


@pytest.mark.negative
def test_delete_identity_invalid_api_key(internal_api, isolated_identity):
    """Неверный x_api_key → 403."""
    resp = internal_api.delete(
        ENDPOINT.format(user_uuid=isolated_identity["user_uuid"]),
        use_bearer=False,
        use_api_key=True,
        headers={"x_api_key": "bad-key-999"},
    )
    assert resp.status_code == 403


@pytest.mark.negative
def test_delete_identity_invalid_uuid(internal_api):
    """Невалидный UUID → 422."""
    resp = internal_api.delete(
        ENDPOINT.format(user_uuid="not-a-uuid"),
        use_bearer=False,
        use_api_key=True,
    )
    assert resp.status_code == 422