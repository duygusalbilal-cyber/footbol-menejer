import tempfile
import tkinter as tk
import unittest
from main import create_app


class TestUIPanelsIntegration(unittest.TestCase):
    def test_all_nav_sections_render_without_error(self):
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                root, controller, window = create_app(save_dir=tmpdir)
                for section_key in ["overview", "squad", "tactics", "match", "fixtures", "transfers", "training", "news", "saves"]:
                    window.select_section(section_key)
                    self.assertEqual(window.active_key, section_key)
                controller.simulate_full_week()
                self.assertEqual(controller.current_week, 2)
                root.destroy()
        except tk.TclError:
            self.skipTest("Headless ortamda Tk ekran baglantisi yok")


if __name__ == "__main__":
    unittest.main()
