# LAB-04 — Capstone: production-grade end-to-end ETL

**Время на работу**: 12-16 часов
**Сложность**: capstone
**Что используем**: ВСЁ. httpx, tenacity, pydantic, pydantic-settings, structlog, psycopg3, pandas, pyarrow, pytest, pytest-cov, ruff, mypy, docker-compose, GitHub Actions.

## Это не учебная задача. Это твой первый production-pipeline.

Всё, что ты учил последние два месяца, собирается в один проект. После сдачи этот репозиторий пойдёт в твой GitHub профиль и в резюме. На собеседовании на позицию junior DE этот код будут открывать и листать.

## Что строим

End-to-end ETL pipeline, который:

1. **Extract**: тянет issues из GitHub API одного публичного репозитория (логика из LAB-02).
2. **Land**: сохраняет сырой JSON постранично в `data/raw/{repo}/{date}/page_*.jsonl.gz` — это **raw layer**, immutable, gzipped.
3. **Transform**: с помощью pandas нормализует, чистит, проверяет схему и пишет в **Parquet** (partitioned by `event_date`).
4. **Load**: COPY-bulk из Parquet в Postgres staging → `ON CONFLICT` upsert в `issues` (логика из LAB-03).
5. **Watermark**: инкрементальная загрузка по `updated_at`.
6. **Logging**: structlog c контекстом (`pipeline_id`, `step`, `repo`).
7. **Settings**: pydantic-settings через `.env`.
8. **CLI**: `uv run etl run <owner>/<repo>`.
9. **CI**: GitHub Actions с lint + type-check + tests + coverage.

## Архитектура

```
┌──────────┐     ┌──────────┐     ┌──────────────┐     ┌──────────┐
│  GitHub  │────▶│  Extract │────▶│   Land       │────▶│ Transform│
│   API    │     │  (httpx) │     │ raw/.jsonl.gz│     │ (pandas) │
└──────────┘     └──────────┘     └──────────────┘     └─────┬────┘
                                                              │
                                                              ▼
                                                       ┌──────────────┐
                                                       │   Parquet    │
                                                       │ (partitioned)│
                                                       └─────┬────────┘
                                                             │
                                                             ▼
                                                       ┌──────────┐
                                                       │   Load   │
                                                       │ (COPY +  │
                                                       │  upsert) │
                                                       └─────┬────┘
                                                             │
                                                             ▼
                                                       ┌──────────┐
                                                       │ Postgres │
                                                       └──────────┘
```

Каждый этап — отдельный модуль и отдельная команда CLI. Их можно запускать по отдельности (для отладки) или вместе через `etl run`.

## Что лежит в репозитории

```
LAB-04-capstone-etl/
├── README.md
├── pyproject.toml
├── docker-compose.yml
├── .env.example
├── .github/workflows/ci.yml
├── migrations/
│   ├── 001_init.sql
│   └── 002_watermark.sql
├── src/etl/
│   ├── __init__.py
│   ├── settings.py
│   ├── logging_config.py
│   ├── client.py             # GitHub client (как в LAB-02)
│   ├── extract.py            # вызывает client, передаёт дальше
│   ├── land.py               # пишет JSONL.gz
│   ├── transform.py          # pandas-нормализация → Parquet
│   ├── load.py               # COPY + upsert (как в LAB-03)
│   ├── pipeline.py           # связка всех этапов
│   └── cli.py                # argparse: extract/land/transform/load/run/migrate/stats
├── tests/
│   ├── conftest.py
│   ├── test_client.py
│   ├── test_transform.py
│   ├── test_load.py          # @integration
│   └── test_pipeline.py      # @integration end-to-end
└── solution/
```

## Слои данных

### Raw (immutable)
```
data/raw/{owner}__{repo}/{YYYY-MM-DD}/page_0001.jsonl.gz
data/raw/{owner}__{repo}/{YYYY-MM-DD}/page_0002.jsonl.gz
...
```
Сырой ответ API, gzipped. **Никогда не удаляй и не переписывай** — это контракт с источником.

### Curated (Parquet)
```
data/parquet/issues/event_date=2024-03-15/part-001.parquet
data/parquet/issues/event_date=2024-03-16/part-001.parquet
...
```
Нормализованные данные с типами. `event_date` — это `DATE(updated_at)`, используется для partition pruning при чтении.

### Postgres
Финальная таблица `issues` для аналитики через SQL.

## CLI

```bash
# Подготовка
docker compose up -d
uv run etl migrate

# Полный pipeline
uv run etl run apache/airflow --state open

# Стадии по отдельности (для отладки)
uv run etl extract apache/airflow
uv run etl land apache/airflow
uv run etl transform apache/airflow
uv run etl load apache/airflow

# Статистика
uv run etl stats apache/airflow
```

## Settings

```env
GITHUB_TOKEN=
GITHUB_BASE_URL=https://api.github.com
LOG_LEVEL=INFO
PER_PAGE=100
RETRY_MAX_ATTEMPTS=5

PG_HOST=localhost
PG_PORT=5434
PG_USER=etl
PG_PASSWORD=etl_pw
PG_DATABASE=etl

DATA_DIR=data
```

