"""Independent structural verification helpers for solutions and traces."""

from __future__ import annotations

from collections.abc import Sequence

from sudoku.state import ContradictionError
from sudoku.steps import Step
from sudoku.variants import PuzzleModel


def verify_solution(model: PuzzleModel, values: Sequence[int]) -> list[str]:
    errors: list[str] = []
    if len(values) != model.geometry.cell_count:
        return ["размер решения не совпадает с размером поля"]
    if any(not value for value in values):
        errors.append("решение содержит пустые клетки")
    errors.extend(model.validate_solution(values))
    return errors


def verify_trace(
    model: PuzzleModel,
    steps: Sequence[Step],
    *,
    reference_solution: Sequence[int] | None = None,
) -> list[str]:
    """Replay the log and check every action against the current state.

    If ``reference_solution`` is supplied, the trace is checked to be compatible
    with it. This is meaningful for unique puzzles or for the logical prefix
    before the first guess; after a guess the trace belongs to that branch.
    """

    errors: list[str] = []
    state = model.initial_state()
    for index, step in enumerate(steps, start=1):
        if step.kind == "contradiction":
            continue
        for item in step.placements:
            if state.values[item.cell]:
                errors.append(
                    f"шаг {index}: клетка {model.geometry.coord(item.cell)} уже заполнена"
                )
                continue
            if not state.cell_has_candidate(item.cell, item.value):
                errors.append(
                    f"шаг {index}: значение {item.value} отсутствует в кандидатах "
                    f"{model.geometry.coord(item.cell)}"
                )
                continue
            if reference_solution is not None and reference_solution[item.cell] != item.value:
                errors.append(f"шаг {index}: поставленное значение противоречит эталону")
        for item in step.eliminations:
            if not state.cell_has_candidate(item.cell, item.value):
                errors.append(f"шаг {index}: исключаемый кандидат уже отсутствует")
            if reference_solution is not None and reference_solution[item.cell] == item.value:
                errors.append(f"шаг {index}: исключён кандидат, входящий в эталонное решение")
        try:
            state.apply_step(step)
        except ContradictionError as exc:
            errors.append(f"шаг {index}: {exc}")
            break
    if not errors and all(state.values):
        errors.extend(verify_solution(model, state.values))
    return errors


__all__ = ["verify_solution", "verify_trace"]
