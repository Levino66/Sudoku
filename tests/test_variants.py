from __future__ import annotations

import pytest

from sudoku.formats import parse_json
from sudoku.solver import Solver
from tests.conftest import EASY_PUZZLE, EASY_SOLUTION, flat


def test_thermo_variant_solves_and_explains() -> None:
    payload = {
        "schema": 1,
        "variant": "thermo",
        "size": 9,
        "givens": [EASY_PUZZLE[row * 9 : (row + 1) * 9] for row in range(9)],
        "constraints": [
            {"type": "thermo", "cells": ["R1C3", "R1C4"]},
            {"type": "thermo", "cells": ["R9C1", "R9C2", "R9C3"]},
        ],
    }
    model = parse_json(payload).to_model()
    assert model.validate_solution(flat(EASY_SOLUTION)) == []
    result = Solver(model, allow_search=False).solve()
    assert result.solved
    assert result.model.validate_solution(result.solution) == []
    assert any(step.technique == "thermo" for step in result.steps)


def test_anti_knight_variant_on_empty_board() -> None:
    payload = {
        "schema": 1,
        "variant": "anti-knight",
        "size": 9,
        "givens": ["........."] * 9,
    }
    result = Solver(parse_json(payload).to_model()).solve()
    assert result.solved
    assert result.model.validate_solution(result.solution) == []
    assert any(step.technique == "anti-knight" for step in result.steps)


def test_diagonal_variant_enforces_both_diagonals() -> None:
    payload = {
        "schema": 1,
        "variant": "diagonal",
        "size": 9,
        "givens": ["........."] * 9,
    }
    model = parse_json(payload).to_model()
    result = Solver(model).solve()
    assert result.solved
    assert model.validate_solution(result.solution) == []
    main = {result.solution[i * 9 + i] for i in range(9)}
    anti = {result.solution[i * 9 + (8 - i)] for i in range(9)}
    assert main == set(range(1, 10))
    assert anti == set(range(1, 10))


def test_killer_and_arrow_on_4x4() -> None:
    payload = {
        "schema": 1,
        "size": 4,
        "givens": ["...."] * 4,
        "constraints": [
            {"type": "killer", "cells": ["R1C1", "R1C2"], "sum": 3},
            {"type": "arrow", "circle": "R2C1", "path": ["R1C1", "R1C2"]},
        ],
    }
    model = parse_json(payload).to_model()
    result = Solver(model).solve()
    assert result.solved
    assert model.validate_solution(result.solution) == []
    assert result.solution[0] + result.solution[1] == 3
    assert result.solution[4] == result.solution[0] + result.solution[1]


def test_unknown_variant_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown constraint type"):
        parse_json(
            {
                "size": 9,
                "givens": ["........."] * 9,
                "constraints": [{"type": "made-up-rule"}],
            }
        ).to_model()


def test_diagonal_flag_is_deduplicated() -> None:
    payload = {
        "size": 9,
        "variant": "diagonal",
        "givens": ["........."] * 9,
        "constraints": [{"type": "diagonal"}],
    }
    model = parse_json(payload).to_model()
    assert len(model.geometry.houses_of_kind("diagonal")) == 2
    assert len(model.constraints) == 29
