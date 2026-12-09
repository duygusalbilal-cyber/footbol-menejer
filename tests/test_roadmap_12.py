import unittest
from fm27.app_controller import FM27GameController
from fm27.roadmap_system import RoadmapSystem


class TestRoadmapAll12Items(unittest.TestCase):
    def test_all_roadmap_stages_end_to_end(self):
        ctrl = FM27GameController(seed=2027)
        rm = RoadmapSystem(ctrl)

        audit = rm.audit_repo_and_data(".")
        self.assertGreaterEqual(audit["club_count"], 1)
        rm.enrich_football_data()

        intervention_note = rm.apply_live_match_intervention(mentality="Hucumcu", pressing="Yuksek Pres")
        self.assertIn("Mentalite", intervention_note)

        ctrl.simulate_full_week()
        self.assertEqual(ctrl.current_week, 2)

        season_info = rm.advance_new_season()
        self.assertEqual(rm.season_number, 2)
        self.assertIn("new_season", season_info)

        exe_cmd = rm.pyinstaller_build_command()
        self.assertIn("pyinstaller", exe_cmd)


if __name__ == "__main__":
    unittest.main()
