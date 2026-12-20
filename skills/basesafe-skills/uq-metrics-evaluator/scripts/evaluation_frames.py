"""Assemble evaluation columns by semantic role rather than source name."""

from __future__ import annotations

import pandas as pd


def assemble_role_frame(role_series: dict[str, pd.Series]) -> pd.DataFrame:
    """Return a row-wise frame whose columns are roles, not CSV header names.

    Prediction, truth, and uncertainty/probability series often share a header
    such as ``label``. Building a DataFrame from a dict keyed by those headers
    keeps only the last series written for a colliding name. Role keys keep
    each series intact. Values are taken positionally so the current row-wise
    alignment contract is preserved.
    """
    if not role_series:
        raise ValueError("No evaluation columns were provided.")
    lengths = {role: len(series) for role, series in role_series.items()}
    if len(set(lengths.values())) != 1:
        detail = ", ".join(f"{role}={n}" for role, n in lengths.items())
        raise ValueError(f"Evaluation columns have different lengths: {detail}.")
    return pd.DataFrame(
        {role: series.to_numpy() for role, series in role_series.items()}
    )


ARTIFACT_METRIC_LABELS = frozenset({"residual", "abs_residual", "pct_diff"})
ROLE_ORDER = ("truth", "prediction")


def _unique_artifact_label(preferred: str, used: set[str]) -> str:
    """Return ``preferred`` or the first unused ``preferred:n`` suffix."""
    if preferred not in used:
        return preferred
    suffix = 2
    while f"{preferred}:{suffix}" in used:
        suffix += 1
    return f"{preferred}:{suffix}"


def artifact_column_labels(role_to_source_name: dict[str, str]) -> dict[str, str]:
    """Map each role to an artifact column label.

    Distinct source names are preserved when they do not collide with each
    other or with the generated metric labels ``residual``, ``abs_residual``,
    and ``pct_diff``. Otherwise a role prefix is applied. Labels are assigned
    in a fixed role order, and a numeric suffix is added if a preferred label
    is already taken. The result is unique across source roles and reserved
    artifact columns.
    """
    source_names = list(role_to_source_name.values())
    sources_collide = len(source_names) != len(set(source_names))
    reserved_collide = any(name in ARTIFACT_METRIC_LABELS for name in source_names)
    if not sources_collide and not reserved_collide:
        return dict(role_to_source_name)

    used = set(ARTIFACT_METRIC_LABELS)
    labels: dict[str, str] = {}
    role_order = [role for role in ROLE_ORDER if role in role_to_source_name]
    role_order.extend(role for role in role_to_source_name if role not in role_order)
    for role in role_order:
        source = role_to_source_name[role]
        if sources_collide or source in ARTIFACT_METRIC_LABELS:
            preferred = f"{role}:{source}"
        else:
            preferred = source
        label = _unique_artifact_label(preferred, used)
        used.add(label)
        labels[role] = label
    return labels
