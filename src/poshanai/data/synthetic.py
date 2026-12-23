"""Seeded synthetic longitudinal data generator for Indian adults (18-45)."""

from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from poshanai.calculations.anthropometry import assess_bmi
from poshanai.calculations.energy import estimate_daily_expenditure
from poshanai.calculations.nutrients import INDBCatalog, NUTRIENT_COLS
from poshanai.config import PROCESSED_DATA_DIR, RANDOM_SEED, SQLITE_DB_PATH
from poshanai.data.schema import init_sqlite_db

INDIAN_STATES = [
    "Karnataka",
    "Maharashtra",
    "Tamil Nadu",
    "Delhi",
    "Telangana",
    "Kerala",
    "Gujarat",
    "West Bengal",
]
DIET_PREFS = ["vegetarian", "non-vegetarian", "eggetarian", "vegan"]
ACTIVITY_TYPES = ["walking", "running", "cycling", "yoga", "gym", "weights", "sports"]
INTENSITIES = ["light", "moderate", "vigorous"]

NON_VEG_KEYWORDS = ("chicken", "mutton", "fish", "prawn", "egg", "meat", "keema", "biryani")
ANIMAL_DAIRY_KEYWORDS = ("milk", "curd", "paneer", "ghee", "butter", "cheese", "lassi", "chai", "tea")


def _build_food_pools(catalog: INDBCatalog) -> dict[str, pd.DataFrame]:
    """Partition INDB foods into diet-preference-compatible pools with reasonable energy."""
    df = catalog.df[catalog.df["energy_kcal"].between(25.0, 600.0)].copy()
    names = df["food_name"].str.lower()
    is_non_veg = names.apply(lambda s: any(k in s for k in NON_VEG_KEYWORDS))
    is_dairy = names.apply(lambda s: any(k in s for k in ANIMAL_DAIRY_KEYWORDS))

    return {
        "non-vegetarian": df.reset_index(drop=True),
        "eggetarian": df[~names.str.contains("chicken|mutton|fish|prawn|meat|keema", regex=True)].reset_index(drop=True),
        "vegetarian": df[~is_non_veg].reset_index(drop=True),
        "vegan": df[~is_non_veg & ~is_dairy].reset_index(drop=True),
    }


