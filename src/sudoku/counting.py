"""Solution counting for uniqueness checks."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Any

from sudoku.state import State
from sudoku.techniques import find_technique
from sudoku.variants import PuzzleModel

DEFAULT_MAX_NODES = 200_000


@dataclass(frozen=True)
class CountResult:
    """Result of a capped solution search."""

    count: int
    limit: int
    exhausted: bool
    nodes: int
    elapsed: float

    @property
    def status(self) -> str:
        if self.count == 0:
            return "none" if self.exhausted else "incomplete"
        if self.count >= self.limit:
            return "multiple" if self.limit >= 2 else "at_least_one"
        if self.count == 1 and self.exhausted:
            return "unique"
        return "incomplete"

    @property
    def message(self) -> str:
        if self.status == "none":
            return "Решений не найдено: головоломка противоречива."
        if self.status == "unique":
            return "Решение единственно."
        if self.status == "multiple":
            return f"Найдено несколько решений (не менее {self.count})."
        if self.status == "at_least_one":
            return "Найдено как минимум одно решение."
        return (
            f"Поиск остановлен по лимиту узлов; найдено решений: {self.count}, "
            "единственность не доказана."
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "message": self.message,
            "count": self.count,
            "limit": self.limit,
            "exhausted": self.exhausted,
            "nodes": self.nodes,
            "elapsed_seconds": round(self.elapsed, 4),
        }


def _propagate(model: PuzzleModel, state: State) -> bool:
    """Apply all constraint eliminations; return False on a contradiction."""

    while True:
        changed = False
        for constraint in model.constraints:
            step = constraint.propagate(state)
            if step is None:
                continue
            if step.contradiction:
                return False
            for item in step.eliminations:
                if state.remove_candidate(item.cell, item.value):
                    changed = True
            if state.has_empty_candidate():
                return False
        if not changed:
            return True


def count_solutions(
    model: PuzzleModel,
    *,
    limit: int = 2,
    max_nodes: int = DEFAULT_MAX_NODES,
) -> CountResult:
    """Count solutions up to *limit*, stopping after *max_nodes* branches.

    ``exhausted`` is true only when the whole search tree was explored.  When
    the search stops because ``limit`` was reached, the puzzle has at least
    ``limit`` solutions; when it stops because of ``max_nodes``, the result is
    inconclusive.
    """

    if limit < 1:
        raise ValueError("limit must be at least 1")
    if max_nodes < 1:
        raise ValueError("max_nodes must be at least 1")

    started = perf_counter()
    count = 0
    nodes = 0
    exhausted = True

    def search(state: State) -> None:
        nonlocal count, exhausted, nodes
        if count >= limit:
            exhausted = False
            return
        nodes += 1
        if nodes > max_nodes:
            exhausted = False
            return

        while True:
            if not _propagate(model, state):
                return
            if all(state.values):
                if not model.validate_solution(state.values):
                    count += 1
                    if count >= limit:
                        exhausted = False
                return
            step = find_technique(state)
            if step is None:
                break
            state.apply_step(step)
            if state.has_empty_candidate():
                return

        best: int | None = None
        best_count = model.geometry.size + 1
        for cell, value in enumerate(state.values):
            if value:
                continue
            candidate_count = state.candidates[cell].bit_count()
            if candidate_count < best_count:
                best = cell
                best_count = candidate_count
        if best is None:
            return
        for value in state.candidate_values(best):
            branch = state.copy()
            branch.place(best, value)
            search(branch)
            if count >= limit or not exhausted:
                return

    search(model.initial_state())
    return CountResult(
        count=count,
        limit=limit,
        exhausted=exhausted,
        nodes=nodes,
        elapsed=perf_counter() - started,
    )


__all__ = ["CountResult", "count_solutions"]
