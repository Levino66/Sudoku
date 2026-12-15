from __future__ import annotations

import pytest

from sudoku.formats import parse_json
from sudoku.solver import Solver
from sudoku.variants import SUPPORTED_VARIANTS, PuzzleModel, build_puzzle
from tests.conftest import EASY_PUZZLE, flat


def _empty(size: int = 9) -> list[int]:
    return [0] * (size * size)


def test_supported_variants_include_core_set() -> None:
    assert {"classic", "diagonal", "anti-knight", "anti-king", "thermo", "custom"} <= (
        SUPPORTED_VARIANTS
    )


def test_build_puzzle_errors() -> None:
    with pytest.raises(ValueError, match="unknown variant"):
        build_puzzle(_empty(), variant="nope")
    with pytest.raises(ValueError, match="expected 81 givens"):
        build_puzzle(_empty(4), size=9)
    with pytest.raises(ValueError, match="outside 0..9"):
        build_puzzle([10] + [0] * 80)


def test_build_puzzle_constraint_errors() -> None:
    with pytest.raises(ValueError, match="non-empty 'cells'"):
        build_puzzle(_empty(), constraints=[{"type": "thermo"}])
    with pytest.raises(ValueError, match="requires a 'circle'"):
        build_puzzle(_empty(), constraints=[{"type": "arrow"}])
    with pytest.raises(ValueError, match="integer 'sum'"):
        build_puzzle(_empty(), constraints=[{"type": "killer", "cells": [0, 1]}])
    with pytest.raises(ValueError, match="unknown constraint"):
        build_puzzle(_empty(), constraints=[{"type": "magic"}])


def test_puzzle_model_initial_state_and_validation() -> None:
    model = build_puzzle(flat(EASY_PUZZLE))
    state = model.initial_state()
    assert state.values[0] == 5
    assert model.validate_solution([0] * 81)
    assert model.validate_solution([1, 2, 3])


def test_structural_errors() -> None:
    model = build_puzzle(flat(EASY_PUZZLE))
    assert model.structural_errors() == []

    duplicate = build_puzzle([1, 1] + [0] * 79)
    assert duplicate.structural_errors()

    thermo = build_puzzle(
        [4, 1] + [0] * 79,
        constraints=[{"type": "thermo", "cells": [0, 1]}],
    )
    assert thermo.structural_errors()


def test_anti_knight_spec_is_deduplicated() -> None:
    model = build_puzzle(
        _empty(),
        variant="anti-knight",
        constraints=[{"type": "anti-knight"}],
    )
    assert len([c for c in model.constraints if c.kind == "anti-knight"]) == 1


def test_anti_king_on_empty_board() -> None:
    model = build_puzzle(_empty(), variant="anti-king")
    result = Solver(model).solve()
    assert result.solved
    assert model.validate_solution(result.solution) == []


def test_custom_diagonal_spec() -> None:
    payload = {
        "size": 9,
        "givens": ["........."] * 9,
        "constraints": [{"type": "diagonal"}],
    }
    model = parse_json(payload).to_model()
    assert isinstance(model, PuzzleModel)
    assert len(model.geometry.houses_of_kind("diagonal")) == 2
    assert len(model.constraints) == 29
