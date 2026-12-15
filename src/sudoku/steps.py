"""Structured explanation steps shared by constraints, techniques and search."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, order=True)
class CellValue:
    cell: int
    value: int


@dataclass
class Step:
    """A single, replayable deduction in the solution log."""

    kind: str
    technique: str
    level: int
    title: str
    description: str
    placements: list[CellValue] = field(default_factory=list)
    eliminations: list[CellValue] = field(default_factory=list)
    contradiction: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "technique": self.technique,
            "level": self.level,
            "title": self.title,
            "description": self.description,
            "placements": [{"cell": cv.cell, "value": cv.value} for cv in self.placements],
            "eliminations": [{"cell": cv.cell, "value": cv.value} for cv in self.eliminations],
            "contradiction": self.contradiction,
        }


def placement(
    *,
    technique: str,
    level: int,
    title: str,
    description: str,
    cell: int,
    value: int,
    kind: str = "technique",
) -> Step:
    return Step(
        kind=kind,
        technique=technique,
        level=level,
        title=title,
        description=description,
        placements=[CellValue(cell, value)],
    )
