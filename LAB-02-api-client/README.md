# LAB-02 — REST API client с pagination и retries

**Время на работу**: 5-7 часов
**Сложность**: beginner+
**Что используем**: httpx, tenacity, pydantic v2, pydantic-settings, structlog, pytest, ruff, mypy

## Контекст

Та же команда, что и в LAB-01. Через две недели тебя зовут на стендап и говорят:

> Нам нужны все open issues из репозитория `apache/airflow` в Postgres, чтобы аналитика смотрела динамику. Сначала просто вытащи их из GitHub в JSON-файл. Только аккуратно — GitHub имеет лимиты по запросам, страница 100 элементов, можно нарваться на rate-limit. Чтобы потом не переписывать, сразу делай ретраи с backoff.

Это самая частая задача junior DE на первом году — вытащить данные из REST API «грамотно». Без багов уровня «у меня всё работало на 10 страницах, а на 1000-й упало», «я не понял, почему я получил 50% данных», «оно молча легло из-за 429».

## Цель

Написать клиент к GitHub Issues API, который:

1. Тянет все issues публичного репозитория через **cursor pagination** по `Link` header.
2. Валидирует ответ через **Pydantic-модель** `Issue`.
3. На транзиентных ошибках (5xx, network) — **ретраит с exponential backoff** через tenacity.
4. На rate-limit (HTTP 403/429 с заголовком `Retry-After`) — ждёт указанное время и продолжает.
5. Логирует прогресс через **structlog** (структурированные JSON-логи).
6. Конфигурируется через **pydantic-settings** (env-переменные / `.env` файл).
7. Имеет CLI: `uv run github-fetch <owner>/<repo> --out issues.jsonl --state open`.

## Что такое cursor pagination в GitHub API

GitHub возвращает `Link`-header такого вида:

```
Link: <https://api.github.com/repositories/123/issues?page=2>; rel="next",
      <https://api.github.com/repositories/123/issues?page=42>; rel="last"
```

Клиент должен:
1. Сделать первый запрос (`?per_page=100&state=open`).
2. Распарсить `Link`, найти `rel="next"`.
3. Если есть — перейти по URL, повторить.
4. Если нет — закончить итерацию.

Это **сложнее**, чем `offset/limit` — нужно реально парсить заголовок. Это то, чем GitHub API отличается от учебной theory.

## Что лежит в репозитории

```
LAB-02-api-client/
├── README.md
├── pyproject.toml                  # с зависимостями
├── .env.example                    # шаблон переменных окружения
├── src/github_client/
│   ├── __init__.py
│   ├── cli.py                      # CLI entry point
│   ├── client.py                   # сам клиент (httpx + tenacity)
│   ├── models.py                   # Pydantic-модели Issue, Label, User
│   ├── pagination.py               # парсер Link-header + generator
│   └── settings.py                 # pydantic-settings
├── tests/
│   ├── conftest.py
│   ├── test_pagination.py
│   ├── test_client.py              # с httpx.MockTransport
│   └── test_models.py
└── solution/                       # эталон
```

## Что должен уметь клиент

Минимальный API класса `GitHubClient`:

```python
class GitHubClient:
    def __init__(self, token: str | None = None, base_url: str = "https://api.github.com"): ...

    def list_issues(
        self,
        owner: str,
        repo: str,
        state: Literal["open", "closed", "all"] = "open",
    ) -> Iterator[Issue]:
        """Стримит все issues постранично."""

    def __enter__(self) -> GitHubClient: ...
    def __exit__(self, *exc_info) -> None: ...
```

Использование:

```python
with GitHubClient(token=settings.github_token) as gh:
    for issue in gh.list_issues("apache", "airflow", state="open"):
        print(issue.number, issue.title)
```

## Pydantic-модель

Минимальный `Issue` (можешь добавить полей, если нужно):

```python
class Issue(BaseModel):
    id: int
    number: int
    title: str
    state: Literal["open", "closed"]
    user: User                       # login + id
    labels: list[Label] = []
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    body: str | None = None
    html_url: HttpUrl
```

GitHub API возвращает в issues список и **pull requests**. Их надо отфильтровать: у PR есть поле `pull_request`. В модели можно завести `is_pull_request: bool` и фильтровать после парсинга.

## Settings (pydantic-settings)

В `.env.example`:

