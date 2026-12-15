from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("git_ref", help="Git ref, for example refs/tags/v0.1.0")
    parser.add_argument("--pyproject", default="pyproject.toml")
    args = parser.parse_args(argv)

    with Path(args.pyproject).open("rb") as handle:
        version = tomllib.load(handle)["project"]["version"]
    expected = f"refs/tags/v{version}"
    if args.git_ref != expected:
        print(
            f"Tag mismatch: got {args.git_ref!r}, expected {expected!r} "
            f"for project version {version}",
            file=sys.stderr,
        )
        return 1
    print(f"Version {version} matches tag {args.git_ref}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
