from dataclasses import dataclass
import random
from typing import Dict, List, Optional
from .logger import get_logger
from .models import Club, Player
from .squad_manager import SquadManager
from .tactics import TacticsEngine
from .training_engine import TrainingEngine
from .transfer_engine import TransferEngine


@dataclass
class AIManagerProfile:
    club_id: str
    manager_name: str
    style: str  # balanced, attacking, counter, possession
    tenure_weeks: int = 0
    sacked_count: int = 0


class AIClubManagerSystem:
    """Rakip AI kuluplerin taktik, transfer, satis, genc gelisimi ve hoca degisimi kararlarini yonetir."""

    MANAGER_NAMES = [
        "Volkan Demir", "Hakan Kara", "Okan Yilmaz", "Selcuk Kaya",
        "Emre Aksoy", "Tolga Arslan", "Baris Ozkan", "Kerem Yildirim",
    ]

    def __init__(
        self,
        clubs: Dict[str, Club],
        transfer_engine: Optional[TransferEngine] = None,
        user_club_id: Optional[str] = None,
        seed: Optional[int] = None,
    ):
        self.logger = get_logger("fm27.ai")
        self.clubs = clubs
        self.transfer_engine = transfer_engine or TransferEngine(clubs, transfer_window_open=True)
        self.user_club_id = user_club_id
        self.rng = random.Random(seed)
        self.managers: Dict[str, AIManagerProfile] = {}
        self.tactics_map: Dict[str, TacticsEngine] = {}
        self.training_map: Dict[str, TrainingEngine] = {}
        self.action_log: List[str] = []
        self._init_ai_clubs()

    def _init_ai_clubs(self) -> None:
        styles = ["balanced", "attacking", "counter", "possession"]
        for idx, (cid, club) in enumerate(self.clubs.items()):
            if cid == self.user_club_id:
                continue
            mgr_name = self.MANAGER_NAMES[idx % len(self.MANAGER_NAMES)]
            style = styles[idx % len(styles)]
            self.managers[cid] = AIManagerProfile(club_id=cid, manager_name=mgr_name, style=style)
            self.tactics_map[cid] = TacticsEngine(club)
            self.training_map[cid] = TrainingEngine(club, SquadManager(club), coach_rating=club.reputation, seed=self.rng.randint(1, 9999))

    def choose_match_strategy(self, club_id: str, opponent_ovr: float = 75.0) -> str:
        club = self.clubs.get(club_id)
        tactics = self.tactics_map.get(club_id)
        profile = self.managers.get(club_id)
        if not club or not tactics or not profile:
            return "Dengeli"

        my_ovr = (sum(p.ovr for p in club.squad) / len(club.squad)) if club.squad else 70.0
        diff = my_ovr - opponent_ovr

        if diff >= 5.0 or profile.style == "attacking":
            tactics.set_formation("4-3-3")
            tactics.set_instruction("mentality", "Hucumcu")
            tactics.set_instruction("pressing", "Yuksek Pres")
            return "Hucumcu"
        if diff <= -5.0 or profile.style == "counter":
            tactics.set_formation("4-2-3-1")
            tactics.set_instruction("mentality", "Defansif")
            tactics.set_instruction("pressing", "Dusuk Blok")
            return "Defansif"

        tactics.set_formation("4-2-3-1")
        tactics.set_instruction("mentality", "Dengeli")
        tactics.set_instruction("pressing", "Orta Blok")
        return "Dengeli"

    def evaluate_manager_sack(self, club_id: str, recent_points_per_match: float) -> bool:
        club = self.clubs.get(club_id)
        profile = self.managers.get(club_id)
        if not club or not profile:
            return False

        # Basarisiz gidiste yonetim kredisi duser ve hoca degisikligi tetiklenir
        if recent_points_per_match < 0.85 or club.board_confidence < 35:
            old_mgr = profile.manager_name
            candidates = [n for n in self.MANAGER_NAMES if n != old_mgr]
            profile.manager_name = self.rng.choice(candidates)
            profile.tenure_weeks = 0
            profile.sacked_count += 1
            club.board_confidence = min(100, club.board_confidence + 15)
            msg = f"HOCA DEGISIMI ({club.name}): {old_mgr} ayrildi, yeni teknik direktor {profile.manager_name}."
            self.action_log.append(msg)
            self.logger.info(msg)
            return True
        return False

    def step_world_week(self, week: int = 1, recent_ppm: float = 1.35) -> None:
        for cid, club in self.clubs.items():
            if cid == self.user_club_id or cid not in self.managers:
                continue
            profile = self.managers[cid]
            profile.tenure_weeks += 1

            # 1) Gunluk antrenman ve genc oyuncu gelisimi
            trainer = self.training_map.get(cid)
            if trainer:
                for _ in range(3):
                    trainer.run_daily_session(focus="Dengeli")
                if week % 8 == 0:
                    youths = trainer.generate_youth_intake(count=1)
                    if youths and len(club.squad) < 28:
                        trainer.promote_youth_player(youths[0].id)

            # 2) Satis / kadro dengeleme ve transfer
            if len(club.squad) > 24:
                oldest = max(club.squad, key=lambda p: p.age)
                if oldest.age >= 30:
                    ok, note = self.transfer_engine.sell_player(cid, oldest.id, int(oldest.market_value * 0.85), week=week)
                    if ok:
                        self.action_log.append(f"AI SATIS ({club.name}): {note}")

            if self.transfer_engine.transfer_window_open and club.transfer_budget >= 1_500_000 and len(club.squad) < 25:
                candidates = self.transfer_engine.search_players(min_ovr=68, max_age=28, max_value=int(club.transfer_budget * 0.6))
                for item in candidates:
                    p = item["player"]
                    owner_id = item["club_id"]
                    if owner_id and owner_id != cid and isinstance(p, Player):
                        fee = min(p.market_value, int(club.transfer_budget * 0.5))
                        wage = max(5_000, min(p.wage, int(club.wage_budget * 0.12)))
                        ok, _ = self.transfer_engine.negotiate_and_sign(cid, p.id, fee, wage, contract_years=3, week=week)
                        if ok:
                            self.action_log.append(f"AI TRANSFER ({club.name}): {p.name} kadroya katildi.")
                            break

            # 3) Teknik direktor degerlendirmesi
            self.evaluate_manager_sack(cid, recent_points_per_match=recent_ppm)
