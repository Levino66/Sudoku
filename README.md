# Sudoku Explainer

Решатель судоку, который не просто выдаёт ответ, а объясняет каждый шаг: одиночки,
скрытые одиночки, связанные кандидаты, пары/тройки, X-Wing, Swordfish, XY-Wing,
а для сложных случаев — явно помеченный поиск с предположениями. Ядро расширяется
правилами вариантов: термометры, стрелки, клетки-убийцы, анти-король, анти-конь,
диагонали.

[![CI](https://gitverse.ru/api/repos/OWNER/REPO/actions/workflows/ci.yml/badge.svg?lang=ru)](https://gitverse.ru/OWNER/REPO/cicd?workflow=ci.yml&workflowName=CI)

> Замените `OWNER/REPO` в ссылке бейджа после создания репозитория на GitVerse.

## Документация

- [docs/USAGE.md](docs/USAGE.md) — пошаговое руководство: установка, первый
  запуск, команды, форматы, проверка решения и единственности, решение проблем.
- Ниже в этом файле — краткий обзор, архитектура и описание CI/CD.

## Быстрый старт

Для запуска достаточно Python 3.11+:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e .
python -m sudoku solve examples/classic.txt
```

Для разработки (pytest, ruff, mypy, build, Hypothesis):

```bash
python -m pip install -e ".[dev]"
```

Для работы с Excel нужен extra `excel` (он уже входит в `dev`):

```bash
python -m pip install -e ".[excel]"
python -m sudoku solve grid.xlsx --output solved.xlsx
```

Проверка установленного wheel и CLI:

```bash
python -m pip install build
python -m build
python -m pip install dist/*.whl
python -m sudoku solve examples/classic.txt --brief --no-guess
```

## Команды

```text
sudoku solve <input> [--variant classic|diagonal|anti-knight|anti-king|...]
                     [--constraints extra.json] [--format text|json]
                     [--no-guess] [--brief] [--max-depth N]
                     [--time-limit SECONDS] [--output FILE]
sudoku validate <input> [--solution FILE]
sudoku count <input> [--limit N] [--max-nodes N] [--format text|json]
sudoku techniques
sudoku constraints
```

`<input>` — файл `.txt`, `.json`, `.xlsx` или `-` для чтения из stdin.

Примеры:

```bash
# Показать решение и объяснение
sudoku solve examples/classic.txt

# Только машинный результат (решение + журнал шагов)
sudoku solve examples/classic.txt --format json > result.json

# Запретить перебор: решать только объяснимыми приёмами
sudoku solve examples/hard.txt --no-guess

# Прочитать головоломку из stdin (Linux/macOS)
sudoku solve - --brief < examples/classic.txt

# Проверить готовое решение
sudoku validate examples/classic.txt --solution solved.txt

# Проверить, единственно ли решение
sudoku count examples/classic.txt
```

Коды возврата: `0` — решено/проверка успешна, `2` — решение не найдено
(в режиме `--no-guess`), `1` — ошибка ввода или некорректное решение,
`3` — проверка `count` остановлена по лимиту узлов.

## Форматы ввода

### Текст

Девять строк по девять символов; `.`, `0` и `_` означают пустую клетку. Разделители
`|`, `+`, `-` и пробелы игнорируются. Поддерживаются также поля 4×4 и 6×6.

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

### JSON

```json
{
  "schema": 1,
  "variant": "thermo",
  "size": 9,
  "givens": [
    "53..7....",
    "6..195...",
    ".98....6.",
    "8...6...3",
    "4..8.3..1",
    "7...2...6",
    ".6....28.",
    "...419..5",
    "....8..79"
  ],
  "constraints": [
    {"type": "thermo", "cells": ["R1C3", "R1C4"]},
    {"type": "killer", "cells": ["R5C1", "R5C2"], "sum": 10},
    {"type": "arrow", "circle": "R1C1", "path": ["R1C2", "R1C3"]},
    {"type": "anti-knight"},
    {"type": "diagonal"}
  ]
}
```

Координаты задаются как `R<строка>C<столбец>`, нумерация с единицы. Поле `variant`
может быть `classic`, `diagonal`/`sudoku-x`, `anti-knight`, `anti-king`, `thermo`,
`arrow`, `killer`, `custom`. Сами правила задаются списком `constraints`; пресеты
добавляют ограничения автоматически (например, `anti-knight`).

Поддерживаемые ограничения:

| Тип | Параметры | Смысл |
| --- | --- | --- |
| `thermo` | `cells` — путь | значения строго возрастают |
| `arrow` | `circle`, `path` | значение в кружке равно сумме пути |
| `killer` | `cells`, `sum`, `distinct` | сумма клеток; по умолчанию цифры различаются |
| `anti-king` | — | клетки на ход короля не содержат одинаковых цифр |
| `anti-knight` | — | клетки на ход коня не содержат одинаковых цифр |
| `diagonal` | — | обе главные диагонали являются областями «все разные» |

### Excel

Читается первый найденный блок 9×9 на активном листе. `--output result.xlsx`
записывает решение на новый лист. Старый `grid.xlsx` из корня репозитория
поддерживается как входной файл.

Вместо файла можно передать `-`, чтобы прочитать головоломку из stdin:

```bash
python -m sudoku solve - --brief < examples/classic.txt
Get-Content examples/classic.txt | python -m sudoku solve - --brief
```

## Как устроено объяснение

Каждый шаг — это структура `Step` с типом, приёмом, уровнем сложности,
человекочитаемым описанием, точными поставленными значениями и исключёнными
кандидатами. Журнал можно воспроизвести: `replay_steps()` применяет шаги к
начальному состоянию и получает финальную сетку. JSON-вывод содержит те же шаги:

```json
{
  "status": "solved_logic",
  "message": "Решение найдено только логическими приёмами.",
  "guesses": 0,
  "max_level": 1,
  "steps": [
    {
      "kind": "technique",
      "technique": "naked_single",
      "level": 1,
      "title": "Одиночка в клетке",
      "description": "В R1C3 остался единственный кандидат 4.",
      "placements": [{"cell": 2, "value": 4}],
      "eliminations": []
    }
  ]
}
```

Правила варианта и логические приёмы всегда сначала пытаются сделать ход без
перебора. Если логика зашла в тупик, включается поиск: он выбирает клетку с
наименьшим числом кандидатов (MRV), фиксирует предположение отдельным шагом и
отбрасывает ветку при противоречии. В журнал успешного решения попадают только
шаги успешной ветки, поэтому его можно воспроизвести. Флаг `--no-guess` полностью
отключает поиск. Флаг `--time-limit` (по умолчанию 30 секунд, `0` — без
ограничения) защищает от слишком долгого перебора.

Команда `count` не строит объяснение, а считает решения с тем же набором правил:

```bash
python -m sudoku count examples/classic.txt
python -m sudoku count examples/classic.txt --limit 5 --format json
```

Она позволяет отличить единственное решение от нескольких и проверяет
головоломки вариантов.

## Архитектура

```text
src/sudoku/
  geometry.py      клетки, строки, столбцы, блоки, диагонали, соседи
  state.py         значения и кандидаты (битовые маски), снимки состояния
  constraints.py   AllDifferent, Thermo, Arrow, KillerCage, PairwiseRule
  variants.py      сборка варианта: геометрия + ограничения
  techniques.py    реестр логических приёмов
  counting.py      подсчёт решений и проверка единственности
  solver.py        цикл «правила → приёмы → объяснённый поиск»
  formats.py       текст, JSON, Excel
  render.py        человекочитаемый вывод
  cli.py           командная строка
```

Ключевые инварианты:

- ограничения только **исключают** кандидатов и сообщают причину;
- приёмы находят один ход и возвращают `Step`, не меняя состояние;
- состояние меняет только решатель, применяя шаг;
- каждый шаг можно воспроизвести, а итоговое решение независимо проверяется
  всеми ограничениями.

### Как добавить правило

1. Создайте наследника `Constraint` в `constraints.py` (или отдельном модуле).
2. Реализуйте `validate()` для проверки полного решения и `propagate()` для
   безопасного сужения кандидатов. `propagate` обязан возвращать только те
   исключения, которые следуют из текущего состояния; при невозможности —
   `Step(contradiction=...)`.
3. Зарегистрируйте тип в `build_puzzle()` в `variants.py` и добавьте пример JSON.
4. Добавьте модульные тесты на положительный и отрицательный случаи, а также
   end-to-end тест решения варианта.
5. Обновите таблицу в README и `constraint_catalog()`.

### Как добавить приём

1. Напишите функцию `technique(state) -> Step | None`, возвращающую один шаг.
2. Используйте только текущие кандидаты и точные посылки; описание должно
   объяснять, почему исключение или постановка корректны.
3. Добавьте функцию в `TECHNIQUES` в порядке возрастания сложности и в
   `technique_catalog()`.
4. Добавьте тест на срабатывание и тест, что приём не делает ложных исключений.
5. Проверьте, что `pytest` и `--no-guess` на фикстурах остаются зелёными.

## Проверки

```bash
python -m pytest
python -m ruff check src tests tools
python -m ruff format --check src tests tools
python -m mypy
```

Тесты включают:

- unit-тесты геометрии, форматов, ограничений и каждого приёма;
- end-to-end решения классических и вариантных головоломок;
- проверку каждого шага: исключения не должны удалять значение из известного
  решения, постановки должны быть допустимы, журнал должен воспроизводиться;
- property-based тесты Hypothesis на случайных преобразованиях корректных сеток;
- CLI-тесты, проверку единственности решений, тега релиза и smoke-тест wheel;
- покрытие ядра не ниже 80% в CI.

## CI/CD в GitVerse

Workflow лежит в `.gitverse/workflows/ci.yml`:

- `lint` — ruff;
- `types` — mypy;
- `tests` — матрица Python 3.11/3.12/3.13, coverage и артефакт `coverage.xml`;
- `package` — сборка sdist/wheel, установка wheel в чистое окружение и smoke-тест
  CLI, артефакт `dist`;
- `release` — на тег `v*` после зелёных тестов и сборки: проверка соответствия
  тега версии из `pyproject.toml` и создание релиза GitVerse с wheel/sdist.

Для релиза добавьте в настройках репозитория GitVerse секрет `GITVERSE_API_KEY`
(API-ключ с правом «Репозитории → Запись»). Защитите основную ветку, включив
обязательные проверки CI в branch protection. Бейдж CI вставьте из интерфейса
GitVerse (CI/CD → нужный workflow → «Создать статус-бейдж»).

Релиз:

```bash
# версия в pyproject.toml должна совпадать с тегом
git tag v0.1.0
git push gitverse v0.1.0
```

## Ограничения и планы

- Полноценно поддержан размер 9×9; геометрия и парсеры умеют 4×4/6×6, но
  фикстуры и UI ориентированы на 9×9.
- Killer и стрелки используют безопасное, но не самое сильное арифметическое
  сужение; более сильные методы (combinations, cage splitting) можно добавить
  как отдельные ограничения/приёмы.
- `solve` возвращает одно решение; команда `count` проверяет единственность
  (с ограничением `--max-nodes`). Генерации новых головоломок пока нет.
- Старый учебный код `main.py`/`excel.py` оставлен в `legacy/` для истории и не
  используется пакетом.

## Лицензия

MIT.
