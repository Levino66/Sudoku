"""Explainable Sudoku solver and variant framework."""

from sudoku.formats import PuzzleData, load_puzzle, parse_json, parse_text
from sudoku.geometry import Geometry, House
from sudoku.solver import Solver, SolveResult, solve
from sudoku.variants import build_puzzle
from sudoku.verify import verify_solution, verify_trace

__all__ = [
    "Geometry",
    "House",
    "PuzzleData",
    "SolveResult",
    "Solver",
    "build_puzzle",
    "load_puzzle",
    "parse_json",
    "parse_text",
    "solve",
    "verify_solution",
    "verify_trace",
]

__version__ = "0.1.0"
