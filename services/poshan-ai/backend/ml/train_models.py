# backend/ml/train_models.py
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.ensemble import (
    ExtraTreesClassifier,
    ExtraTreesRegressor,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    IsolationForest,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, RidgeCV
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
    silhouette_score,
)
from sklearn.model_selection import GroupKFold, KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

DATA_PATH = Path("data/processed/nfhs5_districts_clean.csv")
ARTIFACT_DIR = Path("backend/ml/artifacts")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

# Upstream non-anthropometric predictors only (zero child-target leakage)
UPSTREAM_FEATURES = [
    "adequate_diet_children_pct",
    "exclusive_breastfeeding_pct",
    "iodized_salt_pct",
    "mothers_ifa_100days_pct",
    "mothers_4plus_anc_pct",
    "women_10plus_schooling_pct",
    "women_married_before_18_pct",
    "improved_sanitation_pct",
    "improved_water_pct",
    "clean_cooking_fuel_pct",
    "child_diarrhoea_pct",
    "child_ari_pct",
]

# Core orthogonal nutrition & double-burden dimensions for sharp clustering
CLUSTERING_FEATURES = [
    "child_stunting_pct",
    "child_wasting_pct",
    "child_anaemia_pct",
    "women_bmi_below_normal_pct",
    "women_overweight_obese_pct",
    "improved_sanitation_pct",
]

TARGET_REG = "child_stunting_pct"


def who_stunting_tier(val: float) -> str:
    if val < 20.0:
        return "Low-to-Medium (<20%)"
    if val < 30.0:
        return "High (20-29.9%)"
    return "Very High (>=30%)"


def make_prep(features: list[str]) -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]),
                features,
            )
        ],
        remainder="drop",
    )


def train_regression(df: pd.DataFrame, features: list[str]) -> dict:
    sub = df.dropna(subset=[TARGET_REG]).copy()
    X, y, groups = sub[features], sub[TARGET_REG].astype(float), sub["state"]

    # Stratify split by target quantiles so train & test cover the full India distribution
    bins = pd.qcut(y, q=5, labels=False, duplicates="drop")
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=bins, random_state=42)

    candidates = {
        "RidgeCV": RidgeCV(alphas=np.logspace(-1, 3, 25)),
        "RandomForest": RandomForestRegressor(
            n_estimators=300, max_depth=10, min_samples_leaf=3, random_state=42
        ),
        "ExtraTrees": ExtraTreesRegressor(
            n_estimators=300, max_depth=12, min_samples_leaf=2, random_state=42
        ),
        "GradientBoosting": GradientBoostingRegressor(
            n_estimators=200, learning_rate=0.04, max_depth=3, subsample=0.85, random_state=42
        ),
    }

    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    gkf = GroupKFold(n_splits=5)

    comparison = {}
    best_name, best_rmse, best_pipe = "", float("inf"), None

    for name, est in candidates.items():
        pipe = Pipeline([("prep", make_prep(features)), ("model", est)])
        pipe.fit(X_tr, y_tr)
        preds = pipe.predict(X_te)

        rmse = float(root_mean_squared_error(y_te, preds))
        mae = float(mean_absolute_error(y_te, preds))
        r2 = float(r2_score(y_te, preds))
        cv5_r2 = float(cross_val_score(pipe, X, y, cv=kf, scoring="r2").mean())
        group_cv5_r2 = float(cross_val_score(pipe, X, y, cv=gkf, groups=groups, scoring="r2").mean())

        comparison[name] = {
            "rmse": round(rmse, 3),
            "mae": round(mae, 3),
            "r2": round(r2, 3),
            "cv5_district_r2": round(cv5_r2, 3),
            "cv5_unseen_state_r2": round(group_cv5_r2, 3),
        }
        if rmse < best_rmse:
            best_name, best_rmse, best_pipe = name, rmse, pipe

    # 90% prediction interval regressors
    lower_90 = Pipeline([
        ("prep", make_prep(features)),
        ("model", GradientBoostingRegressor(loss="quantile", alpha=0.05, n_estimators=150, max_depth=3, random_state=42)),
    ]).fit(X_tr, y_tr)

    upper_90 = Pipeline([
        ("prep", make_prep(features)),
        ("model", GradientBoostingRegressor(loss="quantile", alpha=0.95, n_estimators=150, max_depth=3, random_state=42)),
    ]).fit(X_tr, y_tr)

    model_step = best_pipe.named_steps["model"]
    if hasattr(model_step, "feature_importances_"):
        importances = dict(zip(features, [round(float(v), 4) for v in model_step.feature_importances_]))
    elif hasattr(model_step, "coef_"):
        importances = dict(zip(features, [round(float(v), 4) for v in model_step.coef_]))
    else:
        importances = {}

    bundle = {
        "point_model": best_pipe,
        "lower_90_model": lower_90,
        "upper_90_model": upper_90,
        "features": features,
        "target": TARGET_REG,
        "unit": "% of children under 5 years",
        "selected_algorithm": best_name,
        "split_strategy": "Quantile-Stratified 80/20 District Split + 5-Fold District & GroupKFold State CV",
        "metrics": comparison[best_name],
        "all_candidates": comparison,
        "feature_importance": dict(sorted(importances.items(), key=lambda kv: abs(kv[1]), reverse=True)),
        "feature_medians": {f: round(float(X_tr[f].median()), 2) for f in features},
    }
    joblib.dump(bundle, ARTIFACT_DIR / "regression_bundle.joblib")
    m = comparison[best_name]
    print(
        f"[OK] Regression ({best_name}): Test RMSE={m['rmse']}, Test R2={m['r2']} "
        f"| 5-Fold District R2={m['cv5_district_r2']}, 5-Fold State-Group R2={m['cv5_unseen_state_r2']}"
    )
    return bundle


