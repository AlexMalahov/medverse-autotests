"""Все эндпоинты MedVerse в одном месте."""


class MedVerseEndpoints:
    # ==== AUTH ====
    AUTH_USER = "/medverse-auth/auth-user/"
    CONFIRM_ACCESS = "/medverse-auth/confirm-access"
    REFRESH_TOKEN = "/medverse-auth/refresh-token"
    LOGOUT = "/medverse-auth/logout"

    # ==== IDENTITIES (internal) ====
    INTERNAL_IDENTITIES = "/medverse-auth/internal/identities"
    INTERNAL_IDENTITY = "/medverse-auth/internal/identities/{user_uuid}"

    # ==== ROLES ====
    ROLES = "/v1/roles"
    ROLES_LIST = "/medverse-auth/roles"
    ROLE_BY_UUID = "/medverse-auth/roles/{role_uuid}"
    ROLE_HARD_DELETE = "/medverse-auth/roles/{role_uuid}/hard"
    INTERNAL_ROLE = "/medverse-auth/internal/roles/{role_uuid}"

    # ==== PERMS ====
    PERMS = "/v1/perms"
    PERM_BY_UUID = "/v1/perms/{perm_uuid}"
    PERM_HARD_DELETE = "/v1/perms/{perm_uuid}/hard"
    PERMS_BULK = "/v1/perms-bulk"

    # ==== SERVICES ====
    SERVICES = "/medverse-auth/services"
    SERVICE_BY_UUID = "/medverse-auth/services/{service_uuid}"
    SERVICE_HARD_DELETE = "/medverse-auth/services/{service_uuid}/hard"