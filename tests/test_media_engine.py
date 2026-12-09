import unittest
from fm27.database import FootballDatabase
from fm27.media_engine import MediaEngine


class TestMediaEngine(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        self.club = self.db.all_clubs()[0]
        self.media = MediaEngine(self.club)

    def test_press_and_post_match_impacts(self):
        initial_fan = self.club.fan_satisfaction
        self.media.hold_press_conference(week=1, question="Hedef nedir?", answer_tone="confident")
        self.media.post_match_statement(week=1, opponent_name="Rakip SK", goals_for=3, goals_against=1)
        self.assertGreater(self.club.fan_satisfaction, initial_fan)
        self.assertEqual(len(self.media.feed), 2)

    def test_transfer_and_world_news(self):
        p = self.club.squad[0]
        self.media.player_interview(week=2, player=p, statement="Takim olarak kenetlendik.")
        self.media.publish_transfer_news(week=2, player_name="Yeni Yildiz", target_club_name=self.club.name, fee=2_500_000)
        self.media.publish_world_event(week=2, title="Avrupa Kupasi Kuralari", detail="Yeni eslesmeler belli oldu.")
        self.assertEqual(len(self.media.feed), 3)


if __name__ == "__main__":
    unittest.main()
