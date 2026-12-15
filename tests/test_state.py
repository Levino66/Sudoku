from __future__ import annotations

import pytest

from sudoku.geometry import Geometry
from sudoku.state import ContradictionError, State
from sudoku.steps import CellValue, Step
from tests.conftest import EASY_SOLUTION, flat, make_state


def test_from_values_validates_length_and_range() -> None:
    geometry = Geometry(9)
    with pytest.raises(ValueError, match="number of values"):
        State.from_values(geometry, [0] * 80)
    with pytest.raises(ValueError, match="outside"):
        State.from_values(geometry, [10] + [0] * 80)
    with pytest.raises(ValueError, match="outside"):
        State.from_values(geometry, [-1] + [0] * 80)


def test_copy_is_independent() -> None:
    state = make_state(candidates={0: {1, 2}})
    clone = state.copy()
    clone.values[1] = 3
    clone.candidates[0] = 1 << 4
    clone.givens[0] = True
    assert state.values[1] == 0
    assert state.candidates[0] == (1 << 1) | (1 << 2)
    assert not state.givens[0]


def test_place_updates_values_and_candidates() -> None:
    state = make_state()
    assert state.place(0, 5)
    assert state.values[0] == 5
    assert state.candidates[0] == 1 << 5
    assert not state.place(0, 5)
    with pytest.raises(ContradictionError):
        state.place(0, 6)


def test_place_rejects_invalid_input_and_absent_candidates() -> None:
    state = make_state(candidates={0: {1, 2}})
    with pytest.raises(IndexError):
        state.place(81, 1)
    with pytest.raises(ValueError):
        state.place(0, 0)
    with pytest.raises(ValueError):
        state.place(0, 10)
    with pytest.raises(ContradictionError):
        state.place(0, 3)


def test_remove_candidate() -> None:
    state = make_state(candidates={0: {1, 2}})
    assert state.remove_candidate(0, 1)
    assert not state.remove_candidate(0, 1)
    assert state.remove_candidate(0, 2)
    assert not state.remove_candidate(0, 2)
    state.place(1, 4)
    assert not state.remove_candidate(1, 4)


def test_helpers_and_grids() -> None:
    state = make_state()
    state.place(0, 1)
    state.place(1, 2)
    assert state.charged_values() == [1, 2]
    assert len(state.empty_cells()) == 79
    assert len(state.to_grid()) == 9
    assert len(state.candidate_grid()) == 9
    assert state.candidate_grid()[0][0] == [1]
    assert state.to_grid()[0][:3] == [1, 2, 0]


def test_eliminations_from_filters_filled_and_absent() -> None:
    state = make_state(candidates={1: {1, 2}})
    state.place(0, 5)
    assert state.eliminations_from([CellValue(0, 1), CellValue(1, 1), CellValue(1, 3)]) == [
        CellValue(1, 1)
    ]


def test_apply_step_places_and_eliminates() -> None:
    state = make_state()
    step = Step(
        kind="technique",
        technique="test",
        level=1,
        title="test",
        description="test",
        placements=[CellValue(1, 5)],
        eliminations=[CellValue(0, 5)],
    )
    state.apply_step(step)
    assert state.values[1] == 5
    assert not state.cell_has_candidate(0, 5)


def test_is_consistent_and_solved() -> None:
    geometry = Geometry(9)
    solved = State.from_values(geometry, flat(EASY_SOLUTION))
    assert solved.is_solved()
    assert solved.is_consistent()

    duplicate = State.from_values(geometry, [1, 1] + [0] * 79)
    assert not duplicate.is_consistent()
    assert not duplicate.is_solved()

    empty = make_state()
    empty.candidates[0] = 0
    assert empty.has_empty_candidate()
    assert not empty.is_consistent()
