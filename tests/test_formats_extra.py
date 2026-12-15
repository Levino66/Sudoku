from __future__ import annotations

import json
from pathlib import Path

import pytest

from sudoku.formats import (
    grid_from_values,
    load_puzzle,
    parse_json,
    parse_text,
    pretty_grid,
    values_to_text,
    write_solution,
)
from tests.conftest import EASY_PUZZLE, EASY_SOLUTION, flat, text_grid


def test_parse_text_skips_comments_and_separators() -> None:
    text = """
    # comment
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
    """
    assert parse_text(text).givens == flat(EASY_PUZZLE)


def test_parse_text_errors() -> None:
    with pytest.raises(ValueError, match="empty"):
        parse_text("\n# only comments\n")
    with pytest.raises(ValueError, match="unexpected character"):
        parse_text("x........\n" + ".........\n" * 8)
    with pytest.raises(ValueError, match="row 2"):
        parse_text(".........\n........\n" + ".........\n" * 7)


def test_parse_json_flat_integer_givens() -> None:
    payload = {"size": 4, "givens": [1] + [0] * 15}
    puzzle = parse_json(payload)
    assert puzzle.givens[0] == 1
    assert puzzle.to_model().geometry.box_rows == 2


def test_parse_json_newline_givens() -> None:
    payload = {"size": 4, "givens": "....\n....\n....\n...."}
    puzzle = parse_json(payload)
    assert len(puzzle.givens) == 16


def test_parse_json_givens_errors() -> None:
    with pytest.raises(ValueError, match="expected 16 givens"):
        parse_json({"size": 4, "givens": "0" * 15})
    with pytest.raises(ValueError, match="given row has 3 cells"):
        parse_json({"size": 4, "givens": [[0, 0, 0]] * 4})
    with pytest.raises(ValueError, match="expected 16 givens"):
        parse_json({"size": 4, "givens": [0] * 15})
    with pytest.raises(ValueError, match="within 0..4"):
        parse_json({"size": 4, "givens": [5] + [0] * 15})
    with pytest.raises(ValueError, match="'givens' cannot be empty"):
        parse_json({"size": 4, "givens": []})
    with pytest.raises(ValueError, match="must be a string or a list"):
        parse_json({"size": 4, "givens": 42})


def test_parse_json_validation_errors() -> None:
    with pytest.raises(ValueError, match="unsupported JSON schema"):
        parse_json({"schema": 2, "givens": ["........."] * 9})
    with pytest.raises(ValueError, match="'box' must be"):
        parse_json({"size": 9, "givens": ["........."] * 9, "box": [3]})
    with pytest.raises(ValueError, match="'constraints' must be"):
        parse_json({"size": 9, "givens": ["........."] * 9, "constraints": [1]})
    with pytest.raises(ValueError, match="unsupported board size"):
        parse_json({"size": 5, "givens": [0] * 25})


def test_parse_json_box_override() -> None:
    payload = {
        "size": 6,
        "box": [2, 3],
        "givens": [0] * 36,
    }
    model = parse_json(payload).to_model()
    assert model.geometry.box_rows == 2
    assert model.geometry.box_cols == 3


def test_load_puzzle_text_and_json(tmp_path: Path) -> None:
    text_path = tmp_path / "puzzle.txt"
    text_path.write_text(text_grid(flat(EASY_PUZZLE)), encoding="utf-8")
    assert load_puzzle(text_path).givens == flat(EASY_PUZZLE)

    json_path = tmp_path / "puzzle.json"
    json_path.write_text(
        json.dumps({"size": 4, "givens": "....\n....\n....\n...."}),
        encoding="utf-8",
    )
    assert load_puzzle(json_path).size == 4


def test_write_solution_text_and_json(tmp_path: Path) -> None:
    text_path = tmp_path / "solution.txt"
    write_solution(text_path, flat(EASY_SOLUTION))
    assert text_path.read_text(encoding="utf-8").splitlines()[0] == EASY_SOLUTION[:9]

    json_path = tmp_path / "solution.json"
    write_solution(json_path, flat(EASY_SOLUTION))
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["solution"] == flat(EASY_SOLUTION)

    wrong_size_path = tmp_path / "solution.unknown"
    write_solution(wrong_size_path, flat(EASY_SOLUTION), size=9)
    assert wrong_size_path.read_text(encoding="utf-8").splitlines()[0] == EASY_SOLUTION[:9]


def test_pretty_grid_sizes() -> None:
    for size in (4, 6, 9):
        rendered = pretty_grid([0] * (size * size), size)
        lines = rendered.splitlines()
        assert len({len(line) for line in lines}) == 1
        assert lines[0].startswith("+")


def test_grid_helpers() -> None:
    values = list(range(1, 17))
    grid = grid_from_values(values, size=4)
    assert len(grid) == 4
    assert grid[0] == [1, 2, 3, 4]
    assert values_to_text(values, size=4).splitlines()[0] == "1234"


def test_xlsx_offset_grid(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    path = tmp_path / "offset.xlsx"
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet["A1"] = "not a number"
    sheet["B2"] = 5
    workbook.save(path)

    puzzle = load_puzzle(path)
    assert 5 in puzzle.givens
    assert len(puzzle.givens) == 81


def test_xlsx_missing_grid(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    path = tmp_path / "empty.xlsx"
    workbook = openpyxl.Workbook()
    workbook.active["A1"] = "text"
    workbook.save(path)
    with pytest.raises(ValueError, match="could not find"):
        load_puzzle(path)
