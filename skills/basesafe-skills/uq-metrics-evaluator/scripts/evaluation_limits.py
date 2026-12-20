"""Enforce the evaluation row limit without scoring a silent prefix."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from models import MAX_ROWS


def read_evaluation_csv(path: Path, max_rows: int = MAX_ROWS) -> pd.DataFrame:
    """Read an evaluation CSV, rejecting files longer than the resource limit.

    ``nrows=max_rows`` hides any extra rows, so two files of unequal original
    length can appear equal after loading. Reading one extra row detects that
    overflow and keeps the intended memory bound.
    """
    frame = pd.read_csv(path, nrows=max_rows + 1)
    if len(frame) > max_rows:
        raise ValueError(
            f"CSV '{path.name}' exceeds the evaluation limit of {max_rows} rows. "
            "Reduce the file to at most that many rows, or evaluate a subset. "
            "The evaluator will not score a truncated prefix."
        )
    return frame
