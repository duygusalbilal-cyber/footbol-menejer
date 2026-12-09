import unittest
from fm27.database import FootballDatabase
from fm27.match_engine import MatchEngine2D


class TestMatchEngine2D(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        clubs = self.db.all_clubs()
        self.home = clubs[0]
        self.away = clubs[1] if len(clubs) > 1 else clubs[0]

    def test_full_match_simulation_and_stats(self):
        engine = MatchEngine2D(self.home, self.away, seed=42)
        report = engine.simulate_full_match()
        self.assertEqual(engine.minute, 90)
        self.assertGreaterEqual(report.home_goals, 0)
        self.assertGreaterEqual(report.away_goals, 0)
        self.assertAlmostEqual(
            report.possession[self.home.id] + report.possession[self.away.id],
            100.0,
            places=1,
        )
        self.assertTrue(len(report.analysis) >= 3)

    def test_2d_player_coordinates_in_bounds(self):
        engine = MatchEngine2D(self.home, self.away, seed=7)
        engine.step_minute()
        for st in engine.home_states + engine.away_states:
            self.assertGreaterEqual(st.x, 0.0)
            self.assertLessEqual(st.x, 1.0)
            self.assertGreaterEqual(st.y, 0.0)
            self.assertLessEqual(st.y, 1.0)


if __name__ == "__main__":
    unittest.main()
