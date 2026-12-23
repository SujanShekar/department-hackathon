export type MealType = "breakfast" | "lunch" | "dinner" | "snack";
export type SexType = "male" | "female";
export type DietPreference = "vegetarian" | "non-vegetarian" | "eggetarian" | "vegan";
export type WorkoutIntensity = "light" | "moderate" | "vigorous";
export type ScenarioKey = "current" | "better_diet" | "more_exercise" | "both";
export type AvatarBodyCategory = "Slim" | "Fit" | "Built / Muscular" | "Obese";

export interface INDBFoodItem {
  food_code: string;
  food_name: string;
  servings_unit: string | null;
  energy_kcal: number;
}

export interface FoodLogPayloadItem {
  food_name: string;
  quantity_g: number;
  meal_type: MealType;
  food_code?: string;
}

export interface Mod2AssessmentRequest {
  age: number;
  sex: SexType;
  height_cm: number;
  weight_kg: number;
  diet_preference: DietPreference;
  food_logs: FoodLogPayloadItem[];
  workout_type: string;
  workout_minutes: number;
  workout_intensity: WorkoutIntensity;
  workout_days_per_week: number;
  steps: number;
  sedentary_hours: number;
}

export interface NutrientComparisonRow {
  nutrient: string;
  intake: number;
  reference_rda: number;
  pct_of_rda: number;
  gap: number;
  status: string;
}

export interface HorizonProjection {
  horizon_weeks: number;
  weight_low_kg: number;
  weight_mid_kg: number;
  weight_high_kg: number;
  bmi_mid: number;
}

export interface ScenarioPrediction {
  estimated_intake_kcal: number;
  estimated_tdee_kcal: number;
  energy_balance_kcal: number;
  projections: Record<"4w" | "8w" | "12w", HorizonProjection>;
  weight_class_12w: string;
  cluster: {
    cluster_id: number;
    description: string;
  };
}

export interface Mod2AssessmentResponse {
  disclaimer: string;
  current_assessment: {
    bmi: number;
    bmi_category: string;
    bmi_standard: string;
    bmr_kcal: number;
    workout_kcal: number;
    neat_steps_kcal: number;
    estimated_tdee_kcal: number;
    activity_tier: string;
    daily_nutrients: Record<string, number>;
    icmr_nin_comparison: NutrientComparisonRow[];
  };
  what_if_scenarios: Record<ScenarioKey, ScenarioPrediction>;
}

export function visualBmiBand(bmi: number): string {
  if (bmi < 18.5) return "Underweight";
  if (bmi < 23.0) return "Normal";
  if (bmi < 25.0) return "Overweight";
  return "Obese";
}

export function mapAssessmentToAvatarProfile(params: {
  sex: SexType;
  bmi: number | null;
  bmiCategory: string | null;
  activityTier: string | null;
  workoutMinutes: number;
  workoutDaysPerWeek: number;
  workoutType: string;
}): { category: AvatarBodyCategory; explanation: string; isFallback: boolean } {
  const { sex, bmi, bmiCategory, activityTier, workoutMinutes, workoutDaysPerWeek, workoutType } = params;
  if (bmi === null || !bmiCategory) {
    return {
      category: "Fit",
      explanation: "Awaiting backend assessment. Showing default balanced avatar.",
      isFallback: true,
    };
  }

  const tier = (activityTier || "sedentary").toLowerCase();
  const isStrengthOrHigh =
    ["gym", "weights", "sports", "running", "cycling"].includes(workoutType.toLowerCase()) &&
    workoutMinutes >= 35 &&
    workoutDaysPerWeek >= 3;

  if (bmiCategory === "Underweight") {
    return {
      category: "Slim",
      explanation: `Mapped to Slim (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory} by Asian-Indian cut-offs), indicating a leaner frame.`,
      isFallback: false,
    };
  }

  if (bmiCategory === "Normal") {
    if (tier === "heavy" || (isStrengthOrHigh && bmi >= 21.0)) {
      return {
        category: "Built / Muscular",
        explanation: `Mapped to Built / Muscular (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory}) paired with regular ${workoutType} (${workoutMinutes} min, ${workoutDaysPerWeek} days/wk).`,
        isFallback: false,
      };
    }
    if (tier === "sedentary" && bmi < 19.8) {
      return {
        category: "Slim",
        explanation: `Mapped to Slim (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory}) with a ${tier} activity tier.`,
        isFallback: false,
      };
    }
    return {
      category: "Fit",
      explanation: `Mapped to Fit (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory}) with balanced ${tier} activity.`,
      isFallback: false,
    };
  }

  if (bmiCategory === "Overweight") {
    if ((tier === "moderate" || tier === "heavy") && isStrengthOrHigh) {
      return {
        category: "Built / Muscular",
        explanation: `Mapped to Built / Muscular (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory}), while frequent ${workoutType} (${workoutDaysPerWeek} days/wk) indicates higher lean-mass contribution.`,
        isFallback: false,
      };
    }
    if ((tier === "moderate" || tier === "heavy") && bmi < 23.8) {
      return {
        category: "Fit",
        explanation: `Mapped to Fit (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory}) with an active ${tier} routine.`,
        isFallback: false,
      };
    }
    return {
      category: "Obese",
      explanation: `Mapped to Obese (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory}) with a ${tier} activity pattern. Visual category only, not a medical diagnosis.`,
      isFallback: false,
    };
  }

  if (tier === "heavy" && isStrengthOrHigh && bmi < 27.5) {
    return {
      category: "Built / Muscular",
      explanation: `Mapped to Built / Muscular (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory}), paired with heavy ${workoutType} training.`,
      isFallback: false,
    };
  }

  return {
    category: "Obese",
    explanation: `Mapped to Obese (illustrative): backend BMI is ${bmi} kg/m² (${bmiCategory} by Asian-Indian cut-offs). Visual category only, not a medical diagnosis.`,
    isFallback: false,
  };
}

export async function fetchMod2Foods(query = ""): Promise<INDBFoodItem[]> {
  const qs = new URLSearchParams({ q: query, limit: "1100" }).toString();
  const res = await fetch(`/api/mod2/foods?${qs}`);
  if (!res.ok) throw new Error(`Module 2 foods API error (${res.status})`);
  return (await res.json()) as INDBFoodItem[];
}

export async function runMod2Assessment(payload: Mod2AssessmentRequest): Promise<Mod2AssessmentResponse> {
  const res = await fetch("/api/mod2/assess", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Assessment failed (${res.status})`);
  }
  return (await res.json()) as Mod2AssessmentResponse;
}
