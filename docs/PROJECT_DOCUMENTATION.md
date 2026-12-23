# PoshanAI — Complete Project & MLOps Documentation

> **Disclaimer:** All individual 4-, 8-, and 12-week weight projections, lifestyle clusters, and 3D avatar profiles in Module 2 are **estimates from synthetic data** for educational decision support only — **not medical advice**. Population indicators in Module 1 reflect NFHS-5 and CNNS aggregates.

---

## 1. Project Overview

**PoshanAI** is an India-focused nutrition intelligence platform combining two integrated modules:
- **Module 1 (Community & Geographic Intelligence)**: Next.js App Router (`/` Map Explorer, `/ai` AI Centre, `/insights`, `/sources`, `/surveys`) backed by `services/poshan-ai/backend/api/main.py` (`127.0.0.1:8000`) for state/district NFHS-5 and CNNS analysis.
- **Module 2 (Individual Nutrition Assessment & 3D AI Fitness Avatar)**: Integrated directly into `/community` (`components/Module2Assessment.tsx`, `components/FitnessAvatar3D.tsx`) and also available as a standalone Streamlit prototype (`src/poshanai/dashboard/app.py`), backed by `src/poshanai/api/main.py` (`127.0.0.1:8002`).

---

## 2. What We Built (End-to-End Architecture)

### A. Deterministic Calculations (`src/poshanai/calculations/`)
- **Anthropometry (`anthropometry.py`)**: Computes BMI and classifies adults aged 18–45 using **Asian-Indian Consensus cut-offs** (`< 18.5` Underweight, `18.5–22.9` Normal, `23.0–24.9` Overweight, `>= 25.0` Obese). Rejects `< 18`.
- **Energy Expenditure (`energy.py`)**: Estimates Basal Metabolic Rate (Mifflin-St Jeor), workout expenditure from Compendium METs, NEAT from daily steps and sedentary hours, 10% Thermic Effect of Food (TEF), and ICMR-NIN activity tier (`sedentary`, `moderate`, `heavy`).
- **INDB & ICMR-NIN Gap Analysis (`nutrients.py`)**: Deterministic nutrient lookup across **1,014 Indian recipes** from `data/raw/INDB.xlsx` and comparison against **ICMR-NIN 2020/2024** adult EAR/RDA values (`data/reference/icmr_nin_rda_2024.json`).

### B. Synthetic Longitudinal Data & SQLite (`src/poshanai/data/`)
- **Dynamic Energy-Balance Generator (`synthetic.py`)**: Generates **28,000 daily records** for **250 synthetic `person_id`s** over **112 days (16 weeks)** with fixed `RANDOM_SEED = 42`. Expenditure updates daily as weight changes, with individual metabolic variation (`Normal(1.0, 0.055)`) and weekly scale noise (`Normal(0, 0.2 kg)`).
- **Storage (`schema.py`)**: Persists 7 relational tables (`profiles`, `food_logs`, `daily_nutrients`, `workout_logs`, `daily_activity`, `health_measurements`, `prediction_history`) in `data/processed/poshanai.db` and `data/processed/daily_panel.parquet`.

### C. Interactive 3D AI Fitness Avatar (`assets/avatar.glb`, `components/FitnessAvatar3D.tsx`, `src/poshanai/dashboard/avatar.py`)
- **Offline Spline-Matched GLB**: Built `assets/avatar.glb` (394 KB, also served at `public/assets/avatar.glb`) with named anatomical groups (`Torso`, `Abdomen`, `Hips`, `LeftArm`, `RightArm`, `LeftLeg`, `RightLeg`, `HeadGroup`, `FemaleHairBack`, `StudioPlatform`).
- **Illustrative Visual Mapping**: Combines backend `bmi`, `bmi_category`, `activity_tier`, and workout routine to assign `Slim`, `Fit`, `Built / Muscular`, or `Obese` (without relying on BMI alone).
- **Live Morphing & Controls**: Smoothly scales X and Z axes (keeping Y height constant) as weight/BMI changes across current and projected scenarios, with 360° `OrbitControls`, zoom, and breathing idle animation.

### D. Unified Next.js + FastAPI Integration
- **Next.js `/community` (`components/SectionPage.tsx`)**: Defaults to **Individual Assessment & 3D Avatar (Module 2)** with a two-step workflow (Step 1: Intake → Step 2: Assessment Details + 3D Avatar) and preserves **Community Aggregate Surveys (Module 1)** in the second tab.
- **API Proxies**: `/api/poshan/*` forwards to Module 1 (`:8000`); `/api/mod2/*` forwards to Module 2 (`:8002`, with fallback to `:8000`).

