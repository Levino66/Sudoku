from __future__ import annotations

from sudoku.techniques import (
    hidden_single,
    hidden_subset,
    locked_candidates,
    naked_single,
    naked_subset,
    swordfish,
    technique_catalog,
    x_wing,
    xy_wing,
)
from tests.conftest import make_state


def test_naked_single() -> None:
    state = make_state(candidates={0: {5}})
    step = naked_single(state)
    assert step is not None
    assert step.placements[0].cell == 0
    assert step.placements[0].value == 5
    assert step.level == 1


def test_hidden_single() -> None:
    state = make_state()
    for cell in range(1, 9):
        state.candidates[cell] &= ~(1 << 5)
    step = hidden_single(state)
    assert step is not None
    assert step.placements[0].cell == 0
    assert step.placements[0].value == 5
    assert "строка 1" in step.description


def test_locked_candidates() -> None:
    state = make_state()
    for column in range(3, 9):
        state.candidates[column] &= ~(1 << 5)
    step = locked_candidates(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (9, 5) in eliminated
    assert (20, 5) in eliminated
    assert not any(cell < 3 for cell, _ in eliminated)


def test_naked_subset() -> None:
    state = make_state(candidates={0: {1, 2}, 1: {1, 2}})
    step = naked_subset(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (2, 1) in eliminated
    assert (8, 2) in eliminated
    assert (0, 1) not in eliminated
    assert step.level == 3


def test_hidden_subset() -> None:
    state = make_state()
    for cell in range(2, 9):
        state.candidates[cell] &= ~((1 << 1) | (1 << 2))
    step = hidden_subset(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (0, 3) in eliminated
    assert (1, 9) in eliminated
    assert (0, 1) not in eliminated


def test_x_wing() -> None:
    state = make_state()
    for row in (0, 4):
        for column in range(9):
            if column not in (0, 3):
                state.candidates[row * 9 + column] &= ~(1 << 1)
    step = x_wing(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (9, 1) in eliminated
    assert (12, 1) in eliminated
    assert (18, 1) in eliminated
    assert (21, 1) in eliminated
    assert (0, 1) not in eliminated
    assert (36, 1) not in eliminated
    assert all(value == 1 for _, value in eliminated)
    assert step.title == "X-Wing"


def test_swordfish() -> None:
    state = make_state()
    for row in (0, 4, 7):
        for column in range(9):
            if column not in (0, 3, 6):
                state.candidates[row * 9 + column] &= ~(1 << 1)
    step = swordfish(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (9, 1) in eliminated
    assert (12, 1) in eliminated
    assert (15, 1) in eliminated
    assert (0, 1) not in eliminated
    assert (36, 1) not in eliminated
    assert all(value == 1 for _, value in eliminated)
    assert step.title == "Swordfish"


def test_xy_wing() -> None:
    state = make_state(
        candidates={
            0: {1, 2},
            1: {1, 3},
            9: {2, 3},
            10: {3},
        }
    )
    step = xy_wing(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (10, 3) in eliminated
    assert all(value == 3 for _, value in eliminated)


def test_catalog_is_ordered_and_documented() -> None:
    catalog = technique_catalog()
    assert [level for _, level, _ in catalog] == sorted(level for _, level, _ in catalog)
    assert {name for name, _, _ in catalog} >= {
        "naked_single",
        "hidden_single",
        "locked_candidates",
        "x_wing",
        "xy_wing",
    }
