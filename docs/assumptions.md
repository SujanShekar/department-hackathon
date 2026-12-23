# Synthetic Data & Modelling Assumptions (PoshanAI Module 2)

> **Important:** All longitudinal predictions in this prototype are **estimates generated from synthetic data** (`is_synthetic = 1`), not medical advice or validated clinical outcomes.

## 1. Target Population
- Indian adults aged **18–45 years**.
- BMI classified using **Asian-Indian Consensus cut-offs**:
  - Underweight: `< 18.5 kg/m²`
  - Normal: `18.5 – 22.9 kg/m²`
  - Overweight: `23.0 – 24.9 kg/m²`
  - Obese: `>= 25.0 kg/m²`

## 2. Food & Nutrient References
- Food composition values are sourced deterministically from **Indian Nutrient Databank (`INDB.xlsx`)** (1,014 Indian recipes).
- Nutrient adequacy is compared against **ICMR-NIN 2020 / updated 2024** adult EAR/RDA tables (65 kg reference man, 55 kg reference woman, 0.83 g/kg protein RDA, 30 g/2000 kcal dietary fibre).

## 3. Dynamic Energy-Balance Model (Synthetic Generator)
- Fixed random seed: `RANDOM_SEED = 42`.
- **250 synthetic `person_id`s**, each tracked for **112 days (16 weeks)** with weekly weighed measurements.
- **Basal Metabolic Rate (BMR)** uses the Mifflin-St Jeor equation and updates every day as weight changes.
- **Workout expenditure** uses Compendium MET values: `(MET - 1) * weight_kg * (duration_min / 60)`.
- **NEAT** combines step count (`~0.04 kcal * (weight_kg / 65)` per step) and sedentary penalty above 8 hours/day.
- **TDEE** includes a 10% Thermic Effect of Food (TEF) and an individual metabolic factor (`Normal(1.0, 0.055)`).
- **Daily weight change** follows `(intake_kcal - tdee_kcal) / 7700.0`, with weekly scale noise `Normal(0, 0.2 kg)`.

## 4. Known Limitations
- A model trained on synthetic data learns the generator's energy-balance assumptions and noise distribution; it does not prove real-world clinical efficacy.
- Real-world longitudinal Indian cohorts (with consented repeated weights, food logs, and wearable/activity records) are required for clinical validation.