---

## 3. Machine Learning Models Explained

All models use a **strict `person_id`-grouped split** (`70% train / 15% val / 15% test`, zero person overlap) and **strictly causal features** computed only from `<= anchor_day_idx` (`src/poshanai/models/features.py`) so no future information leaks into training.

### 1. Weight Trajectory Regression (4, 8, and 12 Weeks)
- **File**: `src/poshanai/models/train_regression.py`
- **Models Compared**: `LinearRegression` (baseline) vs. `XGBRegressor` (`n_estimators=180`, `max_depth=3`, `learning_rate=0.05`).
- **Uncertainty Quantification**: Computes the empirical 90th percentile absolute residual on the validation set (`q90_half_width_kg`) so every prediction returns a range `[low, mid, high]` rather than a single point estimate.
- **Registered Models & Test Results**:
  - `poshanai-weight-4w` (`linear_regression`): Test MAE `0.313 kg`, Test RMSE `0.372 kg`, 90% half-width `±0.68 kg`.
  - `poshanai-weight-8w` (`linear_regression`): Test MAE `0.421 kg`, Test RMSE `0.511 kg`, 90% half-width `±0.95 kg`.
  - `poshanai-weight-12w` (`linear_regression`): Test MAE `0.576 kg`, Test RMSE `0.701 kg`, 90% half-width `±1.34 kg`.

### 2. 12-Week Weight Trend Classification
- **File**: `src/poshanai/models/train_classification.py`
- **Classes**: `lose` (`delta < -1.0 kg`), `stable` (`|delta| <= 1.0 kg`), `gain` (`delta > +1.0 kg`).
- **Models Compared**: `StandardScaler + LogisticRegression` vs. `RandomForestClassifier` (`n_estimators=200`, `max_depth=6`).
- **Registered Model & Test Results**:
  - `poshanai-weight-class-12w` (`random_forest`): Test Accuracy `0.8649`, Test Macro-F1 `0.854`.

### 3. Lifestyle Pattern Clustering
- **File**: `src/poshanai/models/train_clustering.py`
- **Algorithm**: `StandardScaler + KMeans` (`n_init=15`) on 6 diet and activity features (`avg_intake_kcal`, `avg_protein_g`, `avg_fibre_g`, `avg_workout_min`, `avg_steps`, `avg_sedentary_hours`).
- **Model Selection**: Evaluates `k = 2..8` using Silhouette score, Davies-Bouldin index, and interpretability (`best_k = 3`, registered as `poshanai-lifestyle-clusters`).
- **Plain-Language Clusters**:
  - **Cluster 0**: Sedentary / low-workout pattern with higher-calorie, higher-protein intake (~2,455 kcal/day, 65 g protein, 6,237 steps/day, 8.9 h sedentary).
  - **Cluster 1**: Sedentary / low-workout pattern with moderate/lower-calorie, lower-protein intake (~1,744 kcal/day, 45 g protein, 5,798 steps/day, 8.6 h sedentary).
  - **Cluster 2**: Active pattern with regular workouts & higher steps (~2,229 kcal/day, 57 g protein, 9,948 steps/day, 5.5 h sedentary).

---

## 4. MLOps Stack

| Tool | Purpose | Key Files |
|---|---|---|
| **MLflow** | Logs all training runs (params, metrics) and registers best models in SQLite (`mlflow.db`) | `src/poshanai/models/train_*.py` |
| **DVC** | Versions `data/raw/INDB.xlsx` and defines reproducible pipeline stages (`generate_data`, `train_*`) | `dvc.yaml`, `data/raw/INDB.xlsx.dvc` |
| **FastAPI** | Serves deterministic nutrition calculations, ML predictions, and 4 what-if scenarios | `src/poshanai/api/main.py` |
| **Docker Compose** | Runs MLflow (`:5000`), FastAPI (`:8000`), and Streamlit (`:8501`) with one command | `docker-compose.yml`, `Dockerfile.*` |
| **GitHub Actions** | Runs `pytest` unit tests, smoke data/model training, and API integration tests on push/PR | `.github/workflows/ci.yml` |
| **Evidently** | Generates HTML/JSON data drift reports comparing reference vs. current cohorts (`retrain_triggered` at `>= 30%` drift) | `src/poshanai/monitoring/drift_report.py`, `docs/retraining_policy.md` |
