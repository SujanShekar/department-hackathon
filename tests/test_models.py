"""Unit tests for Phase 3 causal feature engineering and person_id splitting."""

import pandas as pd

from poshanai.data.synthetic import generate_synthetic_dataset
from poshanai.models.features import build_supervised_dataset, classify_weight_change, split_by_person_id


def test_person_id_split_has_zero_overlap(tmp_path):
    panel = generate_synthetic_dataset(
        n_persons=20,
        n_days=112,
        seed=42,
        output_dir=tmp_path,
        db_path=tmp_path / "split_test.db",
    )
    sup = build_supervised_dataset(panel)
    train_df, val_df, test_df = split_by_person_id(sup)

    train_ids = set(train_df["person_id"])
    val_ids = set(val_df["person_id"])
    test_ids = set(test_df["person_id"])

    assert train_ids.isdisjoint(val_ids)
    assert train_ids.isdisjoint(test_ids)
    assert val_ids.isdisjoint(test_ids)
    assert len(train_df) + len(val_df) + len(test_df) == len(sup)


def test_classify_weight_change():
    assert classify_weight_change(-1.5) == "lose"
    assert classify_weight_change(0.5) == "stable"
    assert classify_weight_change(-1.0) == "stable"
    assert classify_weight_change(1.0) == "stable"
    assert classify_weight_change(1.8) == "gain"
