"""
Конфигурация тестового окружения MedVerse.
Все значения берутся из .env файла.
"""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    base_url: str = os.getenv("BASE_URL", "https://auth.iwater-crm.online").rstrip("/")
    medverse_api_key: str = os.getenv("MEDVERSE_API_KEY", "")

    test_user_email: str = os.getenv("TEST_USER_EMAIL", "")
    test_user_password: str = os.getenv("TEST_USER_PASSWORD", "")

    company_uuid: str = os.getenv("COMPANY_UUID", "")
    role_superadmin_uuid: str = os.getenv("ROLE_SUPERADMIN_UUID", "")
    role_specialist_uuid: str = os.getenv("ROLE_SPECIALIST_UUID", "")
    role_patient_uuid: str = os.getenv("ROLE_PATIENT_UUID", "")

    http_timeout: int = int(os.getenv("HTTP_TIMEOUT", "30"))

    reports_dir: Path = field(default_factory=lambda: ROOT_DIR / "reports")
    logs_dir: Path = field(default_factory=lambda: ROOT_DIR / "logs")
    fixtures_dir: Path = field(default_factory=lambda: ROOT_DIR / "fixtures")


settings = Settings()

settings.reports_dir.mkdir(exist_ok=True)
settings.logs_dir.mkdir(exist_ok=True)
settings.fixtures_dir.mkdir(exist_ok=True)