"""Puzzle input/output formats: text, JSON and optional Excel."""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sudoku.geometry import BOX_DIMENSIONS
from sudoku.variants import PuzzleModel, build_puzzle


@dataclass
class PuzzleData:
    givens: list[int]
    size: int = 9
    box_rows: int | None = None
    box_cols: int | None = None
    variant: str = "classic"
    constraints: list[dict[str, Any]] = field(default_factory=list)
    source: str | None = None

    def to_model(self) -> PuzzleModel:
        return build_puzzle(
            self.givens,
            size=self.size,
            box_rows=self.box_rows,
            box_cols=self.box_cols,
            variant=self.variant,
            constraints=self.constraints,
        )


def _infer_box_dimensions(size: int) -> tuple[int, int]:
    if size not in BOX_DIMENSIONS:
        raise ValueError(
            f"unsupported board size {size}; supported: "
            f"{', '.join(str(value) for value in sorted(BOX_DIMENSIONS))}"
        )
    return BOX_DIMENSIONS[size]


def _char_to_value(char: str) -> int:
    if char in {".", "0", "_", "-"}:
        return 0
    if char.isdigit():
        return int(char)
    raise ValueError(f"unexpected character in text puzzle: {char!r}")


def parse_text(text: str) -> PuzzleData:
    """Parse a plain-text grid made of digits and dots."""

    lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        cleaned = "".join(char for char in line if not char.isspace() and char not in "|+")
        if set(cleaned) <= {"-"}:
            continue
        if not cleaned:
            continue
        lines.append(cleaned)
    if not lines:
        raise ValueError("the puzzle is empty")
    size = len(lines[0])
    if len(lines) != size:
        raise ValueError(f"expected {size} rows, got {len(lines)}")
    if size not in BOX_DIMENSIONS:
        raise ValueError(f"unsupported board size {size}")
    givens: list[int] = []
    for line_number, line in enumerate(lines, start=1):
        if len(line) != size:
            raise ValueError(f"row {line_number} has {len(line)} cells, expected {size}")
        givens.extend(_char_to_value(char) for char in line)
    box_rows, box_cols = _infer_box_dimensions(size)
    return PuzzleData(givens, size=size, box_rows=box_rows, box_cols=box_cols)


def _flatten_givens(raw: Any, size: int) -> list[int]:
    if isinstance(raw, str):
        text = raw.strip()
        if "\n" in text:
            return parse_text(text).givens
        flat_values = [_char_to_value(char) for char in text if not char.isspace()]
        if len(flat_values) != size * size:
            raise ValueError(f"expected {size * size} givens, got {len(flat_values)}")
        return flat_values
    if not isinstance(raw, list):
        raise ValueError("'givens' must be a string or a list")
    if not raw:
        raise ValueError("'givens' cannot be empty")
    if all(isinstance(item, int) for item in raw):
        if len(raw) != size * size:
            raise ValueError(f"expected {size * size} givens, got {len(raw)}")
        flat_values = [int(item) for item in raw]
        if any(not 0 <= value <= size for value in flat_values):
            raise ValueError(f"given values must be within 0..{size}")
        return flat_values
    values: list[int] = []
    if all(isinstance(item, str) for item in raw):
        for line in raw:
            row = [_char_to_value(char) for char in str(line).strip()]
            if len(row) != size:
                raise ValueError(f"given row has {len(row)} cells, expected {size}")
            values.extend(row)
    else:
        for row in raw:
            if not isinstance(row, list):
                raise ValueError("given rows must be strings or lists")
            if len(row) != size:
                raise ValueError(f"given row has {len(row)} cells, expected {size}")
            for item in row:
                value = int(item)
                if not 0 <= value <= size:
                    raise ValueError(f"given value {value} is outside 0..{size}")
                values.append(value)
    if len(values) != size * size:
        raise ValueError(f"expected {size * size} givens, got {len(values)}")
    return values


def parse_json(data: str | dict[str, Any]) -> PuzzleData:
    payload = json.loads(data) if isinstance(data, str) else data
    if not isinstance(payload, dict):
        raise ValueError("JSON puzzle must be an object")
    schema = payload.get("schema", 1)
    if schema != 1:
        raise ValueError(f"unsupported JSON schema version: {schema}")
    size = int(payload.get("size", 9))
    box = payload.get("box")
    box_rows = payload.get("box_rows")
    box_cols = payload.get("box_cols")
    if box is not None:
        if not isinstance(box, list) or len(box) != 2:
            raise ValueError("'box' must be [rows, columns]")
        box_rows, box_cols = int(box[0]), int(box[1])
    if box_rows is None or box_cols is None:
        box_rows, box_cols = _infer_box_dimensions(size)
    givens = _flatten_givens(payload.get("givens"), size)
    constraints = payload.get("constraints", [])
    if not isinstance(constraints, list) or not all(isinstance(item, dict) for item in constraints):
        raise ValueError("'constraints' must be a list of objects")
    variant = str(payload.get("variant", "classic"))
    return PuzzleData(
        givens,
        size=size,
        box_rows=int(box_rows),
        box_cols=int(box_cols),
        variant=variant,
        constraints=[dict(item) for item in constraints],
    )


