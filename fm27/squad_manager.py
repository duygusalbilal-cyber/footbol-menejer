from typing import Dict, List, Tuple
from .logger import get_logger
from .models import Club, Player


FORMATION_SLOTS: Dict[str, List[str]] = {
    "4-3-3": ["GK", "LB", "CB", "CB", "RB", "CM", "CM", "CM", "LW", "ST", "RW"],
    "4-2-3-1": ["GK", "LB", "CB", "CB", "RB", "CDM", "CDM", "LAM", "CAM", "RAM", "ST"],
    "4-4-2": ["GK", "LB", "CB", "CB", "RB", "LM", "CM", "CM", "RM", "ST", "ST"],
    "3-5-2": ["GK", "CB", "CB", "CB", "LWB", "CM", "CDM", "CM", "RWB", "ST", "ST"],
    "3-4-3": ["GK", "CB", "CB", "CB", "LM", "CM", "CM", "RM", "LW", "ST", "RW"],
    "OZEL": ["GK", "LB", "CB", "CB", "RB", "CM", "CM", "CAM", "LW", "ST", "RW"],
}


class SquadManager:
    """Kulup kadrosu, ilk 11, sakatlik/kondisyon ve oyuncu degisimlerini yonetir."""

    def __init__(self, club: Club):
        self.logger = get_logger("fm27.squad")
        self.club = club
        self.starting_xi: List[Player] = []
        self.bench: List[Player] = []
        self.condition_map: Dict[str, int] = {}
        self.injury_days: Dict[str, int] = {}
        self._sync_squad_states()
        self.auto_pick_xi(self.club.tactic.get("formation", "4-2-3-1"))

    def _sync_squad_states(self) -> None:
        for player in self.club.squad:
            if player.id not in self.condition_map:
                base_cond = 60 if player.injury_history else 92
                self.condition_map[player.id] = min(100, max(35, base_cond + (player.morale - 75) // 3))
            if player.id not in self.injury_days:
                self.injury_days[player.id] = 3 if player.injury_history else 0

    def get_condition(self, player_id: str) -> int:
        return self.condition_map.get(player_id, 85)

    def is_available(self, player_id: str) -> bool:
        return self.injury_days.get(player_id, 0) <= 0

    def set_injury(self, player_id: str, days: int, reason: str = "Adale zorlanmasi") -> None:
        days = max(0, int(days))
        self.injury_days[player_id] = days
        player = next((p for p in self.club.squad if p.id == player_id), None)
        if player and days > 0:
            player.injury_history.append(f"{days}g - {reason}")
            player.morale = max(25, player.morale - 5)
            self.logger.info("Sakatlik eklendi: %s (%d gun)", player.name, days)

    def advance_recovery(self, days: int = 1, condition_delta: int = 2) -> None:
        for pid in list(self.injury_days.keys()):
            if self.injury_days[pid] > 0:
                self.injury_days[pid] = max(0, self.injury_days[pid] - days)
        for pid in list(self.condition_map.keys()):
            cap = 75 if self.injury_days.get(pid, 0) > 0 else 100
            self.condition_map[pid] = min(cap, max(30, self.condition_map[pid] + condition_delta))

    @staticmethod
    def position_fit(player: Player, slot: str) -> float:
        pos = player.position.upper()
        target = slot.upper()
        if pos == target:
            return 1.0
        groups = [
            {"GK"},
            {"LB", "LWB", "CB", "RB", "RWB"},
            {"CDM", "CM", "LM", "RM", "LAM", "CAM", "RAM"},
            {"LW", "RW", "ST"},
        ]
        for grp in groups:
            if pos in grp and target in grp:
                return 0.85
        return 0.65

    def _match_score(self, player: Player, slot: str) -> float:
        avail_penalty = 0.0 if self.is_available(player.id) else -100.0
        fit = self.position_fit(player, slot)
        cond_factor = 0.7 + (self.get_condition(player.id) / 100.0) * 0.3
        form_bonus = (player.form - 70) * 0.15
        return avail_penalty + (player.ovr * fit * cond_factor) + form_bonus

    def auto_pick_xi(self, formation: str = "4-2-3-1") -> Tuple[List[Player], List[Player]]:
        self._sync_squad_states()
        slots = FORMATION_SLOTS.get(formation, FORMATION_SLOTS["4-2-3-1"])
        self.club.tactic["formation"] = formation

        remaining = list(self.club.squad)
        xi: List[Player] = []

        for slot in slots:
            if not remaining:
                break
            best_player = max(remaining, key=lambda p: self._match_score(p, slot))
            xi.append(best_player)
            remaining.remove(best_player)

        remaining.sort(key=lambda p: (self.is_available(p.id), p.ovr, self.get_condition(p.id)), reverse=True)
        self.starting_xi = xi
        self.bench = remaining
        return list(self.starting_xi), list(self.bench)

    def substitute(self, out_player_id: str, in_player_id: str) -> bool:
        xi_idx = next((i for i, p in enumerate(self.starting_xi) if p.id == out_player_id), None)
        bench_idx = next((i for i, p in enumerate(self.bench) if p.id == in_player_id), None)
        if xi_idx is None or bench_idx is None:
            return False
        in_player = self.bench[bench_idx]
        if not self.is_available(in_player.id):
            return False

        out_player = self.starting_xi[xi_idx]
        self.starting_xi[xi_idx] = in_player
        self.bench[bench_idx] = out_player
        self.logger.info("Degisiklik yapildi: %s girdi, %s cikti", in_player.name, out_player.name)
        return True
