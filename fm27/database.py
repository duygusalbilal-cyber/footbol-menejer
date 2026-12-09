import json
import os
from typing import Dict, List, Optional
from .config import DEFAULT_TACTIC_SETTINGS, resource_path
from .logger import get_logger
from .models import Club, Player, PlayerAttributes


class FootballDatabase:
    """Oyuncu ve kulup verilerini tutarli tek kaynak olarak yoneten veritabani katmani."""

    def __init__(self, json_path: Optional[str] = None):
        self.logger = get_logger("fm27.database")
        self.json_path = json_path or resource_path("data_2026_2027.json")
        self.clubs: Dict[str, Club] = {}
        self.players: Dict[str, Player] = {}
        self.market_players: List[Player] = []
        self.raw_data: Dict = {}
        self.load()

    @staticmethod
    def _clamp(val: int, low: int = 1, high: int = 99) -> int:
        return max(low, min(high, int(val)))

    def _parse_player(self, item: Dict, fallback_idx: int, club_id: str = "") -> Player:
        pid = str(item.get("id") or f"{club_id or 'p'}_{fallback_idx}")
        if pid in self.players:
            return self.players[pid]

        ovr = self._clamp(item.get("ovr", 72), 40, 99)
        pot = self._clamp(item.get("potential", item.get("pot", max(ovr, ovr + 6))), ovr, 99)
        attrs_raw = item.get("attributes") if isinstance(item.get("attributes"), dict) else {}

        attrs = PlayerAttributes(
            technical=self._clamp(attrs_raw.get("technical", ovr), 35, 99),
            physical=self._clamp(attrs_raw.get("physical", ovr - 1), 35, 99),
            mental=self._clamp(attrs_raw.get("mental", ovr), 35, 99),
        )

        injuries_raw = item.get("injury_history", [])
        injuries = [str(x) for x in injuries_raw] if isinstance(injuries_raw, list) else []

        player = Player(
            id=pid,
            name=str(item.get("name") or f"Oyuncu {fallback_idx}"),
            age=self._clamp(item.get("age", 23), 16, 45),
            nationality=str(item.get("nationality") or "TR"),
            position=str(item.get("position") or item.get("pos") or "CM"),
            ovr=ovr,
            potential=pot,
            attributes=attrs,
            form=self._clamp(item.get("form", 70), 30, 99),
            morale=self._clamp(item.get("morale", 75), 20, 100),
            injury_history=injuries,
            market_value=max(0, int(item.get("market_value", item.get("value", ovr * 150_000)))),
            wage=max(0, int(item.get("wage", ovr * 1_200))),
            contract_years=max(0, int(item.get("contract_years", item.get("contract", 2)))),
        )
        self.players[pid] = player
        return player

    def load(self) -> None:
        self.clubs.clear()
        self.players.clear()
        self.market_players.clear()

        if not os.path.exists(self.json_path):
            self.logger.error("Veritabani dosyasi bulunamadi: %s", self.json_path)
            raise FileNotFoundError(f"Veritabani dosyasi bulunamadi: {self.json_path}")

        with open(self.json_path, encoding="utf-8-sig") as f:
            self.raw_data = json.load(f)

        teams_raw = self.raw_data.get("teams", [])
        for idx, t in enumerate(teams_raw):
            cid = str(t.get("id") or f"club_{idx + 1}")
            squad_raw = t.get("players") or t.get("squad") or []
            squad: List[Player] = []
            for p_idx, p_item in enumerate(squad_raw):
                if isinstance(p_item, dict):
                    squad.append(self._parse_player(p_item, p_idx + 1, cid))

            tactic_cfg = dict(DEFAULT_TACTIC_SETTINGS)
            if isinstance(t.get("tactic"), dict):
                tactic_cfg.update(t["tactic"])

            club = Club(
                id=cid,
                name=str(t.get("name") or f"Kulup {idx + 1}"),
                reputation=self._clamp(t.get("reputation", 72), 30, 99),
                board_confidence=self._clamp(t.get("board_confidence", 75), 1, 100),
                fan_satisfaction=self._clamp(t.get("fan_satisfaction", 75), 1, 100),
                balance=int(t.get("balance", 12_000_000)),
                transfer_budget=int(t.get("transfer_budget", 5_000_000)),
                wage_budget=int(t.get("wage_budget", 300_000)),
                stadium_level=self._clamp(t.get("stadium_level", 2), 1, 5),
                facility_level=self._clamp(t.get("facility_level", 2), 1, 5),
                tactic=tactic_cfg,
                squad=squad,
            )
            self.clubs[cid] = club

        market_raw = self.raw_data.get("market", [])
        for m_idx, m_item in enumerate(market_raw):
            if isinstance(m_item, dict):
                self.market_players.append(self._parse_player(m_item, m_idx + 1, "market"))

        self.logger.info(
            "Veritabani yuklendi: %d kulup, %d tekil oyuncu, %d pazar oyuncusu",
            len(self.clubs),
            len(self.players),
            len(self.market_players),
        )

    def get_club(self, club_id: str) -> Optional[Club]:
        return self.clubs.get(club_id)

    def get_player(self, player_id: str) -> Optional[Player]:
        return self.players.get(player_id)

    def all_clubs(self) -> List[Club]:
        return list(self.clubs.values())
