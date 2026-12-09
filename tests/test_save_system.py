import tempfile
import unittest
from fm27.database import FootballDatabase
from fm27.save_system import SaveSystem


class TestSaveSystem(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        self.clubs = self.db.all_clubs()
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.saver = SaveSystem(save_dir=self.tmp_dir.name)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_save_load_list_and_delete(self):
        sample_tr = [{"week": 1, "player": "Test Oyuncu", "fee": 1_500_000}]
        self.saver.save_game(
            slot_name="kariyer_1",
            clubs=self.clubs,
            season="2026/27",
            week=5,
            user_club_id=self.clubs[0].id if self.clubs else None,
            transfer_history=sample_tr,
        )
        saves = self.saver.list_saves()
        self.assertEqual(len(saves), 1)
        self.assertEqual(saves[0]["week"], 5)

        loaded = self.saver.load_game("kariyer_1")
        self.assertEqual(len(loaded["clubs"]), len(self.clubs))
        self.assertEqual(loaded["transfer_history"], sample_tr)
        if self.clubs and self.clubs[0].squad:
            self.assertEqual(loaded["clubs"][0].squad[0].name, self.clubs[0].squad[0].name)

        self.assertTrue(self.saver.delete_save("kariyer_1"))
        self.assertEqual(len(self.saver.list_saves()), 0)


if __name__ == "__main__":
    unittest.main()
