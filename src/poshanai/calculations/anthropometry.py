"""Anthropometric calculations using Asian-Indian adult BMI cut-offs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BMIResult:
    """Result of an adult BMI calculation with Asian-Indian classification."""

    bmi: float
    category: str
    cut_off_standard: str = "Asian-Indian Consensus (Misra et al. / WHO Asia-Pacific)"


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    """Calculate Body Mass Index as weight (kg) / height (m)^2."""
    if weight_kg <= 0:
        raise ValueError("weight_kg must be positive.")
    if height_cm <= 0:
        raise ValueError("height_cm must be positive.")
    height_m = height_cm / 100.0
    return round(weight_kg / (height_m * height_m), 2)


def classify_bmi_asian_indian(bmi: float, age_years: int) -> str:
    """Classify adult (18-45) BMI using Asian-Indian cut-offs.

    Cut-offs:
      - < 18.5: Underweight
      - 18.5 - 22.9: Normal
      - 23.0 - 24.9: Overweight
      - >= 25.0: Obese
    """
    if age_years < 18:
        raise ValueError("Adult Asian-Indian BMI cut-offs must not be applied to individuals under 18.")
    if bmi <= 0:
        raise ValueError("bmi must be positive.")

    if bmi < 18.5:
        return "Underweight"
    if bmi < 23.0:
        return "Normal"
    if bmi < 25.0:
        return "Overweight"
    return "Obese"


def assess_bmi(weight_kg: float, height_cm: float, age_years: int) -> BMIResult:
    """Compute BMI and Asian-Indian category for an adult."""
    bmi = calculate_bmi(weight_kg=weight_kg, height_cm=height_cm)
    category = classify_bmi_asian_indian(bmi=bmi, age_years=age_years)
    return BMIResult(bmi=bmi, category=category)
