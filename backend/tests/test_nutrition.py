import unittest
from backend.app.nutrition import analyze

BASE = {"kind": "biochemical", "indicator": "iron", "geography": "India",
        "level": "national", "parent": "", "state": "", "source": "Test fixture",
        "population": "Adults 18+", "age_group": "Adults 18+", "sex": "All",
        "year": 2024, "reference": "Test reference", "assessed": 10,
        "below": 3, "within": 7, "above": 0}


class NutritionTests(unittest.TestCase):
    def test_counts_and_comparable_insight(self):
        state = {**BASE, "geography": "Karnataka", "level": "state", "below": 5, "within": 5}
        result = analyze({"rows": [BASE, state], "scope": {"geography": "Karnataka", "level": "state"}})
        self.assertEqual(result["assessments"][0]["percentages"]["below"], 30)
        self.assertEqual(result["insights"][0]["difference"], 20)
        self.assertEqual(result["estimates"][0]["indicator"], "iron_status")

    def test_no_comparison_with_different_reference(self):
        state = {**BASE, "geography": "Karnataka", "level": "state", "reference": "Different", "below": 5, "within": 5}
        self.assertEqual(analyze({"rows": [BASE, state], "scope": {"geography": "Karnataka", "level": "state"}})["insights"], [])

    def test_missing_is_not_zero(self):
        result = analyze({"rows": [{**BASE, "within": None, "above": None}]})
        self.assertIsNone(result["assessments"][0]["percentages"]["within"])
        self.assertIsNone(result["estimates"][1]["value"])

    def test_invalid_counts_and_duplicates(self):
        with self.assertRaises(ValueError):
            analyze({"rows": [{**BASE, "below": 11}]})
        with self.assertRaises(ValueError):
            analyze({"rows": [BASE, BASE]})

    def test_adult_bmi_boundaries_and_exclusions(self):
        records = [{"age_years": 30, "height_cm": 200, "weight_kg": w,
                    "pregnant": False, "postpartum": False} for w in (72, 74, 100, 120)]
        records += [{**records[0], "pregnant": True}, {**records[0], "age_years": 12}]
        result = analyze({"mode": "adult_measurements", "metadata": BASE, "records": records})
        row = result["assessments"][0]
        self.assertEqual([row[k] for k in ("underweight", "normal", "overweight", "obese")], [1, 1, 1, 1])
        self.assertEqual(result["excluded"], 2)
        self.assertAlmostEqual(row["mean_bmi"], (18 + 18.5 + 25 + 30) / 4)

    def test_protein_is_not_a_biochemical_deficiency(self):
        with self.assertRaises(ValueError):
            analyze({"rows": [{**BASE, "indicator": "protein"}]})

    def test_small_community_withheld(self):
        with self.assertRaises(ValueError):
            analyze({"rows": [{**BASE, "level": "community", "geography": "Village", "parent": "Mysuru", "state": "Karnataka", "assessed": 5}]})


if __name__ == "__main__":
    unittest.main()

