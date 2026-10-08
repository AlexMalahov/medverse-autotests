# MedVerse Autotests

Автотесты для сервиса MedVerse (FastAPI + pytest).

**Base URL:** https://auth.iwater-crm.online
**Swagger:** https://auth.iwater-crm.online/docs

## Что покрыто

| Блок | Файлы | ~Тестов |
|---|---|---|
| **Auth** | `tests/test_auth/` | 40 |
| **Roles** | `tests/test_roles/` | 92 |
| **Perms** | `tests/test_perms/` | 76 |
| **Services** | `tests/test_services/` | 64 |
| **Identities** | `tests/test_identities/` | 43 |
| **ИТОГО** | | **~315** |

Все тесты делятся на:
- `@pytest.mark.smoke` — быстрые критичные проверки
- `@pytest.mark.negative` — негативные сценарии
- `@pytest.mark.roles/perms/services/auth/identities` — по блокам

## Требования

- Python 3.11+
- Пакеты из `requirements.txt`

## Установка

    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env

## Запуск

    pytest                                # все тесты
    pytest -m smoke                       # только smoke
    pytest -m negative                    # только негативные
    pytest tests/test_roles -v            # конкретный блок
    pytest --html=reports/html/report.html --self-contained-html

## Отчёты

- HTML: reports/html/report.html
- Логи: logs/pytest.log, logs/tests.log

## Очистка тестовых данных

Все QA-сущности создаются с префиксом QA_* и доменом @medverse-test.com.

Авто-cleanup после прогона:

    $env:CLEANUP_AFTER_SESSION="1"
    pytest
    Remove-Item Env:CLEANUP_AFTER_SESSION

Или вручную:

    python -m utils.cleanup_db --dry-run
    python -m utils.cleanup_db

## Структура

    medverse-autotests/
    ├── config/settings.py
    ├── utils/
    │   ├── logger.py
    │   ├── helpers.py
    │   └── cleanup_db.py
    ├── tests/
    │   ├── conftest.py
    │   ├── api/client.py, endpoints.py
    │   ├── data/constants.py, test_data.py
    │   ├── models/schemas.py
    │   ├── test_auth/
    │   ├── test_roles/
    │   ├── test_perms/
    │   ├── test_services/
    │   └── test_identities/
    ├── reports/
    ├── logs/
    ├── README.md
    ├── pytest.ini
    ├── requirements.txt
    ├── .env
    └── .env.example

## Известные дефекты, найденные автотестами

### BUG-1: Pydantic non-strict коэрсит name: int -> str

- Где: POST /v1/roles, PATCH /medverse-auth/roles/{uuid}
- Суть: {"name": 123} создаёт роль с name="123" вместо 422.
- Тест: test_create_role_wrong_type_name_int_coerced
- Фикс: StringConstraints(strict=True) для поля.

### BUG-2: POST /internal/identities не валидирует company_uuid

- Суть: принимает случайный company_uuid и возвращает 201.
  Дополнительно не проверяется связка role_uuid <-> company_uuid.
- Тесты: test_create_identity_nonexistent_company_accepted,
  test_create_identity_cross_company_role_mismatch
- Фикс: проверка companies и role.company_uuid == payload.company_uuid.

### BUG-3: role_name в JWT нормализуется в lowercase

- Где: GET /confirm-access и все токены
- Суть: в токене role_name="суперадминистратор" (в БД "СуперАдминистратор").
- Тест: test_confirm_access_returns_superadmin_role
- Вопрос к разработке: намеренно или баг.

## CI

См. .github/workflows/tests.yml.
