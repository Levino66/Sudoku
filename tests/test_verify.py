from __future__ import annotations

from sudoku.formats import parse_text
from sudoku.steps import CellValue, Step
from sudoku.variants import PuzzleModel
from sudoku.verify import verify_solution, verify_trace
from tests.conftest import EASY_SOLUTION, flat, solve_text


def _model(easy_puzzle: str) -> PuzzleModel:
    return parse_text(easy_puzzle).to_model()


def test_verify_solution_accepts_correct_grid(easy_puzzle: str) -> None:
    model = _model(easy_puzzle)
    assert verify_solution(model, flat(EASY_SOLUTION)) == []


def test_verify_solution_rejects_wrong_size(easy_puzzle: str) -> None:
    model = _model(easy_puzzle)
    assert verify_solution(model, [1, 2, 3])


def test_verify_solution_rejects_empty_cells(easy_puzzle: str) -> None:
    model = _model(easy_puzzle)
    values = flat(EASY_SOLUTION)
    values[0] = 0
    assert verify_solution(model, values)


def test_verify_trace_accepts_good_log(easy_puzzle: str) -> None:
    result = solve_text(easy_puzzle)
    errors = verify_trace(
        result.model,
        result.steps,
        reference_solution=result.solution,
    )
    assert errors == []


def test_verify_trace_rejects_unsound_elimination(easy_puzzle: str) -> None:
    model = _model(easy_puzzle)
    reference = flat(EASY_SOLUTION)
    step = Step(
        kind="technique",
        technique="test",
        level=1,
        title="bad",
        description="bad elimination",
        eliminations=[CellValue(2, reference[2])],
    )
    errors = verify_trace(model, [step], reference_solution=reference)
    assert any("эталонное решение" in error for error in errors)


def test_verify_trace_rejects_absent_elimination(easy_puzzle: str) -> None:
    model = _model(easy_puzzle)
    # R1C1 is a given 5, so candidate 1 is absent there.
    step = Step(
        kind="technique",
        technique="test",
        level=1,
        title="bad",
        description="absent candidate",
        eliminations=[CellValue(0, 1)],
    )
    errors = verify_trace(model, [step])
    assert any("уже отсутствует" in error for error in errors)


def test_verify_trace_rejects_wrong_placement(easy_puzzle: str) -> None:
    model = _model(easy_puzzle)
    reference = flat(EASY_SOLUTION)
    step = Step(
        kind="technique",
        technique="test",
        level=1,
        title="bad",
        description="wrong placement",
        placements=[CellValue(2, 1)],
    )
    errors = verify_trace(model, [step], reference_solution=reference)
    assert any("эталону" in error for error in errors)


def test_verify_trace_rejects_placing_filled_cell(easy_puzzle: str) -> None:
    model = _model(easy_puzzle)
    step = Step(
        kind="technique",
        technique="test",
        level=1,
        title="bad",
        description="filled cell",
        placements=[CellValue(0, 5)],
    )
    errors = verify_trace(model, [step])
    assert any("уже заполнена" in error for error in errors)


def test_verify_trace_allows_partial_trace(easy_puzzle: str) -> None:
    result = solve_text(easy_puzzle)
    first = result.steps[0]
    errors = verify_trace(result.model, [first])
    assert errors == []


def test_verify_trace_handles_contradiction_steps(easy_puzzle: str) -> None:
    model = _model(easy_puzzle)
    step = Step(
        kind="contradiction",
        technique="contradiction",
        level=0,
        title="dead end",
        description="dead end",
        contradiction="dead end",
    )
    assert verify_trace(model, [step]) == []
