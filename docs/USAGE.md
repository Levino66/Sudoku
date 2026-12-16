# Руководство по запуску и работе

Это пошаговое руководство: как установить Sudoku Explainer, запустить его,
решить обычное судоку 9×9, проверить ответ и работать с вариантами.
Краткий обзор проекта находится в [README.md](../README.md).

## 1. Что понадобится

- Python 3.11, 3.12 или 3.13.
- `pip` (обычно идёт вместе с Python).
- Терминал: PowerShell, Windows Terminal, bash или zsh.
- Для чтения и записи Excel — дополнительный пакет `openpyxl`
  (ставится вместе с extra `excel`).

Проверить Python:

```bash
python --version
```

Если команда `python` не найдена, попробуйте `py --version` в Windows или
`python3 --version` в Linux/macOS. Дальше в примерах используется `python`.

## 2. План первого запуска

1. Создать виртуальное окружение в папке проекта.
2. Активировать окружение.
3. Установить пакет командой `python -m pip install -e .`.
4. Проверить версию: `python -m sudoku --version`.
5. Решить готовый пример: `python -m sudoku solve examples/classic.txt`.
6. Проверить готовое решение командой `validate`.
7. Проверить единственность решения командой `count`.
8. Для разработки установить `.[dev]` и запустить `pytest`.

## 3. Установка

### 3.1. Из исходников (обычный вариант)

```bash
git clone https://gitverse.ru/OWNER/REPO.git
cd REPO
python -m venv .venv
```

Активация окружения:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bat
:: Windows cmd
.venv\Scripts\activate.bat
```

```bash
# Linux / macOS
source .venv/bin/activate
```

Установка пакета и команды `sudoku`:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

После установки работают оба варианта запуска:

```bash
python -m sudoku --help
sudoku --help
```

`python -m sudoku` удобнее: он не зависит от того, попал ли каталог со
скриптами в `PATH`.

### 3.2. Для разработки

```bash
python -m pip install -e ".[dev]"
```

Extra `dev` добавляет pytest, Hypothesis, ruff, mypy, build, pytest-cov и
openpyxl. Эти инструменты нужны для тестов, проверки стиля и сборки пакета.

### 3.3. Excel

```bash
python -m pip install -e ".[excel]"
```

Без `openpyxl` команды с `.xlsx` завершатся понятной ошибкой с подсказкой,
остальные форматы продолжат работать.

### 3.4. Из готового wheel

```bash
python -m pip install build
python -m build
python -m pip install dist/sudoku_explainer-0.1.0-py3-none-any.whl
```

Для запуска из wheel нужен только сам wheel; dev-инструменты не требуются.
Проверка:

```bash
python -m sudoku solve examples/classic.txt --brief --no-guess
```

## 4. Первое решение 9×9

В репозитории уже есть пример `examples/classic.txt`:

```text
530070000
600195000
098000060
800060003
400803001
700020006
060000280
000419005
000080079
```

Полное решение с объяснением:

```bash
python -m sudoku solve examples/classic.txt
```

Будут показаны исходная сетка, решение, список шагов, статус, число
предположений и время. Если нужен только итог:

```bash
python -m sudoku solve examples/classic.txt --brief
```

Машинный формат с журналом шагов:

```bash
python -m sudoku solve examples/classic.txt --format json > result.json
```

Сохранение решения в файл:

```bash
python -m sudoku solve examples/classic.txt --output solved.txt
python -m sudoku solve examples/classic.txt --output solved.json
python -m sudoku solve grid.xlsx --output solved.xlsx
```

### Запуск без файла: stdin

Вместо имени файла можно передать `-`. Тогда головоломка читается из
стандартного ввода.

Linux/macOS:

```bash
python -m sudoku solve - --brief < examples/classic.txt
```

PowerShell:

```powershell
Get-Content examples/classic.txt | python -m sudoku solve - --brief
```

JSON тоже можно передать через stdin:

```bash
python -m sudoku solve - --format json < examples/thermo.json
```

## 5. Своя головоломка

### 5.1. Текстовый файл

Создайте `puzzle.txt` с девятью строками по девять символов. Пустые клетки
обозначаются `.`, `0` или `_`. Пробелы, `|`, `+` и строки из дефисов
игнорируются, поэтому можно вставить сетку прямо из интернета.

```text
+-------+-------+-------+
| 5 3 . | . 7 . | . . . |
| 6 . . | 1 9 5 | . . . |
| . 9 8 | . . . | . 6 . |
+-------+-------+-------+
| 8 . . | . 6 . | . . 3 |
| 4 . . | 8 . 3 | . . 1 |
| 7 . . | . 2 . | . . 6 |
+-------+-------+-------+
| . 6 . | . . . | 2 8 . |
| . . . | 4 1 9 | . . 5 |
| . . . | . 8 . | . 7 9 |
+-------+-------+-------+
```

Запуск:

```bash
python -m sudoku solve puzzle.txt
```

Поддерживаются поля 4×4 и 6×6 с обычными блоками; для 9×9 используется
классическая геометрия 3×3.

### 5.2. JSON

JSON удобен для вариантов и дополнительных правил:

```json
{
  "schema": 1,
  "variant": "classic",
  "size": 9,
  "givens": [
    "530070000",
    "600195000",
    "098000060",
    "800060003",
    "400803001",
    "700020006",
    "060000280",
    "000419005",
    "000080079"
  ],
  "constraints": []
}
```

`givens` можно задать строками, плоским списком из 81 числа или списком
списков. Координаты правил записываются как `R<строка>C<столбец>`, нумерация
с единицы.

### 5.3. Excel

Читается первый найденный блок 9×9 на активном листе. Подходит и старый
`grid.xlsx` из корня репозитория:

```bash
python -m sudoku solve grid.xlsx --output solved.xlsx
```

## 6. Команды и флаги

```text
sudoku solve <input> [--variant ...] [--constraints FILE]
                     [--format text|json] [--no-guess] [--brief]
                     [--max-depth N] [--time-limit SECONDS]
                     [--output FILE]
