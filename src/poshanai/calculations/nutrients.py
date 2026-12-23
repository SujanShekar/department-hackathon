"""INDB food nutrient lookup, meal/day aggregation, and ICMR-NIN gap comparison."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

from poshanai.config import ICMR_NIN_REF_PATH, INDB_LOCAL_PATH

NUTRIENT_COLS = (
    "energy_kcal",
    "protein_g",
    "carb_g",
    "fat_g",
    "fibre_g",
    "calcium_mg",
    "iron_mg",
    "zinc_mg",
    "vitc_mg",
)


@dataclass(frozen=True)
class FoodLogEntry:
    """Single logged food item with quantity in grams (or servings)."""

    food_name: str
    quantity_g: float
    meal_type: str = "lunch"
    food_code: str | None = None


@dataclass(frozen=True)
class NutrientComparison:
    """Intake vs. ICMR-NIN 2020/2024 reference requirement for one nutrient."""

    nutrient: str
    intake: float
    reference_rda: float
    pct_of_rda: float
    gap: float
    status: str


class INDBCatalog:
    """In-memory lookup for Indian Nutrient Databank (INDB) foods & recipes."""

    def __init__(self, df: pd.DataFrame) -> None:
        self.df = df.copy()
        self.df["food_name_lower"] = self.df["food_name"].astype(str).str.strip().str.lower()
        self.df["food_code_upper"] = self.df["food_code"].astype(str).str.strip().str.upper()

    @classmethod
    def from_excel(cls, path: Path = INDB_LOCAL_PATH) -> "INDBCatalog":
        if not path.exists():
            raise FileNotFoundError(f"INDB file not found at {path}")
        df = pd.read_excel(path, sheet_name="Nutrient Data")
        for col in NUTRIENT_COLS:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        return cls(df)

    def lookup(self, food_name: str | None = None, food_code: str | None = None) -> pd.Series:
        """Find a food row by exact code or exact/partial food name."""
        if food_code:
            code_u = food_code.strip().upper()
            match = self.df[self.df["food_code_upper"] == code_u]
            if not match.empty:
                return match.iloc[0]

        if food_name:
            name_l = food_name.strip().lower()
            exact = self.df[self.df["food_name_lower"] == name_l]
            if not exact.empty:
                return exact.iloc[0]
            partial = self.df[self.df["food_name_lower"].str.contains(name_l, regex=False)]
            if not partial.empty:
                return partial.iloc[0]

        raise KeyError(f"Food not found in INDB: name={food_name!r}, code={food_code!r}")

    def list_foods(self, limit: int | None = None) -> list[dict[str, object]]:
        """Return food_code, food_name, servings_unit, and per-100g energy_kcal."""
        subset = self.df if limit is None else self.df.head(limit)
        return subset[["food_code", "food_name", "servings_unit", "energy_kcal"]].to_dict(
            orient="records"
        )


def load_icmr_nin_references(path: Path = ICMR_NIN_REF_PATH) -> dict:
    """Load verified ICMR-NIN 2020/2024 adult reference requirements."""
    if not path.exists():
        raise FileNotFoundError(f"ICMR-NIN reference file not found at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def calculate_entry_nutrients(entry: FoodLogEntry, catalog: INDBCatalog) -> dict[str, float]:
    """Compute deterministic nutrient amounts for one food entry (per 100g scaling)."""
    if entry.quantity_g < 0:
        raise ValueError("quantity_g cannot be negative.")
    row = catalog.lookup(food_name=entry.food_name, food_code=entry.food_code)
    factor = entry.quantity_g / 100.0
    return {col: round(float(row[col]) * factor, 3) for col in NUTRIENT_COLS}


def aggregate_daily_nutrients(
    entries: Iterable[FoodLogEntry],
    catalog: INDBCatalog,
) -> dict[str, float]:
    """Sum nutrients across all food entries logged for a day."""
    totals = {col: 0.0 for col in NUTRIENT_COLS}
    for entry in entries:
        item_nutrients = calculate_entry_nutrients(entry, catalog)
        for col in NUTRIENT_COLS:
            totals[col] += item_nutrients[col]
    return {col: round(val, 2) for col, val in totals.items()}


def compare_with_icmr_nin(
    daily_totals: dict[str, float],
    sex: str,
    weight_kg: float,
    activity_tier: str = "sedentary",
    references: dict | None = None,
) -> list[NutrientComparison]:
    """Compare daily nutrient intake against ICMR-NIN 2020/2024 adult requirements."""
    refs = references or load_icmr_nin_references()
    sex_norm = sex.strip().lower()
    if sex_norm not in {"male", "female", "m", "f"}:
        raise ValueError("sex must be 'male' or 'female'.")
    tier = activity_tier.strip().lower()
    if tier not in {"sedentary", "moderate", "heavy"}:
        tier = "sedentary"

    group = refs["adult_male"] if sex_norm in {"male", "m"} else refs["adult_female"]
    protein_rda = round(refs["protein_g_per_kg"]["rda"] * weight_kg, 1)
    energy_rda = float(group["energy_kcal"][tier])
    fibre_rda = round(refs["fibre_g_per_2000_kcal"] * (energy_rda / 2000.0), 1)

    target_map = {
        "energy_kcal": energy_rda,
        "protein_g": protein_rda,
        "fibre_g": fibre_rda,
        "calcium_mg": float(group["calcium_mg"]),
        "iron_mg": float(group["iron_mg"]),
        "zinc_mg": float(group["zinc_mg"]),
        "vitc_mg": float(group["vitc_mg"]),
    }

    comparisons: list[NutrientComparison] = []
    for nutrient, rda in target_map.items():
        intake = float(daily_totals.get(nutrient, 0.0))
        pct = round((intake / rda) * 100.0, 1) if rda > 0 else 0.0
        gap = round(intake - rda, 2)
        if pct < 75.0:
            status = "Below reference (<75% RDA)"
        elif pct <= 120.0:
            status = "Near reference (75-120% RDA)"
        else:
            status = "Above reference (>120% RDA)"
        comparisons.append(
            NutrientComparison(
                nutrient=nutrient,
                intake=round(intake, 2),
                reference_rda=rda,
                pct_of_rda=pct,
                gap=gap,
                status=status,
            )
        )
    return comparisons
