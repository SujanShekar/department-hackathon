"""K-Means clustering on scaled diet and activity features (k=2..8)."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from poshanai.config import (
    MLFLOW_EXPERIMENT_NAME,
    MLFLOW_TRACKING_URI,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    ROOT_DIR,
)
from poshanai.models.features import CLUSTER_FEATURE_COLS, build_supervised_dataset

ARTIFACTS_DIR = ROOT_DIR / "models_artifacts"


def _describe_cluster(center: pd.Series, overall_median: pd.Series) -> str:
    """Generate a plain-language description of a diet-activity cluster."""
    kcal_desc = "higher-calorie" if center["avg_intake_kcal"] > overall_median["avg_intake_kcal"] else "moderate/lower-calorie"
    prot_desc = "higher-protein" if center["avg_protein_g"] > overall_median["avg_protein_g"] else "lower-protein"
    act_desc = (
        "active (regular workouts & higher steps)"
        if (center["avg_workout_min"] > overall_median["avg_workout_min"] and center["avg_steps"] >= overall_median["avg_steps"])
        else "sedentary / low-workout"
    )
    return (
        f"{act_desc.capitalize()} pattern with {kcal_desc}, {prot_desc} intake "
        f"(~{center['avg_intake_kcal']:.0f} kcal/day, {center['avg_protein_g']:.0f} g protein, "
        f"{center['avg_steps']:.0f} steps/day, {center['avg_sedentary_hours']:.1f} h sedentary)."
    )


def train_clustering_model(
    panel_path: Path = PROCESSED_DATA_DIR / "daily_panel.parquet",
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict:
    """Evaluate K-Means for k=2..8 using silhouette, Davies-Bouldin, and interpretability."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(panel_path)
    sup = build_supervised_dataset(panel)
    X = sup[CLUSTER_FEATURE_COLS].copy()

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT_NAME)

    k_metrics: list[dict] = []
    best_k = 4
    best_score = -float("inf")
    best_pipe: Pipeline | None = None

    for k in range(2, 9):
        pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("kmeans", KMeans(n_clusters=k, n_init=15, random_state=RANDOM_SEED)),
            ]
        )
        labels = pipe.fit_predict(X)
        sil = float(silhouette_score(X_scaled, labels))
        dbi = float(davies_bouldin_score(X_scaled, labels))
        # Combined interpretability-friendly score favoring 3-5 clusters when metrics are close
        interpretability_bonus = 0.04 if 3 <= k <= 5 else 0.0
        composite = sil - 0.15 * dbi + interpretability_bonus

        with mlflow.start_run(run_name=f"kmeans_k{k}"):
            mlflow.log_params({"task": "clustering", "k": k})
            mlflow.log_metrics({"silhouette": sil, "davies_bouldin": dbi, "composite": composite})

        k_metrics.append({"k": k, "silhouette": round(sil, 4), "davies_bouldin": round(dbi, 4)})
        if composite > best_score:
            best_score = composite
            best_k = k
            best_pipe = pipe

    assert best_pipe is not None
    sup["cluster_id"] = best_pipe.predict(X)
    overall_median = X.median()
    centers = sup.groupby("cluster_id")[CLUSTER_FEATURE_COLS].mean()
    descriptions = {
        int(cid): _describe_cluster(centers.loc[cid], overall_median)
        for cid in sorted(centers.index)
    }

    artifact_path = artifacts_dir / "diet_activity_kmeans.joblib"
    joblib.dump(
        {
            "pipeline": best_pipe,
            "features": CLUSTER_FEATURE_COLS,
            "best_k": best_k,
            "descriptions": descriptions,
        },
        artifact_path,
    )

    with mlflow.start_run(run_name=f"register_kmeans_k{best_k}"):
        mlflow.log_params({"best_k": best_k})
        mlflow.sklearn.log_model(
            sk_model=best_pipe,
            name="model",
            registered_model_name="poshanai-lifestyle-clusters",
        )

    summary = {
        "best_k": best_k,
        "k_evaluations": k_metrics,
        "cluster_descriptions": descriptions,
        "artifact_path": str(artifact_path),
    }
    (artifacts_dir / "clustering_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(train_clustering_model(), indent=2))
