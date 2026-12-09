import os
import sys

FORMATIONS = [
    "4-3-3",
    "4-2-3-1",
    "4-4-2",
    "3-5-2",
    "3-4-3",
    "OZEL",
]

DEFAULT_TACTIC_SETTINGS = {
    "formation": "4-2-3-1",
    "mentality": "Dengeli",
    "pressing": "Orta Blok",
    "defensive_line": "Standart",
    "tempo": "Normal",
    "passing_style": "Kisa Pas",
    "set_pieces": "Standart",
}

def resource_path(relative_path: str) -> str:
    base_dir = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base_dir, relative_path)