sudoku validate <input> [--variant ...] [--constraints FILE]
                        [--solution FILE]
sudoku count <input> [--variant ...] [--constraints FILE]
                      [--limit N] [--max-nodes N] [--format text|json]
sudoku techniques
sudoku constraints
```

`<input>` — файл `.txt`, `.json`, `.xlsx` или `-` для чтения из stdin.

### Флаги `solve`

| Флаг | Смысл |
| --- | --- |
| `--variant NAME` | выбрать вариант: `classic`, `diagonal`, `anti-knight`, `anti-king`, `thermo`, `arrow`, `killer`, `custom` |
| `--constraints FILE` | добавить правила из JSON-файла (список или объект с полем `constraints`) |
| `--format text\|json` | человекочитаемый вывод или JSON |
| `--no-guess` | запретить поиск, использовать только логические приёмы |
| `--brief` | не печатать шаги в текстовом выводе |
| `--max-depth N` | максимальная глубина поиска, по умолчанию 81 |
| `--time-limit SECONDS` | лимит времени поиска, по умолчанию 30; `0` — без ограничения |
| `--output FILE` | сохранить решение в `.txt`, `.json` или `.xlsx` |

### Коды возврата

| Код | Значение |
| --- | --- |
| `0` | решено, проверка успешна или найдено хотя бы одно решение |
| `1` | ошибка ввода, неизвестный вариант, некорректная сетка |
| `2` | решение не найдено (`--no-guess`, противоречие, нет решений) |
| `3` | проверка `count` остановлена по лимиту узлов |

## 7. Как читать объяснение

Каждый шаг содержит:

- тип (`приём`, `правило`, `поиск`, `противоречие`);
- название приёма и уровень сложности;
- текстовое объяснение;
- поставленные значения вида `R1C3=4`;
- исключённых кандидатов вида `R2C4≠7`.

Пример шага:

```text
  1. [приём, уровень 1] Одиночка в клетке
     В R1C3 остался единственный кандидат 4.
     Поставлено: R1C3=4
