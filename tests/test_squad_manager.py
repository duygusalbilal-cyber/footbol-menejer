import unittest
from fm27.database import FootballDatabase
from fm27.squad_manager import SquadManager


class TestSquadManager(unittest.TestCase):
    def setUp(self):
        self.db = FootballDatabase()
        self.club = self.db.all_clubs()[0]
        self.mgr = SquadManager(self.club)

    def test_auto_pick_xi_and_bench(self):
        xi, bench = self.mgr.auto_pick_xi("4-3-3")
        expected_xi = min(11, len(self.club.squad))
        self.assertEqual(len(xi), expected_xi)
        self.assertEqual(len(xi) + len(bench), len(self.club.squad))

    def test_injury_blocks_bench_sub(self):
        if len(self.mgr.starting_xi) >= 1 and len(self.mgr.bench) >= 1:
            out_p = self.mgr.starting_xi[0]
            in_p = self.mgr.bench[0]
            self.mgr.set_injury(in_p.id, 10, "Kasiyer yırtığı")
            changed = self.mgr.substitute(out_p.id, in_p.id)
            self.assertFalse(changed)


if __name__ == "__main__":
    unittest.main()
