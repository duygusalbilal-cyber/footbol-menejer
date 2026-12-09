import unittest
from fm27.theme import DARK_THEME, NAV_SECTIONS


class TestUITheme(unittest.TestCase):
    def test_dark_theme_keys(self):
        for key in ["bg_main", "bg_sidebar", "bg_topbar", "bg_card", "accent_primary", "text_primary"]:
            self.assertIn(key, DARK_THEME)
            self.assertTrue(DARK_THEME[key].startswith("#"))

    def test_nav_sections_complete(self):
        keys = [k for k, _ in NAV_SECTIONS]
        for expected in ["overview", "squad", "tactics", "match", "fixtures", "transfers", "training", "news", "saves"]:
            self.assertIn(expected, keys)


if __name__ == "__main__":
    unittest.main()
