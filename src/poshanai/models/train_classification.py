"""Train 12-week weight direction classifier (Logistic Regression vs Random Forest)."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import mlflow
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from poshanai.config import (
    MLFLOW_EXPERIMENT_NAME,
    MLFLOW_TRACKING_URI,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    ROOT_DIR,
)
from poshanai.models.features import FEATURE_COLS, build_supervised_dataset, split_by_person_id

ARTIFACTS_DIR = ROOT_DIR / "models_artifacts"


def train_classification_models(
    panel_path: Path = PROCESSED_DATA_DIR / "daily_panel.parquet",
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict:
    """Train LogisticRegression vs RandomForestClassifier for lose/stable/gain over 12 weeks."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(panel_path)
    sup = build_supervised_dataset(panel)
    train_df, val_df, test_df = split_by_person_id(sup)

    X_train, y_train = train_df[FEATURE_COLS], train_df["target_class_12w"]
    X_val, y_val = val_df[FEATURE_COLS], val_df["target_class_12w"]
    X_test, y_test = test_df[FEATURE_COLS], test_df["target_class_12w"]

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT_NAME)

    candidates = {
        "logistic_regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, random_state=RANDOM_SEED)),
            ]
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=6,
            random_state=RANDOM_SEED,
        ),
    }

    best_name = None
    best_model = None
    best_val_f1 = -1.0
    best_metrics: dict[str, float] = {}

    for model_name, model in candidates.items():
        with mlflow.start_run(run_name=f"clf_12w_{model_name}"):
            model.fit(X_train, y_train)
            val_pred = model.predict(X_val)
            test_pred = model.predict(X_test)

            val_acc = float(accuracy_score(y_val, val_pred))
            val_f1 = float(f1_score(y_val, val_pred, average="macro"))
            test_acc = float(accuracy_score(y_test, test_pred))
            test_f1 = float(f1_score(y_test, test_pred, average="macro"))

            mlflow.log_params({"task": "classification", "model_type": model_name})
            mlflow.log_metrics(
                {
                    "val_accuracy": val_acc,
                    "val_macro_f1": val_f1,
                    "test_accuracy": test_acc,
                    "test_macro_f1": test_f1,
                }
            )

            if val_f1 > best_val_f1:
                best_val_f1 = val_f1
                best_name = model_name
                best_model = model
                best_metrics = {
                    "val_accuracy": round(val_acc, 4),
                    "val_macro_f1": round(val_f1, 4),
                    "test_accuracy": round(test_acc, 4),
                    "test_macro_f1": round(test_f1, 4),
                }

    artifact_path = artifacts_dir / f"weight_class_12w_{best_name}.joblib"
    joblib.dump({"model": best_model, "features": FEATURE_COLS}, artifact_path)

    with mlflow.start_run(run_name=f"register_clf_12w_{best_name}"):
        mlflow.log_params({"best_model": best_name})
        mlflow.log_metrics(best_metrics)
        log_kwargs = (
            {"skops_trusted_types": ["sklearn.tree._tree.Tree"]}
            if best_name == "random_forest"
            else {}
        )
        mlflow.sklearn.log_model(
            sk_model=best_model,
            name="model",
            registered_model_name="poshanai-weight-class-12w",
            **log_kwargs,
        )

    summary = {"best_model": best_name, "artifact_path": str(artifact_path), **best_metrics}
    (artifacts_dir / "classification_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(train_classification_models(), indent=2))
