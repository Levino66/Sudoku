from __future__ import annotations

from sudoku.constraints import AllDifferent, Arrow, KillerCage, PairwiseRule, Thermo
from sudoku.geometry import Geometry
from sudoku.state import State
from tests.conftest import make_state


def test_all_different_removes_placed_value() -> None:
    geometry = Geometry(9)
    state = State.from_values(geometry, [1] + [0] * 80)
    step = AllDifferent(geometry.rows[0]).propagate(state)
    assert step is not None
    assert not step.contradiction
    assert {(item.cell, item.value) for item in step.eliminations} == {
        (cell, 1) for cell in range(1, 9)
    }
    assert "строка 1" in step.description


def test_all_different_detects_duplicate_and_missing_place() -> None:
    geometry = Geometry(9)
    duplicate = State.from_values(geometry, [1, 1] + [0] * 79)
    step = AllDifferent(geometry.rows[0]).propagate(duplicate)
    assert step is not None
    assert step.contradiction

    empty = make_state()
    for cell in range(9):
        empty.candidates[cell] &= ~(1 << 1)
    step = AllDifferent(empty.geometry.rows[0]).propagate(empty)
    assert step is not None
    assert step.contradiction


def test_pairwise_anti_knight_eliminates_attacks() -> None:
    geometry = Geometry(9)
    state = State.from_values(geometry, [1] + [0] * 80)
    rule = PairwiseRule("anti-knight", geometry)
    step = rule.propagate(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (11, 1) in eliminated
    assert (19, 1) in eliminated
    assert all(value == 1 for _, value in eliminated)

    duplicate = State.from_values(geometry, [1] + [0] * 10 + [1] + [0] * 69)
    assert rule.validate(duplicate.values, geometry)


def test_thermo_prunes_impossible_order() -> None:
    state = make_state(size=4, candidates={0: {1, 2}, 1: {1, 2}})
    thermo = Thermo((0, 1))
    step = thermo.propagate(state)
    assert step is not None
    assert {(item.cell, item.value) for item in step.eliminations} == {(0, 2), (1, 1)}


def test_thermo_validation() -> None:
    geometry = Geometry(9)
    thermo = Thermo((0, 1, 2))
    values = [0] * 81
    values[0], values[1], values[2] = 1, 3, 2
    assert thermo.validate(values, geometry)
    values[2] = 4
    assert not thermo.validate(values, geometry)


def test_arrow_prunes_path_and_circle() -> None:
    state = make_state(candidates={0: {1, 3}, 1: {1, 2}, 9: {3}})
    arrow = Arrow(9, (0, 1))
    step = arrow.propagate(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (0, 3) in eliminated
    assert (1, 1) in eliminated
    assert (1, 2) not in eliminated


def test_arrow_validation() -> None:
    geometry = Geometry(9)
    values = [0] * 81
    values[9] = 5
    values[0], values[1] = 2, 3
    arrow = Arrow(9, (0, 1))
    assert not arrow.validate(values, geometry)
    values[1] = 4
    assert arrow.validate(values, geometry)


def test_killer_cage_prunes_by_sum() -> None:
    state = make_state(candidates={0: {1, 5}, 1: {1, 4}})
    cage = KillerCage((0, 1), 5)
    step = cage.propagate(state)
    assert step is not None
    eliminated = {(item.cell, item.value) for item in step.eliminations}
    assert (0, 5) in eliminated
    assert (1, 1) in eliminated


def test_killer_cage_validation_and_distinctness() -> None:
    geometry = Geometry(9)
    cage = KillerCage((0, 1), 5)
    values = [0] * 81
    values[0], values[1] = 1, 4
    assert cage.validate(values, geometry) == []
    values[0], values[1] = 2, 2
    assert cage.validate(values, geometry)
    values[0], values[1] = 1, 5
    assert cage.validate(values, geometry)
