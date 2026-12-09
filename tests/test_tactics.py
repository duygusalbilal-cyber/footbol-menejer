import unittest
from fm27.database import FootballDatabase
from fm27.tactics import TacticsEngine


class TestTacticsEngine(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        self.club = self.db.all_clubs()[0]
        self.tactics = TacticsEngine(self.club)

    def test_formations_and_instructions(self):
        self.assertTrue(self.tactics.set_formation("4-3-3"))
        self.assertEqual(self.club.tactic["formation"], "4-3-3")
        self.assertTrue(self.tactics.set_instruction("mentality", "Hucumcu"))
        self.assertTrue(self.tactics.set_instruction("pressing", "Gegenpressing"))
        mods = self.tactics.get_tactical_modifiers()
        self.assertGreater(mods["attack"], 1.1)
        self.assertGreater(mods["stamina_drain"], 1.1)

    def test_custom_formation_validation(self):
        invalid = [("CM", 0.5, 0.5)] * 5
        self.assertFalse(self.tactics.set_custom_formation(invalid))
        valid = [("CM", 0.5, 0.5)] * 11
        self.assertTrue(self.tactics.set_custom_formation(valid))
        self.assertEqual(self.club.tactic["formation"], "OZEL")


if __name__ == "__main__":
    unittest.main()
