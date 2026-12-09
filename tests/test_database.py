import unittest
from fm27.database import FootballDatabase


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()

    def test_clubs_loaded(self):
        clubs = self.db.all_clubs()
        self.assertGreater(len(clubs), 0)
        for c in clubs:
            self.assertTrue(c.name)
            self.assertIn("formation", c.tactic)

    def test_unique_player_identity_consistency(self):
        for pid, player in self.db.players.items():
            fetched = self.db.get_player(pid)
            self.assertIs(player, fetched)
            self.assertGreaterEqual(player.potential, player.ovr)


if __name__ == "__main__":
    unittest.main()
