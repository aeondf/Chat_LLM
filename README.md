# LLMChat

Pet-проект — чат с LLM, который постепенно обрастал функциональностью: контекст разговора, стриминг, персистентность, RAG, наблюдаемость и лёгкое разделение на сервисы. Архитектура — **модульный монолит** с чёткими границами через `Protocol`, плюс один реально вынесенный сервис (`rag_service`), чтобы на практике показать, как этот распил работает.

## Стек

- **Python 3.12**, менеджер пакетов — `uv` (сборка через `uv_build`)
- **FastAPI** + `uvicorn` — HTTP-слой
- **OpenAI SDK** (`AsyncOpenAI`) — чат-модель (`gpt-4o-mini`) и эмбеддинги (`text-embedding-3-small`)
- **PostgreSQL** + SQLAlchemy 2.0 (async) + Alembic — полный лог истории сообщений
- **Redis** — краткосрочная память разговора (скользящее окно последних сообщений + суммаризация того, что из окна выпало)
- **Qdrant** — векторное хранилище для RAG
- **Streamlit** — простой UI для ручного тестирования
- **ruff** — линтер/форматтер

## Архитектура

```
                     ┌──────────────┐
                     │  frontend    │  Streamlit UI
                     │ (streamlit)  │
                     └──────┬───────┘
                            │ HTTP
                     ┌──────▼───────┐        ┌──────────────┐
                     │   backend    │──HTTP──▶  rag-service  │
                     │  (FastAPI)   │        │  (FastAPI)    │
                     └──┬───┬───┬───┘        └──────┬───────┘
                        │   │   │                   │
                 ┌──────┘   │   └──────┐             │
                 ▼          ▼          ▼             ▼
            Postgres     Redis     OpenAI          Qdrant
          (вся история) (STM)   (чат/эмбеддинги)  (векторный поиск)
```

`backend` — основной сервис: HTTP API, оркестрация разговора (`ChatService`), знает про Postgres/Redis/OpenAI напрямую. За поиском по базе знаний обращается не к Qdrant напрямую, а к отдельному `rag-service` по HTTP — это единственная реально вынесенная граница, специально сделанная, чтобы показать механику разделения на сервисы (протокол `RagClient` в коде не поменялся бы, даже если бы `rag-service` умер и на его место встала любая другая реализация).

## Структура проекта

```
LLMChat/
├── backend/                # то, что принадлежит именно бэкенду как деплою
│   ├── Dockerfile
│   ├── alembic/             # миграции Postgres
│   └── alembic.ini
├── rag_service/
│   └── main.py              # отдельный процесс: эмбеддинг + поиск по Qdrant
├── ui/
│   ├── streamlit_app.py
│   └── Dockerfile
├── src/llmchat/             # сама библиотека — общий код (см. оговорку ниже)
│   ├── models.py             # общий доменный тип Message/Role
│   ├── llm/                  # протокол LLMClient + реализация через OpenAI
│   ├── storage/               # протокол Storage (Postgres) — полная история
│   ├── memory/                 # протокол ShortTermMemory (Redis) — окно + summary
│   ├── rag/                     # протоколы Embedder/VectorStorage/RagClient
│   ├── services/chat_service.py  # оркестрация: обычный чат, стриминг, RAG-чат
│   ├── api/routes/                # тонкий HTTP-слой
│   └── schemas/                    # Pydantic DTO для HTTP-границы
├── scripts/ingest.py         # разовая загрузка базы знаний в Qdrant
├── data/                      # исходные документы для RAG
├── docker-compose.yml
└── pyproject.toml / uv.lock   # один общий набор зависимостей на все сервисы
```

**Честная оговорка**: `backend/`, `rag_service/` и `ui/` разложены по папкам как отдельные деплой-юниты (у каждого свой процесс, свой `Dockerfile`/команда запуска, свой порт) — визуально и организационно это уже похоже на микросервисы. Но `src/llmchat/` — это **общая библиотека**, один `pyproject.toml`/`uv.lock`/venv на всё: и `backend`, и `rag_service` импортируют из неё (`llmchat.rag`, `llmchat.config` и т.д.). Настоящее разделение подразумевало бы у каждого сервиса свой собственный набор зависимостей (и, скорее всего, свою копию нужного кода или отдельно опубликованную shared-библиотеку) — здесь это осознанно не делалось, чтобы не городить лишнюю инфраструктуру ради pet-проекта. Граница, которая была реально нужна для демонстрации механики (протокол `RagClient`, переключаемый между in-process и HTTP-реализацией), сделана по-настоящему; остальное — организационная подготовка на будущее.

