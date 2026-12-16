"""Logic-first solver with a fully logged, explained search fallback."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from time import perf_counter
from typing import Any

from sudoku.state import State
from sudoku.steps import CellValue, Step
from sudoku.techniques import find_technique
from sudoku.variants import PuzzleModel


@dataclass
class SolveResult:
    model: PuzzleModel
    state: State
    solved: bool
    status: str
    message: str
    steps: list[Step] = field(default_factory=list)
    guesses: int = 0
    max_level: int = 0
    elapsed: float = 0.0

    @property
    def solution(self) -> list[int]:
        return self.state.values.copy()

    @property
    def technique_counts(self) -> dict[str, int]:
        counts = Counter(step.technique for step in self.steps)
        return dict(sorted(counts.items()))

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "message": self.message,
            "variant": self.model.variant,
            "size": self.model.geometry.size,
            "givens": self.model.givens,
            "solution": self.solution if self.solved else None,
            "guesses": self.guesses,
            "max_level": self.max_level,
            "elapsed_seconds": round(self.elapsed, 4),
            "technique_counts": self.technique_counts,
            "steps": [step.to_dict() for step in self.steps],
        }


class Solver:
    def __init__(
        self,
        model: PuzzleModel,
        *,
        allow_search: bool = True,
        max_depth: int = 81,
        max_seconds: float | None = 30.0,
    ) -> None:
        self.model = model
        self.allow_search = allow_search
        self.max_depth = max_depth
        self.max_seconds = max_seconds
        self._started = 0.0
        # Puzzles with fewer than 17 clues cannot have a unique 9x9 solution.
        # For plain classic/diagonal boards the full technique set is needlessly
        # expensive: use singles and constraints to complete one branch quickly.
        # Variant rules keep the full registry because they can prune much more.
        clue_count = sum(1 for value in model.givens if value)
        simple_rules = all(
            constraint.kind in {"all_different", "diagonal"} for constraint in model.constraints
        )
        self._sparse = model.geometry.size == 9 and clue_count < 17 and simple_rules

    def solve(self) -> SolveResult:
        started = perf_counter()
        self._started = started
        state = self.model.initial_state()
        steps: list[Step] = []
        solved, reason = self._search(state, steps, depth=0)

        guesses = sum(1 for step in steps if step.kind == "guess")
        max_level = max((step.level for step in steps if step.kind != "guess"), default=0)
        if solved:
            errors = self.model.validate_solution(state.values)
            if errors:
                solved = False
                reason = "; ".join(errors)
                status = "invalid_solution"
                message = "Найденное заполнение не прошло проверку правил."
            elif guesses:
                status = "solved_with_guess"
                message = (
                    "Решение найдено: логические приёмы и объяснённый поиск "
                    f"({guesses} предположение(й))."
                )
            else:
                status = "solved_logic"
                message = "Решение найдено только логическими приёмами."
        else:
            if reason == "logic_exhausted":
                status = "logic_exhausted"
                message = (
                    "Логические приёмы зашли в тупик, а поиск отключён. "
                    "Запустите без --no-guess, чтобы включить объяснённый перебор."
                )
            elif reason == "max_depth":
                status = "search_limit"
                message = "Превышена максимальная глубина поиска."
            elif reason == "time_limit":
                status = "search_limit"
                limit_text = (
                    "без ограничения" if self.max_seconds is None else f"{self.max_seconds:g} с"
                )
                message = f"Превышен лимит времени поиска ({limit_text})."
            else:
                status = "unsolvable"
                message = f"Решение не найдено: {reason}"

        return SolveResult(
            model=self.model,
            state=state,
            solved=solved,
            status=status,
            message=message,
            steps=steps,
            guesses=guesses,
            max_level=max_level,
            elapsed=perf_counter() - started,
        )

    def _search(
        self,
        state: State,
        steps: list[Step],
        *,
        depth: int,
    ) -> tuple[bool, str]:
        if depth > self.max_depth:
            return False, "max_depth"

        while True:
            contradiction = self._propagate(state, steps)
            if contradiction:
                return False, contradiction

            if all(state.values):
                errors = self.model.validate_solution(state.values)
                if errors:
                    return False, "; ".join(errors)
                return True, "solved"

            step = find_technique(state, max_level=1) if self._sparse else find_technique(state)
            if step is not None:
                state.apply_step(step)
                steps.append(step)
                if state.has_empty_candidate():
                    return False, "technique created an empty cell"
                continue

            if not self.allow_search:
                return False, "logic_exhausted"
            if self.max_seconds is not None and perf_counter() - self._started > self.max_seconds:
                return False, "time_limit"
            if depth >= self.max_depth:
                return False, "max_depth"

            cell = self._choose_branch_cell(state)
            if cell is None:
                return False, "no candidates left"
            values = state.candidate_values(cell)
            if not values:
                return False, f"{state.geometry.coord(cell)} has no candidates"

            branch_reason: str | None = None
            for value in values:
                branch_state = state.copy()
                branch_steps: list[Step] = []
                guess = Step(
                    kind="guess",
                    technique="guess",
                    level=99,
                    title="Предположение",
                    description=(
                        "Логические приёмы не дают хода. Поиск выбирает клетку с "
                        f"наименьшим числом кандидатов: {state.geometry.coord(cell)}. "
                        f"Пробуем {value}; если ветка приведёт к противоречию, "
                        "она будет отброшена."
                    ),
                    placements=[CellValue(cell, value)],
                )
                branch_steps.append(guess)
                try:
                    branch_state.place(cell, value)
                except Exception:  # pragma: no cover - defensive
                    continue
                solved, reason = self._search(
                    branch_state,
                    branch_steps,
                    depth=depth + 1,
                )
                if solved:
                    # Propagate the successful branch state back to the caller.
                    state.values[:] = branch_state.values
                    state.candidates[:] = branch_state.candidates
                    steps.extend(branch_steps)
                    return True, "solved"
                if reason == "max_depth":
                    branch_reason = reason
                # The failed branch is deliberately not added to the explanation:
                # its eliminations may be invalid outside that branch.
            if branch_reason is not None:
                return False, branch_reason
            return False, "all branches lead to contradictions"

    def _propagate(self, state: State, steps: list[Step]) -> str | None:
        while True:
            changed = False
            for constraint in self.model.constraints:
                step = constraint.propagate(state)
                if step is None:
                    continue
                if step.contradiction:
                    steps.append(step)
                    return step.contradiction
                applied: list[CellValue] = []
                for item in step.eliminations:
                    if state.remove_candidate(item.cell, item.value):
                        applied.append(item)
                if not applied:
                    continue
                step.eliminations = sorted(set(applied))
                steps.append(step)
                changed = True
                if state.has_empty_candidate():
                    empty = next(
                        cell
                        for cell, value in enumerate(state.values)
                        if not value and not state.candidates[cell]
                    )
                    detail = (
                        f"У клетки {state.geometry.coord(empty)} не осталось "
                        "кандидатов после применения правил."
                    )
                    steps.append(
                        Step(
                            kind="contradiction",
                            technique="contradiction",
                            level=0,
                            title="Противоречие",
                            description=detail,
                            contradiction=detail,
                        )
                    )
                    return detail
            if not changed:
                return None

    @staticmethod
    def _choose_branch_cell(state: State) -> int | None:
        best: int | None = None
        best_count = 10**9
        for cell, value in enumerate(state.values):
            if value:
                continue
            count = state.candidates[cell].bit_count()
            if count < best_count:
                best = cell
                best_count = count
                if count == 2:
                    break
        return best


def solve(
    model: PuzzleModel,
    *,
    allow_search: bool = True,
    max_seconds: float | None = 30.0,
) -> SolveResult:
    return Solver(model, allow_search=allow_search, max_seconds=max_seconds).solve()


def replay_steps(initial: State, steps: list[Step]) -> State:
    """Apply a solution log to a copy of the initial state."""

    state = initial.copy()
    for step in steps:
        if step.kind in {"contradiction"}:
            continue
        state.apply_step(step)
    return state


__all__ = ["SolveResult", "Solver", "replay_steps", "solve"]
