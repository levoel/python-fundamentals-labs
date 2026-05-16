# LAB-01 — Парсер реального legacy CSV

**Время на работу**: 4-6 часов
**Сложность**: beginner+
**Что используем**: csv, pathlib, pydantic, decimal, datetime, pytest, ruff, mypy

## Контекст

Ты только что вышел на работу в data-команду небольшой компании. На второй день к тебе подходит team-lead и говорит:

> Слушай, нам каждую неделю присылают три CSV-файла: продажи из 1С, банковская выписка, экспорт от партнёра. Аналитики потом сводят их в один отчёт, но руками — это ад. Можешь написать парсер, который читает все три файла и складывает данные в один JSONL-файл с нормализованной схемой? Образцы в `data/input/`. Эталонный результат, как должно получиться, — в `data/expected/`. На неделю времени.

Ты открываешь файлы. Один в `cp1251`, точка с запятой как разделитель, амортизированные кавычки. Второй с BOM, многострочными ячейками. Третий с битыми датами и пустыми полями. Добро пожаловать в data engineering.

## Цель

Написать парсер, который:

1. Принимает на вход путь к CSV-файлу одного из трёх типов.
2. Автоматически определяет, какой это тип файла (по заголовкам или имени файла).
3. Парсит файл, обрабатывая все edge cases.
4. Валидирует каждую запись через Pydantic-модель `SaleRecord`.
5. Записывает результат в JSONL — один JSON-объект на строку.
6. Битые записи логирует, но **не падает** на них — кладёт в отдельный «карантин» файл.

CLI должен работать примерно так:

```bash
uv run csv-parser parse data/input/sales_1c.csv --out data/output/sales.jsonl --reject data/output/sales.reject.jsonl
```

И выводить статистику:

```
[INFO] file=data/input/sales_1c.csv source=1c rows_total=152 rows_ok=148 rows_rejected=4
[INFO] output=data/output/sales.jsonl
[INFO] rejects=data/output/sales.reject.jsonl
```

## Что лежит в репозитории

```
LAB-01-csv-parser/
├── README.md                        # эта инструкция
├── pyproject.toml                   # зависимости + entry point
├── data/
│   ├── input/                       # три грязных CSV (тебе их парсить)
│   │   ├── sales_1c.csv             # cp1251, ;-разделитель, запятая в числах
│   │   ├── bank_statement.csv       # UTF-8 с BOM, многострочные ячейки
│   │   └── partner_export.csv       # битые даты, пустые поля, дубли
│   └── expected/                    # эталонный JSONL для каждого из трёх
│       ├── sales_1c.jsonl
│       ├── bank_statement.jsonl
│       └── partner_export.jsonl
├── src/csv_parser/                  # пустой starter, сюда пишешь код
│   ├── __init__.py
│   ├── cli.py                       # CLI entry point
│   ├── models.py                    # Pydantic-модели
│   ├── detect.py                    # автодетект источника
│   └── parsers/                     # парсеры на каждый источник
│       ├── __init__.py
│       ├── one_c.py
│       ├── bank.py
│       └── partner.py
├── tests/
│   ├── conftest.py
│   ├── test_detect.py
│   ├── test_parsers.py
│   └── test_cli.py
└── solution/                        # эталон — не смотреть до сдачи!
```

## Нормализованная схема (Pydantic)

Каждая запись в выходном JSONL должна быть валидным `SaleRecord`:

```python
class SaleRecord(BaseModel):
    transaction_id: str             # уникальный ID — строка, не пустая
    occurred_at: datetime           # точка времени в UTC (aware)
    source: Literal["1c", "bank", "partner"]
    counterparty: str               # контрагент (нормализованная строка)
    amount: Decimal                 # сумма, всегда положительная
    currency: str                   # ISO 4217, ровно 3 символа, заглавные
    direction: Literal["in", "out"] # in — приход, out — расход
    description: str | None         # пометка, может быть None
```

Все поля **обязательны**, кроме `description`. Любая запись, в которой не получается заполнить эти поля, должна попасть в reject.

## Что внутри каждого источника

### `sales_1c.csv` — выгрузка из 1С

- Кодировка: **cp1251** (Windows-1251).
- Разделитель: **точка с запятой** (`;`).
- Десятичный разделитель в числах: **запятая** (`1 234,56`).
- Даты: формат `DD.MM.YYYY HH:MM:SS` в локальном времени Москвы (UTC+3).
- Колонки: `Номер документа;Дата;Контрагент;Сумма;Валюта;Тип;Комментарий`.
- `Тип` принимает значения `Поступление` / `Списание` → маппится в `in` / `out`.
- В строках встречаются неразрывные пробелы (`\xa0`), их надо вычищать.

### `bank_statement.csv` — банковская выписка

- Кодировка: **UTF-8 с BOM** (`utf-8-sig`).
- Разделитель: **запятая**.
- В одной из ячеек может быть **перенос строки** в кавычках — это валидный CSV, `csv.reader` сам справится, главное не открывать файл руками построчно.
- Даты: ISO 8601 с явной таймзоной (`2024-03-15T14:30:00+03:00`).
- Колонки: `tx_id,timestamp,counterparty,debit,credit,currency,memo`.
- Если заполнено `debit` — это `out`, если `credit` — это `in`. Одна из колонок всегда пустая.

