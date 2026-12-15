"""Human-readable rendering of solutions and explanation logs."""

from __future__ import annotations

from sudoku.formats import pretty_grid
from sudoku.geometry import Geometry
from sudoku.solver import SolveResult
from sudoku.steps import Step


def format_step(index: int, step: Step, geometry: Geometry) -> str:
    kind = {
        "technique": "приём",
        "constraint": "правило",
        "guess": "поиск",
        "contradiction": "противоречие",
    }.get(step.kind, step.kind)
    lines = [f"{index:3d}. [{kind}, уровень {step.level}] {step.title}"]
    lines.append(f"     {step.description}")
    if step.placements:
        cells = ", ".join(f"{geometry.coord(item.cell)}={item.value}" for item in step.placements)
        lines.append(f"     Поставлено: {cells}")
    if step.eliminations:
        shown = ", ".join(
            f"{geometry.coord(item.cell)}≠{item.value}" for item in step.eliminations[:16]
        )
        if len(step.eliminations) > 16:
            shown += f" … (всего {len(step.eliminations)})"
        lines.append(f"     Исключено: {shown}")
    if step.contradiction:
        lines.append(f"     Противоречие: {step.contradiction}")
    return "\n".join(lines)


def render_text(result: SolveResult, *, show_steps: bool = True) -> str:
    geometry = result.model.geometry
    lines: list[str] = []
    lines.append("Исходная сетка:")
    lines.append(pretty_grid(result.model.givens, geometry.size))
    lines.append("")
    if result.solved:
        lines.append("Решение:")
        lines.append(pretty_grid(result.solution, geometry.size))
    else:
        lines.append("Текущее состояние (решение не найдено):")
        lines.append(pretty_grid(result.state.values, geometry.size))
    lines.append("")
    if show_steps and result.steps:
        lines.append("Ход решения:")
        for index, step in enumerate(result.steps, start=1):
            lines.append(format_step(index, step, geometry))
        lines.append("")
    lines.append(f"Статус: {result.status}")
    lines.append(f"Сообщение: {result.message}")
    lines.append(
        f"Шагов: {len(result.steps)}; предположений: {result.guesses}; "
        f"максимальный уровень: {result.max_level}; "
        f"время: {result.elapsed:.3f} с."
    )
    if result.technique_counts:
        summary = ", ".join(
            f"{technique}: {count}" for technique, count in result.technique_counts.items()
        )
        lines.append(f"Использовано: {summary}.")
    return "\n".join(lines)
