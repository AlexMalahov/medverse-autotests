"""Локальные фикстуры для тестов MedVerse Services."""
import pytest

from tests.data import constants as C


@pytest.fixture
def existing_services():
    """UUID сервисов из БД (read-only)."""
    return {
        "analytic": C.SERVICE_ANALYTIC_UUID,
        "users": C.SERVICE_USERS_UUID,
        "dashboard": C.SERVICE_DASHBOARD_UUID,
        "patients": C.SERVICE_PATIENTS_UUID,
        "statistic": C.SERVICE_STATISTIC_UUID,
        "visits": C.SERVICE_VISITS_UUID,
        "sessions": C.SERVICE_SESSIONS_UUID,
        "activities": C.SERVICE_ACTIVITIES_UUID,
        "specialists": C.SERVICE_SPECIALISTS_UUID,
        "services": C.SERVICE_SERVICES_UUID,
        "company": C.SERVICE_COMPANY_UUID,
    }


@pytest.fixture
def existing_service_with_perms():
    """
    Сервис из БД, на котором точно есть права:
    - analytic (id c401dd5c) — используется в perms.xlsx
    """
    return C.SERVICE_ANALYTIC_UUID