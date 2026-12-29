"""Regression test for the calibration artifact description.

Run from this directory:

uv run --with pandas --with numpy --with pydantic --with uncertainty-toolbox \\
    --with matplotlib --with seaborn \\
    python -m unittest test_calibration_error_direction.py
"""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from evaluate_metrics_tool import evaluate_metrics_tool


def evaluate(predicted_std: float) -> tuple[float, str]:
    """Return the mean calibration_error and the artifact description.

    The true errors have a standard deviation of 1.0.
    """
    errors = np.random.default_rng(0).normal(size=500)
    with tempfile.TemporaryDirectory() as tmp_dir:
        path = Path(tmp_dir) / "data.csv"
        pd.DataFrame(
            {"ground_truth": errors, "prediction": 0.0, "std": predicted_std}
        ).to_csv(path, index=False)
        result = evaluate_metrics_tool(
            str(path),
            str(path),
            uncertainty_col="std",
            run="calibration",
            allowed_root=tmp_dir,
        )
        artifact = result.artifacts.calibration
        assert artifact is not None
        calibration = pd.read_csv(artifact.path)
        return float(calibration["calibration_error"].mean()), artifact.description


class CalibrationErrorDirectionTests(unittest.TestCase):
    def test_description_matches_the_sign_of_the_data(self) -> None:
        for predicted_std, expected_label in (
            (0.2, "overconfident"),
            (5.0, "underconfident"),
        ):
            with self.subTest(predicted_std=predicted_std):
                error, description = evaluate(predicted_std)
                sign = "positive" if error > 0 else "negative"
                match = re.search(rf"{sign} means (\w+)", description)
                assert match is not None
                self.assertEqual(match.group(1), expected_label)


if __name__ == "__main__":
    unittest.main()
