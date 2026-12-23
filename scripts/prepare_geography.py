"""Prepare compact local map assets from the pinned boundary catalogue."""
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEO = ROOT / "public" / "geo"


def simplify(points, tolerance=0.018):
    if len(points) < 4:
        return points
    a, b = points[0], points[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    largest, index = 0, 0
    for i, p in enumerate(points[1:-1], 1):
        t = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dy) / length)) if length else 0
        distance = (p[0]-a[0]-t*dx)**2 + (p[1]-a[1]-t*dy)**2
        if distance > largest:
            largest, index = distance, i
    if largest > tolerance**2:
        return simplify(points[:index+1], tolerance)[:-1] + simplify(points[index:], tolerance)
    return [a, b]


def ring(points):
    result = simplify(points)
    if len(result) < 4:
        result = points if len(points) < 5 else [points[0], points[len(points)//3], points[2*len(points)//3], points[0]]
    return [[round(x, 4), round(y, 4)] for x, y, *_ in result]


def compact(geometry):
    if geometry["type"] == "Polygon":
        return {"type": "Polygon", "coordinates": [ring(r) for r in geometry["coordinates"]]}
    if geometry["type"] == "MultiPolygon":
        return {"type": "MultiPolygon", "coordinates": [[ring(r) for r in p] for p in geometry["coordinates"]]}
    return geometry


def boundary_lines(features):
    edges = defaultdict(Counter)
    for f in features:
        g = f["geometry"]
        polygons = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for polygon in polygons:
            for r in polygon:
                for a, b in zip(r, r[1:]):
                    a, b = tuple(round(v, 5) for v in a[:2]), tuple(round(v, 5) for v in b[:2])
                    if a != b:
                        edges[f["properties"]["st_nm"]][tuple(sorted((a, b)))] += 1
    result = []
    for state, counts in edges.items():
        remaining = {edge for edge, count in counts.items() if count == 1}
        adjacent = defaultdict(set)
        for a, b in remaining:
            adjacent[a].add(b)
            adjacent[b].add(a)
        lines = []
        while remaining:
            a, b = next(iter(remaining))
            line = [a, b]
            remaining.remove(tuple(sorted((a, b))))
            while True:
                choices = [c for c in adjacent[b] if tuple(sorted((b, c))) in remaining]
                if not choices:
                    break
                c = choices[0]
                remaining.remove(tuple(sorted((b, c))))
                line.append(c)
                b = c
            if len(line) > 1:
                lines.append(simplify(line, 0.025))
        result.append({"type": "Feature", "properties": {"name": state}, "geometry": {"type": "MultiLineString", "coordinates": lines}})
    return result


def main():
    raw = json.loads((GEO / "india.geojson").read_text(encoding="utf-8-sig"))
    groups = {}
    state_shapes = {}
    districts = []
    for f in raw["features"]:
        p = f["properties"]
        if not p.get("district"):
            state_shapes[p["st_nm"]] = compact(f["geometry"])
            continue
        state, district = p["st_nm"], p["district"]
        geometry = compact(f["geometry"])
        polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
        groups.setdefault(state, []).extend(polygons)
        districts.append({"type": "Feature", "properties": {"state": state, "name": district}, "geometry": geometry})
    for name, polygons in groups.items():
        if name not in state_shapes:
            state_shapes[name] = {"type": "MultiPolygon", "coordinates": polygons}
    states = [{"type": "Feature", "properties": {"name": name}, "geometry": geometry} for name, geometry in state_shapes.items()]
    lines = []
    for f in states:
        g = f["geometry"]
        polygons = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        lines.append({"type": "Feature", "properties": f["properties"], "geometry": {"type": "MultiLineString", "coordinates": [r for p in polygons for r in p]}})
    for name, features in [("states", states), ("state-lines", lines), ("districts", districts)]:
        (GEO / (name + ".json")).write_text(json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")), encoding="utf-8")
    print(f"Prepared {len(states)} states/territories and {len(districts)} districts")


if __name__ == "__main__":
    main()
