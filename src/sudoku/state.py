"""Mutable board state with bitmask candidates."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from sudoku.geometry import Geometry
from sudoku.steps import CellValue, Step


class ContradictionError(RuntimeError):
    """Raised when an operation would make the state inconsistent."""


@dataclass
class State:
    geometry: Geometry
    values: list[int]
    candidates: list[int]
    givens: list[bool]

    @classmethod
    def from_values(cls, geometry: Geometry, values: Sequence[int]) -> State:
        if len(values) != geometry.cell_count:
            raise ValueError("the number of values does not match the board")
        clean_values: list[int] = []
        candidates: list[int] = []
        givens: list[bool] = []
        for raw in values:
            value = int(raw)
            if value < 0 or value > geometry.size:
                raise ValueError(f"value {value} is outside 1..{geometry.size}")
            clean_values.append(value)
            if value:
                candidates.append(1 << value)
                givens.append(True)
            else:
                candidates.append(geometry.full_mask)
                givens.append(False)
        return cls(geometry, clean_values, candidates, givens)

    def copy(self) -> State:
        return State(
            self.geometry,
            self.values.copy(),
            self.candidates.copy(),
            self.givens.copy(),
        )

    def candidate_values(self, cell: int) -> list[int]:
        return self.geometry.candidate_values(self.candidates[cell])

    def cell_has_candidate(self, cell: int, value: int) -> bool:
        return bool(self.candidates[cell] & (1 << value))

    def place(self, cell: int, value: int) -> bool:
        if not 0 <= cell < self.geometry.cell_count:
            raise IndexError(cell)
        if not 1 <= value <= self.geometry.size:
            raise ValueError(value)
        current = self.values[cell]
        if current == value:
            return False
        if current:
            raise ContradictionError(f"{self.geometry.coord(cell)} already contains {current}")
        if not self.cell_has_candidate(cell, value):
            raise ContradictionError(f"{self.geometry.coord(cell)} cannot contain {value}")
        self.values[cell] = value
        self.candidates[cell] = 1 << value
        return True

    def remove_candidate(self, cell: int, value: int) -> bool:
        if self.values[cell]:
            return False
        bit = 1 << value
        if not self.candidates[cell] & bit:
            return False
        self.candidates[cell] &= ~bit
        return True

    def charged_values(self) -> list[int]:
        return [value for value in self.values if value]

    def empty_cells(self) -> list[int]:
        return [cell for cell, value in enumerate(self.values) if not value]

    def is_solved(self) -> bool:
        return all(self.values) and self.is_consistent()

    def has_empty_candidate(self) -> bool:
        return any(
            not self.values[cell] and not self.candidates[cell]
            for cell in range(self.geometry.cell_count)
        )

    def is_consistent(self) -> bool:
        if self.has_empty_candidate():
            return False
        seen: dict[tuple[str, int, int], int] = {}
        for house in self.geometry.houses:
            for cell in house.cells:
                value = self.values[cell]
                if not value:
                    continue
                key = (house.kind, house.index, value)
                previous = seen.get(key)
                if previous is not None:
                    return False
                seen[key] = cell
        return True

    def apply_step(self, step: Step) -> None:
        for item in step.placements:
            self.place(item.cell, item.value)
        for item in step.eliminations:
            self.remove_candidate(item.cell, item.value)

    def to_grid(self) -> list[list[int]]:
        size = self.geometry.size
        return [self.values[row * size : (row + 1) * size] for row in range(size)]

    def candidate_grid(self) -> list[list[list[int]]]:
        size = self.geometry.size
        result: list[list[list[int]]] = []
        for row in range(size):
            line: list[list[int]] = []
            for column in range(size):
                cell = row * size + column
                line.append(self.candidate_values(cell))
            result.append(line)
        return result

    def eliminations_from(self, candidates: Iterable[CellValue]) -> list[CellValue]:
        return [
            item
            for item in candidates
            if not self.values[item.cell] and self.cell_has_candidate(item.cell, item.value)
        ]

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"State(values={self.values!r})"
