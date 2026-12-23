# backend/api/main.py
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

PROCESSED_DIR = Path("data/processed")
ARTIFACT_DIR = Path("backend/ml/artifacts")

app = FastAPI(
    title="PoshanAI – India Nutrition Intelligence API",
    version="1.0.0",
    description="Public-health nutrition analytics, CNNS lab biomarker intelligence, and ML services.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
def root() -> dict[str, Any]:
    return {
        "service": "PoshanAI – India Nutrition Intelligence API",
        "status": "running",
        "docs": "/docs",
        "sample_endpoints": [
            "/api/v1/india/overview",
            "/api/v1/states/Karnataka",
            "/api/v1/districts/karnataka__mysuru",
            "/api/v1/ml/metadata",
        ],
    }

# Load cleaned datasets & trained ML artifacts at startup
DISTRICTS_DF = pd.read_csv(PROCESSED_DIR / "nfhs5_districts_clean.csv")
STATES_DF = pd.read_csv(PROCESSED_DIR / "nfhs5_states_clean.csv")
CNNS_DF = pd.read_csv(PROCESSED_DIR / "cnns_states_clean.csv")
CLUSTERS_DF = pd.read_csv(PROCESSED_DIR / "district_clusters.csv")[["geo_key", "cluster_id"]]
DISTRICTS_DF = DISTRICTS_DF.merge(CLUSTERS_DF, on="geo_key", how="left")

GEOJSON_PATH = PROCESSED_DIR / "districts_map.geojson"
GEOJSON_DATA = json.loads(GEOJSON_PATH.read_text(encoding="utf-8")) if GEOJSON_PATH.exists() else None

REG_BUNDLE = joblib.load(ARTIFACT_DIR / "regression_bundle.joblib")
CLF_BUNDLE = joblib.load(ARTIFACT_DIR / "classification_bundle.joblib")
CLU_BUNDLE = joblib.load(ARTIFACT_DIR / "clustering_bundle.joblib")
MODEL_META = json.loads((ARTIFACT_DIR / "model_metadata.json").read_text(encoding="utf-8"))


def clean_json(obj: Any) -> Any:
    """Recursively converts NaN/Inf and numpy scalars to JSON-safe Python types."""
    if isinstance(obj, dict):
        return {k: clean_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean_json(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return None if (math.isnan(float(obj)) or math.isinf(float(obj))) else round(float(obj), 3)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if pd.isna(obj):
        return None
    return obj


# Evidence-based, non-diagnostic health-risk associations (WHO & ICMR-NIN 2024)
NUTRIENT_HEALTH_GUIDANCE = [
    {
        "key": "anaemia_any_5_9_pct",
        "name": "Anaemia (Venous Haemoglobin <11.5 g/dL)",
        "cohort": "Children aged 5-9 years",
        "measurement_type": "Directly measured lab biomarker (CNNS Table 6.4)",
        "who_status_col": "who_anaemia_5_9_severity",
        "associated_risks": "May be associated with reduced cognitive attention, fatigue, and impaired physical growth. Further assessment may be appropriate.",
        "education_note": "ICMR-NIN 2024 recommends pairing iron-rich foods (green leafy vegetables, legumes, millets) with Vitamin C sources (amla, citrus, guava) and continuing IFA programmes where indicated.",
        "evidence_source": "WHO Haemoglobin Guidelines; CNNS 2016-18 (MoHFW/UNICEF); ICMR-NIN Dietary Guidelines 2024",
    },
    {
        "key": "iron_deficiency_5_9_pct",
        "name": "Iron Deficiency (Low Serum Ferritin, inflammation-adjusted)",
        "cohort": "Children aged 5-9 years",
        "measurement_type": "Directly measured lab biomarker (CNNS Table 6.4)",
        "who_status_col": None,
        "associated_risks": "May be associated with increased risk of iron-deficiency anaemia and lower learning capacity even before haemoglobin drops.",
        "education_note": "Avoid tea/coffee immediately around meals as tannins inhibit iron absorption; emphasize dietary diversity.",
        "evidence_source": "WHO Serum Ferritin Guidelines; ICMR-NIN Dietary Guidelines 2024",
    },
    {
        "key": "vitamin_a_deficiency_1_4_pct",
        "name": "Vitamin A Deficiency (Low Serum Retinol)",
        "cohort": "Children aged 1-4 years",
        "measurement_type": "Directly measured lab biomarker (CNNS Table 7.4)",
        "who_status_col": "who_vitamin_a_1_4_severity",
        "associated_risks": "May be associated with increased risk of childhood infections and impaired night vision. Further assessment may be appropriate.",
        "education_note": "Promote dark green leafy vegetables, yellow/orange fruits and vegetables (papaya, carrot, pumpkin), and routine national Vitamin A prophylaxis.",
        "evidence_source": "WHO Vitamin A Public Health Thresholds; CNNS 2016-18",
    },
    {
        "key": "vitamin_d_deficiency_1_4_pct",
        "name": "Vitamin D Deficiency (Serum 25(OH)D <12 ng/mL)",
        "cohort": "Children aged 1-4 years",
        "measurement_type": "Directly measured lab biomarker (CNNS Table 7.4)",
        "who_status_col": None,
        "associated_risks": "May be associated with impaired calcium absorption and compromised bone mineralization in growing children.",
        "education_note": "Support safe morning outdoor play/sunlight exposure and fortified foods/dairy as part of community nutrition education.",
        "evidence_source": "CNNS 2016-18 (MoHFW/UNICEF); ICMR-NIN 2024",
    },
    {
        "key": "zinc_deficiency_1_4_pct",
        "name": "Zinc Deficiency (Low Serum Zinc)",
        "cohort": "Children aged 1-4 years",
        "measurement_type": "Directly measured lab biomarker (CNNS Table 7.4)",
        "who_status_col": None,
        "associated_risks": "May be associated with increased susceptibility to diarrhoeal episodes and linear growth faltering.",
        "education_note": "Encourage pulses, nuts, oilseeds, and whole grains; ensure ORS + Zinc availability during childhood diarrhoea episodes.",
        "evidence_source": "IZiNCG / WHO; CNNS 2016-18",
    },
    {
        "key": "vitamin_b12_deficiency_1_4_pct",
        "name": "Vitamin B12 Deficiency (<203 pg/mL)",
        "cohort": "Children aged 1-4 years",
        "measurement_type": "Directly measured lab biomarker (CNNS Table 7.10)",
        "who_status_col": None,
        "associated_risks": "May be associated with megaloblastic anaemia and neurological/developmental delays in young children.",
        "education_note": "In predominantly vegetarian communities, promote regular milk/curd intake and fortified staples where accessible.",
        "evidence_source": "CNNS 2016-18 (MoHFW/UNICEF); ICMR-NIN 2024",
    },
    {
        "key": "folate_deficiency_1_4_pct",
        "name": "Folate Deficiency (Erythrocyte Folate <151 ng/mL)",
        "cohort": "Children aged 1-4 years",
        "measurement_type": "Directly measured lab biomarker (CNNS Table 7.10)",
        "who_status_col": None,
        "associated_risks": "May be associated with anaemia and impaired cellular growth.",
        "education_note": "Promote green leafy vegetables, legumes, sprouts, and balanced cereal-pulse meal patterns (ICMR-NIN 3:1 cereal-to-pulse ratio).",
        "evidence_source": "WHO Folate Reference; CNNS 2016-18; ICMR-NIN 2024",
    },
    {
        "key": "urinary_iodine_low_1_4_pct",
        "name": "Low Urinary Iodine (<50 ug/L)",
        "cohort": "Children aged 1-4 years",
        "measurement_type": "Directly measured urinary biomarker (CNNS Table 7.16)",
        "who_status_col": "who_iodine_1_4_status",
        "associated_risks": "Suboptimal iodine intake may be associated with thyroid dysfunction and impaired cognitive development.",
        "education_note": "Verify universal household use of properly stored iodized salt.",
        "evidence_source": "WHO Urinary Iodine Standards; CNNS 2016-18",
    },
]


def build_cnns_panel(state_name: str) -> dict[str, Any]:
    cnns_name = "Delhi" if state_name.lower() == "nct delhi" else state_name
    row_df = CNNS_DF[CNNS_DF["state"].str.lower() == cnns_name.lower()]
    if row_df.empty:
        return {
            "available": False,
            "state": state_name,
            "note": "CNNS 2016-18 lab biomarker survey covered 30 Indian states; no direct state table is available for this UT/region.",
            "insights": [],
        }
    row = row_df.iloc[0]
    insights = []
    for item in NUTRIENT_HEALTH_GUIDANCE:
        val = row.get(item["key"], np.nan)
        status = row.get(item["who_status_col"], None) if item["who_status_col"] else None
        extra = {}
        if item["key"] == "urinary_iodine_low_1_4_pct":
            extra["median_urinary_iodine_ug_l"] = row.get("urinary_iodine_median_1_4_ug_l", np.nan)
        insights.append({
            "indicator_key": item["key"],
            "nutrient": item["name"],
            "prevalence_pct": val,
            "unit": "%",
            "available": not pd.isna(val),
            "population_group": item["cohort"],
            "geographic_region": row["state"],
            "measurement_type": item["measurement_type"],
            "reference_status": status,
            "associated_health_risks": item["associated_risks"],
            "nutrition_education": item["education_note"],
            "evidence_source": item["evidence_source"],
            **extra,
        })
    return {
        "available": True,
        "state": row["state"],
        "source": "CNNS 2016-18 (MoHFW & UNICEF)",
        "badge": "LAB_BIOMARKER_SURVEY",
        "disclaimer": "Educational and programme-planning context only. Does not diagnose clinical disease or prescribe supplements.",
        "insights": insights,
    }


def evaluate_district_flags(row: pd.Series) -> dict[str, Any]:
    """Generates ethical & practical programme-planning signals for a district."""
    stunt = row.get("child_stunting_pct", np.nan)
    wast = row.get("child_wasting_pct", np.nan)
    overwt = row.get("women_overweight_obese_pct", np.nan)
    hyper = row.get("women_hypertension_pct", np.nan)

    double_burden = bool(
        (not pd.isna(stunt) and stunt >= 25.0)
        and ((not pd.isna(overwt) and overwt >= 25.0) or (not pd.isna(hyper) and hyper >= 20.0))
    )
    return {
        "double_burden_alert": double_burden,
        "double_burden_note": (
            "Co-existing high child undernutrition and elevated adult overweight/hypertension detected. "
            "Prioritize protein & micronutrient quality rather than calorie-dense rations alone."
            if double_burden
            else None
        ),
        "who_2030_gaps": {
            "child_wasting_target_below_5pct_gap_pp": round(max(0.0, float(wast) - 5.0), 2) if not pd.isna(wast) else None,
            "child_stunting_medium_below_20pct_gap_pp": round(max(0.0, float(stunt) - 20.0), 2) if not pd.isna(stunt) else None,
        },
        "has_low_sample_caveat": bool(row.get("has_low_sample_caveat", False)),
        "low_sample_note": (
            "One or more indicators in this district were flagged in NFHS-5 as based on 25-49 unweighted cases; interpret with caution."
            if bool(row.get("has_low_sample_caveat", False))
            else None
        ),
    }


# =====================================================================
# GEOGRAPHIC & ANALYTICS ENDPOINTS (INDIA -> STATE -> DISTRICT)
# =====================================================================
@app.get("/api/v1/india/overview")
def get_india_overview() -> dict[str, Any]:
    india_rows = STATES_DF[STATES_DF["state"].str.lower() == "india"]
    kpis = {}
    for _, r in india_rows.iterrows():
        kpis[r["indicator_slug"]] = {
            "nfhs5_total": r["nfhs5_total"],
            "nfhs5_urban": r["nfhs5_urban"],
            "nfhs5_rural": r["nfhs5_rural"],
            "nfhs4_total": r["nfhs4_total"],
            "change_pp": r["nfhs_change_pp"],
            "source": "NFHS-5 (2019-21)",
            "badge": "SURVEY_OBSERVATION",
        }
    return clean_json({
        "country": "India",
        "districts_covered": int(len(DISTRICTS_DF)),
        "states_covered": int(DISTRICTS_DF["state"].nunique()),
        "kpis": kpis,
        "cnns_national": build_cnns_panel("India"),
        "clustering_summary": {
            "n_clusters": MODEL_META["clustering"]["n_clusters"],
            "outlier_count": MODEL_META["clustering"]["outlier_count"],
            "outlier_percentage": MODEL_META["clustering"]["outlier_percentage"],
            "inlier_silhouette_score": MODEL_META["clustering"]["inlier_silhouette_score"],
            "profiles": MODEL_META["clustering"]["profiles"],
        },
    })


@app.get("/api/v1/states")
def list_states(indicator: str = Query("child_stunting_pct")) -> dict[str, Any]:
    """Powers the India choropleth map at state level."""
    sub = STATES_DF[(STATES_DF["state"].str.lower() != "india") & (STATES_DF["indicator_slug"] == indicator)]
    records = sub[["state", "nfhs5_total", "nfhs5_urban", "nfhs5_rural", "nfhs4_total", "nfhs_change_pp"]].to_dict(
        orient="records"
    )
    return clean_json({
        "indicator": indicator,
        "unit": "%",
        "source": "NFHS-5 (2019-21)",
        "missing_policy": "Unavailable values are null and must be rendered grey, never zero.",
        "states": records,
    })


@app.get("/api/v1/states/{state_name}")
def get_state_profile(state_name: str) -> dict[str, Any]:
    st_rows = STATES_DF[STATES_DF["state"].str.lower() == state_name.lower()]
    dist_rows = DISTRICTS_DF[DISTRICTS_DF["state"].str.lower() == state_name.lower()]
    if st_rows.empty and dist_rows.empty:
        raise HTTPException(status_code=404, detail=f"State '{state_name}' not found.")

    canonical_state = st_rows.iloc[0]["state"] if not st_rows.empty else dist_rows.iloc[0]["state"]
    indicators = {}
    for _, r in st_rows.iterrows():
        indicators[r["indicator_slug"]] = {
            "nfhs5_total": r["nfhs5_total"],
            "nfhs5_urban": r["nfhs5_urban"],
            "nfhs5_rural": r["nfhs5_rural"],
            "nfhs4_total": r["nfhs4_total"],
            "change_pp": r["nfhs_change_pp"],
            "urban_rural_gap_pp": r["urban_rural_gap_pp"],
        }

    return clean_json({
        "state": canonical_state,
        "source": "NFHS-5 (2019-21) & CNNS (2016-18)",
        "indicators": indicators,
        "cnns_deficiencies": build_cnns_panel(canonical_state),
        "district_count": int(len(dist_rows)),
        "districts": dist_rows.to_dict(orient="records"),
    })


@app.get("/api/v1/districts/{geo_key}")
def get_district_profile(geo_key: str) -> dict[str, Any]:
    row_df = DISTRICTS_DF[DISTRICTS_DF["geo_key"] == geo_key.lower()]
    if row_df.empty:
        raise HTTPException(status_code=404, detail=f"District '{geo_key}' not found.")
    row = row_df.iloc[0]

    # Run live ML prediction + classification on this district's upstream drivers
    up_feats = REG_BUNDLE["features"]
    X_row = pd.DataFrame([{f: row.get(f, np.nan) for f in up_feats}])
    pred = float(np.clip(REG_BUNDLE["point_model"].predict(X_row)[0], 0, 100))
    low_90 = float(np.clip(REG_BUNDLE["lower_90_model"].predict(X_row)[0], 0, pred))
    high_90 = float(np.clip(REG_BUNDLE["upper_90_model"].predict(X_row)[0], pred, 100))
    who_tier = str(CLF_BUNDLE["model"].predict(X_row)[0])

    # State & National comparison for core indicators
    st_bench = STATES_DF[STATES_DF["state"].str.lower() == str(row["state"]).lower()].set_index("indicator_slug")["nfhs5_total"].to_dict()
    in_bench = STATES_DF[STATES_DF["state"].str.lower() == "india"].set_index("indicator_slug")["nfhs5_total"].to_dict()

    cid = int(row["cluster_id"]) if not pd.isna(row.get("cluster_id")) else None
    cluster_profile = next((p for p in CLU_BUNDLE["profiles"] if p["cluster_id"] == cid), None)

    return clean_json({
        "geo_key": row["geo_key"],
        "state": row["state"],
        "district": row["district"],
        "source": "NFHS-5 District Fact Sheets (2019-21)",
        "indicators": row.to_dict(),
        "benchmarks": {"state_nfhs5_total": st_bench, "india_nfhs5_total": in_bench},
        "programme_flags": evaluate_district_flags(row),
        "ml_intelligence": {
            "badge": "ML_ESTIMATE_NOT_CLINICAL_DIAGNOSIS",
            "predicted_child_stunting_pct": round(pred, 2),
            "prediction_interval_90": {"lower": round(low_90, 2), "upper": round(high_90, 2)},
            "predicted_who_stunting_tier": who_tier,
            "cluster_assignment": cluster_profile,
        },
        "state_level_cnns_context": {
            "granularity_warning": "CNNS lab micronutrient data is measured at State level only—shown here strictly as state context, not district-level lab readings.",
            **build_cnns_panel(str(row["state"])),
        },
    })


@app.get("/api/v1/geo/districts")
def get_districts_geojson(state: str | None = Query(None)) -> dict[str, Any]:
    if GEOJSON_DATA is None:
        raise HTTPException(status_code=404, detail="districts_map.geojson not generated yet.")
    if not state:
        return GEOJSON_DATA
    filtered = [
        f for f in GEOJSON_DATA.get("features", [])
        if str(f.get("properties", {}).get("state", "")).lower() == state.lower()
    ]
    return {"type": "FeatureCollection", "features": filtered}


# =====================================================================
# AI INTELLIGENCE CENTRE ENDPOINTS (TABS A, B, C)
# =====================================================================
class UpstreamPredictRequest(BaseModel):
    adequate_diet_children_pct: float | None = Field(..., ge=0, le=100)
    exclusive_breastfeeding_pct: float | None = Field(..., ge=0, le=100)
    iodized_salt_pct: float | None = Field(..., ge=0, le=100)
    mothers_ifa_100days_pct: float | None = Field(..., ge=0, le=100)
    mothers_4plus_anc_pct: float | None = Field(..., ge=0, le=100)
    women_10plus_schooling_pct: float | None = Field(..., ge=0, le=100)
    improved_sanitation_pct: float | None = Field(..., ge=0, le=100)
    clean_cooking_fuel_pct: float | None = Field(..., ge=0, le=100)
    child_diarrhoea_pct: float | None = Field(..., ge=0, le=100)
    child_ari_pct: float | None = Field(..., ge=0, le=100)
    women_married_before_18_pct: float | None = Field(default=None, ge=0, le=100)
    improved_water_pct: float | None = Field(default=None, ge=0, le=100)


class ClusterAssignRequest(BaseModel):
    indicators: dict[str, float]


@app.get("/api/v1/ml/metadata")
def get_ml_metadata() -> dict[str, Any]:
    return MODEL_META


@app.post("/api/v1/ml/predict-and-classify")
def predict_and_classify(payload: UpstreamPredictRequest) -> dict[str, Any]:
    row = pd.DataFrame([payload.model_dump()]).astype(float)
    feats = REG_BUNDLE["features"]
    if row[feats].isna().all(axis=1).iloc[0]:
        raise HTTPException(status_code=422, detail="At least one model feature is required.")

    pred = float(np.clip(REG_BUNDLE["point_model"].predict(row[feats])[0], 0, 100))
    low_90 = float(np.clip(REG_BUNDLE["lower_90_model"].predict(row[feats])[0], 0, pred))
    high_90 = float(np.clip(REG_BUNDLE["upper_90_model"].predict(row[feats])[0], pred, 100))

    clf = CLF_BUNDLE["model"]
    tier = str(clf.predict(row[CLF_BUNDLE["features"]])[0])
    probs = {str(c): round(float(p), 4) for c, p in zip(clf.classes_, clf.predict_proba(row[CLF_BUNDLE["features"]])[0])}

    return clean_json({
        "badge": "ML_ESTIMATE_NOT_CLINICAL_DIAGNOSIS",
        "imputed_features": [f for f in feats if pd.isna(row.iloc[0][f])],
        "regression": {
            "target": REG_BUNDLE["target"],
            "predicted_value": round(pred, 2),
            "unit": REG_BUNDLE["unit"],
            "prediction_interval_90": {"lower": round(low_90, 2), "upper": round(high_90, 2)},
            "model_used": REG_BUNDLE["selected_algorithm"],
            "metrics": REG_BUNDLE["metrics"],
        },
        "classification": {
            "predicted_who_tier": tier,
            "class_probabilities": probs,
            "reference_standard": CLF_BUNDLE["reference_standard"],
            "model_used": CLF_BUNDLE["selected_algorithm"],
            "metrics": CLF_BUNDLE["metrics"],
        },
        "disclaimer": (
            "Statistical population estimate derived from NFHS-5 district associations. "
            "Not a clinical diagnosis; associations do not prove individual causality."
        ),
    })


@app.post("/api/v1/ml/assign-cluster")
def assign_cluster(payload: ClusterAssignRequest) -> dict[str, Any]:
    for k, v in payload.indicators.items():
        if not (0.0 <= v <= 100.0):
            raise HTTPException(status_code=422, detail=f"Indicator '{k}' must be within 0-100%.")

    feats = CLU_BUNDLE["features"]
    row = pd.DataFrame([{f: payload.indicators.get(f, np.nan) for f in feats}])
    X_scaled = CLU_BUNDLE["preprocessor"].transform(row)

    is_inlier = int(CLU_BUNDLE["outlier_detector"].predict(X_scaled)[0]) == 1
    cid = int(CLU_BUNDLE["kmeans"].predict(X_scaled)[0]) if is_inlier else -1
    profile = next(p for p in CLU_BUNDLE["profiles"] if p["cluster_id"] == cid)

    return clean_json({
        "badge": "OUTLIER_MANUAL_REVIEW" if cid == -1 else "POPULATION_CLUSTER_PATTERN",
        "cluster_id": cid,
        "is_outlier": cid == -1,
        "profile": profile,
        "note": "Group-level statistical pattern only; never infer individual clinical status from cluster membership.",
    })


# =====================================================================
# COMMUNITY ANALYTICS PRIVACY GUARD (SMALL-CELL SUPPRESSION)
# =====================================================================
class CommunityMetricItem(BaseModel):
    indicator: str
    sample_size: int = Field(..., ge=0)
    value: float | None = None


@app.post("/api/v1/community/apply-privacy")
def apply_community_privacy(metrics: list[CommunityMetricItem], min_n: int = 10) -> dict[str, Any]:
    """Suppresses village-level aggregates when n < min_n to prevent household re-identification."""
    results = []
    for m in metrics:
        if m.sample_size < min_n:
            results.append({
                "indicator": m.indicator,
                "suppressed": True,
                "value": None,
                "reason": f"Suppressed to protect community privacy (n={m.sample_size} < {min_n}).",
            })
        else:
            results.append({
                "indicator": m.indicator,
                "suppressed": False,
                "sample_size": m.sample_size,
                "value": m.value,
            })
    return {"privacy_threshold_min_n": min_n, "results": results}


# CNNS measurements are available only for the national and state tables.
CNNS_INDICATORS = {
    "anaemia_any_5_9_pct": ("Children aged 5-9 years", "anaemia_5_9_unweighted_n", "unweighted"),
    "anaemia_mild_5_9_pct": ("Children aged 5-9 years", "anaemia_5_9_unweighted_n", "unweighted"),
    "anaemia_moderate_5_9_pct": ("Children aged 5-9 years", "anaemia_5_9_unweighted_n", "unweighted"),
    "anaemia_severe_5_9_pct": ("Children aged 5-9 years", "anaemia_5_9_unweighted_n", "unweighted"),
    "crp_elevated_5_9_pct": ("Children aged 5-9 years", "crp_5_9_weighted_n", "weighted"),
    "iron_deficiency_5_9_pct": ("Children aged 5-9 years", "iron_5_9_weighted_n", "weighted"),
    "vitamin_a_deficiency_1_4_pct": ("Children aged 1-4 years", "vitamin_a_1_4_weighted_n", "weighted"),
    "vitamin_d_deficiency_1_4_pct": ("Children aged 1-4 years", "vitamin_d_1_4_weighted_n", "weighted"),
    "zinc_deficiency_1_4_pct": ("Children aged 1-4 years", "zinc_1_4_weighted_n", "weighted"),
    "vitamin_b12_deficiency_1_4_pct": ("Children aged 1-4 years", "vitamin_b12_1_4_weighted_n", "weighted"),
    "folate_deficiency_1_4_pct": ("Children aged 1-4 years", "folate_1_4_weighted_n", "weighted"),
    "urinary_iodine_low_1_4_pct": ("Children aged 1-4 years", "urinary_iodine_1_4_weighted_n", "weighted"),
}


@app.get("/api/v1/cnns/states")
def list_cnns_states(indicator: str = Query("iron_deficiency_5_9_pct")) -> dict[str, Any]:
    if indicator not in CNNS_INDICATORS:
        raise HTTPException(status_code=422, detail="Unsupported CNNS indicator.")
    cohort, sample_col, sample_type = CNNS_INDICATORS[indicator]
    records = []
    national = None
    for _, row in CNNS_DF.iterrows():
        record = {
            "state": row["state"], "indicator": indicator, "value": row.get(indicator),
            "unit": "%", "population_cohort": cohort, "survey_period": "2016-18",
            "measurement_type": "Lab biomarker survey", "sample_size": row.get(sample_col),
            "sample_size_type": sample_type, "source": "CNNS 2016-18 (MoHFW & UNICEF)",
        }
        if str(row["geo_level"]).lower() == "national":
            national = record
        else:
            records.append(record)
    return clean_json({"indicator": indicator, "national": national, "states": records})


@app.get("/api/v1/locations")
def search_locations(query: str = Query(..., min_length=2, max_length=100)) -> dict[str, Any]:
    term = query.strip().lower()
    states = sorted(set(DISTRICTS_DF["state"].dropna().astype(str)))
    state_matches = [{"name": s, "level": "state"} for s in states if term in s.lower()]
    matches = DISTRICTS_DF[
        DISTRICTS_DF["district"].str.lower().str.contains(term, regex=False, na=False)
        | (DISTRICTS_DF["state"].str.lower() + " " + DISTRICTS_DF["district"].str.lower()).str.contains(term, regex=False, na=False)
    ].head(20)
    districts = [{"name": r["district"], "level": "district", "parent": r["state"], "geoKey": r["geo_key"]}
                 for _, r in matches.iterrows()]
    return clean_json({"locations": (state_matches + districts)[:20]})
