"""SQLite schema for PoshanAI Module 2."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from poshanai.config import SQLITE_DB_PATH

DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS profiles (
        person_id TEXT PRIMARY KEY,
        age INTEGER NOT NULL CHECK (age BETWEEN 18 AND 45),
        sex TEXT NOT NULL,
        height_cm REAL NOT NULL,
        baseline_weight_kg REAL NOT NULL,
        diet_preference TEXT NOT NULL,
        state TEXT NOT NULL,
        occupation_activity TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS food_logs (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id TEXT NOT NULL,
        log_date TEXT NOT NULL,
        meal_type TEXT NOT NULL,
        food_code TEXT NOT NULL,
        food_name TEXT NOT NULL,
        quantity_g REAL NOT NULL,
        FOREIGN KEY (person_id) REFERENCES profiles(person_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS daily_nutrients (
        person_id TEXT NOT NULL,
        log_date TEXT NOT NULL,
        energy_kcal REAL NOT NULL,
        protein_g REAL NOT NULL,
        carb_g REAL NOT NULL,
        fat_g REAL NOT NULL,
        fibre_g REAL NOT NULL,
        calcium_mg REAL NOT NULL,
        iron_mg REAL NOT NULL,
        zinc_mg REAL NOT NULL,
        vitc_mg REAL NOT NULL,
        PRIMARY KEY (person_id, log_date),
        FOREIGN KEY (person_id) REFERENCES profiles(person_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS workout_logs (
        workout_id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id TEXT NOT NULL,
        log_date TEXT NOT NULL,
        activity_type TEXT NOT NULL,
        duration_min REAL NOT NULL,
        intensity TEXT NOT NULL,
        days_per_week INTEGER NOT NULL,
        FOREIGN KEY (person_id) REFERENCES profiles(person_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS daily_activity (
        person_id TEXT NOT NULL,
        log_date TEXT NOT NULL,
        steps INTEGER NOT NULL,
        walking_min REAL NOT NULL,
        sedentary_hours REAL NOT NULL,
        estimated_tdee_kcal REAL NOT NULL,
        PRIMARY KEY (person_id, log_date),
        FOREIGN KEY (person_id) REFERENCES profiles(person_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS health_measurements (
        person_id TEXT NOT NULL,
        measure_date TEXT NOT NULL,
        weight_kg REAL NOT NULL,
        bmi REAL NOT NULL,
        bmi_category TEXT NOT NULL,
        is_synthetic INTEGER NOT NULL DEFAULT 1,
        PRIMARY KEY (person_id, measure_date),
        FOREIGN KEY (person_id) REFERENCES profiles(person_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS prediction_history (
        pred_id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id TEXT NOT NULL,
        pred_date TEXT NOT NULL,
        horizon_weeks INTEGER NOT NULL,
        scenario TEXT NOT NULL,
        pred_weight_low REAL NOT NULL,
        pred_weight_mid REAL NOT NULL,
        pred_weight_high REAL NOT NULL,
        weight_class TEXT NOT NULL,
        cluster_id INTEGER NOT NULL,
        model_version TEXT NOT NULL,
        FOREIGN KEY (person_id) REFERENCES profiles(person_id)
    );
    """,
]


def init_sqlite_db(db_path: Path = SQLITE_DB_PATH) -> sqlite3.Connection:
    """Create SQLite database and tables if they do not exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    for stmt in DDL_STATEMENTS:
        conn.execute(stmt)
    conn.commit()
    return conn
