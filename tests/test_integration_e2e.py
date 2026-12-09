import tempfile
import time
import unittest
from fm27.ai_manager import AIClubManagerSystem
from fm27.database import FootballDatabase
from fm27.league import LeagueSystem
from fm27.media_engine import MediaEngine
from fm27.save_system import SaveSystem
from fm27.squad_manager import SquadManager
from fm27.tactics import TacticsEngine
from fm27.training_engine import TrainingEngine
from fm27.transfer_engine import TransferEngine


class TestFullIntegrationAndPerformance(unittest.TestCase):
    def test_end_to_end_season_flow_and_performance(self):
        t0 = time.perf_counter()
        db = FootballDatabase()
        clubs = db.all_clubs()
        self.assertGreaterEqual(len(clubs), 1)

        user_club = clubs[0]
        squad_mgr = SquadManager(user_club)
        squad_mgr.auto_pick_xi("4-2-3-1")

        tactics = TacticsEngine(user_club)
        tactics.set_instruction("mentality", "Hucumcu")
        tactics.set_instruction("pressing", "Yuksek Pres")

        training = TrainingEngine(user_club, squad_mgr, coach_rating=82, seed=2027)
        for _ in range(7):
            training.run_daily_session(focus="Taktik Uyum")

        transfer_eng = TransferEngine(db.clubs, free_agents=list(db.market_players), transfer_window_open=True)
        ai_mgr = AIClubManagerSystem(db.clubs, transfer_engine=transfer_eng, user_club_id=user_club.id, seed=2027)
        media = MediaEngine(user_club)
        league = LeagueSystem(clubs, double_round=True)

        opp = next((c for c in clubs if c.id != user_club.id), user_club)
        steps = 3 if league.fixtures else 1
        for wk in range(1, steps + 1):
            media.pre_match_statement(week=wk, opponent_name=opp.name, bold=True)
            ai_mgr.step_world_week(week=wk, recent_ppm=1.4)
            week_fx = [f for f in league.fixtures if f.week == league.current_week and not f.played]
            if week_fx:
                played = league.simulate_current_week(seed=500 + wk)
                self.assertGreater(len(played), 0)
            row = league.standings[user_club.id]
            media.post_match_statement(week=wk, opponent_name=opp.name, goals_for=row.goals_for, goals_against=row.goals_against)

        with tempfile.TemporaryDirectory() as tmpdir:
            saver = SaveSystem(save_dir=tmpdir)
            saver.save_game(
                slot_name="e2e_check",
                clubs=clubs,
                season="2026/27",
                week=league.current_week,
                user_club_id=user_club.id,
                transfer_history=[r.__dict__ for r in transfer_eng.history],
                news_feed=[n.__dict__ for n in media.feed],
            )
            loaded = saver.load_game("e2e_check")
            self.assertEqual(loaded["meta"]["week"], league.current_week)
            self.assertEqual(len(loaded["clubs"]), len(clubs))

        elapsed = time.perf_counter() - t0
        self.assertLess(elapsed, 5.0, f"Simulasyon beklenenden yavas calisti: {elapsed:.2f}s")


if __name__ == "__main__":
    unittest.main()
