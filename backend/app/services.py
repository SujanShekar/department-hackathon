"""Aggregate-only analytics services for the prototype."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
INDICATORS = (
    {"id": "stunting", "definition": "Height-for-age below -2 SD"},
    {"id": "wasting", "definition": "Weight-for-height below -2 SD"},
    {"id": "underweight", "definition": "Weight-for-age below -2 SD"},
)
BASE = {"stunting": 31.4, "wasting": 17.2, "underweight": 28.6}


def js_hash(text):
    h = 2166136261
    encoded = text.encode("utf-16-le")
    for i in range(0, len(encoded), 2):
        h ^= int.from_bytes(encoded[i:i+2], "little")
        h = (h * 16777619) & 0xffffffff
    return h


def demo_value(name, level, parent, indicator):
    if level == "national":
        return BASE[indicator]
    if level == "district" and (parent != "Karnataka" or name not in
            ["Mysuru", "Bengaluru Urban", "Belagavi", "Mandya"]):
        return None
    special = {"Karnataka": {"stunting": 30.2, "wasting": 18.4, "underweight": 27.1},
               "Mysuru": {"stunting": 26.8, "wasting": 15.6, "underweight": 23.4}}
    if name in special:
        return special[name][indicator]
    return round(BASE[indicator] - 9 + (js_hash(name + indicator) % 180) / 10, 1)


def estimates(indicator, level=None, parent=None):
    if indicator not in BASE:
        raise ValueError("Unknown indicator")
    areas = [{"name": "India", "level": "national", "parent": None}]
    for filename, kind in [("states", "state"), ("districts", "district")]:
        geo = json.loads((ROOT / "public" / "geo" / (filename + ".json")).read_text(encoding="utf-8"))
        areas.extend({"name": f["properties"]["name"], "level": kind,
                      "parent": f["properties"].get("state")} for f in geo["features"])
    result = []
    for area in areas:
        if level and area["level"] != level:
            continue
        if parent and area["parent"] != parent:
            continue
        value = demo_value(area["name"], area["level"], area["parent"], indicator)
        result.append({**area, "indicator": indicator, "value": value, "unit": "%",
                       "population": "Children under 5", "year": 2024,
                       "source": "Synthetic demo", "kind": "illustrative"})
    return result

