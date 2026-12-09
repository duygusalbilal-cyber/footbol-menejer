import json
import os
import unittest
from fm27.config import FORMATIONS, resource_path
from fm27.models import Club, Player

class TestArchitecture(unittest.TestCase):
    def test_formations_present(self):
        for f in ["4-3-3", "4-2-3-1", "4-4-2", "3-5-2", "3-4-3", "OZEL"]:
            self.assertIn(f, FORMATIONS)

    def test_json_dataset_valid(self):
        path = resource_path("data_2026_2027.json")
        self.assertTrue(os.path.exists(path), "data_2026_2027.json bulunamadi")
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
        self.assertIn("teams", data)
        self.assertGreater(len(data["teams"]), 0)

    def test_player_and_club_models(self):
        p = Player(id="p1", name="Test Oyuncu", age=22, nationality="TR", position="ST", ovr=78, potential=86)
        c = Club(id="c1", name="Test Kulup", squad=[p])
        self.assertEqual(c.squad[0].name, "Test Oyuncu")

if __name__ == "__main__":
    unittest.main()
