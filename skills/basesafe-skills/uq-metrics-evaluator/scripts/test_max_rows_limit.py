"""Production-path tests for the evaluation row limit."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from models import MAX_ROWS


SCRIPT_DIR = Path(__file__).resolve().parent
CLASSIFICATION = SCRIPT_DIR / "evaluate_classification_tool.py"
REGRESSION = SCRIPT_DIR / "evaluate_metrics_tool.py"


def write_classification_csv(path: Path, n_rows: int, column: str) -> None:
    pd.DataFrame(
        {
            "id": range(n_rows),
            column: [i % 2 for i in range(n_rows)],
        }
    ).to_csv(path, index=False)


def write_regression_csv(path: Path, n_rows: int, column: str) -> None:
    pd.DataFrame(
        {
            "id": range(n_rows),
            column: [float(i + 1) for i in range(n_rows)],
        }
    ).to_csv(path, index=False)


def run_tool(script: Path, args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
    )


class MaxRowsLimitTests(unittest.TestCase):
    def test_classification_cli_rejects_unequal_files_above_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_classification_csv(root / "pred.csv", MAX_ROWS + 1, "prediction")
            write_classification_csv(root / "truth.csv", MAX_ROWS + 2, "label")
            result = run_tool(
                CLASSIFICATION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm.csv"),
                ],
                root,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertIn("exceeds the evaluation limit", payload["error"])
            self.assertIn("pred.csv", payload["error"])
            self.assertIn("500000", payload["error"])
            self.assertIn("will not score a truncated prefix", payload["error"])
            self.assertFalse((root / "cm.csv").exists())

    def test_classification_cli_rejects_truth_file_one_row_over_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_classification_csv(root / "pred.csv", MAX_ROWS, "prediction")
            write_classification_csv(root / "truth.csv", MAX_ROWS + 1, "label")
            result = run_tool(
                CLASSIFICATION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm.csv"),
                ],
                root,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertIn("exceeds the evaluation limit", payload["error"])
            self.assertIn("truth.csv", payload["error"])

    def test_classification_cli_rejects_prediction_file_one_row_over_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_classification_csv(root / "pred.csv", MAX_ROWS + 1, "prediction")
            write_classification_csv(root / "truth.csv", MAX_ROWS, "label")
            result = run_tool(
                CLASSIFICATION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm.csv"),
                ],
                root,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertIn("pred.csv", payload["error"])
            self.assertIn("exceeds the evaluation limit", payload["error"])

    def test_regression_cli_rejects_unequal_files_above_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_regression_csv(root / "pred.csv", MAX_ROWS + 1, "prediction")
            write_regression_csv(root / "truth.csv", MAX_ROWS + 2, "ground_truth")
            result = run_tool(
                REGRESSION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "ground_truth",
                    "--run",
                    "accuracy",
                    "--allowed-root",
                    str(root),
                    "--accuracy-output-path",
                    str(root / "resid.csv"),
                ],
                root,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertIn("exceeds the evaluation limit", payload["error"])

    def test_classification_cli_accepts_exactly_max_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_classification_csv(root / "pred.csv", MAX_ROWS, "prediction")
            write_classification_csv(root / "truth.csv", MAX_ROWS, "label")
            result = run_tool(
                CLASSIFICATION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm.csv"),
                ],
                root,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            metrics = json.loads(result.stdout)["metrics"]
            self.assertEqual(metrics["row_count"], MAX_ROWS)
            self.assertEqual(metrics["accuracy"], 1.0)

    def test_regression_cli_accepts_exactly_max_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_regression_csv(root / "pred.csv", MAX_ROWS, "prediction")
            write_regression_csv(root / "truth.csv", MAX_ROWS, "ground_truth")
            result = run_tool(
                REGRESSION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "ground_truth",
                    "--run",
                    "accuracy",
                    "--allowed-root",
                    str(root),
                    "--accuracy-output-path",
                    str(root / "resid.csv"),
                ],
                root,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            metrics = json.loads(result.stdout)["metrics"]["accuracy"]
            self.assertEqual(metrics["row_count"], MAX_ROWS)
            self.assertEqual(metrics["mae"], 0.0)


if __name__ == "__main__":
    unittest.main()
