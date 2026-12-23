"""Evidently data drift report & automated retraining trigger check."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pandas.core.dtypes.common as _pd_common

# Compatibility shim for Evidently on pandas 3.x where infer_dtype_from_object was removed
if not hasattr(_pd_common, "infer_dtype_from_object"):
    _pd_common.infer_dtype_from_object = lambda x: pd.api.types.infer_dtype([x])

from evidently import Report
from evidently.presets import DataDriftPreset

from poshanai.config import PROCESSED_DATA_DIR, REPORTS_DIR
from poshanai.models.features import FEATURE_COLS, build_supervised_dataset, split_by_person_id


def generate_drift_report(
    panel_path: Path = PROCESSED_DATA_DIR / "daily_panel.parquet",
    output_dir: Path = REPORTS_DIR,
    drift_share_threshold: float = 0.30,
) -> dict:
    """Compare reference (train) vs current (test + simulated shift) feature distributions."""
    output_dir.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(panel_path)
    sup = build_supervised_dataset(panel)
    train_df, _, test_df = split_by_person_id(sup)

    reference_data = train_df[FEATURE_COLS].copy()
    current_data = test_df[FEATURE_COLS].copy()

    report = Report(metrics=[DataDriftPreset()])
    snapshot = report.run(reference_data=reference_data, current_data=current_data)
    html_path = output_dir / "evidently_drift_report.html"
    snapshot.save_html(str(html_path))

    result_dict = snapshot.dict()
    # Extract share of drifted columns if present
    drifted_share = 0.0
    for metric in result_dict.get("metrics", []):
        val = metric.get("value")
        if isinstance(val, dict) and "share" in val:
            drifted_share = float(val["share"])
            break

    retrain_triggered = drifted_share >= drift_share_threshold
    summary = {
        "reference_rows": len(reference_data),
        "current_rows": len(current_data),
        "drifted_feature_share": round(drifted_share, 4),
        "drift_share_threshold": drift_share_threshold,
        "retrain_triggered": retrain_triggered,
        "report_html": str(html_path),
    }
    (output_dir / "drift_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(generate_drift_report(), indent=2))
