# Drift Monitoring & Retraining Policy (PoshanAI Module 2)

## 1. Drift Detection (Evidently)
- `src/poshanai/monitoring/drift_report.py` compares the **reference** feature distribution (training `person_id` cohort) against **current** incoming/test cohort features (`FEATURE_COLS`) using Evidently's `DataDriftPreset`.
- Output artifacts: `reports/evidently_drift_report.html` and `reports/drift_summary.json`.

## 2. Documented Retraining Trigger
Retraining is **automatically triggered** when any of the following conditions is met:
1. **Feature Drift Share >= 30% (`0.30`)**: At least 30% of monitored input features show statistically significant distribution shift in the Evidently report.
2. **Prediction Error Degradation**: Rolling 12-week validation/production MAE increases by **>= 0.5 kg** above the registered MLflow baseline.
3. **Reference Standard / Data Update**: A new version of `INDB.xlsx` or ICMR-NIN RDA/EAR reference tables is committed to DVC.

## 3. Retraining Procedure
1. Re-run `dvc repro` to regenerate/validate data and retrain Regression, Classification, and Clustering models.
2. Compare candidate metrics against the current Production model in MLflow.
3. Promote the new model only if validation MAE / macro-F1 improves or recovers baseline performance.
