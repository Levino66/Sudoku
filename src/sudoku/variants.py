"""Variant assembly: geometry plus composable constraints."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sudoku.constraints import (
    Arrow,
    Constraint,
    KillerCage,
    PairwiseRule,
    Thermo,
    build_constraints,
    parse_cells,
)
from sudoku.geometry import Geometry
from sudoku.state import State

SUPPORTED_VARIANTS = {
    "classic",
    "diagonal",
    "sudoku-x",
    "anti-knight",
    "anti-king",
    "thermo",
    "arrow",
    "killer",
    "custom",
}


@dataclass
class PuzzleModel:
    geometry: Geometry
    constraints: list[Constraint]
    givens: list[int]
    variant: str

    def initial_state(self) -> State:
        return State.from_values(self.geometry, self.givens)

    def validate_solution(self, values: Sequence[int]) -> list[str]:
        errors: list[str] = []
        if len(values) != self.geometry.cell_count:
            return ["размер решения не совпадает с размером поля"]
        for constraint in self.constraints:
            errors.extend(constraint.validate(values, self.geometry))
        return errors

    def structural_errors(self) -> list[str]:
        """Check givens and immediate constraint consequences without searching."""

        state = self.initial_state()
        if not state.is_consistent():
            return ["начальная сетка содержит повторяющиеся цифры"]
        errors: list[str] = []
        while True:
            changed = False
            for constraint in self.constraints:
                step = constraint.propagate(state)
                if step is None:
                    continue
                if step.contradiction:
                    errors.append(step.contradiction)
                    return errors
                before = state.candidates.copy()
                for item in step.eliminations:
                    state.remove_candidate(item.cell, item.value)
                if state.has_empty_candidate():
                    errors.append("после применения правил у клетки не осталось кандидатов")
                    return errors
                if state.candidates != before:
                    changed = True
            if not changed:
                return errors


def _extract_specs(specs: Sequence[dict[str, Any]]) -> tuple[bool, list[dict[str, Any]]]:
    diagonal = False
    remaining: list[dict[str, Any]] = []
    for spec in specs:
        kind = str(spec.get("type", "")).strip().lower()
        if kind == "diagonal":
            diagonal = True
        else:
            remaining.append(spec)
    return diagonal, remaining


def _spec_cells(
    geometry: Geometry,
    spec: dict[str, Any],
    key: str,
    kind: str,
) -> tuple[int, ...]:
    raw = spec.get(key)
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"{kind} constraint requires a non-empty {key!r} list")
    return parse_cells(geometry, raw)


def build_puzzle(
    givens: Sequence[int],
    *,
    size: int = 9,
    box_rows: int | None = None,
    box_cols: int | None = None,
    variant: str = "classic",
    constraints: Sequence[dict[str, Any]] = (),
) -> PuzzleModel:
    variant = variant.strip().lower()
    if variant not in SUPPORTED_VARIANTS:
        raise ValueError(
            f"unknown variant {variant!r}; supported: {', '.join(sorted(SUPPORTED_VARIANTS))}"
        )

    extra_diagonal, specs = _extract_specs(constraints)
    diagonal = variant in {"diagonal", "sudoku-x"} or extra_diagonal
    geometry = Geometry(size, box_rows, box_cols, diagonal=diagonal)
    if len(givens) != geometry.cell_count:
        raise ValueError(
            f"expected {geometry.cell_count} givens for a {size}x{size} board, got {len(givens)}"
        )
    for value in givens:
        if not 0 <= value <= size:
            raise ValueError(f"given value {value} is outside 0..{size}")

    all_constraints: list[Constraint] = build_constraints(geometry)
    seen_pair_rules: set[str] = set()

    if variant in {"anti-knight", "anti-king"}:
        all_constraints.append(PairwiseRule(variant, geometry))
        seen_pair_rules.add(variant)

    for spec in specs:
        kind = str(spec.get("type", "")).strip().lower()
        if kind in {"anti-knight", "anti-king"}:
            if kind in seen_pair_rules:
                continue
            all_constraints.append(PairwiseRule(kind, geometry))
            seen_pair_rules.add(kind)
        elif kind == "thermo":
            cells = _spec_cells(geometry, spec, "cells", kind)
            all_constraints.append(Thermo(cells, spec.get("name")))
        elif kind == "arrow":
            circle_raw = spec.get("circle")
            if not isinstance(circle_raw, str):
                raise ValueError("arrow constraint requires a 'circle' coordinate")
            circle = geometry.cell_from_coord(circle_raw)
            path = _spec_cells(geometry, spec, "path", kind)
            all_constraints.append(Arrow(circle, path, spec.get("name")))
        elif kind == "killer":
            cells = _spec_cells(geometry, spec, "cells", kind)
            try:
                total = int(spec["sum"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("killer constraint requires an integer 'sum'") from exc
            all_constraints.append(
                KillerCage(cells, total, spec.get("name"), bool(spec.get("distinct", True)))
            )
        elif kind in {"diagonal", "all_different"}:
            # Diagonal houses are already present in the geometry.
            continue
        else:
            raise ValueError(f"unknown constraint type: {kind!r}")

    return PuzzleModel(geometry, all_constraints, [int(value) for value in givens], variant)


__all__ = ["PuzzleModel", "SUPPORTED_VARIANTS", "build_puzzle"]
