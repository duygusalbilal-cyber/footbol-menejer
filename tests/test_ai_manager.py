import unittest
from fm27.ai_manager import AIClubManagerSystem
from fm27.database import FootballDatabase
from fm27.transfer_engine import TransferEngine


class TestAIClubManager(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        self.clubs = self.db.clubs
        self.club_list = self.db.all_clubs()
        self.user_id = self.club_list[0].id
        self.te = TransferEngine(self.clubs, transfer_window_open=True)
        self.ai = AIClubManagerSystem(self.clubs, transfer_engine=self.te, user_club_id=self.user_id, seed=99)

    def test_strategy_and_world_step(self):
        ai_clubs = [c for c in self.club_list if c.id != self.user_id]
        if ai_clubs:
            strat = self.ai.choose_match_strategy(ai_clubs[0].id, opponent_ovr=90.0)
            self.assertIn(strat, ["Defansif", "Dengeli", "Hucumcu"])
            self.ai.step_world_week(week=1, recent_ppm=1.5)
            self.assertEqual(self.ai.managers[ai_clubs[0].id].tenure_weeks, 1)

    def test_manager_sacked_on_poor_form(self):
        ai_clubs = [c for c in self.club_list if c.id != self.user_id]
        if ai_clubs:
            target = ai_clubs[0]
            target.board_confidence = 20
            sacked = self.ai.evaluate_manager_sack(target.id, recent_points_per_match=0.4)
            self.assertTrue(sacked)
            self.assertEqual(self.ai.managers[target.id].sacked_count, 1)


if __name__ == "__main__":
    unittest.main()
