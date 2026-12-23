"""Offline clustering of approved, de-identified household feature matrices.

No model is trained on the bundled demo. The caller must establish feature
definitions and suitability before invoking this service.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


def cluster_households(frame: pd.DataFrame, features: list[str], clusters: int = 3):
    if not features or len(set(features)) != len(features):
        raise ValueError("Provide distinct numeric household features")
    if clusters < 2 or len(frame) <= clusters or len(frame) < 10:
        raise ValueError("At least 10 households and fewer clusters than rows are required")
    values = frame[features].apply(pd.to_numeric, errors="raise").to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Missing or non-finite features need review")
    if len(np.unique(values, axis=0)) < clusters:
        raise ValueError("Not enough distinct household profiles")
    scaled = StandardScaler().fit_transform(values)
    labels = KMeans(n_clusters=clusters, random_state=42, n_init=10).fit_predict(scaled)
    unique = np.unique(labels)
    score = float(silhouette_score(scaled, labels)) if 1 < len(unique) < len(values) else None
    profiles = []
    for label in unique:
        selected = values[labels == label]
        # Small clusters are withheld from the public summary.
        if len(selected) < 10:
            continue
        profiles.append({"cluster": int(label), "households": len(selected),
                         "means": dict(zip(features, selected.mean(axis=0).tolist()))})
    return {"profiles": profiles, "silhouette": score, "suppression_minimum": 10}

