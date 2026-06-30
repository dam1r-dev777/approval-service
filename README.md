# approval-service

Backend-сервис для согласования контента перед публикацией. Принимает заявки (`approval-requests`), хранит их состояние и фиксирует финальное решение: approve / reject / cancel. Каждая заявка изолирована по `workspace_id`; переходы между финальными статусами запрещены.

## Требования

- [Docker](https://docs.docker.com/get-docker/) 24+
- [Docker Compose](https://docs.docker.com/compose/) v2+

Для запуска тестов локально без Docker дополнительно нужен Python 3.12+ и PostgreSQL.

## Локальный запуск (Docker)

```bash
docker compose up --build
```

После старта сервис доступен на `http://localhost:8000`.

| Endpoint | Описание |
|---|---|
| `GET /health` | Liveness-проба |
| `GET /ready` | Readiness-проба (проверяет соединение с БД) |
| `GET /docs` | Swagger UI — интерактивная документация API |

## Запуск тестов

Тесты интеграционные и требуют живую PostgreSQL. Проще всего поднять только контейнер с базой:

```bash
# 1. Поднять только базу данных
docker compose up db -d

# 2. Установить зависимости (один раз)
pip install -r requirements.txt

# 3. Запустить тесты
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/approval_db pytest

# 4. Остановить базу после тестов
docker compose down
```

Конфигурация pytest находится в [pytest.ini](pytest.ini).

## HTTP API

Все эндпоинты пространства согласований:

```
POST   /api/v1/workspaces/{workspace_id}/approval-requests
GET    /api/v1/workspaces/{workspace_id}/approval-requests
GET    /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}
POST   /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/approve
POST   /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/reject
POST   /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/cancel
```

### Создание заявки

```bash
curl -X POST http://localhost:8000/api/v1/workspaces/ws-123/approval-requests \
  -H "Content-Type: application/json" \
  -H "X-User-Id: usr_1" \
  -d '{
    "sourceType": "publication",
    "sourceId": "pub_123",
    "title": "Instagram reel draft",
    "description": "Needs final approval",
    "reviewerUserIds": ["usr_1", "usr_2"]
  }'
```

### Решения

```bash
# Согласовать
curl -X POST http://localhost:8000/api/v1/workspaces/ws-123/approval-requests/{id}/approve \
  -H "X-User-Id: usr_1" \
  -H "Content-Type: application/json" \
  -d '{"comment": "Approved"}'

# Отклонить
curl -X POST http://localhost:8000/api/v1/workspaces/ws-123/approval-requests/{id}/reject \
  -H "X-User-Id: usr_1" \
  -H "Content-Type: application/json" \
  -d '{"reason": "Brand tone is wrong"}'

# Отменить
curl -X POST http://localhost:8000/api/v1/workspaces/ws-123/approval-requests/{id}/cancel \
  -H "X-User-Id: usr_1" \
  -H "Content-Type: application/json" \
  -d '{"reason": "Draft was removed"}'
```

### Список заявок с фильтрацией

```
GET /api/v1/workspaces/{workspace_id}/approval-requests?status=pending&source_type=publication&reviewer_user_id=usr_1&skip=0&limit=10
```

## Auth-заглушка

Сервис не реализует настоящую аутентификацию. Для локального запуска используется заглушка на основе HTTP-заголовка.

**Текущий пользователь** передаётся в заголовке:

```
X-User-Id: <user_id>
```

Если заголовок отсутствует, используется значение по умолчанию `mock_user_1`.

**Workspace** задаётся как параметр пути URL (`{workspace_id}`). Запросы с разными `workspace_id` полностью изолированы — данные одного workspace недоступны из другого.

**Права доступа** (`actions`) определяются по маршруту:

| Действие | Когда проверяется |
|---|---|
| `approval:read` | `GET` запросы к заявкам |
| `approval:create` | `POST /approval-requests` |
| `approval:decide` | `/approve`, `/reject` |
| `approval:cancel` | `/cancel` |

В заглушке проверки прав не выполняются — подразумевается, что в продуктовой версии этот слой будет заменён реальным token-based auth (JWT/OAuth2), который вернёт `workspace_id`, `user_id` и список разрешённых `actions`.
