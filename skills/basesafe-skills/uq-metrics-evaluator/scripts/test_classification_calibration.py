"""Regression tests for equal-width ECE, MCE, and the reliability curve."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from evaluate_classification_tool import _compute_ece_mce, _reliability_curve


class ClassificationCalibrationTests(unittest.TestCase):
    def test_probability_one_is_counted(self):
        y_true = np.array([0.0, 1.0])
        y_prob = np.array([1.0, 1.0])
        ece, mce = _compute_ece_mce(y_true, y_prob)
        self.assertAlmostEqual(ece, 0.5)
        self.assertAlmostEqual(mce, 0.5)
        mean_probs, frac_pos = _reliability_curve(y_true, y_prob)
        self.assertEqual(mean_probs, [1.0])
        self.assertEqual(frac_pos, [0.5])

    def test_probability_zero_stays_in_the_first_bin(self):
        y_true = np.array([0.0])
        y_prob = np.array([0.0])
        ece, mce = _compute_ece_mce(y_true, y_prob)
        self.assertAlmostEqual(ece, 0.0)
        self.assertAlmostEqual(mce, 0.0)
        mean_probs, frac_pos = _reliability_curve(y_true, y_prob)
        self.assertEqual(mean_probs, [0.0])
        self.assertEqual(frac_pos, [0.0])

    def test_interior_edge_belongs_to_the_next_bin(self):
        y_true = np.array([0.0, 1.0])
        y_prob = np.array([0.05, 0.10])
        ece, mce = _compute_ece_mce(y_true, y_prob)
        self.assertAlmostEqual(ece, 0.475)
        self.assertAlmostEqual(mce, 0.9)
        mean_probs, frac_pos = _reliability_curve(y_true, y_prob)
        self.assertEqual(mean_probs, [0.05, 0.10])
        self.assertEqual(frac_pos, [0.0, 1.0])

    def test_last_bin_includes_values_below_and_equal_to_one(self):
        y_true = np.array([1.0, 0.0])
        y_prob = np.array([0.95, 1.0])
        ece, mce = _compute_ece_mce(y_true, y_prob)
        self.assertAlmostEqual(ece, 0.475)
        self.assertAlmostEqual(mce, 0.475)
        mean_probs, frac_pos = _reliability_curve(y_true, y_prob)
        self.assertEqual(len(mean_probs), 1)
        self.assertAlmostEqual(mean_probs[0], 0.975)
        self.assertAlmostEqual(frac_pos[0], 0.5)

    def test_last_bin_includes_the_lower_boundary(self):
        y_true = np.array([1.0])
        y_prob = np.array([0.9])
        ece, mce = _compute_ece_mce(y_true, y_prob)
        self.assertAlmostEqual(ece, 0.1)
        self.assertAlmostEqual(mce, 0.1)

    def test_cli_reports_the_probability_one_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            predictions = root / "predictions.csv"
            truth = root / "truth.csv"
            predictions.write_text("prediction,prob\n1,1.0\n1,1.0\n", encoding="utf-8")
            truth.write_text("label,row\n0,1\n1,2\n", encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_DIR / "evaluate_classification_tool.py"),
                    str(predictions),
                    str(truth),
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--prob-col",
                    "prob",
                    "--allowed-root",
                    str(root),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            payload = json.loads(completed.stdout)
            calibration = payload["calibration"]
            self.assertAlmostEqual(calibration["expected_calibration_error"], 0.5)
            self.assertAlmostEqual(calibration["max_calibration_error"], 0.5)
            self.assertTrue((root / "predictions_confusion_matrix_reliability.png").exists())


if __name__ == "__main__":
    unittest.main()