## Запуск через Docker (рекомендуется)

Поднимает весь стек разом: Postgres, Redis, Qdrant, `backend`, `rag-service`, `frontend`.

```bash
cp .env.docker.example .env.docker   # если ещё не создан — заполнить свои значения
docker compose up --build
```

- Бэкенд: http://localhost:8000 (`/health`, `/docs`)
- RAG-сервис: http://localhost:8100 (`/health`, `/search`)
- UI: http://localhost:8501

## Локальный запуск (без контейнеризации бэкенда/фронта)

Полезно при активной разработке — код меняется, сервер сам перезапускается (`--reload`), не нужно пересобирать образ на каждую правку.

```bash
cp .env.example .env   # если ещё не создан — заполнить свои значения

# базы — всё равно через Docker
docker compose up postgres redis qdrant -d

uv sync
source .venv/bin/activate

# применить миграции (alembic.ini лежит внутри backend/)
cd backend && alembic upgrade head && cd ..

uvicorn llmchat.main:app --reload          # бэкенд, localhost:8000
uvicorn rag_service.main:app --reload --port 8100   # rag-сервис, localhost:8100
streamlit run ui/streamlit_app.py          # UI, localhost:8501
```

## Переменные окружения

`.env` — для локального запуска, `.env.docker` — для запуска внутри Docker Compose (отличие — хосты баз указываются именами сервисов compose, а не `localhost`).

| Переменная | Описание |
|---|---|
| `OPENAI_API_KEY` | ключ OpenAI |
| `DATABASE_URL` | строка подключения к Postgres (`postgresql+asyncpg://...`) |
| `REDIS_URL` | строка подключения к Redis |
| `QDRANT_URL` | адрес Qdrant |
| `RAG_SERVICE_URL` | адрес `rag-service` (по умолчанию `http://127.0.0.1:8100`) |
| `STM_WINDOW_SIZE` | размер окна краткосрочной памяти, сообщений (по умолчанию `20`) |

## Загрузка базы знаний (для RAG)

```bash
python scripts/ingest.py
```

Режет `data/alfa_bank_kb.txt` по абзацам, эмбеддит каждый кусок и кладёт в Qdrant. Файл — самостоятельно составленный синтетический датасет в стиле банковской базы знаний, не выгружен с реального сайта.

## API

Все ручки — под `user_id`/`conversation_id` в пути (аутентификации пока нет, это осознанно отложено).

| Метод | Путь | Описание |
|---|---|---|
| `GET` | `/health` | проверка живости |
| `POST` | `/users/{user_id}/conversations/{conversation_id}/messages` | обычный чат |
| `POST` | `/users/{user_id}/conversations/{conversation_id}/messages/stream` | чат со стримингом ответа (SSE) |
| `POST` | `/users/{user_id}/conversations/{conversation_id}/messages/rag` | чат с подмешиванием знаний из базы (RAG) |
| `POST` | `http://rag-service:8100/search` | прямой поиск по базе знаний, без похода к LLM |

## Что реализовано

- Чат с LLM и памятью разговора (короткосрочная — Redis, полная история — Postgres)
- Стриминг ответа (SSE)
- Надёжность: таймауты и ретраи к OpenAI, обработка ошибок провайдера в ручках
- Наблюдаемость: структурированные логи с `request_id`, сквозным для одного запроса
- RAG: эмбеддинги + Qdrant + генерация, обоснованная найденным контекстом
- Контейнеризация всего стека, включая частичное разделение на сервисы (`backend` + `rag-service`)

## Дальше (не реализовано, опционально)

- Полноценная аутентификация вместо `user_id` в URL
- Учёт стоимости/токенов на запрос
- Tool calling
