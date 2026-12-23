import unittest

try:
    import pandas as pd
    from backend.ml.clustering import cluster_households
except ImportError:
    pd = None


@unittest.skipIf(pd is None, "ML dependencies unavailable")
class ClusteringTests(unittest.TestCase):
    def test_synthetic_clusters(self):
        frame = pd.DataFrame({"diversity": [1] * 12 + [5] * 12,
                              "size": [2] * 12 + [6] * 12})
        result = cluster_households(frame, ["diversity", "size"], 2)
        self.assertEqual(len(result["profiles"]), 2)
        self.assertIsNotNone(result["silhouette"])

    def test_missing_features_rejected(self):
        with self.assertRaises(ValueError):
            cluster_households(pd.DataFrame({"size": [None] * 10}), ["size"], 2)

