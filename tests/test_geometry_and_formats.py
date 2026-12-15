from __future__ import annotations

from pathlib import Path

import pytest

from sudoku.formats import (
    load_puzzle,
    parse_json,
    parse_text,
    pretty_grid,
    values_to_text,
    write_solution,
)
from sudoku.geometry import Geometry, chess_offsets


def test_classic_geometry_has_27_houses_and_peers() -> None:
    geometry = Geometry(9)
    assert len(geometry.rows) == 9
    assert len(geometry.columns) == 9
    assert len(geometry.boxes) == 9
    assert len(geometry.houses) == 27
    assert len(geometry.peers[0]) == 20
    assert geometry.coord(0) == "R1C1"
    assert geometry.coord(80) == "R9C9"
    assert geometry.cell_from_coord("R9C9") == 80
    assert geometry.cell_from_coord("r1c1") == 0


def test_diagonal_geometry_adds_houses() -> None:
    geometry = Geometry(9, diagonal=True)
    assert len(geometry.houses) == 29
    assert len(geometry.houses_of_kind("diagonal")) == 2
    assert len(geometry.peers[40]) == 32


def test_geometry_supports_smaller_boards() -> None:
    geometry = Geometry(4)
    assert len(geometry.houses) == 12
    assert len(geometry.peers[0]) == 7
    assert geometry.box_rows == 2
    assert geometry.box_cols == 2


def test_invalid_geometry() -> None:
    with pytest.raises(ValueError):
        Geometry(5)
    with pytest.raises(ValueError):
        Geometry(9, 2, 2)
    with pytest.raises(ValueError):
        Geometry(9).cell_from_coord("X1Y2")


def test_chess_offsets() -> None:
    assert len(chess_offsets("king")) == 8
    assert len(chess_offsets("knight")) == 8
    with pytest.raises(ValueError):
        chess_offsets("rook")


def test_parse_text_with_separators() -> None:
    text = """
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
    puzzle = parse_text(text)
    assert puzzle.size == 9
    assert len(puzzle.givens) == 81
    assert puzzle.givens[0] == 5
    assert puzzle.givens[2] == 0


def test_parse_text_rejects_bad_rows() -> None:
    with pytest.raises(ValueError, match="unsupported board size 8"):
        parse_text("12345678\n" * 8)
    with pytest.raises(ValueError, match="expected 8 rows"):
        parse_text("12345678\n" * 9)


def test_parse_json_with_constraints() -> None:
    payload = {
        "schema": 1,
        "size": 9,
        "givens": ["........."] * 9,
        "constraints": [
            {"type": "thermo", "cells": ["R1C1", "R1C2"]},
            {"type": "anti-knight"},
        ],
    }
    puzzle = parse_json(payload)
    assert puzzle.size == 9
    assert puzzle.constraints[0]["type"] == "thermo"
    model = puzzle.to_model()
    assert len(model.constraints) == 27 + 2


def test_parse_json_small_board_and_nested_givens() -> None:
    payload = {
        "schema": 1,
        "size": 4,
        "givens": [
            [1, 0, 0, 0],
            [0, 0, 0, 0],
            [0, 0, 0, 0],
            [0, 0, 0, 0],
        ],
    }
    puzzle = parse_json(payload)
    assert puzzle.size == 4
    assert len(puzzle.givens) == 16
    assert puzzle.to_model().geometry.box_rows == 2


def test_parse_json_validation() -> None:
    with pytest.raises(ValueError):
        parse_json({"schema": 2, "givens": ["........."] * 9})
    with pytest.raises(ValueError):
        parse_json({"size": 9, "givens": ["........."] * 8})
    with pytest.raises(ValueError):
        parse_json(
            {
                "size": 9,
                "givens": ["........."] * 9,
                "constraints": "not-a-list",
            }
        )


def test_pretty_grid_is_rectangular() -> None:
    rendered = pretty_grid([0] * 81)
    lines = rendered.splitlines()
    assert len(lines) == 13
    assert len({len(line) for line in lines}) == 1
    assert rendered.count("+") == 16


def test_values_to_text_roundtrip() -> None:
    values = [0] * 81
    values[0] = 5
    values[-1] = 9
    text = values_to_text(values)
    assert text.splitlines()[0].startswith("5")
    assert text.splitlines()[-1].endswith("9")
    assert len(parse_text(text).givens) == 81


def test_xlsx_roundtrip(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")

    source = tmp_path / "puzzle.xlsx"
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    for index in range(81):
        value = 5 if index == 0 else None
        sheet.cell(row=index // 9 + 1, column=index % 9 + 1, value=value)
    workbook.save(source)

    puzzle = load_puzzle(source)
    assert puzzle.givens[0] == 5
    assert len(puzzle.givens) == 81

    target = tmp_path / "solved.xlsx"
    solution = list(range(1, 10)) * 9
    write_solution(target, solution)
    assert target.exists()
    loaded = openpyxl.load_workbook(target, data_only=True)
    assert loaded.active.cell(row=1, column=1).value == 1
    assert loaded.active.cell(row=9, column=9).value == 9
