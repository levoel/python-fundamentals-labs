# LAB-03 — Инкрементальный ETL на Postgres

**Время на работу**: 6-8 часов
**Сложность**: middle
**Что используем**: psycopg3, COPY, ON CONFLICT, SQL-миграции, pydantic-settings, pytest, docker-compose

## Контекст

После LAB-02 у тебя есть JSONL с GitHub-issues. Аналитики просят:

> Положи это в Postgres. Только не разовой пачкой — нам нужен ежедневный инкремент. Чтобы я в SQL смог посмотреть «что обновилось за неделю». И главное — повтор задачи не должен наплодить дубликатов.

Это **idempotent incremental ETL** — фундамент любого продакшен data pipeline. Если он у тебя в голове — на работе ты не будешь по утрам разгребать «почему вчера дважды залилось».

## Цель

Написать ETL, который:

1. Читает JSONL-файл с issues (формат — как из LAB-02).
2. Грузит данные в **Postgres** через **COPY** в `staging`-таблицу.
3. Делает **`INSERT ... ON CONFLICT DO UPDATE`** из staging в `issues` — это и есть idempotent upsert.
4. Сохраняет **watermark** — `MAX(updated_at)` обработанных записей — в отдельную таблицу.
5. При повторном запуске читает только записи с `updated_at > watermark`.
6. CLI: `uv run etl-load <repo> <path-to-jsonl>` и `uv run etl-stats <repo>`.

## Критерии «идемпотентности», которые мы будем проверять

Запустить дважды с одним и тем же файлом → **никаких новых строк в `issues`**, watermark тот же. Это и есть проверка, на которую тебя будут гонять на собеседовании. Все три варианта обязательны:

1. **Повторный запуск тех же данных** → 0 новых строк, 0 изменений.
2. **Запуск с обновлёнными данными** (тот же `id`, но `updated_at` старше) → строка обновляется.
3. **Запуск файла с новыми + старыми записями** → новые добавляются, старые не дублируются.

## Что лежит в репозитории

```
LAB-03-postgres-etl/
├── README.md
├── pyproject.toml
├── docker-compose.yml              # Postgres 16
├── .env.example
├── migrations/                     # SQL-миграции (плоские файлы)
│   ├── 001_init.sql
│   └── 002_watermark.sql
├── src/etl_postgres/
│   ├── __init__.py
│   ├── cli.py
│   ├── db.py                       # connection-helper
│   ├── migrate.py                  # применить миграции
│   ├── load.py                     # COPY + upsert
│   ├── watermark.py
│   └── settings.py
├── tests/                          # pytest + Postgres из docker-compose
└── solution/
```

## Схема БД

Это даём готовую, чтобы ты не угадывал.

**`issues`** — целевая таблица:

```sql
CREATE TABLE IF NOT EXISTS issues (
    id              BIGINT       PRIMARY KEY,
    repo            TEXT         NOT NULL,
    number          INTEGER      NOT NULL,
    title           TEXT         NOT NULL,
    state           TEXT         NOT NULL,
    user_login      TEXT         NOT NULL,
    labels          TEXT[]       NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ  NOT NULL,
    updated_at      TIMESTAMPTZ  NOT NULL,
    closed_at       TIMESTAMPTZ,
    body            TEXT,
    html_url        TEXT         NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_issues_repo_updated ON issues (repo, updated_at DESC);
```

**`etl_watermark`** — таблица состояния:

```sql
CREATE TABLE IF NOT EXISTS etl_watermark (
    repo            TEXT         PRIMARY KEY,
    last_updated_at TIMESTAMPTZ  NOT NULL,
    last_run_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

## Поток данных

```
JSONL ─► читаем по строке ─► фильтр по watermark ─► COPY в staging_issues
                                                          │
                                                          ▼
                                        INSERT ... SELECT FROM staging
                                        ON CONFLICT (id) DO UPDATE
                                                          │
                                                          ▼
                                        UPDATE etl_watermark SET last_updated_at = ...
```

`staging_issues` — временная таблица (`CREATE TEMP TABLE ... ON COMMIT DROP`), её даже создавать не надо в миграциях.

## docker-compose

В файле уже готов Postgres 16. Запуск:

```bash
docker compose up -d
docker compose ps                    # убедиться, что healthy
```

Подключение:

```
host=localhost port=5433 user=etl password=etl_pw dbname=etl
```

(Порт 5433, чтобы не конфликтовать с локальным Postgres на 5432.)

После работы — `docker compose down -v` (минус volume, чтобы база была чистой при следующем запуске).

## CLI

```bash
# Применить миграции (один раз / после изменений в migrations/)
uv run etl-migrate