def train_classification(df: pd.DataFrame, features: list[str]) -> dict:
    sub = df.dropna(subset=[TARGET_REG]).copy()
    sub["who_tier"] = sub[TARGET_REG].apply(who_stunting_tier)
    labels = ["Low-to-Medium (<20%)", "High (20-29.9%)", "Very High (>=30%)"]

    X, y = sub[features], sub["who_tier"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    candidates = {
        "LogisticRegression": LogisticRegression(C=0.5, max_iter=1000, class_weight="balanced", random_state=42),
        "RandomForest": RandomForestClassifier(
            n_estimators=300, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=42
        ),
        "ExtraTrees": ExtraTreesClassifier(
            n_estimators=300, max_depth=10, min_samples_leaf=2, class_weight="balanced", random_state=42
        ),
        "GradientBoosting": GradientBoostingClassifier(
            n_estimators=180, learning_rate=0.05, max_depth=3, random_state=42
        ),
    }

    comparison = {}
    best_name, best_f1, best_pipe, best_cm = "", -1.0, None, None
    for name, est in candidates.items():
        pipe = Pipeline([("prep", make_prep(features)), ("model", est)])
        pipe.fit(X_tr, y_tr)
        preds = pipe.predict(X_te)
        f1 = float(f1_score(y_te, preds, average="macro", zero_division=0))
        prec = float(precision_score(y_te, preds, average="macro", zero_division=0))
        rec = float(recall_score(y_te, preds, average="macro", zero_division=0))
        cm = confusion_matrix(y_te, preds, labels=labels).tolist()
        comparison[name] = {
            "macro_f1": round(f1, 3),
            "macro_precision": round(prec, 3),
            "macro_recall": round(rec, 3),
        }
        if f1 > best_f1:
            best_name, best_f1, best_pipe, best_cm = name, f1, pipe, cm

    bundle = {
        "model": best_pipe,
        "features": features,
        "labels": labels,
        "reference_standard": "WHO-UNICEF TEAM (2018) Public Health Prevalence Thresholds for Child Stunting (<5 yrs)",
        "population_group": "Children under 5 years (0-59 months)",
        "selected_algorithm": best_name,
        "metrics": comparison[best_name],
        "confusion_matrix": {"labels": labels, "matrix": best_cm},
        "all_candidates": comparison,
    }
    joblib.dump(bundle, ARTIFACT_DIR / "classification_bundle.joblib")
    print(f"[OK] Classification ({best_name}): Macro-F1={comparison[best_name]['macro_f1']}")
    return bundle


def train_clustering(df: pd.DataFrame, features: list[str], contamination: float = 0.06) -> dict:
    sub = df.dropna(subset=features, thresh=max(3, len(features) - 1)).copy().reset_index(drop=True)

    # Preprocessor embeds PCA(3) so K-Means & IsolationForest operate in compact orthogonal space
    # while main.py's CLU_BUNDLE["preprocessor"].transform(row) works without any API changes.
    n_pca = min(3, len(features))
    prep = Pipeline([
        ("scale", make_prep(features)),
        ("pca", PCA(n_components=n_pca, random_state=42)),
    ])
    X_emb = prep.fit_transform(sub[features])
    explained_var = round(float(prep.named_steps["pca"].explained_variance_ratio_.sum() * 100), 1)

    # Stage 1: Independent outlier isolation
    iso = IsolationForest(contamination=contamination, random_state=42)
    inlier_mask = iso.fit_predict(X_emb) == 1
    X_inliers = X_emb[inlier_mask]

    # Stage 2: Optimal K (3..5) via inlier Silhouette Score
    best_k, best_sil, best_km = 3, -1.0, None
    sil_by_k = {}
    for k in range(3, 6):
        km = KMeans(n_clusters=k, n_init=30, random_state=42)
        lbls = km.fit_predict(X_inliers)
        sil = float(silhouette_score(X_inliers, lbls))
        sil_by_k[str(k)] = round(sil, 4)
        if sil > best_sil:
            best_k, best_sil, best_km = k, sil, km

    final_labels = np.full(len(sub), -1, dtype=int)
    final_labels[inlier_mask] = best_km.labels_
    sub["cluster_id"] = final_labels

    profiles = []
    for cid in sorted(sub["cluster_id"].unique()):
        grp = sub[sub["cluster_id"] == cid]
        means = {f: round(float(grp[f].mean()), 2) for f in features}
        profiles.append({
            "cluster_id": int(cid),
            "label": "Atypical / Priority Manual Review (Outliers)" if cid == -1 else f"Nutrition Pattern Group {cid + 1}",
            "is_outlier_group": bool(cid == -1),
            "district_count": int(len(grp)),
            "sample_districts": grp[["state", "district"]].head(5).to_dict(orient="records"),
            "mean_indicators": means,
        })

    sub[["geo_key", "state", "district", "cluster_id"] + features].to_csv(
        Path("data/processed/district_clusters.csv"), index=False
    )

    bundle = {
        "preprocessor": prep,
        "outlier_detector": iso,
        "kmeans": best_km,
        "features": features,
        "n_clusters": best_k,
        "pca_variance_retained_pct": explained_var,
        "inlier_silhouette_score": round(best_sil, 4),
        "silhouette_by_k": sil_by_k,
        "outlier_count": int((~inlier_mask).sum()),
        "outlier_percentage": round(float((~inlier_mask).mean() * 100), 2),
        "profiles": profiles,
    }
    joblib.dump(bundle, ARTIFACT_DIR / "clustering_bundle.joblib")
    print(
        f"[OK] Clustering (PCA {explained_var}% var + IsolationForest + KMeans K={best_k}): "
        f"Inlier Silhouette={best_sil:.4f}, Outliers={bundle['outlier_count']} ({bundle['outlier_percentage']}%)"
    )
    return bundle


if __name__ == "__main__":
    df = pd.read_csv(DATA_PATH)
    up_cols = [c for c in UPSTREAM_FEATURES if c in df.columns]
    cl_cols = [c for c in CLUSTERING_FEATURES if c in df.columns]

    reg = train_regression(df, up_cols)
    clf = train_classification(df, up_cols)
    clu = train_clustering(df, cl_cols)

    meta = {
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": "NFHS-5 District Fact Sheets (2019-21)",
        "regression": {
            k: reg[k]
            for k in (
                "selected_algorithm", "target", "unit", "split_strategy",
                "metrics", "all_candidates", "feature_importance", "features", "feature_medians",
            )
        },
        "classification": {
            k: clf[k]
            for k in (
                "selected_algorithm", "reference_standard", "population_group",
                "metrics", "confusion_matrix", "all_candidates", "features",
            )
        },
        "clustering": {
            k: clu[k]
            for k in (
                "n_clusters", "pca_variance_retained_pct", "inlier_silhouette_score",
                "silhouette_by_k", "outlier_count", "outlier_percentage", "profiles", "features",
            )
        },
    }
    (ARTIFACT_DIR / "model_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("[OK] Saved updated model_metadata.json and all 3 .joblib bundles.")