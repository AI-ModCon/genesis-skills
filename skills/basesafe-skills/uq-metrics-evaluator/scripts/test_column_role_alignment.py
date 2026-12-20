"""Production-path tests for colliding prediction, truth, and uncertainty names."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd


SCRIPT_DIR = Path(__file__).resolve().parent
CLASSIFICATION = SCRIPT_DIR / "evaluate_classification_tool.py"
REGRESSION = SCRIPT_DIR / "evaluate_metrics_tool.py"


def run_tool(script: Path, args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
    )


def accuracy_descriptions_name_prediction_file(
    test: unittest.TestCase, payload: dict, filename: str
) -> None:
    artifacts = payload["artifacts"]
    test.assertIn(f"'{filename}'", artifacts["accuracy"]["description"])
    test.assertIn(f"'{filename}'", artifacts["accuracy_plot"]["description"])


def calibration_descriptions_name_prediction_file(
    test: unittest.TestCase, payload: dict, filename: str
) -> None:
    artifacts = payload["artifacts"]
    test.assertIn(f"'{filename}'", artifacts["calibration"]["description"])
    test.assertIn(f"'{filename}'", artifacts["calibration_plot"]["description"])


class ColumnRoleAlignmentTests(unittest.TestCase):
    def test_classification_cli_colliding_label_columns_match_renamed_predictions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame({"id": [0, 1], "label": [1, 0]}).to_csv(
                root / "pred.csv", index=False
            )
            pd.DataFrame({"id": [0, 1], "label": [0, 1]}).to_csv(
                root / "truth.csv", index=False
            )
            pd.DataFrame({"id": [0, 1], "prediction": [1, 0]}).to_csv(
                root / "pred_renamed.csv", index=False
            )

            colliding = run_tool(
                CLASSIFICATION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "label",
                    "--truth-col",
                    "label",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm_collide.csv"),
                ],
                root,
            )
            renamed = run_tool(
                CLASSIFICATION,
                [
                    "pred_renamed.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm_renamed.csv"),
                ],
                root,
            )

            self.assertEqual(colliding.returncode, 0, colliding.stdout + colliding.stderr)
            self.assertEqual(renamed.returncode, 0, renamed.stdout + renamed.stderr)
            colliding_metrics = json.loads(colliding.stdout)["metrics"]
            renamed_metrics = json.loads(renamed.stdout)["metrics"]
            self.assertEqual(colliding_metrics["accuracy"], 0.0)
            self.assertEqual(colliding_metrics["f1_macro"], 0.0)
            self.assertEqual(colliding_metrics["accuracy"], renamed_metrics["accuracy"])
            self.assertEqual(colliding_metrics["f1_macro"], renamed_metrics["f1_macro"])
            collide_cm = (root / "cm_collide.csv").read_text()
            renamed_cm = (root / "cm_renamed.csv").read_text()
            self.assertEqual(collide_cm, renamed_cm)
            self.assertIn("0,0,1", collide_cm.replace(" ", ""))

    def test_classification_cli_distinct_names_keep_perfect_accuracy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame({"id": [0, 1], "prediction": [0, 1], "label": [0, 1]}).to_csv(
                root / "both.csv", index=False
            )
            result = run_tool(
                CLASSIFICATION,
                [
                    "both.csv",
                    "both.csv",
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
            self.assertEqual(metrics["accuracy"], 1.0)
            self.assertEqual(metrics["f1_macro"], 1.0)

    def test_classification_cli_probability_column_named_label(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame(
                {"id": [0, 1], "prediction": [1, 0], "label": [0.9, 0.1]}
            ).to_csv(root / "pred.csv", index=False)
            pd.DataFrame({"id": [0, 1], "label": [0, 1]}).to_csv(
                root / "truth.csv", index=False
            )
            pd.DataFrame(
                {"id": [0, 1], "prediction": [1, 0], "prob": [0.9, 0.1]}
            ).to_csv(root / "pred_prob.csv", index=False)

            colliding = run_tool(
                CLASSIFICATION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--prob-col",
                    "label",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm_collide.csv"),
                ],
                root,
            )
            control = run_tool(
                CLASSIFICATION,
                [
                    "pred_prob.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--prob-col",
                    "prob",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm_control.csv"),
                ],
                root,
            )
            self.assertEqual(colliding.returncode, 0, colliding.stdout + colliding.stderr)
            self.assertEqual(control.returncode, 0, control.stdout + control.stderr)
            colliding_payload = json.loads(colliding.stdout)
            control_payload = json.loads(control.stdout)
            self.assertEqual(colliding_payload["metrics"]["accuracy"], 0.0)
            self.assertEqual(
                colliding_payload["calibration"]["brier_score"],
                control_payload["calibration"]["brier_score"],
            )

    def test_regression_cli_colliding_label_columns_match_renamed_predictions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame({"id": [0, 1], "label": [1.0, 0.0]}).to_csv(
                root / "pred.csv", index=False
            )
            pd.DataFrame({"id": [0, 1], "label": [0.0, 1.0]}).to_csv(
                root / "truth.csv", index=False
            )
            pd.DataFrame({"id": [0, 1], "prediction": [1.0, 0.0]}).to_csv(
                root / "pred_renamed.csv", index=False
            )

            colliding = run_tool(
                REGRESSION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "label",
                    "--truth-col",
                    "label",
                    "--run",
                    "accuracy",
                    "--allowed-root",
                    str(root),
                    "--accuracy-output-path",
                    str(root / "resid_collide.csv"),
                ],
                root,
            )
            renamed = run_tool(
                REGRESSION,
                [
                    "pred_renamed.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--run",
                    "accuracy",
                    "--allowed-root",
                    str(root),
                    "--accuracy-output-path",
                    str(root / "resid_renamed.csv"),
                ],
                root,
            )
            self.assertEqual(colliding.returncode, 0, colliding.stdout + colliding.stderr)
            self.assertEqual(renamed.returncode, 0, renamed.stdout + renamed.stderr)
            colliding_payload = json.loads(colliding.stdout)
            renamed_payload = json.loads(renamed.stdout)
            colliding_metrics = colliding_payload["metrics"]["accuracy"]
            renamed_metrics = renamed_payload["metrics"]["accuracy"]
            self.assertEqual(colliding_metrics["mae"], 1.0)
            self.assertEqual(colliding_metrics["rmse"], 1.0)
            self.assertEqual(colliding_metrics["mae"], renamed_metrics["mae"])
            accuracy_descriptions_name_prediction_file(self, colliding_payload, "pred.csv")
            accuracy_descriptions_name_prediction_file(
                self, renamed_payload, "pred_renamed.csv"
            )
            artifact = pd.read_csv(root / "resid_collide.csv")
            renamed_artifact = pd.read_csv(root / "resid_renamed.csv")
            self.assertEqual(list(artifact.columns[:2]), ["truth:label", "prediction:label"])
            self.assertEqual(list(renamed_artifact.columns[:2]), ["label", "prediction"])
            self.assertEqual(artifact["residual"].tolist(), [-1.0, 1.0])
            self.assertEqual(artifact["residual"].tolist(), renamed_artifact["residual"].tolist())
            self.assertEqual(artifact["truth:label"].tolist(), [0.0, 1.0])
            self.assertEqual(artifact["prediction:label"].tolist(), [1.0, 0.0])

    def test_regression_cli_distinct_names_keep_original_artifact_labels(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame(
                {"id": [0, 1], "prediction": [1.0, 2.0], "ground_truth": [1.0, 2.0]}
            ).to_csv(root / "both.csv", index=False)
            result = run_tool(
                REGRESSION,
                [
                    "both.csv",
                    "both.csv",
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
            payload = json.loads(result.stdout)
            metrics = payload["metrics"]["accuracy"]
            self.assertEqual(metrics["mae"], 0.0)
            accuracy_descriptions_name_prediction_file(self, payload, "both.csv")
            artifact = pd.read_csv(root / "resid.csv")
            self.assertEqual(
                list(artifact.columns),
                ["ground_truth", "prediction", "residual", "abs_residual", "pct_diff"],
            )

    def test_regression_cli_truth_column_named_residual_keeps_original_series(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame(
                {"id": [0, 1], "prediction": [1.0, 0.0], "residual": [0.0, 1.0]}
            ).to_csv(root / "both.csv", index=False)
            result = run_tool(
                REGRESSION,
                [
                    "both.csv",
                    "both.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "residual",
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
            payload = json.loads(result.stdout)
            metrics = payload["metrics"]["accuracy"]
            self.assertEqual(metrics["mae"], 1.0)
            accuracy_descriptions_name_prediction_file(self, payload, "both.csv")
            artifact = pd.read_csv(root / "resid.csv")
            self.assertEqual(
                list(artifact.columns),
                ["truth:residual", "prediction", "residual", "abs_residual", "pct_diff"],
            )
            self.assertEqual(artifact["truth:residual"].tolist(), [0.0, 1.0])
            self.assertEqual(artifact["prediction"].tolist(), [1.0, 0.0])
            self.assertEqual(artifact["residual"].tolist(), [-1.0, 1.0])

    def test_regression_cli_prefixed_truth_label_cannot_collide_with_prediction_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame(
                {"id": [0, 1], "truth:residual": [1.0, 0.0], "residual": [0.0, 1.0]}
            ).to_csv(root / "both.csv", index=False)
            result = run_tool(
                REGRESSION,
                [
                    "both.csv",
                    "both.csv",
                    "--pred-col",
                    "truth:residual",
                    "--truth-col",
                    "residual",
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
            payload = json.loads(result.stdout)
            metrics = payload["metrics"]["accuracy"]
            self.assertEqual(metrics["mae"], 1.0)
            accuracy_descriptions_name_prediction_file(self, payload, "both.csv")
            artifact = pd.read_csv(root / "resid.csv")
            self.assertEqual(
                list(artifact.columns),
                ["truth:residual", "truth:residual:2", "residual", "abs_residual", "pct_diff"],
            )
            self.assertEqual(len(artifact.columns), len(set(artifact.columns)))
            self.assertEqual(artifact["truth:residual"].tolist(), [0.0, 1.0])
            self.assertEqual(artifact["truth:residual:2"].tolist(), [1.0, 0.0])
            self.assertEqual(artifact["residual"].tolist(), [-1.0, 1.0])

    def test_regression_cli_prefixed_prediction_label_cannot_collide_with_truth_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame(
                {
                    "id": [0, 1],
                    "prediction:residual": [0.0, 1.0],
                    "residual": [1.0, 0.0],
                }
            ).to_csv(root / "both.csv", index=False)
            result = run_tool(
                REGRESSION,
                [
                    "both.csv",
                    "both.csv",
                    "--pred-col",
                    "residual",
                    "--truth-col",
                    "prediction:residual",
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
            payload = json.loads(result.stdout)
            metrics = payload["metrics"]["accuracy"]
            self.assertEqual(metrics["mae"], 1.0)
            accuracy_descriptions_name_prediction_file(self, payload, "both.csv")
            artifact = pd.read_csv(root / "resid.csv")
            self.assertEqual(
                list(artifact.columns),
                [
                    "prediction:residual",
                    "prediction:residual:2",
                    "residual",
                    "abs_residual",
                    "pct_diff",
                ],
            )
            self.assertEqual(len(artifact.columns), len(set(artifact.columns)))
            self.assertEqual(artifact["prediction:residual"].tolist(), [0.0, 1.0])
            self.assertEqual(artifact["prediction:residual:2"].tolist(), [1.0, 0.0])
            self.assertEqual(artifact["residual"].tolist(), [-1.0, 1.0])

    def test_regression_calibration_cli_uncertainty_column_named_label(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame(
                {"id": [0, 1], "prediction": [1.0, 0.0], "label": [0.2, 0.3]}
            ).to_csv(root / "pred.csv", index=False)
            pd.DataFrame({"id": [0, 1], "label": [0.0, 1.0]}).to_csv(
                root / "truth.csv", index=False
            )
            pd.DataFrame(
                {"id": [0, 1], "prediction": [1.0, 0.0], "sigma": [0.2, 0.3]}
            ).to_csv(root / "pred_sigma.csv", index=False)

            colliding = run_tool(
                REGRESSION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--uncertainty-col",
                    "label",
                    "--run",
                    "calibration",
                    "--allowed-root",
                    str(root),
                    "--calibration-output-path",
                    str(root / "cal_collide.csv"),
                ],
                root,
            )
            control = run_tool(
                REGRESSION,
                [
                    "pred_sigma.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--uncertainty-col",
                    "sigma",
                    "--run",
                    "calibration",
                    "--allowed-root",
                    str(root),
                    "--calibration-output-path",
                    str(root / "cal_control.csv"),
                ],
                root,
            )
            self.assertEqual(colliding.returncode, 0, colliding.stdout + colliding.stderr)
            self.assertEqual(control.returncode, 0, control.stdout + control.stderr)
            colliding_payload = json.loads(colliding.stdout)
            control_payload = json.loads(control.stdout)
            colliding_metrics = colliding_payload["metrics"]["calibration"]
            control_metrics = control_payload["metrics"]["calibration"]
            calibration_descriptions_name_prediction_file(self, colliding_payload, "pred.csv")
            calibration_descriptions_name_prediction_file(
                self, control_payload, "pred_sigma.csv"
            )
            self.assertEqual(
                colliding_metrics["mean_calibration_error"],
                control_metrics["mean_calibration_error"],
            )
            self.assertEqual(colliding_metrics["nll"], control_metrics["nll"])
            self.assertEqual(control_metrics["mean_calibration_error"], 0.49)

    def test_classification_cli_multiclass_probability_column_named_label(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame(
                {
                    "id": [0, 1, 2],
                    "prediction": ["a", "b", "c"],
                    "label": [0.8, 0.1, 0.1],
                    "p_b": [0.1, 0.8, 0.2],
                    "p_c": [0.1, 0.1, 0.7],
                }
            ).to_csv(root / "pred.csv", index=False)
            pd.DataFrame({"id": [0, 1, 2], "label": ["a", "b", "c"]}).to_csv(
                root / "truth.csv", index=False
            )
            pd.DataFrame(
                {
                    "id": [0, 1, 2],
                    "prediction": ["a", "b", "c"],
                    "p_a": [0.8, 0.1, 0.1],
                    "p_b": [0.1, 0.8, 0.2],
                    "p_c": [0.1, 0.1, 0.7],
                }
            ).to_csv(root / "pred_named.csv", index=False)

            colliding = run_tool(
                CLASSIFICATION,
                [
                    "pred.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--prob-cols",
                    "label",
                    "p_b",
                    "p_c",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm_collide.csv"),
                ],
                root,
            )
            control = run_tool(
                CLASSIFICATION,
                [
                    "pred_named.csv",
                    "truth.csv",
                    "--pred-col",
                    "prediction",
                    "--truth-col",
                    "label",
                    "--prob-cols",
                    "p_a",
                    "p_b",
                    "p_c",
                    "--allowed-root",
                    str(root),
                    "--classification-output-path",
                    str(root / "cm_control.csv"),
                ],
                root,
            )
            self.assertEqual(colliding.returncode, 0, colliding.stdout + colliding.stderr)
            self.assertEqual(control.returncode, 0, control.stdout + control.stderr)
            colliding_payload = json.loads(colliding.stdout)
            control_payload = json.loads(control.stdout)
            self.assertEqual(colliding_payload["metrics"]["accuracy"], 1.0)
            self.assertEqual(
                colliding_payload["calibration"]["brier_score"],
                control_payload["calibration"]["brier_score"],
            )


if __name__ == "__main__":
    unittest.main()
