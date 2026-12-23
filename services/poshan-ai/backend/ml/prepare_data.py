# backend/ml/prepare_data.py
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
DOCS_DIR = Path("docs")

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

STATE_NAME_MAP = {
    "andaman & nicobar islands": "Andaman and Nicobar Islands",
    "andaman and nicobar": "Andaman and Nicobar Islands",
    "dadra & nagar haveli": "Dadra and Nagar Haveli and Daman and Diu",
    "daman & diu": "Dadra and Nagar Haveli and Daman and Diu",
    "dadra and nagar haveli & daman and diu": "Dadra and Nagar Haveli and Daman and Diu",
    "jammu & kashmir": "Jammu and Kashmir",
    "nct of delhi": "Delhi",
    "orissa": "Odisha",
    "pondicherry": "Puducherry",
    "uttaranchal": "Uttarakhand",
}

NFHS5_INDICATOR_PATTERNS = {
    # Child Nutrition Outcomes
    "child_stunting_pct": r"children under 5 years who are stunted",
    "child_wasting_pct": r"children under 5 years who are wasted",
    "child_severe_wasting_pct": r"children under 5 years who are severely wasted",
    "child_underweight_pct": r"children under 5 years who are underweight",
    "child_overweight_pct": r"children under 5 years who are overweight",
    # Anaemia & Adult Nutrition
    "child_anaemia_pct": r"children age 6-59 months who are anaemic",
    "women_anaemia_pct": r"all women age 15-49 years who are anaemic",
    "pregnant_anaemia_pct": r"pregnant women age 15-49 years who are anaemic",
    "women_bmi_below_normal_pct": r"women whose body mass index .* below normal",
    "women_overweight_obese_pct": r"women who are overweight or obese",
    "men_overweight_obese_pct": r"men who are overweight or obese",
    # Upstream Predictors (Dietary, Maternal Care, WASH, Education, Child Morbidity)
    "adequate_diet_children_pct": r"total children age 6-23 months receiving an adequate diet",
    "exclusive_breastfeeding_pct": r"children under age 6 months exclusively breastfed",
    "iodized_salt_pct": r"households using iodized salt",
    "mothers_ifa_100days_pct": r"mothers who consumed iron folic acid for 100 days or more",
    "mothers_4plus_anc_pct": r"mothers who had at least 4 antenatal care visits",
    "women_10plus_schooling_pct": r"women with 10 or more years of schooling",
    "women_married_before_18_pct": r"women age 20-24 years married before age 18|married before age 18",
    "improved_sanitation_pct": r"population living in households that use an improved sanitation",
    "improved_water_pct": r"improved drinking[- ]water",
    "clean_cooking_fuel_pct": r"households using clean fuel for cooking",
    "child_diarrhoea_pct": r"prevalence of diarrhoea in the 2 weeks",
    "child_ari_pct": r"prevalence of symptoms of acute respiratory infection",
    # Diet-Related Adult NCDs (for Double-Burden Clustering)
    "women_high_blood_sugar_pct": r"women.*blood sugar.*140|women.*blood sugar.*high",
    "women_hypertension_pct": r"women.*elevated blood pressure|women.*blood pressure.*hypertension",
}

# Columns where 0.0% in India.csv represents suppressed (<25 cases) or missing data, not a true zero
ZERO_IS_MISSING_COLS = [
    "child_stunting_pct",
    "child_wasting_pct",
    "child_underweight_pct",
    "child_anaemia_pct",
    "women_anaemia_pct",
    "pregnant_anaemia_pct",
    "women_bmi_below_normal_pct",
    "women_overweight_obese_pct",
    "adequate_diet_children_pct",
    "exclusive_breastfeeding_pct",
    "iodized_salt_pct",
    "mothers_ifa_100days_pct",
    "mothers_4plus_anc_pct",
    "women_10plus_schooling_pct",
    "improved_sanitation_pct",
    "improved_water_pct",
    "clean_cooking_fuel_pct",
]


def normalize_state(val: Any) -> str | None:
    if pd.isna(val):
        return None
    s = re.sub(r"\s+", " ", str(val).strip())
    return STATE_NAME_MAP.get(s.lower(), s)


def normalize_district(val: Any) -> str | None:
    if pd.isna(val):
        return None
    return re.sub(r"\s+", " ", str(val).strip())


def to_int_or_none(val: Any) -> int | None:
    if pd.isna(val):
        return None
    try:
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return None


