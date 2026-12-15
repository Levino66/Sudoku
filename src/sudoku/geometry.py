"""Board geometry: cells, houses (units) and peers."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import product

BOX_DIMENSIONS: dict[int, tuple[int, int]] = {
    4: (2, 2),
    6: (2, 3),
    9: (3, 3),
    12: (3, 4),
    16: (4, 4),
}


@dataclass(frozen=True)
class House:
    """A group of cells in which every symbol may appear at most once."""

    kind: str
    index: int
    name: str
    cells: tuple[int, ...]


class Geometry:
    """Immutable description of a Sudoku board."""

    def __init__(
        self,
        size: int = 9,
        box_rows: int | None = None,
        box_cols: int | None = None,
        diagonal: bool = False,
    ) -> None:
        if size not in BOX_DIMENSIONS:
            raise ValueError(f"unsupported board size: {size}")
        default_box_rows, default_box_cols = BOX_DIMENSIONS[size]
        box_rows = box_rows or default_box_rows
        box_cols = box_cols or default_box_cols
        if size % box_rows or size % box_cols:
            raise ValueError("box dimensions must divide the board size")

        self.size = size
        self.box_rows = box_rows
        self.box_cols = box_cols
        self.cell_count = size * size
        self.full_mask = ((1 << (size + 1)) - 1) & ~1

        rows = tuple(
            House("row", r, f"строка {r + 1}", tuple(r * size + c for c in range(size)))
            for r in range(size)
        )
        columns = tuple(
            House("column", c, f"столбец {c + 1}", tuple(r * size + c for r in range(size)))
            for c in range(size)
        )
        box_rows_count = size // box_rows
        box_cols_count = size // box_cols
        boxes = tuple(
            House(
                "box",
                br * box_cols_count + bc,
                f"блок {br * box_cols_count + bc + 1}",
                tuple(
                    (br * box_rows + dr) * size + bc * box_cols + dc
                    for dr in range(box_rows)
                    for dc in range(box_cols)
                ),
            )
            for br in range(box_rows_count)
            for bc in range(box_cols_count)
        )

        extra: list[House] = []
        if diagonal:
            extra.append(
                House(
                    "diagonal",
                    0,
                    "главная диагональ",
                    tuple(i * size + i for i in range(size)),
                )
            )
            extra.append(
                House(
                    "diagonal",
                    1,
                    "побочная диагональ",
                    tuple(i * size + (size - 1 - i) for i in range(size)),
                )
            )

        self.rows = rows
        self.columns = columns
        self.boxes = boxes
        self.houses: tuple[House, ...] = rows + columns + boxes + tuple(extra)

        cell_houses: list[list[int]] = [[] for _ in range(self.cell_count)]
        for house_index, house in enumerate(self.houses):
            for cell in house.cells:
                cell_houses[cell].append(house_index)
        self.cell_houses: tuple[tuple[int, ...], ...] = tuple(
            tuple(indices) for indices in cell_houses
        )

        peer_sets: list[set[int]] = [set() for _ in range(self.cell_count)]
        for house in self.houses:
            for cell in house.cells:
                peer_sets[cell].update(house.cells)
        for cell in range(self.cell_count):
            peer_sets[cell].discard(cell)
        self.peers: tuple[frozenset[int], ...] = tuple(frozenset(peers) for peers in peer_sets)

    def row_of(self, cell: int) -> int:
        return cell // self.size

    def column_of(self, cell: int) -> int:
        return cell % self.size

    def cell(self, row: int, column: int) -> int:
        if not (0 <= row < self.size and 0 <= column < self.size):
            raise ValueError("cell coordinates are outside the board")
        return row * self.size + column

    def coord(self, cell: int) -> str:
        return f"R{self.row_of(cell) + 1}C{self.column_of(cell) + 1}"

    def cell_from_coord(self, coord: str) -> int:
        text = coord.strip().upper()
        if not text.startswith("R") or "C" not in text:
            raise ValueError(f"invalid cell coordinate: {coord!r}")
        row_text, column_text = text[1:].split("C", 1)
        try:
            row = int(row_text) - 1
            column = int(column_text) - 1
        except ValueError as exc:
            raise ValueError(f"invalid cell coordinate: {coord!r}") from exc
        return self.cell(row, column)

    def houses_of_kind(self, kind: str) -> tuple[House, ...]:
        return tuple(house for house in self.houses if house.kind == kind)

    def candidate_values(self, mask: int) -> list[int]:
        return [value for value in range(1, self.size + 1) if mask & (1 << value)]

    def mask_values(self, values: Iterable[int]) -> int:
        mask = 0
        for value in values:
            mask |= 1 << value
        return mask

    def validate_cells(self, cells: Sequence[int]) -> None:
        if len(set(cells)) != len(cells):
            raise ValueError("a constraint contains duplicate cells")
        for cell in cells:
            if not 0 <= cell < self.cell_count:
                raise ValueError(f"cell {cell} is outside the board")

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return (
            f"Geometry(size={self.size}, box_rows={self.box_rows}, "
            f"box_cols={self.box_cols}, houses={len(self.houses)})"
        )


def chess_offsets(name: str) -> tuple[tuple[int, int], ...]:
    """Return board offsets for a chess-like non-attacking rule."""

    normalized = name.lower().replace("_", "-")
    if normalized in {"king", "anti-king"}:
        return tuple((dr, dc) for dr, dc in product((-1, 0, 1), repeat=2) if (dr, dc) != (0, 0))
    if normalized in {"knight", "anti-knight"}:
        return tuple(
            (dr, dc)
            for dr, dc in (
                (1, 2),
                (2, 1),
                (-1, 2),
                (-2, 1),
                (1, -2),
                (2, -1),
                (-1, -2),
                (-2, -1),
            )
        )
    raise ValueError(f"unknown chess rule: {name}")
