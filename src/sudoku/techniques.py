"""Human-style solving techniques ordered from easy to advanced."""

from __future__ import annotations

from collections.abc import Callable
from itertools import combinations

from sudoku.state import State
from sudoku.steps import CellValue, Step, placement

Technique = Callable[[State], Step | None]


def _popcount(mask: int) -> int:
    return mask.bit_count()


def _values(mask: int, size: int) -> list[int]:
    return [value for value in range(1, size + 1) if mask & (1 << value)]


def naked_single(state: State) -> Step | None:
    geometry = state.geometry
    for cell, value in enumerate(state.values):
        if value:
            continue
        mask = state.candidates[cell]
        if _popcount(mask) == 1:
            only = _values(mask, geometry.size)[0]
            return placement(
                technique="naked_single",
                level=1,
                title="Одиночка в клетке",
                description=(f"В {geometry.coord(cell)} остался единственный кандидат {only}."),
                cell=cell,
                value=only,
            )
    return None


def hidden_single(state: State) -> Step | None:
    geometry = state.geometry
    for house in geometry.houses:
        for value in range(1, geometry.size + 1):
            if any(state.values[cell] == value for cell in house.cells):
                continue
            possible = [
                cell
                for cell in house.cells
                if not state.values[cell] and state.cell_has_candidate(cell, value)
            ]
            if len(possible) == 1:
                cell = possible[0]
                return placement(
                    technique="hidden_single",
                    level=1,
                    title="Скрытая одиночка",
                    description=(
                        f"В {house.name} цифра {value} может стоять только в "
                        f"{geometry.coord(cell)}, поэтому {geometry.coord(cell)}={value}."
                    ),
                    cell=cell,
                    value=value,
                )
    return None


def locked_candidates(state: State) -> Step | None:
    geometry = state.geometry
    for source in geometry.houses:
        for value in range(1, geometry.size + 1):
            source_cells = [
                cell
                for cell in source.cells
                if not state.values[cell] and state.cell_has_candidate(cell, value)
            ]
            if len(source_cells) < 2:
                continue
            source_set = set(source_cells)
            for target in geometry.houses:
                if target is source:
                    continue
                if not source_set <= set(target.cells):
                    continue
                eliminations = [
                    CellValue(cell, value)
                    for cell in target.cells
                    if cell not in source_set
                    and not state.values[cell]
                    and state.cell_has_candidate(cell, value)
                ]
                if not eliminations:
                    continue
                source_kind = {
                    "row": "строке",
                    "column": "столбце",
                    "box": "блоке",
                    "diagonal": "диагонали",
                }.get(source.kind, "области")
                source_text = ", ".join(geometry.coord(cell) for cell in source_cells)
                removed_text = ", ".join(
                    f"{geometry.coord(item.cell)}≠{item.value}" for item in eliminations
                )
                return Step(
                    kind="technique",
                    technique="locked_candidates",
                    level=2,
                    title="Связанные кандидаты",
                    description=(
                        f"В {source_kind} {source.name} цифра {value} возможна только "
                        f"в клетках {source_text} внутри {target.name}; значит, в "
                        f"остальных клетках {target.name} цифру {value} можно исключить: "
                        f"{removed_text}."
                    ),
                    eliminations=eliminations,
                )
    return None


def _subset_name(size: int) -> str:
    return {2: "пара", 3: "тройка", 4: "четвёрка"}.get(size, f"набор из {size}")