def make_geo_key(state: str, district: str) -> str:
    s_slug = re.sub(r"[^a-z0-9]+", "_", state.lower()).strip("_")
    d_slug = re.sub(r"[^a-z0-9]+", "_", district.lower()).strip("_")
    return f"{s_slug}__{d_slug}"


def parse_nfhs_value(val: Any) -> tuple[float, bool]:
    if pd.isna(val):
        return np.nan, False
    s = str(val).strip()
    if s == "" or s.lower() in {"na", "n/a", "null", "none", "-", "--", "*"}:
        return np.nan, False

    low_sample = False
    if s.startswith("(") and s.endswith(")"):
        low_sample = True
        s = s[1:-1].strip()

    s = s.replace("%", "").replace(",", "").strip()
    try:
        v = float(s)
        return (v if 0.0 <= v <= 100.0 else np.nan), low_sample
    except ValueError:
        return np.nan, low_sample


def map_indicator_slug(raw_indicator: Any) -> str | None:
    if pd.isna(raw_indicator):
        return None
    text = re.sub(r"\s+", " ", str(raw_indicator).lower().strip())
    for slug, pattern in NFHS5_INDICATOR_PATTERNS.items():
        if re.search(pattern, text):
            return slug
    return None


def clean_nfhs5_districts(raw_csv: Path, min_valid_indicators: int = 10) -> pd.DataFrame:
    df = pd.read_csv(raw_csv, low_memory=False)
    df.columns = [re.sub(r"\s+", " ", str(c).strip()) for c in df.columns]
    col_lower = {c.lower(): c for c in df.columns}

    if "indicator" in col_lower:
        state_col = next((c for c in df.columns if c.lower() == "state"), None) or next(
            (c for c in df.columns if "state" in c.lower()), None
        )
        dist_col = "District" if "District" in df.columns else next(
            (c for c in df.columns if "district" in c.lower()), None
        )
        geo_dist_col = "DISTRICT" if "DISTRICT" in df.columns else dist_col
        ind_col = col_lower["indicator"]

        # Explicitly match 'NFHS 5', 'NFHS-5', 'NFHS_5', or 'NFHS5' (never fall back to NFHS 4)
        val_col = next(
            (c for c in df.columns if re.search(r"nfhs[\s_-]*5", c.lower())),
            next((c for c in df.columns if "total" in c.lower()), df.columns[-1]),
        )
        print(f"[INFO] District value column selected: {val_col!r}")

        df["state"] = df[state_col].apply(normalize_state)
        df["district"] = df[dist_col].apply(normalize_district)
        df["geo_district_raw"] = df[geo_dist_col].astype(str).str.strip()
        df["st_cen_cd"] = df["ST_CEN_CD"].apply(to_int_or_none) if "ST_CEN_CD" in df.columns else None
        df["dt_cen_cd"] = df["DT_CEN_CD"].apply(to_int_or_none) if "DT_CEN_CD" in df.columns else None

        df["slug"] = df[ind_col].apply(map_indicator_slug)
        df = df.dropna(subset=["state", "district", "slug"]).copy()

        parsed = df[val_col].apply(parse_nfhs_value)
        df["val"] = [p[0] for p in parsed]
        df["low_sample_flag"] = [p[1] for p in parsed]

        df = df.sort_values("val", na_position="last").drop_duplicates(subset=["state", "district", "slug"])
        wide = df.pivot(index=["state", "district"], columns="slug", values="val").reset_index()

        meta = (
            df.groupby(["state", "district"], as_index=False)
            .agg(
                has_low_sample_caveat=("low_sample_flag", "any"),
                geo_district_raw=("geo_district_raw", "first"),
                st_cen_cd=("st_cen_cd", "first"),
                dt_cen_cd=("dt_cen_cd", "first"),
            )
        )
        wide = wide.merge(meta, on=["state", "district"], how="left")
    else:
        wide = df.copy()
        state_col = next((c for c in wide.columns if "state" in c.lower()), None)
        dist_col = next((c for c in wide.columns if "district" in c.lower()), None)
        wide["state"] = wide[state_col].apply(normalize_state)
        wide["district"] = wide[dist_col].apply(normalize_district)
        wide["geo_district_raw"] = wide["district"]
        wide["st_cen_cd"] = None
        wide["dt_cen_cd"] = None

        rename_map = {}
        for c in wide.columns:
            slug = map_indicator_slug(c)
            if slug and slug not in rename_map.values():
                rename_map[c] = slug
        wide = wide.rename(columns=rename_map)

        wide["has_low_sample_caveat"] = False
        for slug in NFHS5_INDICATOR_PATTERNS:
            if slug in wide.columns:
                parsed = wide[slug].apply(parse_nfhs_value)
                wide[slug] = [p[0] for p in parsed]
                wide["has_low_sample_caveat"] = wide["has_low_sample_caveat"] | [p[1] for p in parsed]

    # Fix 1: Convert biologically/demographically impossible 0.0 cells back to NaN
    fake_zeros_fixed = 0
    for c in ZERO_IS_MISSING_COLS:
        if c in wide.columns:
            mask = wide[c] == 0.0
            fake_zeros_fixed += int(mask.sum())
            wide.loc[mask, c] = np.nan
    print(f"[INFO] Restored {fake_zeros_fixed} impossible 0.0 cells to NaN (never treat missing as zero).")

    num_cols = [c for c in NFHS5_INDICATOR_PATTERNS if c in wide.columns]
    valid_counts = wide[num_cols].notna().sum(axis=1)
    dropped = wide[valid_counts < min_valid_indicators][["state", "district"]].to_dict(orient="records")

    clean = wide[valid_counts >= min_valid_indicators].copy().reset_index(drop=True)
    clean["geo_key"] = [make_geo_key(s, d) for s, d in zip(clean["state"], clean["district"])]
    clean = clean.drop_duplicates(subset=["geo_key"]).reset_index(drop=True)

    ordered = [
        "geo_key", "state", "district", "geo_district_raw",
        "st_cen_cd", "dt_cen_cd", "has_low_sample_caveat",
    ] + num_cols
    clean = clean[ordered]
    clean.to_csv(PROCESSED_DIR / "nfhs5_districts_clean.csv", index=False)

    print(f"[OK] Districts cleaned: {len(clean)} rows kept, {len(dropped)} incomplete rows dropped.")
    if dropped:
        print(f"[INFO] Dropped incomplete districts: {dropped}")
    return clean


