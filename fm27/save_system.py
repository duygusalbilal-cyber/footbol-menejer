from dataclasses import asdict
from datetime import datetime
import json
import os
from typing import Any, Dict, List, Optional
from .config import resource_path
from .logger import get_logger
from .models import Club, Player, PlayerAttributes


class SaveSystem:
    """Sezon, kulup/oyuncu verileri, fikstur, puan durumu ve transfer gecmisini kaydeder/yukler."""

    def __init__(self, save_dir: Optional[str] = None):
        self.logger = get_logger("fm27.save")
        self.save_dir = save_dir or resource_path("saves")
        os.makedirs(self.save_dir, exist_ok=True)

    @staticmethod
    def _sanitize_slot(slot_name: str) -> str:
        clean = "".join(ch if (ch.isalnum() or ch in ("_", "-")) else "_" for ch in slot_name.strip())
        return clean or "slot_1"

    def _slot_path(self, slot_name: str) -> str:
        return os.path.join(self.save_dir, f"{self._sanitize_slot(slot_name)}.json")

    @staticmethod
    def _serialize_player(player: Player) -> Dict[str, Any]:
        return {
            "id": player.id,
            "name": player.name,
            "age": player.age,
            "nationality": player.nationality,
            "position": player.position,
            "ovr": player.ovr,
            "potential": player.potential,
            "attributes": asdict(player.attributes),
            "form": player.form,
            "morale": player.morale,
            "injury_history": list(player.injury_history),
            "market_value": player.market_value,
            "wage": player.wage,
            "contract_years": player.contract_years,
        }

    @staticmethod
    def _deserialize_player(data: Dict[str, Any]) -> Player:
        attrs_raw = data.get("attributes") if isinstance(data.get("attributes"), dict) else {}
        return Player(
            id=str(data["id"]),
            name=str(data["name"]),
            age=int(data.get("age", 22)),
            nationality=str(data.get("nationality", "TR")),
            position=str(data.get("position", "CM")),
            ovr=int(data.get("ovr", 72)),
            potential=int(data.get("potential", 78)),
            attributes=PlayerAttributes(
                technical=int(attrs_raw.get("technical", 72)),
                physical=int(attrs_raw.get("physical", 72)),
                mental=int(attrs_raw.get("mental", 72)),
            ),
            form=int(data.get("form", 70)),
            morale=int(data.get("morale", 75)),
            injury_history=[str(x) for x in data.get("injury_history", [])],
            market_value=int(data.get("market_value", 1_000_000)),
            wage=int(data.get("wage", 15_000)),
            contract_years=int(data.get("contract_years", 3)),
        )

    def _serialize_club(self, club: Club) -> Dict[str, Any]:
        return {
            "id": club.id,
            "name": club.name,
            "reputation": club.reputation,
            "board_confidence": club.board_confidence,
            "fan_satisfaction": club.fan_satisfaction,
            "balance": club.balance,
            "transfer_budget": club.transfer_budget,
            "wage_budget": club.wage_budget,
            "stadium_level": club.stadium_level,
            "facility_level": club.facility_level,
            "tactic": dict(club.tactic),
            "squad": [self._serialize_player(p) for p in club.squad],
        }

    def _deserialize_club(self, data: Dict[str, Any]) -> Club:
        return Club(
            id=str(data["id"]),
            name=str(data["name"]),
            reputation=int(data.get("reputation", 72)),
            board_confidence=int(data.get("board_confidence", 75)),
            fan_satisfaction=int(data.get("fan_satisfaction", 75)),
            balance=int(data.get("balance", 10_000_000)),
            transfer_budget=int(data.get("transfer_budget", 5_000_000)),
            wage_budget=int(data.get("wage_budget", 250_000)),
            stadium_level=int(data.get("stadium_level", 2)),
            facility_level=int(data.get("facility_level", 2)),
            tactic=dict(data.get("tactic") or {}),
            squad=[self._deserialize_player(p) for p in data.get("squad", [])],
        )

    def save_game(
        self,
        slot_name: str,
        clubs: List[Club],
        season: str = "2026/27",
        week: int = 1,
        user_club_id: Optional[str] = None,
        standings: Optional[List[Dict[str, Any]]] = None,
        fixtures: Optional[List[Dict[str, Any]]] = None,
        transfer_history: Optional[List[Dict[str, Any]]] = None,
        news_feed: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        payload = {
            "meta": {
                "slot": self._sanitize_slot(slot_name),
                "saved_at": datetime.now().isoformat(timespec="seconds"),
                "season": season,
                "week": int(week),
                "user_club_id": user_club_id,
            },
            "clubs": [self._serialize_club(c) for c in clubs],
            "standings": standings or [],
            "fixtures": fixtures or [],
            "transfer_history": transfer_history or [],
            "news_feed": news_feed or [],
        }
        path = self._slot_path(slot_name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        self.logger.info("Kayıt olusturuldu: %s", path)
        return path

    def load_game(self, slot_name: str) -> Dict[str, Any]:
        path = self._slot_path(slot_name)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Kayıt dosyasi bulunamadi: {path}")
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)

        clubs = [self._deserialize_club(c) for c in raw.get("clubs", [])]
        return {
            "meta": raw.get("meta", {}),
            "clubs": clubs,
            "standings": raw.get("standings", []),
            "fixtures": raw.get("fixtures", []),
            "transfer_history": raw.get("transfer_history", []),
            "news_feed": raw.get("news_feed", []),
        }

    def list_saves(self) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        if not os.path.exists(self.save_dir):
            return items
        for fname in sorted(os.listdir(self.save_dir)):
            if fname.endswith(".json"):
                full_path = os.path.join(self.save_dir, fname)
                try:
                    with open(full_path, encoding="utf-8") as f:
                        data = json.load(f)
                    meta = data.get("meta", {})
                    items.append(
                        {
                            "file": fname,
                            "slot": meta.get("slot", fname[:-5]),
                            "saved_at": meta.get("saved_at", ""),
                            "season": meta.get("season", "2026/27"),
                            "week": meta.get("week", 1),
                        }
                    )
                except Exception as exc:
                    self.logger.warning("Kayıt meta okunamadi (%s): %s", fname, exc)
        return items

    def delete_save(self, slot_name: str) -> bool:
        path = self._slot_path(slot_name)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False
