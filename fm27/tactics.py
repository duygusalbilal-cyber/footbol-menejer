from typing import Dict, List, Tuple
from .config import DEFAULT_TACTIC_SETTINGS, FORMATIONS
from .logger import get_logger
from .models import Club, Player


MENTALITY_OPTIONS = ["Cok Defansif", "Defansif", "Dengeli", "Hucumcu", "Cok Hucumcu"]
PRESSING_OPTIONS = ["Dusuk Blok", "Orta Blok", "Yuksek Pres", "Gegenpressing"]
DEFENSIVE_LINE_OPTIONS = ["Cok Derin", "Derin", "Standart", "Yuksek", "Cok Yuksek"]
TEMPO_OPTIONS = ["Cok Dusuk", "Dusuk", "Normal", "Yuksek", "Cok Yuksek"]
PASSING_OPTIONS = ["Kisa Pas", "Karisik", "Uzun Top", "Direkt"]
SET_PIECE_OPTIONS = ["Standart", "Kisa Kullan", "Ceza Sahasina Ortala", "On Direk"]

PLAYER_ROLES: Dict[str, List[str]] = {
    "GK": ["Kaleci", "Sweeper Keeper"],
    "CB": ["Stoper", "Top Oynayan Stoper", "Kademe Stoperi"],
    "LB": ["Bek", "Hucum Beki", "Ters Ayakli Bek"],
    "RB": ["Bek", "Hucum Beki", "Ters Ayakli Bek"],
    "LWB": ["Kanat Beki", "Hucumcu Kanat Beki"],
    "RWB": ["Kanat Beki", "Hucumcu Kanat Beki"],
    "CDM": ["Defansif Orta Saha", "Oyun Kurucu (Derin)", "Bozucu"],
    "CM": ["İki Yonlu Orta Saha", "Oyun Kurucu", "Mezzala"],
    "LM": ["Kanat Orta Saha", "İce Kat Eden Kanat"],
    "RM": ["Kanat Orta Saha", "İce Kat Eden Kanat"],
    "LAM": ["İce Kat Eden Forvet", "Ofansif Orta Saha"],
    "RAM": ["İce Kat Eden Forvet", "Ofansif Orta Saha"],
    "CAM": ["10 Numara", "Golcu Orta Saha", "Serbest Oyun Kurucu"],
    "LW": ["Kanat Forvet", "Ters Ayakli Kanat", "Klasik Kanat"],
    "RW": ["Kanat Forvet", "Ters Ayakli Kanat", "Klasik Kanat"],
    "ST": ["Santrafor", "Pivot Santrafor", "Gizli Forvet"],
}


class TacticsEngine:
    """Dizilis, oyuncu rolleri ve takim talimatlarini yoneten taktik motoru."""

    def __init__(self, club: Club):
        self.logger = get_logger("fm27.tactics")
        self.club = club
        self.settings: Dict[str, str] = dict(DEFAULT_TACTIC_SETTINGS)
        self.settings.update(self.club.tactic or {})
        self.custom_slots: List[Tuple[str, float, float]] = [
            ("GK", 0.08, 0.50),
            ("LB", 0.25, 0.16),
            ("CB", 0.24, 0.38),
            ("CB", 0.24, 0.62),
            ("RB", 0.25, 0.84),
            ("CDM", 0.42, 0.36),
            ("CDM", 0.42, 0.64),
            ("LW", 0.72, 0.18),
            ("CAM", 0.65, 0.50),
            ("RW", 0.72, 0.82),
            ("ST", 0.86, 0.50),
        ]
        self.player_roles: Dict[str, str] = {}
        self._init_default_roles()
        self._sync_to_club()

    def _init_default_roles(self) -> None:
        for p in self.club.squad:
            if p.id not in self.player_roles:
                roles = PLAYER_ROLES.get(p.position.upper(), ["İki Yonlu Orta Saha"])
                self.player_roles[p.id] = roles[0]

    def _sync_to_club(self) -> None:
        self.club.tactic = dict(self.settings)

    def set_formation(self, formation: str) -> bool:
        if formation not in FORMATIONS:
            return False
        self.settings["formation"] = formation
        self._sync_to_club()
        self.logger.info("Dizilis degisti: %s -> %s", self.club.name, formation)
        return True

    def set_custom_formation(self, slots: List[Tuple[str, float, float]]) -> bool:
        if len(slots) != 11:
            return False
        cleaned: List[Tuple[str, float, float]] = []
        for role_code, x_norm, y_norm in slots:
            x_c = max(0.05, min(0.95, float(x_norm)))
            y_c = max(0.05, min(0.95, float(y_norm)))
            cleaned.append((str(role_code).upper(), x_c, y_c))
        self.custom_slots = cleaned
        self.settings["formation"] = "OZEL"
        self._sync_to_club()
        return True

    def set_instruction(self, key: str, value: str) -> bool:
        allowed_map = {
            "mentality": MENTALITY_OPTIONS,
            "pressing": PRESSING_OPTIONS,
            "defensive_line": DEFENSIVE_LINE_OPTIONS,
            "tempo": TEMPO_OPTIONS,
            "passing_style": PASSING_OPTIONS,
            "set_pieces": SET_PIECE_OPTIONS,
        }
        if key not in allowed_map or value not in allowed_map[key]:
            return False
        self.settings[key] = value
        self._sync_to_club()
        self.logger.info("Taktik talimati (%s): %s", key, value)
        return True

    def assign_role(self, player: Player, role: str) -> bool:
        valid_roles = PLAYER_ROLES.get(player.position.upper(), [role])
        if role not in valid_roles and player.position.upper() in PLAYER_ROLES:
            return False
        self.player_roles[player.id] = role
        return True

    def get_tactical_modifiers(self) -> Dict[str, float]:
        mentality_weights = {
            "Cok Defansif": (0.75, 1.30),
            "Defansif": (0.88, 1.15),
            "Dengeli": (1.00, 1.00),
            "Hucumcu": (1.16, 0.86),
            "Cok Hucumcu": (1.30, 0.72),
        }
        pressing_weights = {
            "Dusuk Blok": (0.85, 0.85),
            "Orta Blok": (1.00, 1.00),
            "Yuksek Pres": (1.15, 1.18),
            "Gegenpressing": (1.24, 1.30),
        }
        tempo_weights = {
            "Cok Dusuk": 0.82,
            "Dusuk": 0.91,
            "Normal": 1.00,
            "Yuksek": 1.10,
            "Cok Yuksek": 1.20,
        }

        att, def_ = mentality_weights.get(self.settings.get("mentality", "Dengeli"), (1.0, 1.0))
        p_boost, stamina_drain = pressing_weights.get(self.settings.get("pressing", "Orta Blok"), (1.0, 1.0))
        tempo = tempo_weights.get(self.settings.get("tempo", "Normal"), 1.0)

        return {
            "attack": round(att * (0.95 + 0.05 * p_boost), 3),
            "defense": round(def_ * (0.95 + 0.05 * p_boost), 3),
            "tempo": tempo,
            "stamina_drain": round(stamina_drain * tempo, 3),
        }
