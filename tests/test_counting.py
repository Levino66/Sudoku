from __future__ import annotations

import pytest

from sudoku.counting import CountResult, count_solutions
from sudoku.formats import parse_text
from sudoku.variants import PuzzleModel, build_puzzle
from tests.conftest import EASY_PUZZLE, flat, text_grid


def _easy_model() -> PuzzleModel:
    return parse_text(text_grid(flat(EASY_PUZZLE))).to_model()


def test_count_unique_easy_puzzle() -> None:
    result = count_solutions(_easy_model(), limit=2)
    assert isinstance(result, CountResult)
    assert result.count == 1
    assert result.exhausted
    assert result.status == "unique"
    assert "единственно" in result.message


def test_count_multiple_solutions() -> None:
    model = build_puzzle([0] * 16, size=4)
    result = count_solutions(model, limit=2)
    assert result.count == 2
    assert not result.exhausted
    assert result.status == "multiple"
    assert "несколько" in result.message
    payload = result.to_dict()
    assert payload["status"] == "multiple"
    assert payload["count"] == 2


def test_count_reports_no_solution() -> None:
    model = build_puzzle(
        [0] * 16,
        size=4,
        constraints=[{"type": "killer", "cells": ["R1C1", "R1C2"], "sum": 9}],
    )
    result = count_solutions(model, limit=2)
    assert result.count == 0
    assert result.exhausted
    assert result.status == "none"


def test_count_stops_at_node_limit() -> None:
    model = build_puzzle([0] * 16, size=4)
    result = count_solutions(model, limit=2, max_nodes=1)
    assert result.count == 0
    assert not result.exhausted
    assert result.status == "incomplete"
    assert "лимиту узлов" in result.message


def test_count_with_limit_one() -> None:
    model = build_puzzle([0] * 16, size=4)
    result = count_solutions(model, limit=1)
    assert result.count == 1
    assert result.status == "at_least_one"


def test_count_validates_arguments() -> None:
    model = _easy_model()
    with pytest.raises(ValueError, match="limit"):
        count_solutions(model, limit=0)
    with pytest.raises(ValueError, match="max_nodes"):
        count_solutions(model, max_nodes=0)