def naked_subset(state: State) -> Step | None:
    geometry = state.geometry
    for house in geometry.houses:
        cells = [
            cell
            for cell in house.cells
            if not state.values[cell] and 2 <= _popcount(state.candidates[cell]) <= 4
        ]
        for subset_size in range(2, 5):
            for combo in combinations(cells, subset_size):
                union = 0
                for cell in combo:
                    union |= state.candidates[cell]
                if _popcount(union) != subset_size:
                    continue
                combo_set = set(combo)
                eliminations = [
                    CellValue(cell, value)
                    for cell in house.cells
                    if cell not in combo_set and not state.values[cell]
                    for value in _values(state.candidates[cell] & union, geometry.size)
                ]
                if not eliminations:
                    continue
                cells_text = ", ".join(geometry.coord(cell) for cell in combo)
                values_text = ", ".join(str(value) for value in _values(union, geometry.size))
                return Step(
                    kind="technique",
                    technique="naked_subset",
                    level=3,
                    title=f"Голая {_subset_name(subset_size)}",
                    description=(
                        f"В {house.name} клетки {cells_text} вместе содержат только "
                        f"цифры {values_text}. Эти цифры занимают указанные клетки, "
                        f"поэтому из остальных клеток {house.name} они исключены."
                    ),
                    eliminations=eliminations,
                )
    return None


def hidden_subset(state: State) -> Step | None:
    geometry = state.geometry
    for house in geometry.houses:
        positions: dict[int, set[int]] = {}
        for value in range(1, geometry.size + 1):
            if any(state.values[cell] == value for cell in house.cells):
                continue
            cells = {
                cell
                for cell in house.cells
                if not state.values[cell] and state.cell_has_candidate(cell, value)
            }
            if cells:
                positions[value] = cells
        values = sorted(positions)
        for subset_size in range(2, 5):
            if len(values) < subset_size:
                continue
            for combo in combinations(values, subset_size):
                union: set[int] = set()
                for value in combo:
                    union |= positions[value]
                if len(union) != subset_size:
                    continue
                eliminations: list[CellValue] = []
                for cell in union:
                    for value in _values(state.candidates[cell], geometry.size):
                        if value not in combo:
                            eliminations.append(CellValue(cell, value))
                if not eliminations:
                    continue
                values_text = ", ".join(str(value) for value in combo)
                cells_text = ", ".join(geometry.coord(cell) for cell in sorted(union))
                return Step(
                    kind="technique",
                    technique="hidden_subset",
                    level=3,
                    title=f"Скрытая {_subset_name(subset_size)}",
                    description=(
                        f"В {house.name} цифры {values_text} могут находиться только "
                        f"в клетках {cells_text}. Эти клетки заняты указанными цифрами, "
                        f"поэтому остальные кандидаты из них исключены."
                    ),
                    eliminations=eliminations,
                )
    return None


def _fish(state: State, size: int, name: str) -> Step | None:
    """N-fish: N base houses cover N opposite houses for a single digit."""

    geometry = state.geometry
    for digit in range(1, geometry.size + 1):
        for orientation in ("row", "column"):
            base_houses = geometry.rows if orientation == "row" else geometry.columns
            positions: dict[int, set[int]] = {}
            for house in base_houses:
                cells = {
                    (geometry.column_of(cell) if orientation == "row" else geometry.row_of(cell))
                    for cell in house.cells
                    if not state.values[cell] and state.cell_has_candidate(cell, digit)
                }
                if 1 < len(cells) <= size:
                    positions[house.index] = cells
            for combo in combinations(sorted(positions), size):
                union: set[int] = set()
                for index in combo:
                    union |= positions[index]
                if len(union) != size:
                    continue
                eliminations: list[CellValue] = []
                for target_house in base_houses:
                    if target_house.index in combo:
                        continue
                    for opposite_index in union:
                        cell = (
                            target_house.index * geometry.size + opposite_index
                            if orientation == "row"
                            else opposite_index * geometry.size + target_house.index
                        )
                        if not state.values[cell] and state.cell_has_candidate(cell, digit):
                            eliminations.append(CellValue(cell, digit))
                if not eliminations:
                    continue
                base_text = ", ".join(
                    (
                        geometry.rows[index].name
                        if orientation == "row"
                        else geometry.columns[index].name
                    )
                    for index in combo
                )
                opposite_text = ", ".join(str(index + 1) for index in sorted(union))
                opposite_kind = "столбцах" if orientation == "row" else "строках"
                base_kind = "строках" if orientation == "row" else "столбцах"
                return Step(
                    kind="technique",
                    technique="fish",
                    level=4,
                    title=name,
                    description=(
                        f"Для цифры {digit} кандидаты в {base_text} лежат только в "
                        f"{opposite_kind} {opposite_text}. Это образует {name}; "
                        f"в других {base_kind} эти кандидаты в {opposite_kind} исключены."
                    ),
                    eliminations=eliminations,
                )
    return None


