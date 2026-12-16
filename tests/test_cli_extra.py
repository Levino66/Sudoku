from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from sudoku.cli import _read_extra_constraints, main
from tests.conftest import EASY_PUZZLE, EASY_SOLUTION, HARD_PUZZLE, flat, text_grid


def _easy_text(tmp_path: Path) -> Path:
    puzzle = tmp_path / "puzzle.txt"
    puzzle.write_text(text_grid(flat(EASY_PUZZLE)), encoding="utf-8")
    return puzzle


def test_cli_variant_override(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = _easy_text(tmp_path)
    exit_code = main(
        [
            "solve",
            str(puzzle),
            "--variant",
            "classic",
            "--brief",
            "--format",
            "json",
        ]
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["variant"] == "classic"


def test_cli_extra_constraints_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = _easy_text(tmp_path)
    extra = tmp_path / "extra.json"
    extra.write_text(
        json.dumps([{"type": "thermo", "cells": ["R1C3", "R1C4"]}]),
        encoding="utf-8",
    )
    exit_code = main(
        [
            "solve",
            str(puzzle),
            "--constraints",
            str(extra),
            "--brief",
            "--format",
            "json",
        ]
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] in {"solved_logic", "solved_with_guess"}


def test_read_extra_constraints_accepts_object(tmp_path: Path) -> None:
    path = tmp_path / "extra.json"
    path.write_text(
        json.dumps({"constraints": [{"type": "anti-knight"}]}),
        encoding="utf-8",
    )
    assert _read_extra_constraints(str(path)) == [{"type": "anti-knight"}]


def test_read_extra_constraints_rejects_bad_payload(tmp_path: Path) -> None:
    path = tmp_path / "extra.json"
    path.write_text(json.dumps({"constraints": [1]}), encoding="utf-8")
    with pytest.raises(ValueError):
        _read_extra_constraints(str(path))


def test_cli_validate_json_solution_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    puzzle = _easy_text(tmp_path)
    solution = tmp_path / "solution.json"
    solution.write_text(
        json.dumps({"solution": flat(EASY_SOLUTION)}),
        encoding="utf-8",
    )
    exit_code = main(["validate", str(puzzle), "--solution", str(solution)])
    assert exit_code == 0
    assert "Решение верно" in capsys.readouterr().out


def test_cli_validate_json_solution_list(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    puzzle = _easy_text(tmp_path)
    solution = tmp_path / "solution.json"
    solution.write_text(json.dumps(flat(EASY_SOLUTION)), encoding="utf-8")
    exit_code = main(["validate", str(puzzle), "--solution", str(solution)])
    assert exit_code == 0
    assert "Решение верно" in capsys.readouterr().out


def test_cli_validate_json_solution_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    puzzle = _easy_text(tmp_path)
    solution = tmp_path / "solution.json"
    solution.write_text(json.dumps({"solution": "wrong"}), encoding="utf-8")
    exit_code = main(["validate", str(puzzle), "--solution", str(solution)])
    assert exit_code == 1
    assert "Не удалось прочитать решение" in capsys.readouterr().err


def test_cli_validate_missing_solution_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    puzzle = _easy_text(tmp_path)
    exit_code = main(["validate", str(puzzle), "--solution", str(tmp_path / "missing.txt")])
    assert exit_code == 1
    assert "Не удалось прочитать решение" in capsys.readouterr().err


def test_cli_validate_structural_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    values = flat(EASY_PUZZLE)
    values[1] = 5
    puzzle = tmp_path / "bad.txt"
    puzzle.write_text(text_grid(values), encoding="utf-8")
    exit_code = main(["validate", str(puzzle)])
    assert exit_code == 1
    assert "Сетка некорректна" in capsys.readouterr().out


def test_cli_output_json_result(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = _easy_text(tmp_path)
    output = tmp_path / "result.json"
    exit_code = main(["solve", str(puzzle), "--brief", "--output", str(output)])
    assert exit_code == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["status"] == "solved_logic"
    assert payload["solution"] == flat(EASY_SOLUTION)
    assert "Решение:" in capsys.readouterr().out


def test_cli_unknown_variant(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = _easy_text(tmp_path)
    exit_code = main(["solve", str(puzzle), "--variant", "nope"])
    assert exit_code == 1
    assert "Ошибка" in capsys.readouterr().err


def test_cli_bad_extra_constraints(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = _easy_text(tmp_path)
    extra = tmp_path / "extra.json"
    extra.write_text(json.dumps([{"type": "made-up"}]), encoding="utf-8")
    exit_code = main(["solve", str(puzzle), "--constraints", str(extra)])
    assert exit_code == 1
    assert "Ошибка" in capsys.readouterr().err


def test_cli_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "sudoku" in capsys.readouterr().out


def test_cli_no_guess_hard_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = tmp_path / "hard.txt"
    puzzle.write_text(text_grid(flat(HARD_PUZZLE)), encoding="utf-8")
    exit_code = main(["solve", str(puzzle), "--brief", "--no-guess", "--format", "json"])
    assert exit_code == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "logic_exhausted"
    assert payload["solution"] is None


def test_cli_solve_reads_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(text_grid(flat(EASY_PUZZLE))))
    exit_code = main(["solve", "-", "--brief", "--format", "json"])
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["solution"] == flat(EASY_SOLUTION)


def test_cli_validate_reads_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(text_grid(flat(EASY_PUZZLE))))
    exit_code = main(["validate", "-"])
    assert exit_code == 0
    assert "Структура сетки корректна" in capsys.readouterr().out


def test_cli_solve_reads_json_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    payload = json.dumps({"schema": 1, "size": 9, "givens": flat(EASY_PUZZLE)})
    monkeypatch.setattr("sys.stdin", io.StringIO(payload))
    exit_code = main(["solve", "-", "--brief", "--format", "json"])
    assert exit_code == 0
    result = json.loads(capsys.readouterr().out)
    assert result["solution"] == flat(EASY_SOLUTION)


def test_cli_solve_reports_structural_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    values = flat(EASY_PUZZLE)
    values[1] = values[0]
    puzzle = tmp_path / "duplicate.txt"
    puzzle.write_text(text_grid(values), encoding="utf-8")
    exit_code = main(["solve", str(puzzle), "--brief"])
    assert exit_code == 1
    assert "Сетка некорректна" in capsys.readouterr().out


def test_cli_count_unique_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = _easy_text(tmp_path)
    exit_code = main(["count", str(puzzle), "--format", "json"])
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "unique"
    assert payload["count"] == 1


def test_cli_count_reports_multiple_solutions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    puzzle = tmp_path / "hard.txt"
    puzzle.write_text(text_grid(flat(HARD_PUZZLE)), encoding="utf-8")
    exit_code = main(["count", str(puzzle)])
    assert exit_code == 0
    assert "несколько решений" in capsys.readouterr().out


def test_cli_count_reports_node_limit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = tmp_path / "hard.txt"
    puzzle.write_text(text_grid(flat(HARD_PUZZLE)), encoding="utf-8")
    exit_code = main(["count", str(puzzle), "--max-nodes", "1", "--format", "json"])
    assert exit_code == 3
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "incomplete"


def test_cli_count_rejects_invalid_limit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    puzzle = _easy_text(tmp_path)
    exit_code = main(["count", str(puzzle), "--limit", "0"])
    assert exit_code == 1
    assert "Ошибка" in capsys.readouterr().err
