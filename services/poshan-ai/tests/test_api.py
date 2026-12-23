import unittest
import warnings
import math

import httpx
from sklearn.exceptions import InconsistentVersionWarning

warnings.filterwarnings("error", category=InconsistentVersionWarning)
from backend.api.main import app, DISTRICTS_DF, REG_BUNDLE


class ApiIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_overview_and_profiles(self):
        self.assertEqual((await self.client.get("/")).status_code, 200)
        self.assertEqual((await self.client.get("/docs")).status_code, 200)
        overview = (await self.client.get("/api/v1/india/overview")).json()
        self.assertGreater(overview["districts_covered"], 0)
        self.assertTrue(overview["cnns_national"]["available"])
        state = (await self.client.get("/api/v1/states/Karnataka")).json()
        self.assertEqual(state["state"], "Karnataka")
        delhi = (await self.client.get("/api/v1/states/NCT%20Delhi")).json()
        self.assertTrue(delhi["cnns_deficiencies"]["available"])
        district = (await self.client.get("/api/v1/districts/karnataka__mysore")).json()
        self.assertEqual(district["district"], "Mysore")
        self.assertIn("child_stunting_pct", district["indicators"])
        self.assertLessEqual(district["ml_intelligence"]["prediction_interval_90"]["lower"],
                             district["ml_intelligence"]["predicted_child_stunting_pct"])
        self.assertEqual(district["state_level_cnns_context"]["state"], "Karnataka")

    async def test_map_and_cnns(self):
        search = (await self.client.get("/api/v1/locations", params={"query": "Mysore"})).json()
        self.assertTrue(any(r.get("geoKey") == "karnataka__mysore" for r in search["locations"]))
        states = (await self.client.get("/api/v1/states", params={"indicator": "child_stunting_pct"})).json()["states"]
        self.assertFalse(any(r["state"] == "India" for r in states))
        geo = (await self.client.get("/api/v1/geo/districts", params={"state": "Karnataka"})).json()
        self.assertTrue(any(f["properties"]["geo_key"] == "karnataka__mysore" for f in geo["features"]))
        keys = ["anaemia_any_5_9_pct", "anaemia_mild_5_9_pct", "anaemia_moderate_5_9_pct", "anaemia_severe_5_9_pct",
                "crp_elevated_5_9_pct", "iron_deficiency_5_9_pct", "vitamin_a_deficiency_1_4_pct",
                "vitamin_d_deficiency_1_4_pct", "zinc_deficiency_1_4_pct", "vitamin_b12_deficiency_1_4_pct",
                "folate_deficiency_1_4_pct", "urinary_iodine_low_1_4_pct"]
        for key in keys:
            response = await self.client.get("/api/v1/cnns/states", params={"indicator": key})
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["national"]["state"], "India")
            self.assertFalse(any(r["state"] == "India" for r in data["states"]))
            self.assertEqual(data["national"]["indicator"], key)
        response = await self.client.get("/api/v1/cnns/states", params={"indicator": "unknown"})
        self.assertEqual(response.status_code, 422)

    async def test_models_and_community(self):
        meta = (await self.client.get("/api/v1/ml/metadata")).json()
        row = DISTRICTS_DF[DISTRICTS_DF.geo_key == "karnataka__mysore"].iloc[0]
        features = {f: float(row[f]) if math.isfinite(row[f]) else None for f in REG_BUNDLE["features"]}
        response = await self.client.post("/api/v1/ml/predict-and-classify", json=features)
        self.assertEqual(response.status_code, 200)
        self.assertIn("exclusive_breastfeeding_pct", response.json()["imputed_features"])
        self.assertAlmostEqual(sum(response.json()["classification"]["class_probabilities"].values()), 1, places=2)
        fields = ["child_stunting_pct", "child_wasting_pct", "child_anaemia_pct",
                  "women_bmi_below_normal_pct", "women_overweight_obese_pct", "improved_sanitation_pct"]
        response = await self.client.post("/api/v1/ml/assign-cluster", json={"indicators": {f: float(row[f]) for f in fields}})
        self.assertEqual(response.status_code, 200)
        self.assertIn(response.json()["cluster_id"], [p["cluster_id"] for p in meta["clustering"]["profiles"]])
        response = await self.client.post("/api/v1/community/apply-privacy",
            json=[{"indicator": "stunting", "sample_size": 5, "value": 20}])
        self.assertIsNone(response.json()["results"][0]["value"])


if __name__ == "__main__":
    unittest.main()

