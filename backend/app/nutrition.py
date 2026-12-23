"""Descriptive, unweighted nutrition summaries. No clinical diagnosis or inferred biomarkers."""
from math import isfinite

NUTRIENTS = ("iron", "vitamin_a", "vitamin_d", "vitamin_b12", "folate", "calcium", "zinc", "iodine", "protein")
KINDS = ("biochemical", "intake", "adult_bmi", "child_growth", "dietary", "food_security")
GROWTH = ("stunting", "wasting", "underweight", "thinness")
BMI_KEYS = ("underweight", "normal", "overweight", "obese")
BMI_REFERENCE = "WHO international adult BMI classification, 18+; non-pregnant, non-postpartum"


def integer(value, name, optional=False):
    if value is None or value == "":
        if optional:
            return None
        raise ValueError(name + " is required")
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValueError(name + " must be a count") from None
    if not isfinite(n) or n < 0 or not n.is_integer():
        raise ValueError(name + " must be a nonnegative integer")
    return int(n)


def text(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > 300:
        raise ValueError(key + " is required")
    return value.strip()


def normalize(row):
    if not isinstance(row, dict):
        raise ValueError("Expected an aggregate row")
    out = {k: text(row, k) for k in ("kind", "indicator", "geography", "level", "source",
                                     "population", "age_group", "sex", "reference")}
    if out["kind"] not in KINDS or out["level"] not in ("national", "state", "district", "community"):
        raise ValueError("Unsupported kind or geographic level")
    if out["source"] == "demo":
        raise ValueError("Source name is reserved")
    if out["level"] == "national" and out["geography"] != "India":
        raise ValueError("National geography must be India")
    out["parent"] = str(row.get("parent") or "").strip()
    out["state"] = str(row.get("state") or "").strip()
    if out["level"] in ("district", "community") and not out["parent"]:
        raise ValueError("Parent geography is required")
    if out["level"] == "community" and not out["state"]:
        raise ValueError("Community state is required")
    kind, indicator = out["kind"], out["indicator"]
    allowed = (NUTRIENTS if kind in ("biochemical", "intake") else
               ("adult_bmi",) if kind == "adult_bmi" else
               GROWTH if kind == "child_growth" else
               ("dietary_diversity",) if kind == "dietary" else ("food_insecurity",))
    if indicator not in allowed:
        raise ValueError("Indicator does not match measurement kind")
    if kind == "biochemical" and indicator == "protein":
        raise ValueError("Protein status requires a separately validated assessment; use intake")
    out["year"] = integer(row.get("year"), "year")
    if not 1900 <= out["year"] <= 2100:
        raise ValueError("Invalid year")
    out["assessed"] = integer(row.get("assessed"), "assessed")
    if out["assessed"] == 0:
        raise ValueError("assessed must be positive")
    if out["level"] == "community" and out["assessed"] < 10:
        raise ValueError("Community groups below 10 are withheld")
    if kind == "adult_bmi":
        counts = {k: integer(row.get(k), k) for k in BMI_KEYS}
        if sum(counts.values()) != out["assessed"]:
            raise ValueError("BMI category counts must sum to assessed")
        out.update(counts)
        mean = row.get("mean_bmi")
        if mean is not None and mean != "":
            try:
                mean = float(mean)
            except (TypeError, ValueError):
                raise ValueError("Invalid mean BMI") from None
            if not isfinite(mean) or mean <= 0:
                raise ValueError("Invalid mean BMI")
            out["mean_bmi"] = mean
        else:
            out["mean_bmi"] = None
    else:
        out["below"] = integer(row.get("below"), "below")
        out["within"] = integer(row.get("within"), "within", True)
        out["above"] = integer(row.get("above"), "above", True)
        if sum(out[k] or 0 for k in ("below", "within", "above")) > out["assessed"]:
            raise ValueError("Category counts exceed assessed")
    return out


def adult_measurements(meta, records):
    if not isinstance(meta, dict) or not isinstance(records, list):
        raise ValueError("Provide metadata and measurement rows")
    if len(records) > 20000:
        raise ValueError("Provide at most 20,000 measurements")
    age_group = meta.get("age_group")
    if age_group not in ("Adults 18+", "Adults 18–59", "Adults 60+"):
        raise ValueError("Choose a supported adult age group")
    if not meta.get("sex"):
        raise ValueError("Specify the assessed sex group")
    counts = dict.fromkeys(BMI_KEYS, 0)
    total = 0.0
    excluded = 0
    for r in records:
        try:
            if not isinstance(r, dict) or r.get("pregnant") is not False or r.get("postpartum") is not False:
                raise ValueError()
            age = float(r["age_years"])
            height = float(r["height_cm"])
            weight = float(r["weight_kg"])
            if not all(isfinite(v) for v in (age, height, weight)) or not (18 <= age <= 120 and 50 <= height <= 250 and 10 <= weight <= 400):
                raise ValueError()
            if (age_group == "Adults 18–59" and age >= 60) or (age_group == "Adults 60+" and age < 60):
                raise ValueError()
            if meta["sex"] != "All" and r.get("sex") != meta["sex"]:
                raise ValueError()
            bmi = weight / (height / 100) ** 2
            if not 10 <= bmi <= 80:
                raise ValueError()
            key = "underweight" if bmi < 18.5 else "normal" if bmi < 25 else "overweight" if bmi < 30 else "obese"
            counts[key] += 1
            total += bmi
        except (KeyError, TypeError, ValueError, OverflowError):
            excluded += 1
    n = sum(counts.values())
    if not n:
        raise ValueError("No eligible adult measurements")
    row = {**meta, **counts, "kind": "adult_bmi", "indicator": "adult_bmi",
           "reference": BMI_REFERENCE, "assessed": n, "mean_bmi": total / n}
    return [normalize(row)], excluded


def percentages(row):
    keys = BMI_KEYS if row["kind"] == "adult_bmi" else ("below", "within", "above")
    return {k: round(100 * row[k] / row["assessed"], 2) if row.get(k) is not None else None for k in keys}


def map_values(row):
    p = percentages(row)
    if row["kind"] == "adult_bmi":
        return [("bmi_" + k, p[k]) for k in BMI_KEYS]
    if row["kind"] in ("biochemical", "intake"):
        suffix = "status" if row["kind"] == "biochemical" else "intake"
        return [(row["indicator"] + "_" + suffix, p["below"]),
                (row["indicator"] + "_" + suffix + "_within", p["within"]),
                (row["indicator"] + "_" + suffix + "_above", p["above"])]
    return [(row["indicator"], p["below"])]


def analyze(payload):
    if not isinstance(payload, dict):
        raise ValueError("Expected an object")
    excluded = 0
    if payload.get("mode") == "adult_measurements":
        rows, excluded = adult_measurements(payload.get("metadata"), payload.get("records"))
    else:
        raw = payload.get("rows", [])
        if not isinstance(raw, list) or len(raw) > 20000:
            raise ValueError("Provide at most 20,000 aggregate rows")
        rows = [normalize(r) for r in raw]
    seen = set()
    assessments, estimates = [], []
    for row in rows:
        key = tuple(row[k] for k in ("source", "year", "level", "geography", "parent", "state",
                                      "population", "age_group", "sex", "kind", "indicator"))
        if key in seen:
            raise ValueError("Duplicate assessment for the same scope")
        seen.add(key)
        assessments.append({**row, "percentages": percentages(row)})
        for indicator, value in map_values(row):
            estimates.append({k: row[k] for k in ("geography", "level", "parent", "state", "source", "year",
                                                  "population", "age_group", "sex", "reference")} |
                             {"indicator": indicator, "value": value, "kind": row["kind"]})
    scope = payload.get("scope") or {}
    if not isinstance(scope, dict):
        raise ValueError("Scope must be an object")
    selected = [r for r in estimates if "geography" in scope and "level" in scope and r["value"] is not None and all(
        r.get(k) == v for k, v in scope.items() if k in ("source", "year", "level", "geography", "parent", "state", "population", "age_group", "sex"))]
    index_fields = ("source", "year", "population", "age_group", "sex", "indicator", "reference", "level", "geography")
    index = {tuple(r[k] for k in index_fields): r for r in estimates if r["value"] is not None}
    insights = []
    for r in selected:
        if r["level"] == "national":
            continue
        comparator = r["parent"] if r["level"] in ("district", "community") else "India"
        level = "state" if r["level"] == "district" else "district" if r["level"] == "community" else "national"
        target = {**r, "geography": comparator, "level": level}
        match = index.get(tuple(target[k] for k in index_fields))
        if match and abs(r["value"] - match["value"]) >= 0.01:
            insights.append({"indicator": r["indicator"], "region": r["geography"], "comparison": comparator,
                             "value": r["value"], "comparison_value": match["value"],
                             "difference": round(r["value"] - match["value"], 2),
                             "source": r["source"], "year": r["year"], "reference": r["reference"]})
    return {"assessments": assessments, "estimates": estimates, "insights": insights,
            "excluded": excluded, "method": "Unweighted assessed sample counts"}

