from fastapi import FastAPI, HTTPException
from .services import INDICATORS, estimates
from .database import published_estimates
from .nutrition import analyze

app = FastAPI(title="PoshanAI aggregate analytics", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok", "scope": "aggregate demo"}


@app.get("/catalogue")
def catalogue():
    return published_estimates()


@app.post("/nutrition/analyze")
def nutrition_analysis(payload: dict):
    try:
        return analyze(payload)
    except (ValueError, TypeError, KeyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/indicators")
def indicators():
    return INDICATORS


@app.get("/estimates")
def get_estimates(indicator: str = "stunting", level: str | None = None, parent: str | None = None):
    if level and level not in ("national", "state", "district"):
        raise HTTPException(status_code=422, detail="Unsupported geographic level")
    try:
        return estimates(indicator, level, parent)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/models")
def models():
    return {
        "prediction": {"status": "unavailable", "reason": "No validated target and independent features"},
        "classification": {"status": "unavailable", "reason": "No validated labels or reference tables"},
        "clustering": {"status": "unavailable", "reason": "No household feature dataset"},
    }

