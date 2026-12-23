import unittest
from backend.app.services import demo_value, estimates


class ServiceTests(unittest.TestCase):
    def test_missing_district(self):
        self.assertIsNone(demo_value("Unknown", "district", "Karnataka", "stunting"))

    def test_demo_estimates(self):
        rows = estimates("stunting", "state")
        self.assertEqual(len(rows), 36)
        self.assertTrue(all(r["kind"] == "illustrative" for r in rows))

    def test_unknown_indicator(self):
        with self.assertRaises(ValueError):
            estimates("unknown")


if __name__ == "__main__":
    unittest.main()

