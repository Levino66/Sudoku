from __future__ import annotations

import json
from pathlib import Path

import pytest

from sudoku.cli import main
from tests.conftest import EASY_PUZZLE, EASY_SOLUTION, flat, text_grid


def test_cli_solve_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = tmp_path / "puzzle.txt"
    puzzle.write_text(text_grid(flat(EASY_PUZZLE)), encoding="utf-8")
    exit_code = main(["solve", str(puzzle), "--brief", "--format", "json"])
    assert exit_code == 0
    output = capsys.readouterr().out
    payload = json.loads(output)
    assert payload["status"] == "solved_logic"
    assert payload["solution"] == flat(EASY_SOLUTION)


def test_cli_writes_solution_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = tmp_path / "puzzle.txt"
    puzzle.write_text(text_grid(flat(EASY_PUZZLE)), encoding="utf-8")
    output = tmp_path / "solution.txt"
    exit_code = main(
        [
            "solve",
            str(puzzle),
            "--brief",
            "--no-guess",
            "--output",
            str(output),
        ]
    )
    assert exit_code == 0
    assert output.exists()
    assert output.read_text(encoding="utf-8").splitlines()[0].startswith("534678912")
    assert "Решение:" in capsys.readouterr().out


def test_cli_no_guess_returns_two_on_hard_puzzle(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.conftest import HARD_PUZZLE

    puzzle = tmp_path / "hard.txt"
    puzzle.write_text(text_grid(flat(HARD_PUZZLE)), encoding="utf-8")
    exit_code = main(["solve", str(puzzle), "--brief", "--no-guess"])
    assert exit_code == 2
    assert "логические приёмы" in capsys.readouterr().out.lower()


def test_cli_validate_solution(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = tmp_path / "puzzle.txt"
    puzzle.write_text(text_grid(flat(EASY_PUZZLE)), encoding="utf-8")
    solution = tmp_path / "solution.txt"
    solution.write_text(text_grid(flat(EASY_SOLUTION)), encoding="utf-8")
    exit_code = main(["validate", str(puzzle), "--solution", str(solution)])
    assert exit_code == 0
    assert "Решение верно" in capsys.readouterr().out


def test_cli_validate_bad_solution(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = tmp_path / "puzzle.txt"
    puzzle.write_text(text_grid(flat(EASY_PUZZLE)), encoding="utf-8")
    solution = tmp_path / "solution.txt"
    solution.write_text(text_grid([0] * 81), encoding="utf-8")
    exit_code = main(["validate", str(puzzle), "--solution", str(solution)])
    assert exit_code == 1
    assert "Решение неверно" in capsys.readouterr().out


def test_cli_lists_techniques_and_constraints(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["techniques"]) == 0
    assert "naked_single" in capsys.readouterr().out
    assert main(["constraints"]) == 0
    assert "thermo" in capsys.readouterr().out


def test_cli_reports_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["solve", str(tmp_path / "missing.txt")])
    assert exit_code == 1
    assert "Ошибка" in capsys.readouterr().err
