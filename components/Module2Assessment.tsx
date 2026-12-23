"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  ArrowLeft,
  ArrowRight,
  Plus,
  Trash2,
  UserCheck,
  Utensils,
} from "lucide-react";
import FitnessAvatar3D from "./FitnessAvatar3D";
import {
  type DietPreference,
  type FoodLogPayloadItem,
  type INDBFoodItem,
  type MealType,
  type Mod2AssessmentRequest,
  type Mod2AssessmentResponse,
  type ScenarioKey,
  type SexType,
  type WorkoutIntensity,
  fetchMod2Foods,
  mapAssessmentToAvatarProfile,
  runMod2Assessment,
  visualBmiBand,
} from "../lib/mod2-api";

interface FoodRowState extends FoodLogPayloadItem {
  id: number;
}

const SCENARIO_LABELS: Record<ScenarioKey, string> = {
  current: "Current condition",
  better_diet: "Better diet",
  more_exercise: "More exercise",
  both: "Better diet + more exercise",
};

const WORKOUT_TYPES = [
  "walking",
  "running",
  "cycling",
  "swimming",
  "gym",
  "weights",
  "yoga",
  "sports",
  "household",
];

const MEAL_OPTIONS: MealType[] = ["breakfast", "lunch", "dinner", "snack"];

