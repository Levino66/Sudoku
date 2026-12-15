from __future__ import annotations

from sudoku.formats import parse_text
from sudoku.geometry import Geometry
from sudoku.render import format_step, render_text
from sudoku.solver import solve
from sudoku.steps import CellValue, Step
from sudoku.variants import PuzzleModel
from tests.conftest import EASY_PUZZLE, HARD_PUZZLE, flat, text_grid


def _easy_model() -> PuzzleModel:
    return parse_text(text_grid(flat(EASY_PUZZLE))).to_model()


def test_render_text_with_steps() -> None:
    result = solve(_easy_model())
    rendered = render_text(result)
    assert "Исходная сетка" in rendered
    assert "Решение:" in rendered
    assert "Ход решения" in rendered
    assert "Поставлено:" in rendered
    assert "Исключено:" in rendered
    assert "Использовано:" in rendered


def test_render_text_without_steps() -> None:
    result = solve(_easy_model())
    rendered = render_text(result, show_steps=False)
    assert "Ход решения" not in rendered


def test_render_unsolved_state() -> None:
    model = parse_text(text_grid(flat(HARD_PUZZLE))).to_model()
    result = solve(model, allow_search=False)
    rendered = render_text(result)
    assert "Текущее состояние" in rendered
    assert "logic_exhausted" in rendered


def test_format_step_variants() -> None:
    geometry = Geometry(9)
    placement = Step(
        kind="guess",
        technique="guess",
        level=99,
        title="guess",
        description="desc",
        placements=[CellValue(0, 1)],
    )
    text = format_step(1, placement, geometry)
    assert "поиск" in text
    assert "R1C1=1" in text

    contradiction = Step(
        kind="contradiction",
        technique="contradiction",
        level=0,
        title="contradiction",
        description="desc",
        contradiction="dead end",
    )
    text = format_step(2, contradiction, geometry)
    assert "противоречие" in text
    assert "dead end" in text


def test_format_step_truncates_long_eliminations() -> None:
    geometry = Geometry(9)
    step = Step(
        kind="technique",
        technique="test",
        level=1,
        title="test",
        description="test",
        eliminations=[CellValue(cell, 1) for cell in range(20)],
    )
    text = format_step(1, step, geometry)
    assert "всего 20" in text
