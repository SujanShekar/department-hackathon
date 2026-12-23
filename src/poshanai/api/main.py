"""FastAPI backend serving nutrition assessment, projections, and what-if simulations."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from poshanai.calculations.anthropometry import assess_bmi
from poshanai.calculations.energy import estimate_daily_expenditure
from poshanai.calculations.nutrients import (
    FoodLogEntry,
    INDBCatalog,
    aggregate_daily_nutrients,
    compare_with_icmr_nin,
)
from poshanai.config import HORIZONS_WEEKS, ROOT_DIR
from poshanai.models.features import CLUSTER_FEATURE_COLS, FEATURE_COLS

ARTIFACTS_DIR = ROOT_DIR / "models_artifacts"
DISCLAIMER = "Estimates from synthetic data for educational decision support only; not medical advice."

app = FastAPI(
    title="PoshanAI Module 2 API",
    description="Individual nutrition assessment and 4/8/12-week synthetic-data projections (India, ages 18-45).",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class FoodItemInput(BaseModel):
    food_name: str
    quantity_g: float = Field(..., gt=0, le=3000)
    meal_type: Literal["breakfast", "lunch", "dinner", "snack"] = "lunch"
    food_code: str | None = None


class AssessmentRequest(BaseModel):
    age: int = Field(..., ge=18, le=45)
    sex: Literal["male", "female"]
    height_cm: float = Field(..., ge=120.0, le=220.0)
    weight_kg: float = Field(..., ge=30.0, le=200.0)
    diet_preference: Literal["vegetarian", "non-vegetarian", "eggetarian", "vegan"] = "vegetarian"
    food_logs: list[FoodItemInput] = Field(..., min_length=1)
    workout_type: str = "walking"
    workout_minutes: float = Field(0.0, ge=0.0, le=240.0)
    workout_intensity: Literal["light", "moderate", "vigorous"] = "moderate"
    workout_days_per_week: int = Field(0, ge=0, le=7)
    steps: int = Field(5500, ge=0, le=40000)
    sedentary_hours: float = Field(8.0, ge=0.0, le=20.0)


@lru_cache(maxsize=1)
def get_catalog() -> INDBCatalog:
    return INDBCatalog.from_excel()


@lru_cache(maxsize=1)
def load_model_bundle(artifacts_dir: Path = ARTIFACTS_DIR) -> dict:
    reg_models = {}
    for w in HORIZONS_WEEKS:
        matches = sorted(artifacts_dir.glob(f"weight_{w}w_*.joblib"))
        if matches:
            reg_models[w] = joblib.load(matches[0])

    clf_matches = sorted(artifacts_dir.glob("weight_class_12w_*.joblib"))
    clf_bundle = joblib.load(clf_matches[0]) if clf_matches else None

    cluster_path = artifacts_dir / "diet_activity_kmeans.joblib"
    cluster_bundle = joblib.load(cluster_path) if cluster_path.exists() else None

    return {
        "regression": reg_models,
        "classification": clf_bundle,
        "clustering": cluster_bundle,
    }


def _predict_scenario(
    req: AssessmentRequest,
    intake_totals: dict[str, float],
    tdee_kcal: float,
    avg_workout_min: float,
    steps: int,
    sedentary_hours: float,
    bundle: dict,
) -> dict:
    bmi_res = assess_bmi(req.weight_kg, req.height_cm, req.age)
    row = {
        "age": req.age,
        "sex_male": 1 if req.sex == "male" else 0,
        "height_cm": req.height_cm,
        "current_weight_kg": req.weight_kg,
        "current_bmi": bmi_res.bmi,
        "avg_intake_kcal": intake_totals["energy_kcal"],
        "avg_protein_g": intake_totals["protein_g"],
        "avg_carb_g": intake_totals["carb_g"],
        "avg_fat_g": intake_totals["fat_g"],
        "avg_fibre_g": intake_totals["fibre_g"],
        "avg_tdee_kcal": tdee_kcal,
        "avg_energy_balance_kcal": round(intake_totals["energy_kcal"] - tdee_kcal, 2),
        "avg_workout_min": avg_workout_min,
        "avg_steps": steps,
        "avg_sedentary_hours": sedentary_hours,
    }
    X_df = pd.DataFrame([row])[FEATURE_COLS]

    projections = {}
    for w, reg in bundle["regression"].items():
        mid = float(reg["model"].predict(X_df)[0])
        hw = float(reg["q90_half_width_kg"])
        projections[f"{w}w"] = {
            "horizon_weeks": w,
            "weight_low_kg": round(mid - hw, 2),
            "weight_mid_kg": round(mid, 2),
            "weight_high_kg": round(mid + hw, 2),
            "bmi_mid": round(mid / ((req.height_cm / 100.0) ** 2), 2),
        }

    weight_class = "unknown"
    if bundle["classification"] is not None:
        weight_class = str(bundle["classification"]["model"].predict(X_df)[0])

    cluster_info = {"cluster_id": -1, "description": "Clustering model not loaded."}
    if bundle["clustering"] is not None:
        X_clust = pd.DataFrame([row])[CLUSTER_FEATURE_COLS]
        cid = int(bundle["clustering"]["pipeline"].predict(X_clust)[0])
        cluster_info = {
            "cluster_id": cid,
            "description": bundle["clustering"]["descriptions"].get(cid, ""),
        }

    return {
        "estimated_intake_kcal": round(intake_totals["energy_kcal"], 1),
        "estimated_tdee_kcal": round(tdee_kcal, 1),
        "energy_balance_kcal": round(intake_totals["energy_kcal"] - tdee_kcal, 1),
        "projections": projections,
        "weight_class_12w": weight_class,
        "cluster": cluster_info,
    }


@app.get("/health")
def health() -> dict:
    bundle = load_model_bundle()
    return {
        "status": "ok",
        "regression_horizons": sorted(bundle["regression"].keys()),
        "classification_loaded": bundle["classification"] is not None,
        "clustering_loaded": bundle["clustering"] is not None,
    }


@app.get("/foods")
def list_foods(q: str = Query("", description="Optional food search query"), limit: int = 50) -> list[dict]:
    catalog = get_catalog()
    df = catalog.df
    if q.strip():
        mask = df["food_name_lower"].str.contains(q.strip().lower(), regex=False)
        df = df[mask]
    return df.head(limit)[["food_code", "food_name", "servings_unit", "energy_kcal"]].to_dict(orient="records")


@app.post("/assess")
def assess_individual(req: AssessmentRequest) -> dict:
    catalog = get_catalog()
    bundle = load_model_bundle()
    if not bundle["regression"]:
        raise HTTPException(status_code=503, detail="Trained models not found. Run training first.")

    entries = [
        FoodLogEntry(
            food_name=item.food_name,
            quantity_g=item.quantity_g,
            meal_type=item.meal_type,
            food_code=item.food_code,
        )
        for item in req.food_logs
    ]
    try:
        daily_totals = aggregate_daily_nutrients(entries, catalog)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    bmi_res = assess_bmi(req.weight_kg, req.height_cm, req.age)
    energy_res = estimate_daily_expenditure(
        weight_kg=req.weight_kg,
        height_cm=req.height_cm,
        age_years=req.age,
        sex=req.sex,
        activity_type=req.workout_type,
        workout_duration_min=req.workout_minutes,
        workout_intensity=req.workout_intensity,
        workout_days_per_week=req.workout_days_per_week,
        steps=req.steps,
        sedentary_hours=req.sedentary_hours,
    )
    comparisons = compare_with_icmr_nin(
        daily_totals=daily_totals,
        sex=req.sex,
        weight_kg=req.weight_kg,
        activity_tier=energy_res.activity_tier,
    )

    avg_workout_min = round(req.workout_minutes * (req.workout_days_per_week / 7.0), 2)

    # What-if scenarios:
    # 1. current
    current_sc = _predict_scenario(
        req, daily_totals, energy_res.tdee_kcal, avg_workout_min, req.steps, req.sedentary_hours, bundle
    )
    # 2. better_diet: -300 kcal excess (or closer to TDEE-250) with +15g protein & +6g fibre
    better_diet_totals = dict(daily_totals)
    better_diet_totals["energy_kcal"] = max(1200.0, daily_totals["energy_kcal"] - 280.0)
    better_diet_totals["protein_g"] = daily_totals["protein_g"] + 15.0
    better_diet_totals["fibre_g"] = daily_totals["fibre_g"] + 6.0
    better_diet_sc = _predict_scenario(
        req, better_diet_totals, energy_res.tdee_kcal, avg_workout_min, req.steps, req.sedentary_hours, bundle
    )
    # 3. more_exercise: +25 min/day workout or +3000 steps, -1.5h sedentary
    more_ex_energy = estimate_daily_expenditure(
        weight_kg=req.weight_kg,
        height_cm=req.height_cm,
        age_years=req.age,
        sex=req.sex,
        activity_type=req.workout_type,
        workout_duration_min=max(35.0, req.workout_minutes + 20.0),
        workout_intensity="moderate" if req.workout_intensity == "light" else req.workout_intensity,
        workout_days_per_week=max(5, req.workout_days_per_week),
        steps=min(18000, req.steps + 3000),
        sedentary_hours=max(3.0, req.sedentary_hours - 1.5),
    )
    more_ex_avg_min = round(max(35.0, req.workout_minutes + 20.0) * (max(5, req.workout_days_per_week) / 7.0), 2)
    more_ex_sc = _predict_scenario(
        req,
        daily_totals,
        more_ex_energy.tdee_kcal,
        more_ex_avg_min,
        min(18000, req.steps + 3000),
        max(3.0, req.sedentary_hours - 1.5),
        bundle,
    )
    # 4. both
    both_sc = _predict_scenario(
        req,
        better_diet_totals,
        more_ex_energy.tdee_kcal,
        more_ex_avg_min,
        min(18000, req.steps + 3000),
        max(3.0, req.sedentary_hours - 1.5),
        bundle,
    )

    return {
        "disclaimer": DISCLAIMER,
        "current_assessment": {
            "bmi": bmi_res.bmi,
            "bmi_category": bmi_res.category,
            "bmi_standard": bmi_res.cut_off_standard,
            "bmr_kcal": energy_res.bmr_kcal,
            "workout_kcal": energy_res.workout_kcal,
            "neat_steps_kcal": energy_res.neat_steps_kcal,
            "estimated_tdee_kcal": energy_res.tdee_kcal,
            "activity_tier": energy_res.activity_tier,
            "daily_nutrients": daily_totals,
            "icmr_nin_comparison": [c.__dict__ for c in comparisons],
        },
        "what_if_scenarios": {
            "current": current_sc,
            "better_diet": better_diet_sc,
            "more_exercise": more_ex_sc,
            "both": both_sc,
        },
    }
