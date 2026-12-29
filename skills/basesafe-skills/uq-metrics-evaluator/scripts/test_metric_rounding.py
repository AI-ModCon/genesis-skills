"""Regression tests for metric rounding in the uq-metrics-evaluator CLIs.

Run from this directory:

uv run --with pandas --with numpy --with pydantic --with uncertainty-toolbox \\
    --with matplotlib --with seaborn --with scikit-learn \\
    python -m unittest test_metric_rounding.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd


SCRIPTS = Path(__file__).resolve().parent


def run_tool(script: str, frame: pd.DataFrame, *args: str) -> dict:
    """Run one evaluator CLI on a frame and return its JSON output."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        frame.to_csv(Path(tmp_dir) / "data.csv", index=False)
        completed = subprocess.run(
            [sys.executable, str(SCRIPTS / script), "data.csv", "data.csv", *args],
            cwd=tmp_dir,
            capture_output=True,
            text=True,
            check=False,
        )
    return json.loads(completed.stdout)


class MetricRoundingTests(unittest.TestCase):
    def test_regression_row_count_is_exact(self) -> None:
        rows = 12345
        truth = [float(i % 7) for i in range(rows)]
        # Errors alternate between 0.1 and 0.123456, so MAE needs rounding.
        prediction = [v + (0.1 if i % 2 else 0.123456) for i, v in enumerate(truth)]
        frame = pd.DataFrame({"ground_truth": truth, "prediction": prediction})

        result = run_tool("evaluate_metrics_tool.py", frame, "--run", "accuracy")

        accuracy = result["metrics"]["accuracy"]
        self.assertEqual(accuracy["row_count"], rows)
        self.assertEqual(accuracy["mae"], 0.1117)

    def test_constant_predictions_still_report_metrics(self) -> None:
        # Correlation is undefined (NaN) when every prediction is the same.
        frame = pd.DataFrame(
            {"ground_truth": [1.0, 2.0, 3.0, 4.0], "prediction": [2.5] * 4}
        )

        result = run_tool("evaluate_metrics_tool.py", frame, "--run", "accuracy")

        self.assertEqual(result["status"], "ok")
        accuracy = result["metrics"]["accuracy"]
        self.assertIsNone(accuracy["corr"])
        self.assertEqual(accuracy["mae"], 1.0)
        self.assertEqual(accuracy["row_count"], 4)

    def test_classification_with_undefined_roc_auc(self) -> None:
        # ROC-AUC is undefined when the truth column holds a single class.
        frame = pd.DataFrame(
            {"label": [1, 1, 1, 1], "pred": [1, 1, 0, 1], "prob": [0.9, 0.8, 0.4, 0.7]}
        )

        result = run_tool(
            "evaluate_classification_tool.py",
            frame,
            "--pred-col", "pred",
            "--truth-col", "label",
            "--prob-col", "prob",
        )

        self.assertNotEqual(result.get("status"), "error", result.get("error"))
        self.assertIsNone(result["metrics"]["roc_auc"])
        self.assertEqual(result["metrics"]["accuracy"], 0.75)


if __name__ == "__main__":
    unittest.main()
