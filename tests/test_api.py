"""Unit/integration tests for FastAPI endpoints."""

from fastapi.testclient import TestClient

from poshanai.api.main import app

client = TestClient(app)


def test_health_and_foods():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"

    foods_resp = client.get("/foods", params={"q": "chai", "limit": 5})
    assert foods_resp.status_code == 200
    assert len(foods_resp.json()) >= 1


def test_assess_endpoint():
    payload = {
        "age": 29,
        "sex": "male",
        "height_cm": 172.0,
        "weight_kg": 74.0,
        "diet_preference": "vegetarian",
        "food_logs": [
            {"food_name": "Hot tea (Garam Chai)", "quantity_g": 200.0, "meal_type": "breakfast"},
            {"food_name": "Dal", "quantity_g": 350.0, "meal_type": "lunch"},
        ],
        "workout_type": "running",
        "workout_minutes": 30.0,
        "workout_intensity": "moderate",
        "workout_days_per_week": 3,
        "steps": 7500,
        "sedentary_hours": 8.0,
    }
    resp = client.post("/assess", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert "synthetic data" in body["disclaimer"].lower()
    assert "current_assessment" in body
    assert set(body["what_if_scenarios"].keys()) == {"current", "better_diet", "more_exercise", "both"}