export default function Module2Assessment() {
  const [step, setStep] = useState<"input" | "results">("input");
  const [foods, setFoods] = useState<INDBFoodItem[]>([]);
  const [foodsError, setFoodsError] = useState<string | null>(null);
  const [foodQuery, setFoodQuery] = useState("");

  // Form state (adults 18-45, India)
  const [age, setAge] = useState(28);
  const [sex, setSex] = useState<SexType>("male");
  const [heightCm, setHeightCm] = useState(170);
  const [weightKg, setWeightKg] = useState(72);
  const [dietPreference, setDietPreference] = useState<DietPreference>("vegetarian");
  const [workoutType, setWorkoutType] = useState("walking");
  const [workoutMinutes, setWorkoutMinutes] = useState(30);
  const [workoutIntensity, setWorkoutIntensity] = useState<WorkoutIntensity>("moderate");
  const [workoutDays, setWorkoutDays] = useState(3);
  const [steps, setSteps] = useState(6500);
  const [sedentaryHours, setSedentaryHours] = useState(8.5);

  const [nextRowId, setNextRowId] = useState(4);
  const [foodRows, setFoodRows] = useState<FoodRowState[]>([
    { id: 1, meal_type: "breakfast", food_name: "Hot tea (Garam Chai)", quantity_g: 200 },
    { id: 2, meal_type: "lunch", food_name: "Dal", quantity_g: 350 },
    { id: 3, meal_type: "dinner", food_name: "Chapati/Roti", quantity_g: 250 },
  ]);

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [result, setResult] = useState<Mod2AssessmentResponse | null>(null);

  // Results exploration state
  const [activeTab, setActiveTab] = useState<"nutrients" | "projections" | "energy">("nutrients");
  const [previewMode, setPreviewMode] = useState<"current" | "projected">("current");
  const [selectedScenario, setSelectedScenario] = useState<ScenarioKey>("current");
  const [selectedHorizon, setSelectedHorizon] = useState<4 | 8 | 12>(12);

  useEffect(() => {
    let active = true;
    fetchMod2Foods()
      .then((list) => {
        if (!active || !list.length) return;
        setFoods(list);
        const pick = (re: RegExp, fallback: number) =>
          list.find((f) => re.test(f.food_name))?.food_name ||
          list[Math.min(fallback, list.length - 1)].food_name;
        setFoodRows([
          { id: 1, meal_type: "breakfast", food_name: pick(/\b(chai|idli|poha|upma)\b/i, 0), quantity_g: 200 },
          { id: 2, meal_type: "lunch", food_name: pick(/\b(dal|khichdi|sambar)\b/i, 10), quantity_g: 350 },
          { id: 3, meal_type: "dinner", food_name: pick(/\b(roti|chapati|phulka)\b/i, 20), quantity_g: 250 },
        ]);
      })
      .catch((err) => {
        if (active) {
          setFoodsError(
            err instanceof Error ? err.message : "Module 2 assessment service unavailable."
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const filteredFoods = useMemo(() => {
    const q = foodQuery.trim().toLowerCase();
    if (!q) return foods;
    return foods.filter((f) => f.food_name.toLowerCase().includes(q));
  }, [foods, foodQuery]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitError(null);
    setSubmitting(true);
    try {
      const payload: Mod2AssessmentRequest = {
        age,
        sex,
        height_cm: heightCm,
        weight_kg: weightKg,
        diet_preference: dietPreference,
        food_logs: foodRows.map(({ meal_type, food_name, quantity_g }) => ({
          meal_type,
          food_name,
          quantity_g,
        })),
        workout_type: workoutType,
        workout_minutes: workoutMinutes,
        workout_intensity: workoutIntensity,
        workout_days_per_week: workoutDays,
        steps,
        sedentary_hours: sedentaryHours,
      };
      const res = await runMod2Assessment(payload);
      setResult(res);
      setPreviewMode("current");
      setStep("results");
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Failed to run assessment.");
    } finally {
      setSubmitting(false);
    }
  }

  function addFoodRow() {
    const defaultFood = foods[0]?.food_name || "Hot tea (Garam Chai)";
    setFoodRows((prev) => [
      ...prev,
      { id: nextRowId, meal_type: "snack", food_name: defaultFood, quantity_g: 150 },
    ]);
    setNextRowId((n) => n + 1);
  }

  function removeFoodRow(id: number) {
    setFoodRows((prev) => (prev.length > 1 ? prev.filter((r) => r.id !== id) : prev));
  }

  if (step === "input" || !result) {
    return (
      <form onSubmit={handleSubmit}>
        <div className="notice">
          <strong>Individual Assessment (Module 2 · India Ages 18–45):</strong> Nutrient
          values come deterministically from the Indian Nutrient Databank (INDB) and
          ICMR-NIN 2020/2024 references. Trajectory projections are estimates from synthetic
          data, not medical advice.
        </div>

        {foodsError && (
          <div className="notice">
            <strong>Backend Notice:</strong> {foodsError} (Make sure Module 2 FastAPI is
            running on port 8002: <code>uvicorn poshanai.api.main:app --port 8002</code>)
          </div>
        )}

        <div className="content-grid">
          <div style={{ display: "grid", gap: "16px", alignContent: "start" }}>
            <section className="surface content-card">
              <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 12 }}>
                <span className="title-icon">
                  <UserCheck size={19} />
                </span>
                <div>
                  <h2 style={{ margin: 0 }}>1. Personal Profile</h2>
                  <p style={{ margin: 0, fontSize: 12 }}>Indian adult anthropometric baseline</p>
                </div>
              </div>

              <div className="import-fields" style={{ gridTemplateColumns: "repeat(2, minmax(0, 1fr))" }}>
                <label>
                  Age (18–45 yrs)
                  <input
                    type="number"
                    min={18}
                    max={45}
                    value={age}
                    onChange={(e) => setAge(Number(e.target.value))}
                    required
                  />
                </label>
                <label>
                  Sex
                  <select value={sex} onChange={(e) => setSex(e.target.value as SexType)}>
                    <option value="male">Male</option>
                    <option value="female">Female</option>
                  </select>
                </label>
                <label>
                  Height (cm)
                  <input
                    type="number"
                    min={120}
                    max={220}
                    step={0.5}
                    value={heightCm}
                    onChange={(e) => setHeightCm(Number(e.target.value))}
                    required
                  />
                </label>
                <label>
                  Current Weight (kg)
                  <input
                    type="number"
                    min={30}
                    max={200}
                    step={0.5}
                    value={weightKg}
                    onChange={(e) => setWeightKg(Number(e.target.value))}
                    required
                  />
                </label>
              </div>
              <div className="import-fields" style={{ gridTemplateColumns: "1fr" }}>
                <label>
                  Dietary Preference
                  <select
                    value={dietPreference}
                    onChange={(e) => setDietPreference(e.target.value as DietPreference)}
                  >
                    <option value="vegetarian">Vegetarian</option>
                    <option value="non-vegetarian">Non-vegetarian</option>
                    <option value="eggetarian">Eggetarian</option>
                    <option value="vegan">Vegan</option>
                  </select>
                </label>
              </div>
            </section>

            <section className="surface content-card">
              <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 12 }}>
                <span className="title-icon">
                  <Activity size={19} />
                </span>
                <div>
                  <h2 style={{ margin: 0 }}>2. Workout &amp; Daily Activity</h2>
                  <p style={{ margin: 0, fontSize: 12 }}>Dedicated exercise + everyday movement</p>
                </div>
              </div>

              <div className="import-fields" style={{ gridTemplateColumns: "repeat(2, minmax(0, 1fr))" }}>
                <label>
                  Workout Type
                  <select value={workoutType} onChange={(e) => setWorkoutType(e.target.value)}>
                    {WORKOUT_TYPES.map((w) => (
                      <option key={w} value={w}>
                        {w.charAt(0).toUpperCase() + w.slice(1)}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Minutes / Session
                  <input
                    type="number"
                    min={0}
                    max={240}
                    step={5}
                    value={workoutMinutes}
                    onChange={(e) => setWorkoutMinutes(Number(e.target.value))}
                  />
                </label>
                <label>
                  Intensity
                  <select
                    value={workoutIntensity}
                    onChange={(e) => setWorkoutIntensity(e.target.value as WorkoutIntensity)}
                  >
                    <option value="light">Light</option>
                    <option value="moderate">Moderate</option>
                    <option value="vigorous">Vigorous</option>
                  </select>
                </label>
                <label>
                  Days / Week
                  <input
                    type="number"
                    min={0}
                    max={7}
                    value={workoutDays}
                    onChange={(e) => setWorkoutDays(Number(e.target.value))}
                  />
                </label>
                <label>
                  Daily Steps
                  <input
                    type="number"
                    min={0}
                    max={40000}
                    step={500}
                    value={steps}
                    onChange={(e) => setSteps(Number(e.target.value))}
                  />
                </label>
                <label>
                  Sedentary Hours / Day
                  <input
                    type="number"
                    min={0}
                    max={20}
                    step={0.5}
                    value={sedentaryHours}
                    onChange={(e) => setSedentaryHours(Number(e.target.value))}
                  />
                </label>
              </div>
            </section>
          </div>

          <div style={{ display: "grid", gap: "16px", alignContent: "start" }}>
            <section className="surface content-card">
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 10,
                  marginBottom: 12,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <span className="title-icon">
                    <Utensils size={19} />
                  </span>
                  <div>
                    <h2 style={{ margin: 0 }}>3. Daily Food Log (INDB)</h2>
                    <p style={{ margin: 0, fontSize: 12 }}>
                      {foods.length ? `${foods.length} Indian recipes loaded` : "Indian Nutrient Databank"}
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={addFoodRow}
                  style={{ display: "inline-flex", alignItems: "center", gap: 6 }}
                >
                  <Plus size={15} /> Add Item
                </button>
              </div>

              <div className="import-fields" style={{ gridTemplateColumns: "1fr", marginBottom: 8 }}>
                <label>
                  Filter Food List
                  <input
                    type="text"
                    placeholder="Type e.g. dal, dosa, idli, paneer, rice…"
                    value={foodQuery}
                    onChange={(e) => setFoodQuery(e.target.value)}
                  />
                </label>
              </div>

              <div style={{ display: "grid", gap: 10 }}>
                {foodRows.map((row) => {
                  const options = filteredFoods.length ? filteredFoods : foods;
                  const hasSelected = options.some((f) => f.food_name === row.food_name);
                  return (
                    <div
                      key={row.id}
                      style={{
                        display: "grid",
                        gridTemplateColumns: "110px minmax(0, 1fr) 90px 36px",
                        gap: 8,
                        alignItems: "end",
                      }}
                    >
                      <label style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 12, fontWeight: 600 }}>
                        Meal
                        <select
                          className="form-select"
                          style={{ marginTop: 0 }}
                          value={row.meal_type}
                          onChange={(e) =>
                            setFoodRows((prev) =>
                              prev.map((r) =>
                                r.id === row.id ? { ...r, meal_type: e.target.value as MealType } : r
                              )
                            )
                          }
                        >
                          {MEAL_OPTIONS.map((m) => (
                            <option key={m} value={m}>
                              {m}
                            </option>
                          ))}
                        </select>
                      </label>

                      <label style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 12, fontWeight: 600 }}>
                        Food Item
                        <select
                          className="form-select"
                          style={{ marginTop: 0 }}
                          value={row.food_name}
                          onChange={(e) =>
                            setFoodRows((prev) =>
                              prev.map((r) =>
                                r.id === row.id ? { ...r, food_name: e.target.value } : r
                              )
                            )
                          }
                        >
                          {!hasSelected && <option value={row.food_name}>{row.food_name}</option>}
                          {options.map((f) => (
                            <option key={f.food_code} value={f.food_name}>
                              {f.food_name}
                            </option>
                          ))}
                        </select>
                      </label>

                      <label style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 12, fontWeight: 600 }}>
                        Grams
                        <input
                          type="number"
                          min={1}
                          max={2500}
                          step={1}
                          value={row.quantity_g}
                          onChange={(e) =>
                            setFoodRows((prev) =>
                              prev.map((r) =>
                                r.id === row.id ? { ...r, quantity_g: Number(e.target.value) } : r
                              )
                            )
                          }
                          style={{
                            border: "1px solid var(--line)",
                            background: "#fff",
                            borderRadius: 7,
                            padding: 7,
                          }}
                        />
                      </label>

                      <button
                        type="button"
                        className="secondary-btn"
                        aria-label="Remove item"
                        disabled={foodRows.length <= 1}
                        onClick={() => removeFoodRow(row.id)}
                        style={{ padding: "8px", display: "grid", placeItems: "center" }}
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  );
                })}
              </div>
            </section>

            <section className="surface content-card">
              <p>
                Submit your personal profile, daily activity, and Indian food log to view
                nutrient gaps (ICMR-NIN 2020/2024), 4/8/12-week trajectory projections,
                and your interactive <strong>3D AI Fitness Avatar</strong>.
              </p>
              {submitError && (
                <div className="notice" style={{ marginTop: 12 }}>
                  {submitError}
                </div>
              )}
              <button
                type="submit"
                className="primary-btn"
                disabled={submitting || !!foodsError}
                style={{ width: "100%", marginTop: 14, padding: "12px 16px" }}
              >
                {submitting ? "Running Assessment…" : "Run Assessment & View 3D Profile"}
                <ArrowRight size={16} />
              </button>
            </section>
          </div>
        </div>
      </form>
    );
  }

  // Step 2: Results + 3D AI Fitness Avatar
  const curr = result.current_assessment;
  const scenarios = result.what_if_scenarios;
  const currSc = scenarios.current;
  const selectedSc = scenarios[selectedScenario];
  const selectedProj = selectedSc.projections[`${selectedHorizon}w`];

  const activeWeight = previewMode === "projected" ? selectedProj.weight_mid_kg : weightKg;
  const activeBmi = previewMode === "projected" ? selectedProj.bmi_mid : curr.bmi;
  const activeBmiCat =
    previewMode === "projected" ? visualBmiBand(activeBmi) : curr.bmi_category;
  const activeTier =
    previewMode === "projected" &&
    (selectedScenario === "more_exercise" || selectedScenario === "both")
      ? "moderate"
      : curr.activity_tier;
  const activeDays =
    previewMode === "projected" &&
    (selectedScenario === "more_exercise" || selectedScenario === "both")
      ? Math.max(5, workoutDays)
      : workoutDays;

  const avatarProfile = mapAssessmentToAvatarProfile({
    sex,
    bmi: activeBmi,
    bmiCategory: activeBmiCat,
    activityTier: activeTier,
    workoutMinutes,
    workoutDaysPerWeek: activeDays,
    workoutType,
  });

  const trajectoryChartData = [0, 4, 8, 12].map((w) => {
    if (w === 0) {
      return {
        week: "Now",
        current: weightKg,
        better_diet: weightKg,
        more_exercise: weightKg,
        both: weightKg,
      };
    }
    const key = `${w}w` as "4w" | "8w" | "12w";
    return {
      week: `${w}w`,
      current: scenarios.current.projections[key].weight_mid_kg,
      better_diet: scenarios.better_diet.projections[key].weight_mid_kg,
      more_exercise: scenarios.more_exercise.projections[key].weight_mid_kg,
      both: scenarios.both.projections[key].weight_mid_kg,
    };
  });

  return (
    <div>
      <div className="notice">
        <strong>Notice:</strong> {result.disclaimer}
      </div>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: 12,
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: 18,
        }}
      >
        <button
          type="button"
          className="secondary-btn"
          onClick={() => setStep("input")}
          style={{ display: "inline-flex", alignItems: "center", gap: 6 }}
        >
          <ArrowLeft size={15} /> Edit Inputs / New Assessment
        </button>

        <div
          className="surface"
          style={{
            padding: "8px 14px",
            borderRadius: 10,
            fontSize: 13,
            color: "var(--ink)",
          }}
        >
          <strong>Profile:</strong> {age} yrs · {sex === "female" ? "Female" : "Male"} ·{" "}
          {heightCm.toFixed(1)} cm · {weightKg.toFixed(1)} kg · {dietPreference} ·{" "}
          {workoutType} ({workoutMinutes} min × {workoutDays}d/wk) · {steps.toLocaleString()}{" "}
          steps/day
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0, 1.35fr) minmax(300px, 1fr)",
          gap: 20,
          alignItems: "start",
        }}
      >
        {/* LEFT SIDE: Assessment Details */}
        <div style={{ display: "grid", gap: 16 }}>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
              gap: 12,
            }}
          >
            <div className="surface" style={{ padding: 14, borderRadius: 12 }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: "var(--muted)", textTransform: "uppercase" }}>
                BMI (Asian-Indian)
              </div>
              <div style={{ fontSize: 24, fontWeight: 730, color: "var(--green-dark)", margin: "4px 0" }}>
                {curr.bmi}
              </div>
              <div style={{ fontSize: 12, fontWeight: 650, color: "var(--green)" }}>
                {curr.bmi_category}
              </div>
            </div>

            <div className="surface" style={{ padding: 14, borderRadius: 12 }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: "var(--muted)", textTransform: "uppercase" }}>
                Est. Expenditure
              </div>
              <div style={{ fontSize: 24, fontWeight: 730, color: "var(--green-dark)", margin: "4px 0" }}>
                {Math.round(curr.estimated_tdee_kcal)}
              </div>
              <div style={{ fontSize: 12, fontWeight: 650, color: "var(--green)" }}>
                kcal/day · {curr.activity_tier}
              </div>
            </div>

            <div className="surface" style={{ padding: 14, borderRadius: 12 }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: "var(--muted)", textTransform: "uppercase" }}>
                Logged Intake
              </div>
              <div style={{ fontSize: 24, fontWeight: 730, color: "var(--green-dark)", margin: "4px 0" }}>
                {Math.round(curr.daily_nutrients.energy_kcal)}
              </div>
              <div style={{ fontSize: 12, fontWeight: 650, color: "var(--muted)" }}>
                {currSc.energy_balance_kcal > 0 ? "+" : ""}
                {Math.round(currSc.energy_balance_kcal)} kcal balance
              </div>
            </div>

            <div className="surface" style={{ padding: 14, borderRadius: 12 }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: "var(--muted)", textTransform: "uppercase" }}>
                12-Week Trend
              </div>
              <div style={{ fontSize: 24, fontWeight: 730, color: "var(--green-dark)", margin: "4px 0" }}>
                {currSc.weight_class_12w.toUpperCase()}
              </div>
              <div style={{ fontSize: 12, fontWeight: 650, color: "var(--muted)" }}>
                ML classifier (±1 kg)
              </div>
            </div>
          </div>

          <div className="tab-row" style={{ marginBottom: 0 }}>
            <button
              type="button"
              className={activeTab === "nutrients" ? "active" : ""}
              onClick={() => setActiveTab("nutrients")}
            >
              Nutrient Gaps (ICMR-NIN)
            </button>
            <button
              type="button"
              className={activeTab === "projections" ? "active" : ""}
              onClick={() => setActiveTab("projections")}
            >
              What-If Projections (4/8/12w)
            </button>
            <button
              type="button"
              className={activeTab === "energy" ? "active" : ""}
              onClick={() => setActiveTab("energy")}
            >
              Energy &amp; Lifestyle Cluster
            </button>
          </div>

          {activeTab === "nutrients" && (
            <section className="surface content-card">
              <h2>ICMR-NIN 2020/2024 Nutrient Gap Assessment</h2>
              <p style={{ marginBottom: 12 }}>
                Daily intake from INDB compared with age/sex/activity reference requirements.
              </p>
              <div style={{ width: "100%", height: 260 }}>
                <ResponsiveContainer>
                  <BarChart
                    data={curr.icmr_nin_comparison}
                    layout="vertical"
                    margin={{ top: 5, right: 30, left: 25, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e7ece3" />
                    <XAxis type="number" domain={[0, "auto"]} unit="%" />
                    <YAxis type="category" dataKey="nutrient" width={95} />
                    <Tooltip formatter={(val) => `${val}% RDA`} />
                    <ReferenceLine x={100} stroke="#18382c" strokeDasharray="4 4" />
                    <Bar dataKey="pct_of_rda" fill="#205d42" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="table-scroll" style={{ marginTop: 12 }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Nutrient</th>
                      <th>Intake</th>
                      <th>Reference RDA</th>
                      <th>% RDA</th>
                      <th>Gap</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {curr.icmr_nin_comparison.map((row) => (
                      <tr key={row.nutrient}>
                        <td>
                          <strong>{row.nutrient}</strong>
                        </td>
                        <td>{row.intake}</td>
                        <td>{row.reference_rda}</td>
                        <td>{row.pct_of_rda}%</td>
                        <td>{row.gap > 0 ? `+${row.gap}` : row.gap}</td>
                        <td>{row.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {activeTab === "projections" && (
            <section className="surface content-card">
              <h2>What-If Weight Trajectories (4, 8, and 12 Weeks)</h2>
              <p style={{ marginBottom: 12 }}>
                Predicted weight trajectories from the synthetic-data ML ensemble (showing
                midpoint trends below and 90% prediction ranges in the table).
              </p>
              <div style={{ width: "100%", height: 270 }}>
                <ResponsiveContainer>
                  <LineChart data={trajectoryChartData} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e7ece3" />
                    <XAxis dataKey="week" />
                    <YAxis domain={["auto", "auto"]} unit=" kg" />
                    <Tooltip />
                    <Line type="monotone" dataKey="current" name="Current" stroke="#1f2937" strokeWidth={2.5} />
                    <Line type="monotone" dataKey="better_diet" name="Better diet" stroke="#1b4332" strokeWidth={2.5} />
                    <Line type="monotone" dataKey="more_exercise" name="More exercise" stroke="#2b4c7e" strokeWidth={2.5} />
                    <Line type="monotone" dataKey="both" name="Both" stroke="#b45309" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="table-scroll" style={{ marginTop: 12 }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Scenario</th>
                      <th>Intake (kcal)</th>
                      <th>TDEE (kcal)</th>
                      <th>12w Range (kg)</th>
                      <th>12w Class</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(Object.keys(SCENARIO_LABELS) as ScenarioKey[]).map((key) => {
                      const sc = scenarios[key];
                      const p12 = sc.projections["12w"];
                      return (
                        <tr key={key}>
                          <td>
                            <strong>{SCENARIO_LABELS[key]}</strong>
                          </td>
                          <td>{sc.estimated_intake_kcal}</td>
                          <td>{sc.estimated_tdee_kcal}</td>
                          <td>
                            {p12.weight_low_kg} – {p12.weight_high_kg} (mid {p12.weight_mid_kg})
                          </td>
                          <td>{sc.weight_class_12w}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {activeTab === "energy" && (
            <section className="surface content-card">
              <h2>Energy Expenditure &amp; Lifestyle Cluster</h2>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
                  gap: 12,
                  marginTop: 12,
                  marginBottom: 16,
                }}
              >
                <div className="nutrient-card">
                  <div className="card-caption">Basal Metabolic Rate</div>
                  <div className="nutrient-value" style={{ fontSize: 24 }}>
                    {Math.round(curr.bmr_kcal)} kcal
                  </div>
                </div>
                <div className="nutrient-card">
                  <div className="card-caption">Workout Avg / Day</div>
                  <div className="nutrient-value" style={{ fontSize: 24 }}>
                    {Math.round(curr.workout_kcal)} kcal
                  </div>
                </div>
                <div className="nutrient-card">
                  <div className="card-caption">NEAT (Steps &amp; Daily)</div>
                  <div className="nutrient-value" style={{ fontSize: 24 }}>
                    {Math.round(curr.neat_steps_kcal)} kcal
                  </div>
                </div>
              </div>
              <div className="risk-card">
                <div>
                  <h3>Lifestyle Cluster #{currSc.cluster.cluster_id}</h3>
                  <p>{currSc.cluster.description}</p>
                </div>
              </div>
            </section>
          )}
        </div>

        {/* RIGHT SIDE: Interactive 3D AI Fitness Avatar */}
        <section className="surface content-card">
          <div style={{ fontSize: 11, fontWeight: 700, color: "var(--muted)", textTransform: "uppercase", marginBottom: 8 }}>
            AI Fitness Avatar Companion
          </div>

          <FitnessAvatar3D
            category={avatarProfile.category}
            sex={sex}
            bmi={activeBmi}
            weightKg={activeWeight}
            isFallback={avatarProfile.isFallback}
            heightPx={430}
          />

          <div
            style={{
              display: "inline-block",
              backgroundColor: "#174932",
              color: "#ffffff",
              borderRadius: 6,
              padding: "6px 12px",
              fontSize: 13,
              fontWeight: 650,
              marginTop: 12,
              marginBottom: 10,
            }}
          >
            Illustrative Visual Profile: {avatarProfile.category}
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
              gap: 8,
              marginBottom: 10,
            }}
          >
            <div style={{ background: "#f7faf4", border: "1px solid var(--line)", borderRadius: 8, padding: "8px 10px" }}>
              <div style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700, textTransform: "uppercase" }}>Height</div>
              <div style={{ fontSize: 16, fontWeight: 730, color: "var(--ink)" }}>{heightCm.toFixed(1)} cm</div>
            </div>
            <div style={{ background: "#f7faf4", border: "1px solid var(--line)", borderRadius: 8, padding: "8px 10px" }}>
              <div style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700, textTransform: "uppercase" }}>Weight</div>
              <div style={{ fontSize: 16, fontWeight: 730, color: "var(--ink)" }}>{activeWeight.toFixed(1)} kg</div>
            </div>
            <div style={{ background: "#f7faf4", border: "1px solid var(--line)", borderRadius: 8, padding: "8px 10px" }}>
              <div style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700, textTransform: "uppercase" }}>BMI</div>
              <div style={{ fontSize: 16, fontWeight: 730, color: "var(--ink)" }}>{activeBmi}</div>
            </div>
          </div>

          <div
            style={{
              background: "#f9fbf6",
              border: "1px solid var(--line)",
              borderRadius: 8,
              padding: "10px 12px",
              fontSize: 13,
              color: "#374151",
              marginBottom: 14,
            }}
          >
            <strong>Profile Mapping Note:</strong> {avatarProfile.explanation}
            <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 4 }}>
              Backend BMI category: <strong>{curr.bmi_category}</strong> · Activity tier:{" "}
              <strong>{curr.activity_tier}</strong>
            </div>
          </div>

          <div style={{ borderTop: "1px solid var(--line)", paddingTop: 12 }}>
            <div style={{ fontSize: 11, fontWeight: 700, color: "var(--muted)", textTransform: "uppercase", marginBottom: 8 }}>
              Future Projection Explorer
            </div>

            <div className="tab-row" style={{ marginBottom: 10 }}>
              <button
                type="button"
                className={previewMode === "current" ? "active" : ""}
                onClick={() => setPreviewMode("current")}
              >
                Current weight
              </button>
              <button
                type="button"
                className={previewMode === "projected" ? "active" : ""}
                onClick={() => setPreviewMode("projected")}
              >
                Projected weight (illustrative)
              </button>
            </div>

            <div className="import-fields" style={{ gridTemplateColumns: "1fr", margin: "8px 0" }}>
              <label>
                Select Scenario
                <select
                  value={selectedScenario}
                  onChange={(e) => setSelectedScenario(e.target.value as ScenarioKey)}
                >
                  {(Object.keys(SCENARIO_LABELS) as ScenarioKey[]).map((key) => (
                    <option key={key} value={key}>
                      {SCENARIO_LABELS[key]}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <div className="tab-row" style={{ marginBottom: 10 }}>
              {([4, 8, 12] as const).map((w) => (
                <button
                  key={w}
                  type="button"
                  className={selectedHorizon === w ? "active" : ""}
                  onClick={() => setSelectedHorizon(w)}
                >
                  {w} weeks
                </button>
              ))}
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
                gap: 8,
              }}
            >
              <div className="nutrient-card" style={{ padding: 10 }}>
                <div className="card-caption">Predicted Weight ({selectedHorizon}w)</div>
                <div style={{ fontSize: 19, fontWeight: 730, color: "var(--green-dark)" }}>
                  {selectedProj.weight_mid_kg} kg
                </div>
                <div className="card-caption">
                  Range {selectedProj.weight_low_kg}–{selectedProj.weight_high_kg} kg
                </div>
              </div>
              <div className="nutrient-card" style={{ padding: 10 }}>
                <div className="card-caption">Projected BMI ({selectedHorizon}w)</div>
                <div style={{ fontSize: 19, fontWeight: 730, color: "var(--green-dark)" }}>
                  {selectedProj.bmi_mid} kg/m²
                </div>
                <div className="card-caption">
                  12w trend: {selectedSc.weight_class_12w}
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
