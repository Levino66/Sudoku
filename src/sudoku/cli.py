"""Command-line interface for the explainable Sudoku solver."""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from sudoku import __version__
from sudoku.constraints import constraint_catalog
from sudoku.counting import DEFAULT_MAX_NODES, count_solutions
from sudoku.formats import (
    PuzzleData,
    load_puzzle,
    parse_json,
    parse_text,
    write_solution,
)
from sudoku.render import render_text
from sudoku.solver import Solver, SolveResult
from sudoku.techniques import technique_catalog


def _read_extra_constraints(path: str) -> list[dict[str, Any]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    raw = payload.get("constraints", []) if isinstance(payload, dict) else payload
    if not isinstance(raw, list) or not all(isinstance(item, dict) for item in raw):
        raise ValueError("constraint file must be a list or an object with 'constraints'")
    return [dict(item) for item in raw]


def _load_data(args: argparse.Namespace) -> PuzzleData:
    if args.input == "-":
        raw = sys.stdin.read()
        puzzle = parse_json(raw) if raw.lstrip().startswith("{") else parse_text(raw)
        puzzle.source = "<stdin>"
    else:
        puzzle = load_puzzle(args.input)
    if args.variant:
        puzzle.variant = args.variant
    if getattr(args, "constraints", None):
        puzzle.constraints.extend(_read_extra_constraints(args.constraints))
    return puzzle


def _print_structural_errors(errors: Sequence[str]) -> None:
    print("Сетка некорректна:")
    for error in errors:
        print(f"- {error}")


def _result_json(result: SolveResult) -> str:
    return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)


def _print_result(result: SolveResult, output_format: str, show_steps: bool) -> None:
    if output_format == "json":
        print(_result_json(result))
    else:
        print(render_text(result, show_steps=show_steps))


def _save_result(args: argparse.Namespace, result: SolveResult) -> None:
    if not args.output or not result.solved:
        return
    write_solution(
        args.output,
        result.solution,
        result.model.geometry.size,
        result=result,
    )


def command_solve(args: argparse.Namespace) -> int:
    data = _load_data(args)
    model = data.to_model()
    errors = model.structural_errors()
    if errors:
        _print_structural_errors(errors)
        return 1
    max_seconds = args.time_limit if args.time_limit > 0 else None
    result = Solver(
        model,
        allow_search=not args.no_guess,
        max_depth=args.max_depth,
        max_seconds=max_seconds,
    ).solve()
    _print_result(result, args.format, not args.brief)
    _save_result(args, result)
    return 0 if result.solved else 2


def _solution_from_text(text: str) -> list[int]:
    data = parse_text(text)
    return data.givens


