"""Strictly causal feature engineering and person_id-grouped dataset splitting."""

from __future__ import annotations

import numpy as np
import pandas as pd

from poshanai.config import RANDOM_SEED, STABLE_WEIGHT_TOLERANCE_KG

FEATURE_COLS = [
    "age",
    "sex_male",
    "height_cm",
    "current_weight_kg",
    "current_bmi",
    "avg_intake_kcal",
    "avg_protein_g",
    "avg_carb_g",
    "avg_fat_g",
    "avg_fibre_g",
    "avg_tdee_kcal",
    "avg_energy_balance_kcal",
    "avg_workout_min",
    "avg_steps",
    "avg_sedentary_hours",
]

CLUSTER_FEATURE_COLS = [
    "avg_intake_kcal",
    "avg_protein_g",
    "avg_fibre_g",
    "avg_workout_min",
    "avg_steps",
    "avg_sedentary_hours",
]


def split_by_person_id(
    df: pd.DataFrame,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
    seed: int = RANDOM_SEED,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split DataFrame into train/val/test with zero person_id overlap."""
    persons = np.array(sorted(df["person_id"].unique()))
    rng = np.random.default_rng(seed)
    rng.shuffle(persons)

    n = len(persons)
    n_train = max(1, int(round(n * train_frac)))
    n_val = max(1, int(round(n * val_frac)))

    train_ids = set(persons[:n_train])
    val_ids = set(persons[n_train : n_train + n_val])
    test_ids = set(persons[n_train + n_val :])

    train_df = df[df["person_id"].isin(train_ids)].reset_index(drop=True)
    val_df = df[df["person_id"].isin(val_ids)].reset_index(drop=True)
    test_df = df[df["person_id"].isin(test_ids)].reset_index(drop=True)
    return train_df, val_df, test_df


def classify_weight_change(delta_kg: float, tolerance_kg: float = STABLE_WEIGHT_TOLERANCE_KG) -> str:
    """Classify 12-week weight change into lose / stable / gain."""
    if delta_kg < -tolerance_kg:
        return "lose"
    if delta_kg > tolerance_kg:
        return "gain"
    return "stable"


def build_supervised_dataset(panel_df: pd.DataFrame, anchor_day_idx: int = 21) -> pd.DataFrame:
    """Build strictly causal features from days [0..anchor_day_idx] and targets at +4w/+8w/+12w.

    No future information (> anchor_day_idx) is included in any input feature.
    """
    df = panel_df.copy()
    df["log_date"] = pd.to_datetime(df["log_date"])
    df = df.sort_values(["person_id", "log_date"]).reset_index(drop=True)
    df["day_idx"] = df.groupby("person_id").cumcount()

    rows: list[dict] = []
    for person_id, p_df in df.groupby("person_id"):
        p_df = p_df.set_index("day_idx")
        needed_days = [anchor_day_idx, anchor_day_idx + 28, anchor_day_idx + 56, anchor_day_idx + 84]
        if not all(d in p_df.index for d in needed_days):
            continue

        # Strictly past/present window <= anchor_day_idx
        hist = p_df.loc[:anchor_day_idx]
        anchor_row = p_df.loc[anchor_day_idx]
        w0 = float(anchor_row["weight_kg"])
        w4 = float(p_df.loc[anchor_day_idx + 28, "weight_kg"])
        w8 = float(p_df.loc[anchor_day_idx + 56, "weight_kg"])
        w12 = float(p_df.loc[anchor_day_idx + 84, "weight_kg"])

        if any(np.isnan(x) for x in (w0, w4, w8, w12)):
            continue

        avg_intake = float(hist["energy_kcal"].mean())
        avg_tdee = float(hist["estimated_tdee_kcal"].mean())

        rows.append(
            {
                "person_id": person_id,
                "age": int(anchor_row["age"]),
                "sex_male": 1 if str(anchor_row["sex"]).lower() == "male" else 0,
                "height_cm": float(anchor_row["height_cm"]),
                "current_weight_kg": w0,
                "current_bmi": float(anchor_row["bmi"]),
                "avg_intake_kcal": round(avg_intake, 2),
                "avg_protein_g": round(float(hist["protein_g"].mean()), 2),
                "avg_carb_g": round(float(hist["carb_g"].mean()), 2),
                "avg_fat_g": round(float(hist["fat_g"].mean()), 2),
                "avg_fibre_g": round(float(hist["fibre_g"].mean()), 2),
                "avg_tdee_kcal": round(avg_tdee, 2),
                "avg_energy_balance_kcal": round(avg_intake - avg_tdee, 2),
                "avg_workout_min": round(float(hist["workout_min"].mean()), 2),
                "avg_steps": round(float(hist["steps"].mean()), 1),
                "avg_sedentary_hours": round(float(hist["sedentary_hours"].mean()), 2),
                "target_weight_4w": w4,
                "target_weight_8w": w8,
                "target_weight_12w": w12,
                "target_delta_12w": round(w12 - w0, 2),
                "target_class_12w": classify_weight_change(w12 - w0),
            }
        )

    return pd.DataFrame(rows)
