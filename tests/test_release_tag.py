from __future__ import annotations

from pathlib import Path

from tools.check_release_tag import main


def test_release_tag_matches_pyproject() -> None:
    import tomllib

    version = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"][
        "version"
    ]
    assert main([f"refs/tags/v{version}"]) == 0


def test_release_tag_mismatch() -> None:
    assert main(["refs/tags/v999.0.0"]) == 1


def test_release_tag_rejects_branch() -> None:
    assert main(["refs/heads/main"]) == 1