def command_validate(args: argparse.Namespace) -> int:
    data = _load_data(args)
    model = data.to_model()
    errors = model.structural_errors()
    if args.solution:
        if args.solution == "-":
            print("Файл решения не может читаться из stdin.", file=sys.stderr)
            return 1
        solution_path = Path(args.solution)
        try:
            if solution_path.suffix.lower() == ".json":
                payload = json.loads(solution_path.read_text(encoding="utf-8"))
                raw = payload.get("solution", payload) if isinstance(payload, dict) else payload
                if not isinstance(raw, list):
                    raise ValueError("JSON solution must contain a list")
                values = [int(item) for item in raw]
            else:
                values = _solution_from_text(solution_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            print(f"Не удалось прочитать решение: {exc}", file=sys.stderr)
            return 1
        if len(values) != model.geometry.cell_count:
            print("Размер решения не совпадает с полем.", file=sys.stderr)
            return 1
        errors.extend(model.validate_solution(values))
        if errors:
            print("Решение неверно:")
            for error in errors:
                print(f"- {error}")
            return 1
        print("Решение верно: все правила выполнены.")
        return 0
    if errors:
        _print_structural_errors(errors)
        return 1
    print("Структура сетки корректна; немедленных противоречий не найдено.")
    print("Для полной проверки решений используйте solve или validate --solution.")
    return 0


def command_count(args: argparse.Namespace) -> int:
    data = _load_data(args)
    model = data.to_model()
    errors = model.structural_errors()
    if errors:
        _print_structural_errors(errors)
        return 1
    result = count_solutions(model, limit=args.limit, max_nodes=args.max_nodes)
    if args.format == "json":
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(result.message)
        print(
            f"Найдено решений: {result.count} (лимит: {result.limit}); "
            f"узлов: {result.nodes}; время: {result.elapsed:.3f} с."
        )
    if result.status == "incomplete":
        return 3
    if result.count == 0:
        return 2
    return 0


def command_techniques(_: argparse.Namespace) -> int:
    print("Логические приёмы:")
    for name, level, description in technique_catalog():
        print(f"- {name} (уровень {level}): {description}")
    return 0


def command_constraints(_: argparse.Namespace) -> int:
    print("Поддерживаемые правила:")
    for item in constraint_catalog():
        print(f"- {item}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sudoku",
        description="Решатель судоку с объяснением шагов и поддержкой вариантов.",
    )
    parser.add_argument("--version", action="version", version=f"sudoku {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    solve_parser = subparsers.add_parser("solve", help="решить головоломку и показать объяснение")
    solve_parser.add_argument("input", help="файл .txt, .json или .xlsx; - для чтения из stdin")
    solve_parser.add_argument(
        "--variant",
        help="имя варианта: classic, diagonal, anti-knight, anti-king, thermo, ...",
    )
    solve_parser.add_argument(
        "--constraints",
        help="JSON-файл с дополнительными ограничениями",
    )
    solve_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="формат вывода",
    )
    solve_parser.add_argument(
        "--no-guess",
        action="store_true",
        help="запретить поиск: использовать только объяснимые логические приёмы",
    )
    solve_parser.add_argument(
        "--brief",
        action="store_true",
        help="не печатать список шагов",
    )
    solve_parser.add_argument(
        "--max-depth",
        type=int,
        default=81,
        help="максимальная глубина поиска (по умолчанию 81)",
    )
    solve_parser.add_argument(
        "--time-limit",
        type=float,
        default=30.0,
        help="лимит времени поиска в секундах; 0 — без ограничения (по умолчанию 30)",
    )
    solve_parser.add_argument(
        "--output",
        help="файл для сохранения решения (.txt, .json или .xlsx)",
    )
    solve_parser.set_defaults(func=command_solve)

    validate_parser = subparsers.add_parser(
        "validate", help="проверить структуру головоломки или готовое решение"
    )
    validate_parser.add_argument("input", help="файл головоломки; - для чтения из stdin")
    validate_parser.add_argument("--variant", help="имя варианта")
    validate_parser.add_argument("--constraints", help="JSON-файл ограничений")
    validate_parser.add_argument(
        "--solution",
        help="файл с готовым решением для проверки",
    )
    validate_parser.set_defaults(func=command_validate)

    count_parser = subparsers.add_parser(
        "count", help="посчитать решения и проверить единственность"
    )
    count_parser.add_argument("input", help="файл головоломки; - для чтения из stdin")
    count_parser.add_argument("--variant", help="имя варианта")
    count_parser.add_argument("--constraints", help="JSON-файл ограничений")
    count_parser.add_argument(
        "--limit",
        type=int,
        default=2,
        help="остановиться после стольких решений (по умолчанию 2)",
    )
    count_parser.add_argument(
        "--max-nodes",
        type=int,
        default=DEFAULT_MAX_NODES,
        help=f"лимит узлов поиска (по умолчанию {DEFAULT_MAX_NODES})",
    )
    count_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="формат вывода",
    )
    count_parser.set_defaults(func=command_count)

    techniques_parser = subparsers.add_parser(
        "techniques", help="показать список логических приёмов"
    )
    techniques_parser.set_defaults(func=command_techniques)

    constraints_parser = subparsers.add_parser(
        "constraints", help="показать список поддерживаемых правил"
    )
    constraints_parser.set_defaults(func=command_constraints)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            with contextlib.suppress(ValueError):  # pragma: no cover
                reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