## Критерии приёмки

Это capstone. Список длинный.

### Функциональность
1. `docker compose up -d` поднимает Postgres healthy.
2. `uv run etl migrate` — применяет миграции.
3. `uv run etl run octocat/Hello-World` — full pipeline, end-to-end, без ошибок.
4. Повторный запуск `etl run` ничего не дублирует (watermark работает).
5. `data/raw/...` содержит JSONL.gz по страницам.
6. `data/parquet/issues/event_date=*/*.parquet` partitioned правильно, читается через `pyarrow`.
7. `etl stats` показывает корректное число строк и watermark.

### Качество
8. `uv run pytest -v` — все тесты зелёные.
9. **Coverage ≥ 70%**: `uv run pytest --cov=src --cov-report=term --cov-fail-under=70`.
10. `uv run ruff check .` — exit 0.
11. `uv run mypy src` — strict, exit 0.
12. **CI на GitHub Actions** зелёный: те же шаги lint+type+test+coverage, плюс Postgres-сервис.

### Документация
13. README в самом проекте (отдельный от учебного `README.md` лабы) описывает:
    - что делает pipeline (1-2 абзаца);
    - как запустить локально (4-6 шагов);
    - архитектурную диаграмму (ASCII или mermaid);
    - решения и trade-offs (что выбрано и почему).

### Подводные камни, которые мы проверим
14. **Атомарность** транзакции в `load`: если COPY прошёл, а INSERT упал — БД должна остаться в чистом виде.
15. **Раздельные стадии**: можно запустить только `transform` (если raw уже есть), не делая HTTP-запросов.
16. **Идемпотентность** на каждой стадии (можно повторить безопасно).
17. **Логи структурированные** — стоит включить `JSONRenderer` для прода. В тестах достаточно `KeyValueRenderer`.

## Что должно быть в проектном README (внутри репозитория)

Шаблон (просто заполни своими словами):

```markdown
# GitHub Issues ETL

Production-grade ETL pipeline. Extract issues из GitHub API,
складывает raw в gzipped JSONL, normalize в Parquet, грузит в Postgres
с идемпотентным upsert и watermark.

## Quick start

1. `cp .env.example .env` — заполни GITHUB_TOKEN.
2. `docker compose up -d`
3. `uv sync`
4. `uv run etl migrate`
5. `uv run etl run apache/airflow`

## Architecture

[ASCII или mermaid диаграмма]

## Trade-offs

- COPY текстовый, не binary, для читаемости. Binary быстрее на ~30%, но...
- ...
```

## Hints (минимум, это финал)

<details>
<summary>Hint 1: с какого этапа начать</summary>

Не пытайся написать всё за один раз. Поэтапно:
1. Сначала Extract+Land — просто скачать и сохранить JSONL.gz. Без БД.
2. Потом Transform — прочитать JSONL.gz, превратить в DataFrame, записать Parquet.
3. Потом Load — прочитать Parquet, залить в Postgres.
4. Потом Watermark.
5. Потом CI.

</details>

<details>
<summary>Hint 2: pandas + Parquet partition</summary>

```python
import pyarrow as pa
import pyarrow.parquet as pq

df["event_date"] = df["updated_at"].dt.date
table = pa.Table.from_pandas(df, preserve_index=False)
pq.write_to_dataset(
    table,
    root_path="data/parquet/issues",
    partition_cols=["event_date"],
    existing_data_behavior="overwrite_or_ignore",
)
```

Читать обратно: `pq.read_table("data/parquet/issues")` или с фильтром по дате.

</details>

<details>
<summary>Hint 3: contextvars для логирования</summary>

Чтобы во всех логах одного запуска был один `pipeline_id`:

```python
import structlog
log = structlog.get_logger()
log = log.bind(pipeline_id=uuid.uuid4().hex[:8], repo=repo)
```

Передавай этот `log` через всё дерево вызовов.

</details>

<details>
<summary>Hint 4: GitHub Actions postgres service</summary>

```yaml
services:
  postgres:
    image: postgres:16-alpine
    env:
      POSTGRES_PASSWORD: etl_pw
      POSTGRES_USER: etl
      POSTGRES_DB: etl
    ports: ['5434:5432']
    options: --health-cmd "pg_isready -U etl" --health-interval 2s --health-retries 10
```

</details>

<details>
<summary>Hint 5: атомарность Land + Transform</summary>

Пиши файлы во временный путь `data/raw/.../page_0001.jsonl.gz.tmp`, в конце `os.replace` в финальное имя. Так половинчатый файл никогда не попадёт в выход. То же для Parquet — пиши через `tmp` директорию и `os.replace`.

</details>

## Submission

Создай новый репозиторий **с понятным человеческим именем** — например `github-issues-etl`. Не называй его `python01-lab-04-capstone-etl` — это для тебя репутационный артефакт, должен звучать профессионально.

В README репозитория сразу напиши:

> Pet-project: ETL-pipeline для GitHub Issues. Часть курса Python for Data Engineering. Что внутри: idempotent upsert, Parquet partitioning, structured logging, CI...

Это то, что увидит рекрутёр. Сделай красиво.