```

Статусы:

| Статус | Значение |
| --- | --- |
| `solved_logic` | решение найдено только логикой |
| `solved_with_guess` | понадобился объяснённый поиск |
| `logic_exhausted` | логика зашла в тупик, а поиск запрещён |
| `search_limit` | превышен лимит глубины или времени |
| `unsolvable` | решения нет |
| `invalid_solution` | найденное заполнение не прошло проверку |

`--no-guess` полезен для обучения и для проверки, решается ли головоломка
человеческими приёмами. `--time-limit` защищает от слишком долгого поиска;
для очень сложной задачи лимит можно увеличить или отключить:

```bash
python -m sudoku solve very-hard.txt --time-limit 120
python -m sudoku solve very-hard.txt --time-limit 0
```

## 8. Варианты

Правила задаются в JSON. Пример термометра:

```json
{
  "schema": 1,
  "variant": "thermo",
  "givens": [".........", ".........", ".........", ".........", ".........",
             ".........", ".........", ".........", "........."],
  "constraints": [
    {"type": "thermo", "cells": ["R1C3", "R1C4", "R1C5"]},
    {"type": "anti-knight"},
    {"type": "diagonal"}
  ]
}
```

Запуск:

```bash
python -m sudoku solve examples/thermo.json
python -m sudoku solve examples/anti-knight.json
python -m sudoku solve examples/diagonal.json
python -m sudoku solve examples/killer-arrow-4x4.json
```

Поддерживаемые правила:

| Тип | Параметры | Смысл |
| --- | --- | --- |
| `thermo` | `cells` | значения строго возрастают вдоль пути |
| `arrow` | `circle`, `path` | значение в кружке равно сумме пути |
| `killer` | `cells`, `sum`, `distinct` | сумма клеток; по умолчанию цифры различаются |
| `anti-king` | — | клетки на ход короля не совпадают |
| `anti-knight` | — | клетки на ход коня не совпадают |
| `diagonal` | — | обе главные диагонали содержат все разные цифры |

Список встроенных правил и приёмов всегда доступен командами:

```bash
python -m sudoku constraints
python -m sudoku techniques
```

## 9. Проверка решения и единственности

Проверить структуру головоломки:

```bash
python -m sudoku validate puzzle.txt
```

Проверить готовое решение:

```bash
python -m sudoku validate puzzle.txt --solution solved.txt
python -m sudoku validate puzzle.txt --solution solved.json
```

Проверить, сколько решений у головоломки:

```bash
python -m sudoku count puzzle.txt
python -m sudoku count puzzle.txt --format json
python -m sudoku count puzzle.txt --limit 5
```

Возможные ответы:

- `Решение единственно.` — единственное решение;
- `Найдено несколько решений (не менее 2).` — решений несколько;
- `Решений не найдено...` — головоломка противоречива;
- `Поиск остановлен по лимиту узлов...` — единственность не доказана.

Для больших/сложных головоломок увеличьте `--max-nodes`:

```bash
python -m sudoku count very-hard.txt --limit 2 --max-nodes 1000000
```

`count` использует те же правила варианта, что и `solve`, поэтому проверять
единственность можно и для термометров, стрелок, killer-клеток и других
вариантов.

## 10. Разработка и проверки

Установить dev-зависимости:

```bash
python -m pip install -e ".[dev]"
```

Запустить тесты:

```bash
python -m pytest
```

С покрытием:

```bash
python -m pytest --cov=sudoku --cov-report=term-missing --cov-fail-under=80
```

Проверить стиль и типы:

```bash
python -m ruff check src tests tools
python -m ruff format --check src tests tools
python -m mypy
```

Собрать пакет:

```bash
python -m build
```

CI на GitVerse выполняет эти же шаги: lint, mypy, тесты на Python
3.11–3.13, сборку wheel/sdist, smoke-тест установленного wheel и релиз по
тегу `v*`. Подробности — в [README.md](../README.md) и
`.gitverse/workflows/ci.yml`.

## 11. Если что-то не работает

### `python: command not found`

Установите Python 3.11+ и проверьте, что он есть в `PATH`. В Windows можно
использовать `py` вместо `python`.

### `ModuleNotFoundError: No module named 'sudoku'`

Активируйте виртуальное окружение и установите пакет:

```bash
python -m pip install -e .
```

Либо запускайте из корня репозитория с `PYTHONPATH=src`, но обычная установка
проще.

### Excel: `requires the 'excel' extra`

```bash
python -m pip install -e ".[excel]"
```

### В консоли вместо русских букв странные символы

Файлы проекта хранятся в UTF-8. Используйте современный терминал
(Windows Terminal, PowerShell 7) или задайте кодировку:

```powershell
$OutputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new()
```

### Поиск остановился по лимиту

Увеличьте `--time-limit` или отключите его (`--time-limit 0`). Для `count`
увеличьте `--max-nodes`.

### Головоломка решается, но `count` говорит о нескольких решениях

Это нормально для головоломок с недостаточным числом подсказок: `solve`
возвращает одно допустимое решение, а `count` честно проверяет единственность.
Для классического судоку с единственным решением обычно нужно не менее 17
подсказок.

### CI-бейдж в README не открывается

Замените `OWNER/REPO` в ссылке бейджа на реальный путь репозитория GitVerse
после его создания.

## 12. Структура репозитория

```text
src/sudoku/        пакет: геометрия, правила, приёмы, решатель, CLI
tests/             unit, end-to-end, property-based и CLI-тесты
examples/          текстовые и JSON-примеры, включая варианты
docs/USAGE.md      это руководство
tools/             вспомогательные скрипты (проверка тега релиза)
legacy/            старый учебный код, пакетом не используется
.gitverse/         workflow CI/CD для GitVerse
```

## 13. Куда смотреть дальше

- [README.md](../README.md) — обзор, архитектура и CI/CD.
- `examples/` — готовые входные файлы.
- `src/sudoku/cli.py` — все команды и флаги.
- `src/sudoku/constraints.py` — реализация правил.
- `src/sudoku/techniques.py` — логические приёмы.
- `tests/` — примеры использования API и проверки корректности.
