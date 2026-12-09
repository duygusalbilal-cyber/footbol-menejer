import unittest
from fm27.database import FootballDatabase
from fm27.training_engine import TrainingEngine


class TestTrainingEngine(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        self.club = self.db.all_clubs()[0]
        self.engine = TrainingEngine(self.club, coach_rating=85, seed=12)

    def test_daily_session_and_tactical_familiarity(self):
        before = self.engine.tactical_familiarity
        entry = self.engine.run_daily_session(focus="Taktik Uyum")
        self.assertEqual(entry.day, 1)
        self.assertGreater(self.engine.tactical_familiarity, before)

    def test_youth_intake_and_promotion(self):
        squad_before = len(self.club.squad)
        prospects = self.engine.generate_youth_intake(count=2)
        self.assertEqual(len(prospects), 2)
        promoted = self.engine.promote_youth_player(prospects[0].id)
        self.assertTrue(promoted)
        self.assertEqual(len(self.club.squad), squad_before + 1)


if __name__ == "__main__":
    unittest.main()