# Залить файл
uv run etl-load apache/airflow data/airflow_issues.jsonl

# Посмотреть статистику
uv run etl-stats apache/airflow
```

Ожидаемый вывод `etl-stats`:

```
repo=apache/airflow rows=1234 last_updated_at=2024-03-20T10:15:00Z last_run_at=2024-03-21T09:00:00Z
```

## Критерии приёмки

1. `docker compose up -d` поднимает Postgres healthy за < 30 секунд.
2. `uv run pytest -v` — все зелёные. Тесты сами поднимают Postgres (используй docker compose) или предполагают, что он уже запущен (смотри `tests/conftest.py`).
3. `uv run ruff check .` — exit 0.
4. `uv run mypy src` — exit 0.
5. **Idempotency-тест** (есть в тестах):
   - Залить файл первый раз → N строк в `issues`.
   - Залить тот же файл второй раз → ровно N строк, watermark не изменился, ни одна запись не «трогнута» (можно убедиться через `xmin`).
6. **Bulk** через COPY, не построчный INSERT.

## Что должно быть в коде (минимум)

- `psycopg3` (не `psycopg2`!), с context managers для соединения и транзакции.
- `COPY` через `cur.copy()` и `copy.write_row()` (binary protocol желателен, но текстовый ок).
- Транзакция целиком: COPY → INSERT...ON CONFLICT → UPDATE watermark. Если что-то упало — откат.
- Type hints. Pydantic-settings для конфига. Pathlib для путей.

## Hints

<details>
<summary>Hint 1: psycopg3 COPY синтаксис</summary>

```python
with conn.cursor() as cur:
    cur.execute("CREATE TEMP TABLE staging (LIKE issues INCLUDING ALL) ON COMMIT DROP")
    with cur.copy(
        "COPY staging (id, repo, number, title, state, user_login, labels, "
        "created_at, updated_at, closed_at, body, html_url) FROM STDIN"
    ) as copy:
        for row in rows:
            copy.write_row(row)
```

`row` — это tuple в правильном порядке колонок. `labels` — Python-list, psycopg3 сам адаптирует в `text[]`.

</details>

<details>
<summary>Hint 2: ON CONFLICT — что писать</summary>

```sql
INSERT INTO issues (...)
SELECT ... FROM staging
ON CONFLICT (id) DO UPDATE
SET title = EXCLUDED.title,
    state = EXCLUDED.state,
    labels = EXCLUDED.labels,
    updated_at = EXCLUDED.updated_at,
    closed_at = EXCLUDED.closed_at,
    body = EXCLUDED.body
WHERE issues.updated_at < EXCLUDED.updated_at;
```

`WHERE issues.updated_at < EXCLUDED.updated_at` — оптимизация: если запись пришла такая же или старее, не делаем UPDATE. Это снижает write-нагрузку и WAL.

</details>

<details>
<summary>Hint 3: watermark</summary>

```python
def get_watermark(conn, repo: str) -> datetime | None:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT last_updated_at FROM etl_watermark WHERE repo = %s",
            (repo,),
        )
        row = cur.fetchone()
        return row[0] if row else None

def update_watermark(conn, repo: str, new_ts: datetime) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO etl_watermark (repo, last_updated_at) VALUES (%s, %s) "
            "ON CONFLICT (repo) DO UPDATE "
            "SET last_updated_at = EXCLUDED.last_updated_at, last_run_at = NOW()",
            (repo, new_ts),
        )
```

</details>

<details>
<summary>Hint 4: миграции — простая система</summary>

Не тащи alembic. Сделай простой раннер: читай файлы из `migrations/*.sql` в алфавитном порядке, выполни. Состояние храни в таблице `schema_migrations(version TEXT PRIMARY KEY)`.

</details>

<details>
<summary>Hint 5: тесты — фикстура чистой схемы</summary>

В `conftest.py` сделай fixture, которая в начале каждого теста делает `TRUNCATE issues, etl_watermark`. Не пересоздавай схему, это медленно.

```python
@pytest.fixture
def clean_db(conn):
    with conn.cursor() as cur:
        cur.execute("TRUNCATE issues, etl_watermark RESTART IDENTITY CASCADE")
    conn.commit()
    yield conn
```

</details>
