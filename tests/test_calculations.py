"""Unit tests for Phase 1 deterministic calculations."""

import pytest

from poshanai.calculations.anthropometry import assess_bmi, calculate_bmi, classify_bmi_asian_indian
from poshanai.calculations.energy import (
    calculate_bmr_mifflin,
    calculate_workout_kcal,
    estimate_daily_expenditure,
)
from poshanai.calculations.nutrients import (
    FoodLogEntry,
    INDBCatalog,
    aggregate_daily_nutrients,
    compare_with_icmr_nin,
)


def test_bmi_asian_indian_cutoffs():
    assert calculate_bmi(65.0, 170.0) == 22.49
    assert classify_bmi_asian_indian(18.0, 25) == "Underweight"
    assert classify_bmi_asian_indian(22.5, 25) == "Normal"
    assert classify_bmi_asian_indian(23.5, 25) == "Overweight"
    assert classify_bmi_asian_indian(25.5, 25) == "Obese"
    res = assess_bmi(70.0, 170.0, 30)
    assert res.category == "Overweight"


def test_bmi_rejects_under_18():
    with pytest.raises(ValueError, match="under 18"):
        classify_bmi_asian_indian(20.0, 16)


def test_energy_expenditure():
    bmr_male = calculate_bmr_mifflin(65.0, 170.0, 30, "male")
    assert bmr_male == 1567.5
    workout = calculate_workout_kcal(65.0, "running", 30.0, "moderate")
    assert workout > 200.0
    est = estimate_daily_expenditure(
        weight_kg=65.0,
        height_cm=170.0,
        age_years=30,
        sex="male",
        activity_type="running",
        workout_duration_min=30.0,
        workout_intensity="moderate",
        workout_days_per_week=4,
        steps=8500,
        sedentary_hours=7.0,
    )
    assert est.tdee_kcal > est.bmr_kcal
    assert est.activity_tier == "moderate"


def test_indb_lookup_and_icmr_nin_comparison():
    catalog = INDBCatalog.from_excel()
    assert len(catalog.df) == 1014
    entries = [
        FoodLogEntry(food_name="Hot tea (Garam Chai)", quantity_g=200.0, meal_type="breakfast"),
        FoodLogEntry(food_name="Dal", quantity_g=250.0, meal_type="lunch"),
    ]
    totals = aggregate_daily_nutrients(entries, catalog)
    assert totals["energy_kcal"] > 0
    assert totals["protein_g"] > 0

    comps = compare_with_icmr_nin(totals, sex="male", weight_kg=65.0, activity_tier="sedentary")
    names = {c.nutrient for c in comps}
    assert {"energy_kcal", "protein_g", "calcium_mg", "iron_mg", "vitc_mg"}.issubset(names)