def x_wing(state: State) -> Step | None:
    return _fish(state, 2, "X-Wing")


def swordfish(state: State) -> Step | None:
    return _fish(state, 3, "Swordfish")


def xy_wing(state: State) -> Step | None:
    geometry = state.geometry
    bivalue = [
        cell
        for cell, value in enumerate(state.values)
        if not value and _popcount(state.candidates[cell]) == 2
    ]
    for pivot in bivalue:
        pivot_mask = state.candidates[pivot]
        wings = [cell for cell in bivalue if cell != pivot and cell in geometry.peers[pivot]]
        for first, second in combinations(wings, 2):
            first_mask = state.candidates[first]
            second_mask = state.candidates[second]
            shared = first_mask & second_mask
            if _popcount(shared) != 1:
                continue
            common_value = _values(shared, geometry.size)[0]
            if pivot_mask & shared:
                continue
            first_other = first_mask & ~shared
            second_other = second_mask & ~shared
            if _popcount(first_other) != 1 or _popcount(second_other) != 1:
                continue
            if first_other == second_other:
                continue
            # The two wings must contribute the two different pivot values.
            if (first_other | second_other) != pivot_mask:
                continue
            targets = (geometry.peers[first] & geometry.peers[second]) - {
                pivot,
                first,
                second,
            }
            eliminations = [
                CellValue(cell, common_value)
                for cell in sorted(targets)
                if not state.values[cell] and state.cell_has_candidate(cell, common_value)
            ]
            if not eliminations:
                continue
            removed_text = ", ".join(
                f"{geometry.coord(item.cell)}≠{item.value}" for item in eliminations
            )
            return Step(
                kind="technique",
                technique="xy_wing",
                level=4,
                title="XY-Wing",
                description=(
                    f"Пивот {geometry.coord(pivot)} содержит пару "
                    f"{', '.join(str(value) for value in _values(pivot_mask, geometry.size))}; "
                    f"крылья {geometry.coord(first)} и {geometry.coord(second)} "
                    f"образуют цепочку. Цифра {common_value} не может находиться "
                    f"в клетках, видящих оба крыла: {removed_text}."
                ),
                eliminations=eliminations,
            )
    return None


TECHNIQUES: tuple[tuple[str, int, Technique], ...] = (
    ("naked_single", 1, naked_single),
    ("hidden_single", 1, hidden_single),
    ("locked_candidates", 2, locked_candidates),
    ("naked_subset", 3, naked_subset),
    ("hidden_subset", 3, hidden_subset),
    ("x_wing", 4, x_wing),
    ("swordfish", 4, swordfish),
    ("xy_wing", 4, xy_wing),
)


def find_technique(state: State, *, max_level: int | None = None) -> Step | None:
    """Return the first applicable technique, optionally limited by difficulty."""

    for _, level, technique in TECHNIQUES:
        if max_level is not None and level > max_level:
            break
        step = technique(state)
        if step is not None:
            return step
    return None


def technique_catalog() -> list[tuple[str, int, str]]:
    return [
        ("naked_single", 1, "одиночка в клетке"),
        ("hidden_single", 1, "скрытая одиночка"),
        ("locked_candidates", 2, "связанные кандидаты"),
        ("naked_subset", 3, "голые пары/тройки/четвёрки"),
        ("hidden_subset", 3, "скрытые пары/тройки/четвёрки"),
        ("x_wing", 4, "X-Wing"),
        ("swordfish", 4, "Swordfish"),
        ("xy_wing", 4, "XY-Wing"),
    ]


__all__ = [
    "TECHNIQUES",
    "find_technique",
    "hidden_single",
    "locked_candidates",
    "naked_single",
    "technique_catalog",
]
