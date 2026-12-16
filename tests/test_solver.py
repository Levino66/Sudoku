from __future__ import annotations

import json

from sudoku.formats import parse_text
from sudoku.solver import Solver, solve
from sudoku.verify import verify_solution, verify_trace
from tests.conftest import (
    EASY_PUZZLE,
    assert_trace_sound,
    brute_force,
    flat,
    solve_text,
    text_grid,
)


def test_easy_puzzle_solved_by_logic(easy_puzzle: str, easy_solution: list[int]) -> None:
    result = solve_text(easy_puzzle, allow_search=False)
    assert result.solved
    assert result.status == "solved_logic"
    assert result.guesses == 0
    assert result.solution == easy_solution
    assert result.steps
    assert all(step.kind != "guess" for step in result.steps)
    assert_trace_sound(result, easy_solution)


def test_hard_puzzle_uses_explained_search(hard_puzzle: str) -> None:
    result = solve_text(hard_puzzle)
    assert result.solved
    assert result.status == "solved_with_guess"
    assert result.guesses > 0
    assert result.model.validate_solution(result.solution) == []
    assert verify_solution(result.model, result.solution) == []
    assert verify_trace(result.model, result.steps, reference_solution=result.solution) == []
    assert_trace_sound(result, result.solution)
    guesses = [step for step in result.steps if step.kind == "guess"]
    assert len(guesses) == result.guesses
    assert all("Поиск выбирает клетку" in step.description for step in guesses)
    assert result.max_level >= 1


def test_no_guess_mode_stops_at_logic_wall(hard_puzzle: str) -> None:
    result = solve_text(hard_puzzle, allow_search=False)
    assert not result.solved
    assert result.status == "logic_exhausted"
    assert result.guesses == 0
    assert "поиск отключён" in result.message


def test_duplicate_givens_are_rejected() -> None:
    values = flat(EASY_PUZZLE)
    values[0] = 6
    values[1] = 6
    puzzle = parse_text(text_grid(values))
    result = Solver(puzzle.to_model()).solve()
    assert not result.solved
    assert result.status == "unsolvable"
    assert_trace_sound(result)


def test_empty_board_is_completed_without_hang() -> None:
    model = parse_text(text_grid([0] * 81)).to_model()
    result = Solver(model, max_seconds=5).solve()
    assert result.solved
    assert model.validate_solution(result.solution) == []


def test_search_time_limit_stops_guessing(hard_puzzle: str) -> None:
    model = parse_text(hard_puzzle).to_model()
    result = Solver(model, max_seconds=0).solve()
    assert not result.solved
    assert result.status == "search_limit"
    assert "лимит времени" in result.message


def test_time_limit_does_not_block_logic_only_solution(easy_puzzle: str) -> None:
    model = parse_text(easy_puzzle).to_model()
    result = Solver(model, max_seconds=0).solve()
    assert result.solved
    assert result.status == "solved_logic"


def test_result_json_roundtrip(easy_puzzle: str) -> None:
    result = solve_text(easy_puzzle)
    payload = json.loads(json.dumps(result.to_dict(), ensure_ascii=False))
    assert payload["status"] == "solved_logic"
    assert len(payload["solution"]) == 81
    assert payload["steps"]
    assert payload["steps"][0]["title"]


def test_independent_bruteforce_agrees(easy_puzzle: str) -> None:
    result = solve_text(easy_puzzle)
    reference = brute_force(flat(EASY_PUZZLE))
    assert reference is not None
    assert result.solution == reference


def test_replay_reconstructs_final_state(hard_puzzle: str) -> None:
    from sudoku.solver import replay_steps

    puzzle = parse_text(hard_puzzle)
    model = puzzle.to_model()
    result = solve(model)
    replayed = replay_steps(model.initial_state(), result.steps)
    assert replayed.values == result.solution
    assert result.model.validate_solution(replayed.values) == []


def test_solver_limits_depth(hard_puzzle: str) -> None:
    puzzle = parse_text(hard_puzzle)
    result = Solver(puzzle.to_model(), max_depth=1).solve()
    assert not result.solved
    assert result.status == "search_limit"