def _find_xlsx_grid(rows: list[tuple[Any, ...]]) -> list[list[int]]:
    best: list[list[int]] | None = None
    best_score = -1
    max_width = max((len(row) for row in rows), default=0)
    for start_row in range(0, max(1, len(rows) - 8)):
        for start_col in range(0, max(1, max_width - 8)):
            block: list[list[int]] = []
            score = 0
            valid = True
            for row in rows[start_row : start_row + 9]:
                line: list[int] = []
                for item in row[start_col : start_col + 9]:
                    if item is None or item == "":
                        value = 0
                    else:
                        try:
                            value = int(item)
                        except (TypeError, ValueError):
                            valid = False
                            break
                    if not 0 <= value <= 9:
                        valid = False
                        break
                    if value:
                        score += 1
                    line.append(value)
                if not valid or len(line) != 9:
                    valid = False
                    break
                block.append(line)
            if not valid or len(block) != 9:
                continue
            if score > best_score:
                best_score = score
                best = block
    if best is None:
        raise ValueError("could not find a 9x9 grid in the workbook")
    return best


def load_puzzle(path: str | Path) -> PuzzleData:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix == ".json":
        puzzle = parse_json(file_path.read_text(encoding="utf-8"))
    elif suffix == ".xlsx":
        try:
            import openpyxl  # type: ignore[import-untyped]
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise RuntimeError(
                "reading .xlsx requires the 'excel' extra: pip install .[excel]"
            ) from exc
        workbook = openpyxl.load_workbook(file_path, data_only=True)
        sheet = workbook.active
        rows = list(
            sheet.iter_rows(
                min_row=1,
                max_row=sheet.max_row + 8,
                min_col=1,
                max_col=sheet.max_column + 8,
                values_only=True,
            )
        )
        grid = _find_xlsx_grid(rows)
        givens = [value for row in grid for value in row]
        puzzle = PuzzleData(givens)
    else:
        puzzle = parse_text(file_path.read_text(encoding="utf-8"))
    puzzle.source = str(file_path)
    return puzzle


def values_to_text(values: Sequence[int], size: int = 9) -> str:
    lines = []
    for row in range(size):
        line = "".join(
            "." if not values[row * size + column] else str(values[row * size + column])
            for column in range(size)
        )
        lines.append(line)
    return "\n".join(lines) + "\n"


def pretty_grid(values: Sequence[int], size: int = 9) -> str:
    box_rows = BOX_DIMENSIONS[size][0]
    box_cols = BOX_DIMENSIONS[size][1]
    width = len(str(size))
    separator = (
        "+" + "+".join("-" * (box_cols * (width + 1) + 1) for _ in range(size // box_cols)) + "+"
    )
    lines = [separator]
    for row in range(size):
        rendered = "|"
        for column in range(size):
            value = values[row * size + column]
            cells = "." if not value else str(value)
            rendered += " " + cells.rjust(width)
            if (column + 1) % box_cols == 0:
                rendered += " |"
        lines.append(rendered)
        if (row + 1) % box_rows == 0 and row + 1 < size:
            lines.append(separator)
    lines.append(separator)
    return "\n".join(lines)


def write_solution(
    path: str | Path,
    values: Sequence[int],
    size: int = 9,
    result: Any | None = None,
) -> None:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix == ".json":
        payload = result.to_dict() if result is not None else {"solution": list(values)}
        file_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return
    if suffix == ".xlsx":
        try:
            import openpyxl
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise RuntimeError(
                "writing .xlsx requires the 'excel' extra: pip install .[excel]"
            ) from exc
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        for index, value in enumerate(values):
            row = index // size + 1
            column = index % size + 1
            sheet.cell(row=row, column=column, value=value or None)
        workbook.save(file_path)
        return
    file_path.write_text(values_to_text(values, size), encoding="utf-8")


def model_from_data(puzzle: PuzzleData) -> PuzzleModel:
    return puzzle.to_model()


def grid_from_values(values: Iterable[int], size: int = 9) -> list[list[int]]:
    flat = list(values)
    return [flat[row * size : (row + 1) * size] for row in range(size)]


__all__ = [
    "PuzzleData",
    "grid_from_values",
    "load_puzzle",
    "model_from_data",
    "parse_json",
    "parse_text",
    "pretty_grid",
    "values_to_text",
    "write_solution",
]
