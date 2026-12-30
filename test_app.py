"""Checks for the Reel page."""
import json
import unittest

import app as reel


class ReelTests(unittest.TestCase):
    def test_catalogue_and_matrix_line_up(self):
        self.assertEqual(len(reel.ITEMS), reel.SIM.shape[0])
        self.assertEqual(len(reel.CATALOG), len(reel.ITEMS))

    def test_ten_films_come_back(self):
        out = reel.recommend([1, 260, 1196])
        self.assertEqual(len(out), 10)

    def test_liked_films_are_not_recommended_back(self):
        liked = [1, 260, 1196]
        out = reel.recommend(liked)
        self.assertFalse({f["id"] for f in out} & set(liked))

    def test_no_input_falls_back_to_popularity(self):
        out = reel.recommend([])
        self.assertEqual(len(out), 10)
        self.assertIsNone(out[0]["score"])

    def test_scores_are_ordered_and_bounded(self):
        out = reel.recommend([1, 260])
        scores = [f["score"] for f in out]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertLessEqual(scores[0], 100.0)

    def test_results_file_matches_the_model(self):
        results = json.loads((reel.ROOT / "results.json").read_text())
        self.assertEqual(results["ratings"], 100836)
        self.assertGreater(results["precision_at_10"], results["popularity_precision_at_10"])

    def test_server_has_both_routes(self):
        self.assertTrue(hasattr(reel.Reel, "do_GET"))
        self.assertTrue(hasattr(reel.Reel, "do_POST"))


if __name__ == "__main__":
    unittest.main()
