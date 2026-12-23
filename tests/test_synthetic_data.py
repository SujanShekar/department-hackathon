"""Unit tests for Phase 2 synthetic data generator and SQLite schema."""

from pathlib import Path

from poshanai.data.synthetic import generate_synthetic_dataset


def test_synthetic_generator_creates_plausible_data(tmp_path: Path):
    db_path = tmp_path / "test_poshanai.db"
    panel = generate_synthetic_dataset(
        n_persons=15,
        n_days=90,
        seed=42,
        output_dir=tmp_path,
        db_path=db_path,
    )
    assert db_path.exists()
    assert (tmp_path / "daily_panel.parquet").exists()
    assert panel["person_id"].nunique() == 15
    assert len(panel) == 15 * 90
    assert panel["age"].between(18, 45).all()
    assert panel["energy_kcal"].gt(500).all()
    assert panel["estimated_tdee_kcal"].gt(1000).all()
