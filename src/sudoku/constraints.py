"""Sudoku rules as composable constraints."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Sequence

from sudoku.geometry import Geometry, House, chess_offsets
from sudoku.state import State
from sudoku.steps import CellValue, Step


def values_in_mask(mask: int, size: int) -> list[int]:
    return [value for value in range(1, size + 1) if mask & (1 << value)]


def _mask_without(mask: int, removed: int) -> int:
    return mask & ~(1 << removed)


def _less_than(value: int) -> int:
    return (1 << value) - 1


def _greater_than(value: int, size: int) -> int:
    full = (1 << (size + 1)) - 1
    return full & ~((1 << (value + 1)) - 1)


def _sums_for_masks(masks: Sequence[int], size: int, limit: int) -> set[int]:
    sums = {0}
    for mask in masks:
        candidates = values_in_mask(mask, size)
        sums = {
            current + value for current in sums for value in candidates if current + value <= limit
        }
        if not sums:
            break
    return sums


def _compact_eliminations(items: Iterable[CellValue], geometry: Geometry) -> str:
    ordered = sorted(set(items))
    shown = ", ".join(f"{geometry.coord(item.cell)}≠{item.value}" for item in ordered[:12])
    if len(ordered) > 12:
        shown += f" … (всего {len(ordered)})"
    return shown


class Constraint(ABC):
    """A rule that can validate a solution and prune candidates."""

    kind: str
    name: str
    level: int = 0

    @abstractmethod
    def validate(self, values: Sequence[int], geometry: Geometry) -> list[str]:
        """Return human-readable violations for a complete assignment."""

    @abstractmethod
    def propagate(self, state: State) -> Step | None:
        """Return one step with eliminations/contradiction, or ``None``."""

    def step(
        self,
        *,
        title: str,
        description: str,
        eliminations: Iterable[CellValue] = (),
        contradiction: str | None = None,
    ) -> Step | None:
        items = sorted(set(eliminations))
        if not items and not contradiction:
            return None
        return Step(
            kind="constraint",
            technique=self.kind,
            level=self.level,
            title=title,
            description=description,
            eliminations=items,
            contradiction=contradiction,
        )


class AllDifferent(Constraint):
    kind = "all_different"
    level = 0

    def __init__(self, house: House) -> None:
        self.house = house
        self.name = f"все разные: {house.name}"

    def validate(self, values: Sequence[int], geometry: Geometry) -> list[str]:
        errors: list[str] = []
        seen: dict[int, int] = {}
        for cell in self.house.cells:
            value = values[cell]
            if not value:
                errors.append(f"{self.house.name}: клетка {geometry.coord(cell)} пуста")
                continue
            if value in seen:
                errors.append(
                    f"{self.house.name}: значение {value} повторяется в "
                    f"{geometry.coord(seen[value])} и {geometry.coord(cell)}"
                )
            else:
                seen[value] = cell
        return errors

    def propagate(self, state: State) -> Step | None:
        geometry = state.geometry
        placed: dict[int, list[int]] = {}
        for cell in self.house.cells:
            value = state.values[cell]
            if value:
                placed.setdefault(value, []).append(cell)

        for value, cells in placed.items():
            if len(cells) > 1:
                coords = ", ".join(geometry.coord(cell) for cell in cells)
                return self.step(
                    title="Противоречие в правиле «все разные»",
                    description=(
                        f"В {self.house.name} цифра {value} стоит несколько раз: {coords}."
                    ),
                    contradiction=f"duplicate {value} in {self.house.name}",
                )

        eliminations: list[CellValue] = []
        for value in placed:
            for cell in self.house.cells:
                if not state.values[cell] and state.cell_has_candidate(cell, value):
                    eliminations.append(CellValue(cell, value))

        for value in range(1, geometry.size + 1):
            if value in placed:
                continue
            possible = [cell for cell in self.house.cells if state.cell_has_candidate(cell, value)]
            if not possible:
                return self.step(
                    title="Нет места для цифры",
                    description=(f"В {self.house.name} цифре {value} больше некуда встать."),
                    contradiction=f"{value} has no place in {self.house.name}",
                )

        if not eliminations:
            return None
        values = ", ".join(str(value) for value in sorted(placed))
        return self.step(
            title="Исключение по правилу «все разные»",
            description=(
                f"В {self.house.name} уже стоят цифры {values}; "
                f"эти значения исключены из остальных клеток: "
                f"{_compact_eliminations(eliminations, geometry)}."
            ),
            eliminations=eliminations,
        )


class PairwiseRule(Constraint):
    """Cells related like chess pieces must not contain equal symbols."""

    level = 0

    def __init__(self, rule: str, geometry: Geometry) -> None:
        self.rule = rule
        self.kind = rule
        self.name = f"правило {rule}"
        offsets = chess_offsets(rule)
        pairs: set[tuple[int, int]] = set()
        for cell in range(geometry.cell_count):
            row = geometry.row_of(cell)
            column = geometry.column_of(cell)
            for dr, dc in offsets:
                target_row = row + dr
                target_column = column + dc
                if 0 <= target_row < geometry.size and 0 <= target_column < geometry.size:
                    other = geometry.cell(target_row, target_column)
                    pairs.add((min(cell, other), max(cell, other)))
        self.pairs = tuple(sorted(pairs))

    def validate(self, values: Sequence[int], geometry: Geometry) -> list[str]:
        errors: list[str] = []
        for first, second in self.pairs:
            value = values[first]
            if value and value == values[second]:
                errors.append(
                    f"{self.name}: {geometry.coord(first)} и "
                    f"{geometry.coord(second)} обе содержат {value}"
                )
        return errors

    def propagate(self, state: State) -> Step | None:
        geometry = state.geometry
        eliminations: list[CellValue] = []
        for first, second in self.pairs:
            first_value = state.values[first]
            second_value = state.values[second]
            if first_value and second_value and first_value == second_value:
                return self.step(
                    title=f"Противоречие: {self.name}",
                    description=(
                        f"{geometry.coord(first)} и {geometry.coord(second)} "
                        f"связаны правилом «{self.rule}», но обе содержат {first_value}."
                    ),
                    contradiction=f"duplicate {first_value} under {self.rule}",
                )
            if (
                first_value
                and not state.values[second]
                and state.cell_has_candidate(second, first_value)
            ):
                eliminations.append(CellValue(second, first_value))
            if (
                second_value
                and not state.values[first]
                and state.cell_has_candidate(first, second_value)
            ):
                eliminations.append(CellValue(first, second_value))
        if not eliminations:
            return None
        return self.step(
            title=f"Исключение по правилу «{self.rule}»",
            description=(
                f"Связанные ходом «{self.rule.replace('anti-', '')}» клетки не могут "
                f"содержать одинаковые цифры. Убраны кандидаты: "
                f"{_compact_eliminations(eliminations, geometry)}."
            ),
            eliminations=eliminations,
        )


class Diagonal(Constraint):
    """All-different constraint for one main diagonal."""

    kind = "diagonal"
    level = 0

    def __init__(self, cells: Sequence[int], name: str) -> None:
        self.cells = tuple(cells)
        self.name = name

    def validate(self, values: Sequence[int], geometry: Geometry) -> list[str]:
        seen: dict[int, int] = {}
        errors: list[str] = []
        for cell in self.cells:
            value = values[cell]
            if not value:
                errors.append(f"{self.name}: клетка {geometry.coord(cell)} пуста")
            elif value in seen:
                errors.append(
                    f"{self.name}: значение {value} повторяется в "
                    f"{geometry.coord(seen[value])} и {geometry.coord(cell)}"
                )
            else:
                seen[value] = cell
        return errors

    def propagate(self, state: State) -> Step | None:
        # Diagonals are normally represented as houses in Geometry.
        # This class is kept for programmatic custom diagonal constraints.
        house = House("diagonal", 0, self.name, self.cells)
        return AllDifferent(house).propagate(state)


class Thermo(Constraint):
    kind = "thermo"
    level = 1

    def __init__(self, cells: Sequence[int], name: str | None = None) -> None:
        if len(cells) < 2:
            raise ValueError("a thermometer needs at least two cells")
        self.cells = tuple(cells)
        self.name = name or "термометр"

    def validate(self, values: Sequence[int], geometry: Geometry) -> list[str]:
        errors: list[str] = []
        for first, second in zip(self.cells, self.cells[1:], strict=False):
            left = values[first]
            right = values[second]
            if not left or not right:
                errors.append(
                    f"{self.name}: не заполнены {geometry.coord(first)} "
                    f"и/или {geometry.coord(second)}"
                )
            elif left >= right:
                errors.append(
                    f"{self.name}: {geometry.coord(first)}={left} должно быть "
                    f"меньше {geometry.coord(second)}={right}"
                )
        return errors

    def propagate(self, state: State) -> Step | None:
        geometry = state.geometry
        size = geometry.size
        masks = [state.candidates[cell] for cell in self.cells]
        if any(mask == 0 for mask in masks):
            return self.step(
                title="Термометр: пустая область",
                description=f"{self.name}: у одной из клеток не осталось кандидатов.",
                contradiction="thermo cell has no candidates",
            )

        prefix: list[int] = [0] * len(masks)
        prefix[0] = masks[0]
        for index in range(1, len(masks)):
            reachable = 0
            for value in values_in_mask(masks[index], size):
                if prefix[index - 1] & _less_than(value):
                    reachable |= 1 << value
            if not reachable:
                return self.step(
                    title="Термометр не помещается",
                    description=(
                        f"{self.name}: нельзя продолжить строго возрастающую "
                        f"последовательность до {geometry.coord(self.cells[index])}."
                    ),
                    contradiction="thermo prefix is impossible",
                )
            prefix[index] = reachable

        suffix: list[int] = [0] * len(masks)
        suffix[-1] = masks[-1]
        for index in range(len(masks) - 2, -1, -1):
            reachable = 0
            for value in values_in_mask(masks[index], size):
                if suffix[index + 1] & _greater_than(value, size):
                    reachable |= 1 << value
            if not reachable:
                return self.step(
                    title="Термометр не помещается",
                    description=(
                        f"{self.name}: нельзя подобрать строго возрастающее "
                        f"продолжение после {geometry.coord(self.cells[index])}."
                    ),
                    contradiction="thermo suffix is impossible",
                )
            suffix[index] = reachable

        eliminations: list[CellValue] = []
        for index, cell in enumerate(self.cells):
            feasible = prefix[index] & suffix[index]
            if not feasible:
                return self.step(
                    title="Термометр не помещается",
                    description=(
                        f"{self.name}: нет значения в {geometry.coord(cell)}, "
                        f"допускающего возрастание по всей линии."
                    ),
                    contradiction="thermo has no feasible value",
                )
            impossible = masks[index] & ~feasible
            for value in values_in_mask(impossible, size):
                eliminations.append(CellValue(cell, value))

        if not eliminations:
            return None
        path = " → ".join(geometry.coord(cell) for cell in self.cells)
        return self.step(
            title="Термометр ограничивает кандидатов",
            description=(
                f"{self.name} ({path}) требует строгого возрастания. "
                f"Исключены значения, для которых нет возрастающей "
                f"последовательности: {_compact_eliminations(eliminations, geometry)}."
            ),
            eliminations=eliminations,
        )


class Arrow(Constraint):
    kind = "arrow"
    level = 1

    def __init__(
        self,
        circle: int,
        path: Sequence[int],
        name: str | None = None,
    ) -> None:
        if not path:
            raise ValueError("an arrow needs at least one path cell")
        if circle in path:
            raise ValueError("the arrow circle cannot be part of its path")
        self.circle = circle
        self.path = tuple(path)
        self.name = name or "стрелка"

    def validate(self, values: Sequence[int], geometry: Geometry) -> list[str]:
        circle_value = values[self.circle]
        path_values = [values[cell] for cell in self.path]
        if not circle_value or any(not value for value in path_values):
            return [f"{self.name}: стрелка заполнена не полностью"]
        total = sum(path_values)
        if circle_value != total:
            return [
                f"{self.name}: в кружке {geometry.coord(self.circle)}={circle_value}, "
                f"а сумма пути равна {total}"
            ]
        return []

    def propagate(self, state: State) -> Step | None:
        geometry = state.geometry
        size = geometry.size
        limit = size * len(self.path)
        circle_mask = state.candidates[self.circle]
        path_masks = [state.candidates[cell] for cell in self.path]
        if circle_mask == 0 or any(mask == 0 for mask in path_masks):
            return self.step(
                title="Стрелка: пустая область",
                description=f"{self.name}: у одной из клеток нет кандидатов.",
                contradiction="arrow cell has no candidates",
            )

        prefix: list[set[int]] = [{0}]
        for mask in path_masks:
            values = values_in_mask(mask, size)
            prefix.append(
                {
                    current + value
                    for current in prefix[-1]
                    for value in values
                    if current + value <= limit
                }
            )
        suffix: list[set[int]] = [{0} for _ in range(len(path_masks) + 1)]
        suffix[-1] = {0}
        for index in range(len(path_masks) - 1, -1, -1):
            values = values_in_mask(path_masks[index], size)
            suffix[index] = {
                current + value
                for current in suffix[index + 1]
                for value in values
                if current + value <= limit
            }

        circle_values = set(values_in_mask(circle_mask, size))
        possible_totals = prefix[-1] & circle_values
        if not possible_totals:
            return self.step(
                title="Стрелка не сходится",
                description=(f"{self.name}: сумма пути не может равняться значению в кружке."),
                contradiction="arrow has no feasible sum",
            )

        eliminations: list[CellValue] = []
        for index, cell in enumerate(self.path):
            for value in values_in_mask(path_masks[index], size):
                possible = False
                for left in prefix[index]:
                    if possible:
                        break
                    for right in suffix[index + 1]:
                        if left + value + right in circle_values:
                            possible = True
                            break
                if not possible:
                    eliminations.append(CellValue(cell, value))

        for value in circle_values:
            if value not in prefix[-1]:
                eliminations.append(CellValue(self.circle, value))

        if not eliminations:
            return None
        path = " → ".join(geometry.coord(cell) for cell in self.path)
        return self.step(
            title="Стрелка ограничивает кандидатов",
            description=(
                f"{self.name}: значение в {geometry.coord(self.circle)} равно "
                f"сумме пути {path}. Исключены несовместимые кандидаты: "
                f"{_compact_eliminations(eliminations, geometry)}."
            ),
            eliminations=eliminations,
        )


class KillerCage(Constraint):
    kind = "killer"
    level = 1

    def __init__(
        self,
        cells: Sequence[int],
        total: int,
        name: str | None = None,
        distinct: bool = True,
    ) -> None:
        if not cells:
            raise ValueError("a killer cage needs at least one cell")
        if total < 1:
            raise ValueError("a killer cage sum must be positive")
        self.cells = tuple(cells)
        self.total = total
        self.name = name or "клетка-убийца"
        self.distinct = distinct

    def validate(self, values: Sequence[int], geometry: Geometry) -> list[str]:
        selected = [values[cell] for cell in self.cells]
        if any(not value for value in selected):
            return [f"{self.name}: клетка заполнена не полностью"]
        errors: list[str] = []
        if sum(selected) != self.total:
            errors.append(f"{self.name}: сумма {sum(selected)} не равна заявленной {self.total}")
        if self.distinct and len(set(selected)) != len(selected):
            errors.append(f"{self.name}: цифры в клетке-убийце должны различаться")
        return errors

    def propagate(self, state: State) -> Step | None:
        geometry = state.geometry
        size = geometry.size
        masks = [state.candidates[cell] for cell in self.cells]
        if any(mask == 0 for mask in masks):
            return self.step(
                title="Клетка-убийца: пустая область",
                description=f"{self.name}: у одной из клеток нет кандидатов.",
                contradiction="killer cage cell has no candidates",
            )

        eliminations: list[CellValue] = []
        if self.distinct:
            placed: list[tuple[int, int]] = []
            for cell in self.cells:
                if state.values[cell]:
                    placed.append((cell, state.values[cell]))
            for cell, value in placed:
                for other in self.cells:
                    if other == cell or state.values[other]:
                        continue
                    if state.cell_has_candidate(other, value):
                        eliminations.append(CellValue(other, value))

        # Sum reasoning deliberately ignores distinctness between unplaced cells:
        # this under-approximates pruning but is always sound.
        limit = self.total
        prefix = [{0}]
        for mask in masks:
            values = values_in_mask(mask, size)
            prefix.append(
                {
                    current + value
                    for current in prefix[-1]
                    for value in values
                    if current + value <= limit
                }
            )
        suffix = [{0} for _ in range(len(masks) + 1)]
        for index in range(len(masks) - 1, -1, -1):
            values = values_in_mask(masks[index], size)
            suffix[index] = {
                current + value
                for current in suffix[index + 1]
                for value in values
                if current + value <= limit
            }

        if self.total not in prefix[-1]:
            return self.step(
                title="Клетка-убийца не сходится",
                description=f"{self.name}: сумма кандидатов не может быть равна {self.total}.",
                contradiction="killer cage has no feasible sum",
            )

        for index, cell in enumerate(self.cells):
            for value in values_in_mask(masks[index], size):
                remainder = self.total - value
                possible = any(
                    left + right == remainder
                    for left in prefix[index]
                    for right in suffix[index + 1]
                )
                if not possible:
                    eliminations.append(CellValue(cell, value))

        if not eliminations:
            return None
        cell_list = ", ".join(geometry.coord(cell) for cell in self.cells)
        return self.step(
            title="Клетка-убийца ограничивает кандидатов",
            description=(
                f"{self.name} ({cell_list}) должна дать сумму {self.total}. "
                f"Исключены несовместимые значения: "
                f"{_compact_eliminations(eliminations, geometry)}."
            ),
            eliminations=eliminations,
        )


def build_constraints(geometry: Geometry) -> list[Constraint]:
    """Classic all-different constraints for every house of the geometry."""

    return [AllDifferent(house) for house in geometry.houses]


def parse_cells(geometry: Geometry, raw_cells: Sequence[str | int]) -> tuple[int, ...]:
    cells: list[int] = []
    for raw in raw_cells:
        if isinstance(raw, int):
            cells.append(raw)
        else:
            cells.append(geometry.cell_from_coord(raw))
    geometry.validate_cells(cells)
    return tuple(cells)


def constraint_catalog() -> list[str]:
    return [
        "all_different (встроено для строк, столбцов, блоков и диагоналей)",
        "thermo",
        "arrow",
        "killer",
        "anti-king",
        "anti-knight",
        "diagonal",
    ]


__all__ = [
    "AllDifferent",
    "Arrow",
    "Constraint",
    "Diagonal",
    "KillerCage",
    "PairwiseRule",
    "Thermo",
    "build_constraints",
    "constraint_catalog",
    "parse_cells",
    "values_in_mask",
]
