import unittest
from fm27.database import FootballDatabase
from fm27.models import Player
from fm27.transfer_engine import TransferEngine


class TestTransferEngine(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        self.clubs = self.db.clubs
        self.club_list = self.db.all_clubs()
        self.fa = Player(id="fa_1", name="Serbest Forvet", age=24, nationality="TR", position="ST", ovr=76, potential=82, wage=10_000)
        self.engine = TransferEngine(self.clubs, free_agents=[self.fa], transfer_window_open=True)

    def test_search_and_scout(self):
        found = self.engine.search_players(min_ovr=40)
        self.assertGreater(len(found), 0)
        report = self.engine.scout_player(self.fa, scout_quality=85)
        self.assertEqual(report.player_id, "fa_1")

    def test_free_agent_signing_and_history(self):
        buyer = self.club_list[0]
        buyer.transfer_budget = 10_000_000
        buyer.balance = 10_000_000
        buyer.wage_budget = 500_000
        ok, _ = self.engine.negotiate_and_sign(buyer.id, "fa_1", offered_fee=0, offered_wage=12_000, contract_years=3, week=2)
        self.assertTrue(ok)
        self.assertIn(self.fa, buyer.squad)
        self.assertEqual(len(self.engine.history), 1)


if __name__ == "__main__":
    unittest.main()
