from __future__ import annotations

import random

from hypothesis import given, settings
from hypothesis import strategies as st

from tests.conftest import (
    EASY_SOLUTION,
    flat,
    remove_cells,
    solve_text,
    text_grid,
    transform_solution,
)


def _assert_eliminations_preserve(result: object, reference: list[int]) -> None:
    from sudoku.solver import SolveResult

    assert isinstance(result, SolveResult)
    state = result.model.initial_state()
    for step in result.steps:
        if step.kind == "contradiction":
            continue
        if step.kind == "guess":
            # After an explicit guess the trace is conditional on that branch;
            # it no longer has to preserve every solution of the original puzzle.
            break
        for item in step.eliminations:
            assert reference[item.cell] != item.value, f"unsound elimination {item} at {step.title}"
        state.apply_step(step)


@settings(max_examples=20, deadline=None)
@given(seed=st.integers(min_value=0, max_value=1_000_000), removed=st.integers(20, 50))
def test_random_transformed_puzzles(seed: int, removed: int) -> None:
    rng = random.Random(seed)
    reference = transform_solution(flat(EASY_SOLUTION), rng)
    puzzle = remove_cells(reference, rng, removed)
    result = solve_text(text_grid(puzzle))
    assert result.solved
    assert result.model.validate_solution(result.solution) == []
    _assert_eliminations_preserve(result, reference)


@settings(max_examples=20, deadline=None)
@given(seed=st.integers(min_value=0, max_value=1_000_000))
def test_full_transformed_grid_solvable_without_guessing(seed: int) -> None:
    rng = random.Random(seed)
    reference = transform_solution(flat(EASY_SOLUTION), rng)
    result = solve_text(text_grid(reference), allow_search=False)
    assert result.solved
    assert result.solution == reference
    assert result.guesses == 0