```
GITHUB_TOKEN=ghp_xxxxx
GITHUB_BASE_URL=https://api.github.com
LOG_LEVEL=INFO
PER_PAGE=100
RETRY_MAX_ATTEMPTS=5
RETRY_BACKOFF_BASE=2.0
```

Класс:

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="")
    github_token: str | None = None
    github_base_url: str = "https://api.github.com"
    log_level: str = "INFO"
    per_page: int = 100
    retry_max_attempts: int = 5
    retry_backoff_base: float = 2.0
```

## Retries — tenacity

На транзиентные ошибки (`httpx.TransportError`, статусы 5xx) клиент **ретраит** с exponential backoff. Например:

```python
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

@retry(
    retry=retry_if_exception_type((httpx.TransportError, TransientHTTPError)),
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=2, min=1, max=30),
    reraise=True,
)
def _get(self, url: str) -> httpx.Response: ...
```

На **rate-limit** (403 с `X-RateLimit-Remaining: 0` или 429) — отдельный путь: прочитай `Retry-After` или `X-RateLimit-Reset`, поспи нужное число секунд, повтори. Это **не** обычный retry — это управляемое ожидание.

## Критерии приёмки

1. `uv run pytest -v` — все тесты зелёные.
2. `uv run ruff check .` — exit 0.
3. `uv run mypy src` — exit 0.
4. **Покрытие** — `uv run pytest --cov=src --cov-report=term` ≥ **70%**.
5. **Smoke test** (не на CI, на ноутбуке):
   ```bash
   uv run github-fetch octocat/Hello-World --out /tmp/issues.jsonl --state open
   ```
   Создаёт файл, в логе видно прогресс по страницам.
6. **Без токена** клиент тоже работает (но с меньшим rate-limit) — он опциональный.

## Тесты — структура

Тесты НЕ должны делать настоящие HTTP-запросы. Используй `httpx.MockTransport`:

```python
def test_paginates_two_pages():
    page1 = httpx.Response(
        200,
        json=[{"id": 1, ...}],
        headers={"Link": '<https://api.github.com/foo?page=2>; rel="next"'},
    )
    page2 = httpx.Response(200, json=[{"id": 2, ...}])
    responses = iter([page1, page2])

    def handler(request: httpx.Request) -> httpx.Response:
        return next(responses)

    transport = httpx.MockTransport(handler)
    client = httpx.Client(transport=transport)
    # ... подсунуть client в GitHubClient или сконструировать на нём
```

В тестах должно быть проверено:
- Парсер `Link`-header возвращает правильный `next`-URL.
- Если `Link` нет — pagination останавливается.
- На 500 retry срабатывает.
- На 429 с `Retry-After: 0` клиент пробует ещё раз.
- На 404 (`Not Found`) поднимает понятную ошибку.
- PR-ы фильтруются.

## Hints

<details>
<summary>Hint 1: с чего начать</summary>

Сделай `parse_link_header(value: str) -> dict[str, str]` — функцию, которая на вход берёт `'<url1>; rel="next", <url2>; rel="last"'` и возвращает `{"next": "url1", "last": "url2"}`. Это самостоятельный кусок, его легко тестировать.

</details>

<details>
<summary>Hint 2: dependency injection httpx-клиента</summary>

Не создавай `httpx.Client()` внутри `GitHubClient.__init__` без возможности подменить. Прими его аргументом (или transport отдельно), чтобы в тестах подменить на `MockTransport`. Это пример из урока 06/06 курса.

</details>

<details>
<summary>Hint 3: фильтрация PR</summary>

```python
if "pull_request" in raw:
    continue  # это PR, не issue
```

</details>

<details>
<summary>Hint 4: тест на retry без задержки</summary>

Tenacity-декоратор замедляет тесты — wait 30 секунд. Подмена через `mock_clock` сложна. Проще: вынеси политику retry в переменную/конфиг, в тестах создавай клиент с `wait_exponential(min=0, max=0)` или `wait_fixed(0)`.

</details>

<details>
<summary>Hint 5: structlog basic</summary>

```python
import structlog
log = structlog.get_logger()
log.info("fetched_page", page=2, items=100, url=str(url))
```

Перед использованием один раз настрой:
```python
structlog.configure(processors=[structlog.processors.JSONRenderer()])
```

</details>

## Submission

Создай репозиторий `python01-lab-02-api-client`, скопируй без `solution/`, делай регулярные коммиты.
