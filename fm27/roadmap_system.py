import os
from typing import Dict, List, Optional
from .ai_manager import AIClubManagerSystem
from .app_controller import FM27GameController
from .database import FootballDatabase
from .league import LeagueSystem
from .media_engine import MediaEngine
from .models import Club, Player
from .save_system import SaveSystem
from .squad_manager import SquadManager
from .tactics import TacticsEngine
from .training_engine import TrainingEngine
from .transfer_engine import TransferEngine


class RoadmapSystem:
    """1-12 maddelik yol haritasinin tum katmanlarini tek noktadan yonetir."""

    def __init__(self, controller: FM27GameController):
        self.controller = controller
        self.season_number: int = 1
        self.season_archive: List[Dict[str, object]] = []

    # 1-2: Repo ve veri saglik denetimi
    def audit_repo_and_data(self, root_dir: str = ".") -> Dict[str, object]:
        expected_modules = [
            "fm27/models.py",
            "fm27/database.py",
            "fm27/squad_manager.py",
            "fm27/tactics.py",
            "fm27/match_engine.py",
            "fm27/league.py",
            "fm27/transfer_engine.py",
            "fm27/training_engine.py",
            "fm27/ai_manager.py",
            "fm27/media_engine.py",
            "fm27/save_system.py",
            "fm27/app_controller.py",
            "fm27/panels.py",
            "main.py",
        ]
        present = [m for m in expected_modules if os.path.exists(os.path.join(root_dir, m))]
        missing = [m for m in expected_modules if m not in present]
        clubs = self.controller.db.all_clubs()
        total_players = sum(len(c.squad) for c in clubs)
        return {
            "present_modules": present,
            "missing_modules": missing,
            "club_count": len(clubs),
            "player_count": total_players,
            "free_agent_count": len(self.controller.transfer_engine.free_agents),
        }

    # 3-4: Sozlesme, deger ve nitelik zenginlestirme
    def enrich_football_data(self) -> int:
        updated = 0
        for club in self.controller.db.all_clubs():
            for p in club.squad:
                if p.contract_years <= 0:
                    p.contract_years = 1
                    updated += 1
                if p.market_value <= 0:
                    p.market_value = max(100_000, p.ovr * 120_000)
                    updated += 1
                if p.wage <= 0:
                    p.wage = max(5_000, p.ovr * 450)
                    updated += 1
        return updated

    # 5-6: Canli 2D mac mudahalesi ve oyuncu degisikligi
    def apply_live_match_intervention(
        self,
        mentality: Optional[str] = None,
        pressing: Optional[str] = None,
        sub_out_id: Optional[str] = None,
        sub_in_id: Optional[str] = None,
    ) -> str:
        notes: List[str] = []
        if mentality:
            self.controller.tactics.set_instruction("mentality", mentality)
            notes.append(f"Mentalite -> {mentality}")
        if pressing:
            self.controller.tactics.set_instruction("pressing", pressing)
            notes.append(f"Pres -> {pressing}")
        if sub_out_id and sub_in_id:
            ok, msg = self.controller.squad_manager.substitute_player(sub_out_id, sub_in_id)
            notes.append(msg if ok else f"Degisiklik basarisiz: {msg}")
        return " | ".join(notes) if notes else "Mudahale yapilmadi."

    # 7-8: Transfer teklifi ve scout islemi
    def scout_and_bid(
        self,
        player_id: str,
        offered_fee: int,
        offered_wage: int,
        contract_years: int = 3,
    ) -> tuple[bool, str]:
        player = self.controller.db.players.get(player_id) or next(
            (p for p in self.controller.transfer_engine.free_agents if p.id == player_id),
            None,
        )
        if not player:
            return False, "Oyuncu bulunamadi."
        self.controller.transfer_engine.scout_player(player, scout_quality=85)
        ok, msg = self.controller.transfer_engine.negotiate_and_sign(
            buyer_club_id=self.controller.user_club.id,
            player_id=player.id,
            offered_fee=offered_fee,
            offered_wage=offered_wage,
            contract_years=contract_years,
            week=self.controller.current_week,
        )
        if ok:
            self.controller.media.publish_transfer_news(
                week=self.controller.current_week,
                player_name=player.name,
                target_club_name=self.controller.user_club.name,
                fee=offered_fee,
            )
        return ok, msg

    # 9-10: Bagimsiz futbol dunyasi, sezon sonu ve ekonomi
    def advance_new_season(self) -> Dict[str, object]:
        table = self.controller.league.get_table()
        champion = table[0].club_name if table else self.controller.user_club.name
        self.season_archive.append(
            {
                "season_no": self.season_number,
                "season": self.controller.season,
                "champion": champion,
            }
        )
        self.season_number += 1
        start_y = 2026 + (self.season_number - 1)
        self.controller.season = f"{start_y}/{str(start_y + 1)[-2:]}"

        for club in self.controller.db.all_clubs():
            # Sezonluk ekonomi ve yas/sozlesme guncellemesi
            prize = 2_500_000 if (table and table[0].club_id == club.id) else 1_000_000
            club.balance += prize
            club.transfer_budget += int(prize * 0.5)
            for p in club.squad:
                p.age += 1
                p.contract_years = max(0, p.contract_years - 1)
                if p.contract_years == 0:
                    self.controller.transfer_engine.free_agents.append(p)
            club.squad = [p for p in club.squad if p.contract_years > 0]

        clubs = self.controller.db.all_clubs()
        self.controller.league = LeagueSystem(clubs, league_name=f"Super Lig {self.controller.season}", double_round=True)
        self.controller.media.publish_world_event(
            week=1,
            title=f"{self.controller.season} Sezonu Basladi",
            detail=f"Onceki sezonun sampiyonu: {champion}. Yeni sezon fiksturu cekildi.",
        )
        return {"new_season": self.controller.season, "champion": champion}

    # 11-12: Coklu kayit, performans ve EXE derleme komutu yardimcisi
    def save_all_state(self, slot_name: str = "full_career") -> str:
        self.enrich_football_data()
        return self.controller.save_slot(slot_name)

    @staticmethod
    def pyinstaller_build_command(entry_script: str = "main.py", exe_name: str = "FM27_Studio") -> str:
        return (
            f'pyinstaller --noconfirm --onefile --windowed --name "{exe_name}" '
            f'--add-data "data_2026_2027.json;." "{entry_script}"'
        )
