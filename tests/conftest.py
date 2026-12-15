from __future__ import annotations

import random
from collections.abc import Iterable, Sequence

import pytest

from sudoku.formats import parse_text
from sudoku.geometry import Geometry
from sudoku.solver import Solver, SolveResult
from sudoku.state import State
from sudoku.steps import Step

EASY_PUZZLE = "530070000600195000098000060800060003400803001700020006060000280000419005000080079"

EASY_SOLUTION = "534678912672195348198342567859761423426853791713924856961537284287419635345286179"

HARD_PUZZLE = ".....6....59.....82....8....45........3........6..3.54...325..6.................."


def flat(text: str) -> list[int]:
    return [0 if char in ".0" else int(char) for char in text if char.isdigit() or char == "."]


def text_grid(values: Sequence[int], size: int = 9) -> str:
    lines = []
    for row in range(size):
        line = ""
        for column in range(size):
            value = values[row * size + column]
            line += "." if not value else str(value)
        lines.append(line)
    return "\n".join(lines)


def make_state(
    *,
    size: int = 9,
    values: Sequence[int] | None = None,
    candidates: dict[int, Iterable[int]] | None = None,
    box_rows: int | None = None,
    box_cols: int | None = None,
) -> State:
    geometry = Geometry(size, box_rows, box_cols)
    state = State.from_values(geometry, list(values or [0] * (size * size)))
    if candidates:
        for cell, values_for_cell in candidates.items():
            mask = 0
            for value in values_for_cell:
                mask |= 1 << value
            state.candidates[cell] = mask
    return state


def solve_text(text: str, *, allow_search: bool = True) -> SolveResult:
    data = parse_text(text)
    return Solver(data.to_model(), allow_search=allow_search).solve()


def assert_trace_sound(
    result: SolveResult,
    reference_solution: Sequence[int] | None = None,
) -> None:
    state = result.model.initial_state()
    reference = list(reference_solution) if reference_solution is not None else None
    for index, step in enumerate(result.steps, start=1):
        assert step.title
        assert step.description
        if step.kind == "contradiction":
            continue
        for item in step.placements:
            assert state.values[item.cell] == 0, f"step {index}: cell already filled"
            assert state.cell_has_candidate(item.cell, item.value), (
                f"step {index}: placement candidate disappeared"
            )
            if reference is not None:
                assert reference[item.cell] == item.value, (
                    f"step {index}: placed {item.value} in {item.cell}, "
                    f"but reference has {reference[item.cell]}"
                )
        for item in step.eliminations:
            assert state.cell_has_candidate(item.cell, item.value), (
                f"step {index}: tried to remove an absent candidate"
            )
            if reference is not None:
                assert reference[item.cell] != item.value, (
                    f"step {index}: removed {item.value} from {item.cell}, "
                    "which is present in the reference solution"
                )
        state.apply_step(step)
    if result.solved:
        assert state.values == result.solution
        assert result.model.validate_solution(state.values) == []


def brute_force(givens: Sequence[int], size: int = 9) -> list[int] | None:
    """Small independent classic-Sudoku solver used only as a test oracle."""

    values = list(givens)
    rows: list[set[int]] = [set() for _ in range(size)]
    columns: list[set[int]] = [set() for _ in range(size)]
    boxes: list[set[int]] = [set() for _ in range(size)]
    box_rows = 3 if size == 9 else 2
    box_cols = 3 if size == 9 else 2
    for cell, value in enumerate(values):
        if value:
            row, column = divmod(cell, size)
            box = (row // box_rows) * (size // box_cols) + column // box_cols
            rows[row].add(value)
            columns[column].add(value)
            boxes[box].add(value)

    def search() -> bool:
        best_cell = -1
        best_candidates: list[int] = []
        for cell, value in enumerate(values):
            if value:
                continue
            row, column = divmod(cell, size)
            box = (row // box_rows) * (size // box_cols) + column // box_cols
            options = [
                candidate
                for candidate in range(1, size + 1)
                if candidate not in rows[row]
                and candidate not in columns[column]
                and candidate not in boxes[box]
            ]
            if not options:
                return False
            if best_cell == -1 or len(options) < len(best_candidates):
                best_cell = cell
                best_candidates = options
                if len(options) == 1:
                    break
        if best_cell == -1:
            return True
        row, column = divmod(best_cell, size)
        box = (row // box_rows) * (size // box_cols) + column // box_cols
        for candidate in best_candidates:
            values[best_cell] = candidate
            rows[row].add(candidate)
            columns[column].add(candidate)
            boxes[box].add(candidate)
            if search():
                return True
            values[best_cell] = 0
            rows[row].remove(candidate)
            columns[column].remove(candidate)
            boxes[box].remove(candidate)
        return False

    return values if search() else None


def transform_solution(
    base: Sequence[int],
    rng: random.Random,
    *,
    size: int = 9,
    box_rows: int = 3,
    box_cols: int = 3,
) -> list[int]:
    digits = list(range(1, size + 1))
    rng.shuffle(digits)
    permutation = [0] + digits

    rows = list(range(size))
    for band in range(0, size, box_rows):
        chunk = rows[band : band + box_rows]
        rng.shuffle(chunk)
        rows[band : band + box_rows] = chunk
    bands = list(range(0, size, box_rows))
    rng.shuffle(bands)
    row_order: list[int] = []
    for band in bands:
        row_order.extend(rows[band : band + box_rows])

    columns = list(range(size))
    for stack in range(0, size, box_cols):
        chunk = columns[stack : stack + box_cols]
        rng.shuffle(chunk)
        columns[stack : stack + box_cols] = chunk
    stacks = list(range(0, size, box_cols))
    rng.shuffle(stacks)
    column_order: list[int] = []
    for stack in stacks:
        column_order.extend(columns[stack : stack + box_cols])

    return [permutation[base[row * size + column]] for row in row_order for column in column_order]


def remove_cells(solution: Sequence[int], rng: random.Random, count: int) -> list[int]:
    puzzle = list(solution)
    for cell in rng.sample(range(len(puzzle)), count):
        puzzle[cell] = 0
    return puzzle


@pytest.fixture
def easy_puzzle() -> str:
    return text_grid(flat(EASY_PUZZLE))


@pytest.fixture
def easy_solution() -> list[int]:
    return flat(EASY_SOLUTION)


@pytest.fixture
def hard_puzzle() -> str:
    return text_grid(flat(HARD_PUZZLE))


def assert_steps_replayable(steps: Iterable[Step], initial: State) -> State:
    state = initial.copy()
    for step in steps:
        if step.kind == "contradiction":
            continue
        state.apply_step(step)
    return state