def generate_synthetic_dataset(
    n_persons: int = 250,
    n_days: int = 112,
    seed: int = RANDOM_SEED,
    output_dir: Path = PROCESSED_DATA_DIR,
    db_path: Path = SQLITE_DB_PATH,
) -> pd.DataFrame:
    """Generate 16-week longitudinal synthetic records using a dynamic energy-balance model."""
    rng = np.random.default_rng(seed)
    catalog = INDBCatalog.from_excel()
    pools = _build_food_pools(catalog)

    start_date = date(2026, 1, 1)
    profiles_rows: list[dict] = []
    food_rows: list[dict] = []
    nutrient_rows: list[dict] = []
    workout_rows: list[dict] = []
    activity_rows: list[dict] = []
    measurement_rows: list[dict] = []

    for idx in range(1, n_persons + 1):
        person_id = f"IND_{idx:04d}"
        age = int(rng.integers(18, 46))
        sex = str(rng.choice(["male", "female"]))
        height_cm = float(
            np.clip(
                rng.normal(167.0 if sex == "male" else 155.0, 6.5),
                145.0,
                190.0,
            )
        )
        height_cm = round(height_cm, 1)
        baseline_bmi = float(np.clip(rng.normal(23.8, 3.4), 16.5, 34.0))
        baseline_weight = round(baseline_bmi * ((height_cm / 100.0) ** 2), 2)
        diet_pref = str(rng.choice(DIET_PREFS, p=[0.42, 0.38, 0.14, 0.06]))
        state = str(rng.choice(INDIAN_STATES))
        occ_activity = str(rng.choice(["sedentary", "moderate", "active"], p=[0.55, 0.33, 0.12]))

        profiles_rows.append(
            {
                "person_id": person_id,
                "age": age,
                "sex": sex,
                "height_cm": height_cm,
                "baseline_weight_kg": baseline_weight,
                "diet_preference": diet_pref,
                "state": state,
                "occupation_activity": occ_activity,
            }
        )

        # Latent person-level behavioural & metabolic parameters
        metabolic_factor = float(np.clip(rng.normal(1.0, 0.055), 0.85, 1.15))
        intake_bias_kcal = float(rng.normal(0.0, 260.0))
        base_steps = int(
            np.clip(
                rng.normal(
                    4800 if occ_activity == "sedentary" else 7600 if occ_activity == "moderate" else 10200,
                    1600,
                ),
                1500,
                16000,
            )
        )
        base_sedentary = float(
            np.clip(
                rng.normal(9.5 if occ_activity == "sedentary" else 6.8 if occ_activity == "moderate" else 4.5, 1.4),
                2.5,
                14.0,
            )
        )
        workout_days_pw = int(rng.choice([0, 2, 3, 4, 5, 6], p=[0.25, 0.18, 0.22, 0.18, 0.12, 0.05]))
        pref_activity = str(rng.choice(ACTIVITY_TYPES))
        pref_intensity = str(rng.choice(INTENSITIES, p=[0.35, 0.45, 0.20]))
        pref_duration = float(np.clip(rng.normal(38.0, 12.0), 15.0, 75.0)) if workout_days_pw > 0 else 0.0

        pool = pools[diet_pref]
        if len(pool) < 10:
            pool = pools["vegetarian"]

        # Select 4 staple meal items for this person + daily rotation
        current_weight = baseline_weight
        for day_idx in range(n_days):
            cur_date = (start_date + timedelta(days=day_idx)).isoformat()
            did_workout = workout_days_pw > 0 and (rng.random() < (workout_days_pw / 7.0))
            w_dur = round(float(np.clip(pref_duration + rng.normal(0, 6.0), 15.0, 90.0)), 1) if did_workout else 0.0

            if did_workout:
                workout_rows.append(
                    {
                        "person_id": person_id,
                        "log_date": cur_date,
                        "activity_type": pref_activity,
                        "duration_min": w_dur,
                        "intensity": pref_intensity,
                        "days_per_week": workout_days_pw,
                    }
                )

            steps = int(np.clip(base_steps + rng.normal(0, 1300) + (1800 if did_workout else 0), 1000, 20000))
            sedentary_h = round(float(np.clip(base_sedentary + rng.normal(0, 0.9), 2.0, 15.0)), 2)
            walking_min = round(steps / 100.0, 1)

            energy_est = estimate_daily_expenditure(
                weight_kg=current_weight,
                height_cm=height_cm,
                age_years=age,
                sex=sex,
                activity_type=pref_activity,
                workout_duration_min=w_dur,
                workout_intensity=pref_intensity,
                workout_days_per_week=7.0 if did_workout else 0.0,
                steps=steps,
                sedentary_hours=sedentary_h,
            )
            tdee_kcal = round(energy_est.tdee_kcal * metabolic_factor, 1)

            # Sample 4 INDB foods (breakfast, lunch, snack, dinner) scaled to person's target intake
            target_intake = max(1150.0, tdee_kcal + intake_bias_kcal + float(rng.normal(0, 140.0)))
            sample_idx = rng.integers(0, len(pool), size=4)
            chosen = pool.iloc[sample_idx]
            raw_energy_per_100g = chosen["energy_kcal"].to_numpy(dtype=float)
            # Base portion ~ 220g per meal, scaled so total matches target_intake
            base_grams = np.array([180.0, 280.0, 110.0, 260.0])
            raw_total_kcal = float(np.sum((raw_energy_per_100g * base_grams) / 100.0))
            scale = np.clip(target_intake / max(raw_total_kcal, 200.0), 0.45, 2.2)
            grams = np.round(base_grams * scale, 1)

            day_nutrients = {col: 0.0 for col in NUTRIENT_COLS}
            meals = ["breakfast", "lunch", "snack", "dinner"]
            for m_i, (_, f_row) in enumerate(chosen.iterrows()):
                qty_g = float(grams[m_i])
                if day_idx % 14 == 0:
                    # Keep SQLite food_logs compact while preserving full nutrient totals
                    food_rows.append(
                        {
                            "person_id": person_id,
                            "log_date": cur_date,
                            "meal_type": meals[m_i],
                            "food_code": str(f_row["food_code"]),
                            "food_name": str(f_row["food_name"]),
                            "quantity_g": qty_g,
                        }
                    )
                for col in NUTRIENT_COLS:
                    day_nutrients[col] += float(f_row[col]) * (qty_g / 100.0)

            day_nutrients = {col: round(val, 2) for col, val in day_nutrients.items()}
            nutrient_rows.append({"person_id": person_id, "log_date": cur_date, **day_nutrients})
            activity_rows.append(
                {
                    "person_id": person_id,
                    "log_date": cur_date,
                    "steps": steps,
                    "walking_min": walking_min,
                    "sedentary_hours": sedentary_h,
                    "estimated_tdee_kcal": tdee_kcal,
                }
            )

            # Update latent true weight via dynamic energy balance (~7700 kcal/kg)
            energy_balance = day_nutrients["energy_kcal"] - tdee_kcal
            current_weight = float(np.clip(current_weight + (energy_balance / 7700.0), 38.0, 145.0))

            # Record measured weight at day 0 and every 7 days (with scale noise)
            if day_idx % 7 == 0:
                measured_w = round(float(current_weight + rng.normal(0, 0.2)), 2)
                bmi_res = assess_bmi(measured_w, height_cm, age)
                measurement_rows.append(
                    {
                        "person_id": person_id,
                        "measure_date": cur_date,
                        "weight_kg": measured_w,
                        "bmi": bmi_res.bmi,
                        "bmi_category": bmi_res.category,
                        "is_synthetic": 1,
                    }
                )

    profiles_df = pd.DataFrame(profiles_rows)
    nutrients_df = pd.DataFrame(nutrient_rows)
    activity_df = pd.DataFrame(activity_rows)
    workouts_df = pd.DataFrame(workout_rows)
    measurements_df = pd.DataFrame(measurement_rows)
    food_df = pd.DataFrame(food_rows)

    # Save to SQLite
    if db_path.exists():
        db_path.unlink()
    conn = init_sqlite_db(db_path)
    profiles_df.to_sql("profiles", conn, if_exists="append", index=False)
    food_df.to_sql("food_logs", conn, if_exists="append", index=False)
    nutrients_df.to_sql("daily_nutrients", conn, if_exists="append", index=False)
    workouts_df.to_sql("workout_logs", conn, if_exists="append", index=False)
    activity_df.to_sql("daily_activity", conn, if_exists="append", index=False)
    measurements_df.to_sql("health_measurements", conn, if_exists="append", index=False)
    conn.close()

    # Build merged daily panel for ML pipeline
    w_agg = (
        workouts_df.groupby(["person_id", "log_date"], as_index=False)
        .agg(workout_min=("duration_min", "sum"))
    )
    panel = (
        nutrients_df.merge(activity_df, on=["person_id", "log_date"], how="inner")
        .merge(w_agg, on=["person_id", "log_date"], how="left")
        .merge(profiles_df, on="person_id", how="inner")
        .merge(
            measurements_df[["person_id", "measure_date", "weight_kg", "bmi", "bmi_category"]],
            left_on=["person_id", "log_date"],
            right_on=["person_id", "measure_date"],
            how="left",
        )
    )
    panel["workout_min"] = panel["workout_min"].fillna(0.0)
    panel = panel.drop(columns=["measure_date"])

    output_dir.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(output_dir / "daily_panel.parquet", index=False)
    return panel


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic longitudinal PoshanAI data.")
    parser.add_argument("--persons", type=int, default=250)
    parser.add_argument("--days", type=int, default=112)
    parser.add_argument("--seed", type=int, default=RANDOM_SEED)
    args = parser.parse_args()
    panel = generate_synthetic_dataset(n_persons=args.persons, n_days=args.days, seed=args.seed)
    print(f"Generated {len(panel)} daily records for {args.persons} synthetic persons.")


if __name__ == "__main__":
    main()
