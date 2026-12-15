# Legacy code

`main.py`, `excel.py` and `requirements.txt` are the original educational
implementation kept for history. They use global mutable state, are hard-wired to
9x9 boards and are not used by the `sudoku` package or its CLI.

The maintained implementation lives in `src/sudoku/`. The original `grid.xlsx`
remains in the repository root and can be passed to the new CLI:

```bash
python -m sudoku solve grid.xlsx --output solved.xlsx
```
