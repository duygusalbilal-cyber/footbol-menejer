import unittest
from fm27.database import FootballDatabase
from fm27.league import LeagueSystem


class TestLeagueSystem(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        self.clubs = self.db.all_clubs()
        self.league = LeagueSystem(self.clubs, double_round=True)

    def test_double_round_fixtures_generated(self):
        n = len(self.clubs)
        if n >= 2:
            expected_min = n * (n - 1) if n % 2 == 0 else (n - 1) * n
            self.assertEqual(len(self.league.fixtures), expected_min)

    def test_simulate_week_updates_standings(self):
        if len(self.clubs) >= 2:
            played = self.league.simulate_current_week(seed=101)
            self.assertGreater(len(played), 0)
            self.assertEqual(self.league.current_week, 2)
            total_pts = sum(r.points for r in self.league.get_table())
            self.assertGreater(total_pts, 0)


if __name__ == "__main__":
    unittest.main()
