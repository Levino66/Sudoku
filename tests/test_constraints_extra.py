from __future__ import annotations

import pytest

from sudoku.constraints import (
    AllDifferent,
    Arrow,
    Diagonal,
    KillerCage,
    PairwiseRule,
    Thermo,
    build_constraints,
    constraint_catalog,
    parse_cells,
    values_in_mask,
)
from sudoku.geometry import Geometry
from tests.conftest import make_state


def test_constraint_catalog_and_build() -> None:
    assert "thermo" in constraint_catalog()
    assert len(build_constraints(Geometry(9))) == 27
    assert len(build_constraints(Geometry(9, diagonal=True))) == 29


def test_parse_cells_and_mask_helpers() -> None:
    geometry = Geometry(9)
    assert parse_cells(geometry, ["R1C1", "R1C2"]) == (0, 1)
    with pytest.raises(ValueError, match="duplicate"):
        parse_cells(geometry, [0, 0])
    with pytest.raises(ValueError, match="outside"):
        parse_cells(geometry, ["R10C1"])
    assert values_in_mask((1 << 1) | (1 << 3), 4) == [1, 3]


def test_constraint_constructor_validation() -> None:
    with pytest.raises(ValueError, match="at least two"):
        Thermo((0,))
    with pytest.raises(ValueError, match="at least one path"):
        Arrow(0, [])
    with pytest.raises(ValueError, match="circle cannot"):
        Arrow(0, [0])
    with pytest.raises(ValueError, match="at least one cell"):
        KillerCage((), 5)
    with pytest.raises(ValueError, match="must be positive"):
        KillerCage((0,), 0)
    with pytest.raises(ValueError, match="unknown chess rule"):
        PairwiseRule("rook", Geometry(9))


def test_thermo_contradiction_and_validate_errors() -> None:
    state = make_state(size=4, candidates={0: {4}, 1: {1}})
    step = Thermo((0, 1)).propagate(state)
    assert step is not None
    assert step.contradiction

    thermo = Thermo((0, 1, 2))
    values = [0] * 81
    values[0], values[1], values[2] = 1, 2, 3
    assert thermo.validate(values, Geometry(9)) == []
    values[1] = 0
    assert thermo.validate(values, Geometry(9))
    values[1], values[2] = 4, 3
    assert thermo.validate(values, Geometry(9))


def test_arrow_contradiction_and_validation() -> None:
    state = make_state(candidates={9: {1}, 0: {4}, 1: {4}})
    step = Arrow(9, (0, 1)).propagate(state)
    assert step is not None
    assert step.contradiction

    arrow = Arrow(9, (0, 1))
    values = [0] * 81
    assert arrow.validate(values, Geometry(9))
    values[0] = 1
    assert arrow.validate(values, Geometry(9))


def test_killer_contradiction_and_validation() -> None:
    state = make_state(candidates={0: {4}, 1: {4}})
    step = KillerCage((0, 1), 3).propagate(state)
    assert step is not None
    assert step.contradiction

    cage = KillerCage((0, 1), 4, distinct=False)
    values = [0] * 81
    assert cage.validate(values, Geometry(9))
    values[0], values[1] = 2, 2
    assert cage.validate(values, Geometry(9)) == []


def test_all_different_and_pairwise_noop() -> None:
    geometry = Geometry(9)
    empty = make_state()
    assert AllDifferent(geometry.rows[0]).propagate(empty) is None
    assert PairwiseRule("anti-knight", geometry).propagate(empty) is None
    assert AllDifferent(geometry.rows[0]).validate([0] * 81, geometry)


def test_diagonal_constraint() -> None:
    geometry = Geometry(9)
    cells = tuple(i * 9 + i for i in range(9))
    diagonal = Diagonal(cells, "main")
    state = make_state()
    state.place(0, 5)
    step = diagonal.propagate(state)
    assert step is not None
    assert {(item.cell, item.value) for item in step.eliminations} == {
        (i * 9 + i, 5) for i in range(1, 9)
    }
    values = [0] * 81
    values[0] = 5
    values[10] = 5
    assert diagonal.validate(values, geometry)


def test_constraint_step_helpers() -> None:
    geometry = Geometry(9)
    all_different = AllDifferent(geometry.rows[0])
    assert all_different.step(title="x", description="x", eliminations=[]) is None
    step = all_different.step(title="x", description="x", contradiction="bad")
    assert step is not None
    assert step.contradiction == "bad"
