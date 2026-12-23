"""Estimated energy expenditure (BMR, workout METs, NEAT/steps) for adults 18-45."""

from __future__ import annotations

from dataclasses import dataclass

# Compendium of Physical Activities approximate METs by activity type and intensity.
ACTIVITY_METS: dict[str, dict[str, float]] = {
    "walking": {"light": 2.8, "moderate": 3.5, "vigorous": 4.5},
    "running": {"light": 6.0, "moderate": 8.3, "vigorous": 10.5},
    "cycling": {"light": 4.0, "moderate": 6.8, "vigorous": 10.0},
    "swimming": {"light": 4.8, "moderate": 7.0, "vigorous": 9.8},
    "gym": {"light": 3.5, "moderate": 5.0, "vigorous": 6.5},
    "weights": {"light": 3.0, "moderate": 5.0, "vigorous": 6.0},
    "yoga": {"light": 2.3, "moderate": 3.0, "vigorous": 4.0},
    "sports": {"light": 4.5, "moderate": 6.5, "vigorous": 8.5},
    "household": {"light": 2.2, "moderate": 3.0, "vigorous": 3.8},
}


@dataclass(frozen=True)
class EnergyAssessment:
    """Estimated daily energy expenditure breakdown (not an exact measurement)."""

    bmr_kcal: float
    workout_kcal: float
    neat_steps_kcal: float
    tdee_kcal: float
    activity_tier: str


def calculate_bmr_mifflin(weight_kg: float, height_cm: float, age_years: int, sex: str) -> float:
    """Calculate Basal Metabolic Rate using Mifflin-St Jeor equation (kcal/day)."""
    if weight_kg <= 0 or height_cm <= 0:
        raise ValueError("weight_kg and height_cm must be positive.")
    if not (18 <= age_years <= 45):
        raise ValueError("Target adult age range is 18-45 years.")
    sex_norm = sex.strip().lower()
    if sex_norm not in {"male", "female", "m", "f"}:
        raise ValueError("sex must be 'male' or 'female'.")

    base = 10.0 * weight_kg + 6.25 * height_cm - 5.0 * age_years
    bmr = base + 5.0 if sex_norm in {"male", "m"} else base - 161.0
    return round(bmr, 1)


def calculate_workout_kcal(
    weight_kg: float,
    activity_type: str,
    duration_min: float,
    intensity: str,
) -> float:
    """Estimate net workout calories above resting BMR: (MET - 1) * weight_kg * hours."""
    if duration_min <= 0:
        return 0.0
    act = activity_type.strip().lower()
    inten = intensity.strip().lower()
    mets_map = ACTIVITY_METS.get(act, {"light": 3.0, "moderate": 4.5, "vigorous": 6.5})
    met = mets_map.get(inten, mets_map["moderate"])
    net_kcal = max(met - 1.0, 0.5) * weight_kg * (duration_min / 60.0)
    return round(net_kcal, 1)


def calculate_neat_kcal(
    weight_kg: float,
    steps: int,
    sedentary_hours: float,
    bmr_kcal: float,
) -> float:
    """Estimate non-exercise activity thermogenesis (NEAT) from steps and sedentary time.

    Base NEAT is ~15% of BMR, adjusted down for high sedentary hours (>8h) and
    augmented by step count (~0.04 kcal * (weight_kg / 65) per step).
    """
    steps_clamped = max(0, steps)
    sedentary_clamped = max(0.0, min(sedentary_hours, 20.0))
    step_kcal = steps_clamped * 0.04 * (weight_kg / 65.0)
    sedentary_penalty = max(0.0, sedentary_clamped - 8.0) * 12.0
    base_neat = 0.15 * bmr_kcal
    return round(max(60.0, base_neat + step_kcal - sedentary_penalty), 1)


def infer_icmr_activity_tier(
    steps: int,
    weekly_workout_minutes: float,
    sedentary_hours: float,
) -> str:
    """Map daily steps, weekly workout minutes, and sedentary hours to ICMR-NIN activity tier."""
    if weekly_workout_minutes >= 300 or steps >= 11000:
        return "heavy"
    if weekly_workout_minutes >= 120 or (steps >= 7000 and sedentary_hours <= 8.0):
        return "moderate"
    return "sedentary"


def estimate_daily_expenditure(
    weight_kg: float,
    height_cm: float,
    age_years: int,
    sex: str,
    activity_type: str = "walking",
    workout_duration_min: float = 0.0,
    workout_intensity: str = "moderate",
    workout_days_per_week: float = 0.0,
    steps: int = 5000,
    sedentary_hours: float = 8.0,
) -> EnergyAssessment:
    """Estimate average daily TDEE (BMR + amortized workout + NEAT + 10% TEF)."""
    bmr = calculate_bmr_mifflin(weight_kg, height_cm, age_years, sex)
    single_session_kcal = calculate_workout_kcal(
        weight_kg=weight_kg,
        activity_type=activity_type,
        duration_min=workout_duration_min,
        intensity=workout_intensity,
    )
    avg_daily_workout_kcal = round(single_session_kcal * (max(0.0, min(workout_days_per_week, 7.0)) / 7.0), 1)
    neat = calculate_neat_kcal(weight_kg, steps, sedentary_hours, bmr)
    # Include ~10% Thermic Effect of Food (TEF) on top of BMR + activity.
    tdee = round((bmr + avg_daily_workout_kcal + neat) * 1.10, 1)
    weekly_mins = max(0.0, workout_duration_min) * max(0.0, min(workout_days_per_week, 7.0))
    tier = infer_icmr_activity_tier(steps=steps, weekly_workout_minutes=weekly_mins, sedentary_hours=sedentary_hours)
    return EnergyAssessment(
        bmr_kcal=bmr,
        workout_kcal=avg_daily_workout_kcal,
        neat_steps_kcal=neat,
        tdee_kcal=tdee,
        activity_tier=tier,
    )