### `partner_export.csv` — экспорт от партнёра

- Кодировка: UTF-8.
- Разделитель: запятая.
- **Кривое качество**: пустые ячейки, даты в формате `Mar 15, 2024` или `15/03/2024` (миксованы в одном файле), отрицательные суммы (значит расход), дубли строк.
- Колонки: `id,date,party,amount,ccy,note`.
- Если `amount` отрицательный — `direction = "out"`, `amount` → `abs()`. Если положительный — `direction = "in"`.

## Критерии приёмки

Лаба считается сданной, если:

1. **Все тесты проходят**:
   ```bash
   uv run pytest -v
   ```
   Вывод: `XX passed, 0 failed`.

2. **Линтер ruff чистый**:
   ```bash
   uv run ruff check .
   ```
   Exit code 0, никаких сообщений.

3. **mypy strict проходит**:
   ```bash
   uv run mypy src
   ```
   Exit code 0.

4. **CLI обрабатывает все три файла**:
   ```bash
   uv run csv-parser parse data/input/sales_1c.csv --out /tmp/a.jsonl --reject /tmp/a.rej.jsonl
   uv run csv-parser parse data/input/bank_statement.csv --out /tmp/b.jsonl --reject /tmp/b.rej.jsonl
   uv run csv-parser parse data/input/partner_export.csv --out /tmp/c.jsonl --reject /tmp/c.rej.jsonl
   ```
   В каждом случае печатает статистику, создаёт оба файла.

5. **Выход совпадает с эталоном** (по нормализованным JSONL):
   Тесты сами это проверяют через `data/expected/*.jsonl`.

## Что должно быть в коде (минимум)

- Используй `pathlib.Path`, а не `os.path`.
- Все суммы — через `Decimal`, не `float`.
- Все даты в UTC, aware (`datetime` с `tzinfo`).
- Хотя бы простой `structlog` или stdlib `logging` для статистики.
- Type hints везде. `list[str]`, `dict[str, int]` — современный синтаксис (PEP 585).
- Pydantic v2.
- CLI — на `argparse` или `typer`. Без сторонних UI-фреймворков.

## Hints

Подсматривай по одной — не открывай сразу все.

<details>
<summary>Hint 1: с чего начать</summary>

Сделай работающий happy-path-парсер для одного файла без edge cases. Открой файл, прочитай заголовки, спарси первые 5 строк, выведи в stdout. Только когда это работает, обрабатывай остальное.

</details>

<details>
<summary>Hint 2: как детектить источник</summary>

Самый надёжный способ — посмотреть на заголовки. Открой файл, прочитай первую строку (`f.readline()`), нормализуй (lower, strip), сравни с известными наборами:

```python
ONE_C_HEADERS = {"номер документа", "дата", "контрагент"}
BANK_HEADERS = {"tx_id", "timestamp", "counterparty"}
PARTNER_HEADERS = {"id", "date", "party"}
```

Но не забудь сначала разобраться с кодировкой и BOM.

</details>

<details>
<summary>Hint 3: парсим 1С-сумму</summary>

`"1 234,56"` нужно превратить в `Decimal("1234.56")`. Шаги:
1. Убрать неразрывный пробел: `s.replace("\xa0", "")`.
2. Убрать обычные пробелы: `s.replace(" ", "")`.
3. Точки на запятые поменять местами или просто `s.replace(",", ".")`.
4. `Decimal(s)`.

</details>

<details>
<summary>Hint 4: даты в partner-файле</summary>

Можно использовать `dateutil.parser.parse()` — он понимает много форматов из коробки. Но добавь зависимость в `pyproject.toml`. Альтернатива — пробежаться по списку форматов и попробовать каждый через `datetime.strptime` в try/except.

</details>

<details>
<summary>Hint 5: reject записи без падения</summary>

Оберни парсинг каждой строки в try/except. При ошибке логируй и пиши в reject-файл словарь `{"reason": str(err), "raw_row": row}`. Не делай `except Exception` глобально на весь файл — только на одну строку.

</details>

<details>
<summary>Hint 6: как сравнивать с эталоном в тестах</summary>

Прочитай и эталон, и свой выход как `list[dict]`, отсортируй по `transaction_id`, сравни. Datetime сериализуй с `.isoformat()`, Decimal — как строка через `str()`. В тестах используй `assert actual == expected` — pytest покажет diff.

</details>

## Submission

После того, как локально всё зелёное:

1. Создай репозиторий: `https://github.com/<твой-username>/python01-lab-01-csv-parser`.
2. Скопируй содержимое лабы **без папки `solution/`**.
3. Сделай серию коммитов (не один большой).
4. Запушь.
5. Отправь ссылку.

Если идёшь по курсу самостоятельно — просто положи свою папку в портфолио.
