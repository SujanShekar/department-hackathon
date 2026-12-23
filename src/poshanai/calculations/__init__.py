"""Pure deterministic nutrition, anthropometry, and energy calculations."""

from poshanai.calculations.anthropometry import (
    BMIResult,
    assess_bmi,
    calculate_bmi,
    classify_bmi_asian_indian,
)
from poshanai.calculations.energy import (
    EnergyAssessment,
    calculate_bmr_mifflin,
    calculate_neat_kcal,
    calculate_workout_kcal,
    estimate_daily_expenditure,
    infer_icmr_activity_tier,
)
from poshanai.calculations.nutrients import (
    NUTRIENT_COLS,
    FoodLogEntry,
    INDBCatalog,
    NutrientComparison,
    aggregate_daily_nutrients,
    calculate_entry_nutrients,
    compare_with_icmr_nin,
    load_icmr_nin_references,
)

__all__ = [
    "BMIResult",
    "EnergyAssessment",
    "FoodLogEntry",
    "INDBCatalog",
    "NUTRIENT_COLS",
    "NutrientComparison",
    "aggregate_daily_nutrients",
    "assess_bmi",
    "calculate_bmi",
    "calculate_bmr_mifflin",
    "calculate_entry_nutrients",
    "calculate_neat_kcal",
    "calculate_workout_kcal",
    "classify_bmi_asian_indian",
    "compare_with_icmr_nin",
    "estimate_daily_expenditure",
    "infer_icmr_activity_tier",
    "load_icmr_nin_references",
]