def clean_nfhs5_states(raw_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(raw_csv, low_memory=False)
    df.columns = [re.sub(r"\s+", " ", str(c).strip()) for c in df.columns]

    state_col = next((c for c in df.columns if "state" in c.lower() or "area" in c.lower()), df.columns[0])
    ind_col = next((c for c in df.columns if "indicator" in c.lower()), df.columns[1])
    urban_col = next((c for c in df.columns if "urban" in c.lower()), None)
    rural_col = next((c for c in df.columns if "rural" in c.lower()), None)
    total5_col = next(
        (c for c in df.columns if ("total" in c.lower() and "4" not in c.lower()) or re.search(r"nfhs[\s_-]*5", c.lower())),
        None,
    )
    total4_col = next(
        (c for c in df.columns if re.search(r"nfhs[\s_-]*4", c.lower()) or "2015" in c.lower()),
        None,
    )

    out = pd.DataFrame()
    out["state"] = df[state_col].apply(normalize_state)
    out["indicator_raw"] = df[ind_col].astype(str).str.strip()
    out["indicator_slug"] = out["indicator_raw"].apply(map_indicator_slug)

    for target_col, src_col in [
        ("nfhs5_urban", urban_col),
        ("nfhs5_rural", rural_col),
        ("nfhs5_total", total5_col),
        ("nfhs4_total", total4_col),
    ]:
        out[target_col] = [parse_nfhs_value(v)[0] for v in df[src_col]] if src_col else np.nan

    out = out.dropna(subset=["state", "indicator_slug"]).drop_duplicates(subset=["state", "indicator_slug"])
    out["nfhs_change_pp"] = (out["nfhs5_total"] - out["nfhs4_total"]).round(2)
    out["urban_rural_gap_pp"] = (out["nfhs5_rural"] - out["nfhs5_urban"]).round(2)
    out.to_csv(PROCESSED_DIR / "nfhs5_states_clean.csv", index=False)

    print(f"[OK] States cleaned: {out['state'].nunique()} regions, {len(out)} indicator records.")
    return out


def prepare_geojson(raw_geojson: Path, districts_df: pd.DataFrame) -> dict[str, Any]:
    """
    Matches GeoJSON polygons to cleaned NFHS-5 districts using 3-tier resolution:
      1. Exact (State, DISTRICT) or DISTRICT match (handles '_1' disambiguation suffixes)
      2. Census code pair (ST_CEN_CD, DT_CEN_CD)
      3. Normalized (State, Dist_name) geo_key match
    """
    geo = json.loads(raw_geojson.read_text(encoding="utf-8"))

    by_state_raw: dict[tuple[str, str], tuple[str, str, str]] = {}
    by_raw: dict[str, tuple[str, str, str]] = {}
    by_census: dict[tuple[int, int], tuple[str, str, str]] = {}
    by_geo_key: dict[str, tuple[str, str, str]] = {}

    for _, r in districts_df.iterrows():
        val = (str(r["geo_key"]), str(r["state"]), str(r["district"]))
        by_geo_key[val[0]] = val

        raw_d = str(r.get("geo_district_raw", "")).strip().lower()
        if raw_d and raw_d != "nan":
            by_state_raw[(val[1].lower(), raw_d)] = val
            by_raw.setdefault(raw_d, val)

        st_cd = to_int_or_none(r.get("st_cen_cd"))
        dt_cd = to_int_or_none(r.get("dt_cen_cd"))
        if st_cd is not None and dt_cd is not None:
            by_census[(st_cd, dt_cd)] = val

    matched = 0
    for feat in geo.get("features", []):
        props = feat.get("properties", {})
        st = normalize_state(props.get("ST_NM") or props.get("stname") or props.get("state")) or ""
        raw_d = str(props.get("DISTRICT") or "").strip()
        disp_d = normalize_district(props.get("Dist_name") or props.get("dtname") or re.sub(r"_\d+$", "", raw_d)) or ""
        st_cd = to_int_or_none(props.get("ST_CEN_CD"))
        dt_cd = to_int_or_none(props.get("DT_CEN_CD"))

        hit = (
            by_state_raw.get((st.lower(), raw_d.lower()))
            or by_raw.get(raw_d.lower())
            or (by_census.get((st_cd, dt_cd)) if (st_cd is not None and dt_cd is not None) else None)
            or by_geo_key.get(make_geo_key(st, disp_d))
        )

        if hit:
            gk, matched_st, matched_dt = hit
            feat["properties"] = {
                "state": matched_st,
                "district": matched_dt,
                "geo_key": gk,
                "has_nfhs5_data": True,
            }
            matched += 1
        else:
            feat["properties"] = {
                "state": st,
                "district": disp_d,
                "geo_key": make_geo_key(st, disp_d) if (st and disp_d) else "",
                "has_nfhs5_data": False,
            }

    out_path = PROCESSED_DIR / "districts_map.geojson"
    out_path.write_text(json.dumps(geo), encoding="utf-8")
    total = len(geo.get("features", []))
    print(f"[OK] GeoJSON normalized: {matched}/{total} polygons matched NFHS-5 districts.")
    return {"total_polygons": total, "matched_polygons": matched}


def write_docs(districts_df: pd.DataFrame, states_df: pd.DataFrame, cnns_df: pd.DataFrame, geo_stats: dict) -> None:
    audit_md = [
        "# PoshanAI – Dataset Audit Report",
        "",
        "## 1. NFHS-5 Districts (`nfhs5_districts_clean.csv`)",
        f"- **Granularity:** District-level aggregate ({len(districts_df)} districts across {districts_df['state'].nunique()} States/UTs)",
        "- **Survey Period:** 2019–21 | **Source:** MoHFW / IIPS (NFHS-5 District Fact Sheets)",
        "- **Survey Weights/PSU:** Pre-weighted by IIPS at factsheet publication; raw individual weights not included.",
        f"- **GeoJSON Polygon Match:** {geo_stats.get('matched_polygons', 0)}/{geo_stats.get('total_polygons', 0)} polygons matched.",
        "",
        "## 2. NFHS-5 States & National (`nfhs5_states_clean.csv`)",
        f"- **Granularity:** National (India) + State/UT aggregate ({states_df['state'].nunique()} entities, {len(states_df)} rows)",
        "- **Splits Supported:** Total, Urban, Rural (NFHS-5), and NFHS-4 (2015–16) Total.",
        "",
        "## 3. CNNS Micronutrient Biomarkers (`cnns_states_clean.csv`)",
        f"- **Granularity:** National (India) + {cnns_df['state'].nunique() - 1} States ({len(cnns_df)} rows, {len(cnns_df.columns)} columns)",
        "- **Survey Period:** 2016–18 | **Source:** MoHFW & UNICEF (CNNS Report Tables 6.4, 7.4, 7.10, 7.16)",
        "- **Population Cohorts (Strictly Separated):**",
        "  - Anaemia, Iron deficiency (serum ferritin), Elevated CRP: **Children aged 5–9 years** (Table 6.4)",
        "  - Vitamin A, Vitamin D, Zinc, Vitamin B12, Folate, Urinary Iodine: **Children aged 1–4 years** (Tables 7.4, 7.10, 7.16)",
    ]
    (DOCS_DIR / "data-audit.md").write_text("\n".join(audit_md), encoding="utf-8")

    dict_md = ["# PoshanAI – Data Dictionary", "", "## NFHS-5 Districts (`nfhs5_districts_clean.csv`)"]
    dict_md.append("| Column | Missing (%) | Min | Median | Max |")
    dict_md.append("| :--- | ---: | ---: | ---: | ---: |")
    skip_stats = {"has_low_sample_caveat", "st_cen_cd", "dt_cen_cd"}
    for col in districts_df.columns:
        miss = round(float(districts_df[col].isna().mean() * 100), 2)
        if pd.api.types.is_numeric_dtype(districts_df[col]) and col not in skip_stats:
            dict_md.append(
                f"| `{col}` | {miss}% | {districts_df[col].min():.1f} | {districts_df[col].median():.1f} | {districts_df[col].max():.1f} |"
            )
        else:
            dict_md.append(f"| `{col}` | {miss}% | - | - | - |")

    dict_md.extend(["", "## CNNS State Biomarkers (`cnns_states_clean.csv`)", "| Column | Missing (%) | Sample Values |", "| :--- | ---: | :--- |"])
    for col in cnns_df.columns:
        miss = round(float(cnns_df[col].isna().mean() * 100), 2)
        samples = ", ".join(str(x) for x in cnns_df[col].dropna().unique()[:3])
        dict_md.append(f"| `{col}` | {miss}% | {samples} |")
    (DOCS_DIR / "data-dictionary.md").write_text("\n".join(dict_md), encoding="utf-8")

    limit_md = [
        "# PoshanAI – Data & Clinical Limitations",
        "",
        "1. **No Clinical Diagnosis:** All indicators and ML outputs represent population-level statistical estimates for community programme planning—never individual medical diagnoses or supplement prescriptions.",
        "2. **Geographic Granularity Boundary:** Lab-tested micronutrient biomarkers (Iron ferritin, Vitamin A, D, Zinc, B12, Folate, Urinary Iodine) exist only at the **State** level (CNNS 2016–18). They are displayed as state-level context on district pages and never interpolated to districts.",
        "3. **Age Cohort Separation in CNNS:** Anaemia, Iron, and CRP values come from CNNS Table 6.4 (**5–9 years**), while Vitamin A, D, Zinc, B12, Folate, and Iodine come from Tables 7.4/7.10/7.16 (**1–4 years**).",
        "4. **Anaemia Measurement Difference:** NFHS-5 uses capillary finger-prick blood (HemoCue), whereas CNNS uses venous whole blood; values are not directly comparable across the two surveys.",
        "5. **Suppressed & Missing Values (Fake-Zero Remediation):** In the community-compiled NFHS-5 district CSV, suppressed `<25` sample cells (`*`) were encoded as `0.0`. PoshanAI restores biologically/demographically impossible `0.0` entries back to `null` (alongside CNNS suppressed values for Nagaland and Rajasthan) so unavailable districts render in **grey** on maps and never distort ML training.",
        "6. **Low-Sample NFHS-5 Caveat:** District estimates originally printed in parentheses `(25–49 unweighted cases)` are flagged via `has_low_sample_caveat = true`.",
    ]
    (DOCS_DIR / "data-limitations.md").write_text("\n".join(limit_md), encoding="utf-8")
    print("[OK] Wrote docs/data-audit.md, docs/data-dictionary.md, docs/data-limitations.md")


if __name__ == "__main__":
    districts = clean_nfhs5_districts(RAW_DIR / "nfhs5_districts_raw.csv")
    states = clean_nfhs5_states(RAW_DIR / "NFHS-5-States.csv")
    cnns = pd.read_csv(PROCESSED_DIR / "cnns_states_clean.csv")

    geo_stats = {}
    if (RAW_DIR / "Districts.geojson").exists():
        geo_stats = prepare_geojson(RAW_DIR / "Districts.geojson", districts)

    write_docs(districts, states, cnns, geo_stats)