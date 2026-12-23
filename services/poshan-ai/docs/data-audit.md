# PoshanAI – Dataset Audit Report

## 1. NFHS-5 Districts (`nfhs5_districts_clean.csv`)
- **Granularity:** District-level aggregate (706 districts across 36 States/UTs)
- **Survey Period:** 2019–21 | **Source:** MoHFW / IIPS (NFHS-5 District Fact Sheets)
- **Survey Weights/PSU:** Pre-weighted by IIPS at factsheet publication; raw individual weights not included.
- **GeoJSON Polygon Match:** 639/641 polygons matched.

## 2. NFHS-5 States & National (`nfhs5_states_clean.csv`)
- **Granularity:** National (India) + State/UT aggregate (37 entities, 851 rows)
- **Splits Supported:** Total, Urban, Rural (NFHS-5), and NFHS-4 (2015–16) Total.

## 3. CNNS Micronutrient Biomarkers (`cnns_states_clean.csv`)
- **Granularity:** National (India) + 30 States (31 rows, 29 columns)
- **Survey Period:** 2016–18 | **Source:** MoHFW & UNICEF (CNNS Report Tables 6.4, 7.4, 7.10, 7.16)
- **Population Cohorts (Strictly Separated):**
  - Anaemia, Iron deficiency (serum ferritin), Elevated CRP: **Children aged 5–9 years** (Table 6.4)
  - Vitamin A, Vitamin D, Zinc, Vitamin B12, Folate, Urinary Iodine: **Children aged 1–4 years** (Tables 7.4, 7.10, 7.16)