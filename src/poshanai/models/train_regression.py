"""Train 4-, 8-, and 12-week weight regression models (Linear baseline vs XGBoost)."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from xgboost import XGBRegressor

from poshanai.config import (
    HORIZONS_WEEKS,
    MLFLOW_EXPERIMENT_NAME,
    MLFLOW_TRACKING_URI,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    ROOT_DIR,
)
from poshanai.models.features import FEATURE_COLS, build_supervised_dataset, split_by_person_id

ARTIFACTS_DIR = ROOT_DIR / "models_artifacts"


def train_regression_models(
    panel_path: Path = PROCESSED_DATA_DIR / "daily_panel.parquet",
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict[int, dict]:
    """Train LinearRegression vs XGBRegressor for 4, 8, and 12 weeks and log to MLflow."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(panel_path)
    sup = build_supervised_dataset(panel)
    train_df, val_df, test_df = split_by_person_id(sup)

    X_train, X_val, X_test = train_df[FEATURE_COLS], val_df[FEATURE_COLS], test_df[FEATURE_COLS]

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT_NAME)

    summary: dict[int, dict] = {}
    for weeks in HORIZONS_WEEKS:
        target_col = f"target_weight_{weeks}w"
        y_train = train_df[target_col]
        y_val = val_df[target_col]
        y_test = test_df[target_col]

        candidates = {
            "linear_regression": LinearRegression(),
            "xgboost": XGBRegressor(
                n_estimators=180,
                max_depth=3,
                learning_rate=0.05,
                subsample=0.85,
                colsample_bytree=0.85,
                random_state=RANDOM_SEED,
                objective="reg:squarederror",
            ),
        }

        best_name = None
        best_model = None
        best_val_mae = float("inf")
        best_metrics: dict[str, float] = {}
        best_q90 = 1.5

        for model_name, model in candidates.items():
            with mlflow.start_run(run_name=f"reg_{weeks}w_{model_name}"):
                model.fit(X_train, y_train)
                val_pred = model.predict(X_val)
                test_pred = model.predict(X_test)

                val_mae = float(mean_absolute_error(y_val, val_pred))
                val_rmse = float(root_mean_squared_error(y_val, val_pred))
                test_mae = float(mean_absolute_error(y_test, test_pred))
                test_rmse = float(root_mean_squared_error(y_test, test_pred))
                test_r2 = float(r2_score(y_test, test_pred))
                q90_interval = float(np.quantile(np.abs(y_val - val_pred), 0.90))

                mlflow.log_params(
                    {
                        "task": "regression",
                        "horizon_weeks": weeks,
                        "model_type": model_name,
                        "n_train": len(train_df),
                        "n_val": len(val_df),
                        "n_test": len(test_df),
                    }
                )
                mlflow.log_metrics(
                    {
                        "val_mae": val_mae,
                        "val_rmse": val_rmse,
                        "test_mae": test_mae,
                        "test_rmse": test_rmse,
                        "test_r2": test_r2,
                        "q90_half_width_kg": q90_interval,
                    }
                )

                if val_mae < best_val_mae:
                    best_val_mae = val_mae
                    best_name = model_name
                    best_model = model
                    best_q90 = round(max(0.5, q90_interval), 2)
                    best_metrics = {
                        "val_mae": round(val_mae, 3),
                        "test_mae": round(test_mae, 3),
                        "test_rmse": round(test_rmse, 3),
                        "test_r2": round(test_r2, 4),
                        "q90_half_width_kg": best_q90,
                    }

        # Register best model for this horizon in MLflow and save local joblib artifact
        model_path = artifacts_dir / f"weight_{weeks}w_{best_name}.joblib"
        joblib.dump({"model": best_model, "q90_half_width_kg": best_q90, "features": FEATURE_COLS}, model_path)

        with mlflow.start_run(run_name=f"register_reg_{weeks}w_{best_name}"):
            mlflow.log_params({"best_model": best_name, "horizon_weeks": weeks})
            mlflow.log_metrics(best_metrics)
            mlflow.sklearn.log_model(
                sk_model=best_model,
                name="model",
                registered_model_name=f"poshanai-weight-{weeks}w",
            )

        summary[weeks] = {
            "best_model": best_name,
            "artifact_path": str(model_path),
            **best_metrics,
        }

    (artifacts_dir / "regression_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = train_regression_models()
    print(json.dumps(res, indent=2))
