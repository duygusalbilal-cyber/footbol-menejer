from dataclasses import dataclass
import random
from typing import Dict, List, Optional
from .logger import get_logger
from .models import Club, Player
from .squad_manager import SquadManager


TRAINING_FOCUSES = [
    "Dengeli",
    "Teknik",
    "Fiziksel",
    "Mental",
    "Kondisyon",
    "Taktik Uyum",
]


@dataclass
class TrainingLogEntry:
    day: int
    focus: str
    coach_rating: int
    facility_level: int
    summary: str


class TrainingEngine:
    """Gunluk antrenman, bireysel gelisim, yas egirileri ve altyapi sistemini yonetir."""

    def __init__(self, club: Club, squad_manager: Optional[SquadManager] = None, coach_rating: int = 75, seed: Optional[int] = None):
        self.logger = get_logger("fm27.training")
        self.club = club
        self.squad_manager = squad_manager or SquadManager(club)
        self.coach_rating = max(40, min(99, int(coach_rating)))
        self.rng = random.Random(seed)
        self.day: int = 0
        self.tactical_familiarity: int = 65
        self.individual_focus: Dict[str, str] = {p.id: "Dengeli" for p in club.squad}
        self.youth_academy: List[Player] = []
        self.history: List[TrainingLogEntry] = []

    def set_individual_focus(self, player_id: str, focus: str) -> bool:
        if focus not in TRAINING_FOCUSES:
            return False
        self.individual_focus[player_id] = focus
        return True

    def _age_growth_factor(self, age: int) -> float:
        if age <= 20:
            return 1.35
        if age <= 24:
            return 1.10
        if age <= 28:
            return 0.80
        if age <= 31:
            return 0.45
        return 0.15

    def _age_decline_factor(self, age: int) -> float:
        if age >= 33:
            return 1.40
        if age >= 30:
            return 0.85
        return 0.25

    def run_daily_session(self, focus: str = "Dengeli") -> TrainingLogEntry:
        if focus not in TRAINING_FOCUSES:
            focus = "Dengeli"

        self.day += 1
        facility_mult = 0.80 + (self.club.facility_level * 0.08)
        coach_mult = 0.75 + (self.coach_rating / 100.0) * 0.45
        rate = facility_mult * coach_mult

        cond_gain = 4 if focus == "Kondisyon" else 2
        self.squad_manager.advance_recovery(days=1, condition_delta=cond_gain)

        if focus == "Taktik Uyum":
            self.tactical_familiarity = min(100, self.tactical_familiarity + 3)
        else:
            self.tactical_familiarity = min(100, self.tactical_familiarity + 1)

        improved_count = 0
        declined_count = 0

        for player in self.club.squad:
            p_focus = self.individual_focus.get(player.id, focus)
            growth_potential = max(0, player.potential - player.ovr)
            age_g = self._age_growth_factor(player.age)
            age_d = self._age_decline_factor(player.age)

            if p_focus == "Teknik":
                player.attributes.technical = min(99, player.attributes.technical + (1 if self.rng.random() < 0.25 * rate else 0))
            elif p_focus == "Fiziksel":
                player.attributes.physical = min(99, player.attributes.physical + (1 if self.rng.random() < 0.25 * rate else 0))
            elif p_focus == "Mental":
                player.attributes.mental = min(99, player.attributes.mental + (1 if self.rng.random() < 0.25 * rate else 0))

            if growth_potential > 0 and self.rng.random() < (0.08 * age_g * rate):
                player.ovr = min(player.potential, player.ovr + 1)
                improved_count += 1
            elif player.age >= 31 and self.rng.random() < (0.06 * age_d * (2.0 - min(1.5, rate))):
                player.ovr = max(45, player.ovr - 1)
                player.attributes.physical = max(40, player.attributes.physical - 1)
                declined_count += 1

        entry = TrainingLogEntry(
            day=self.day,
            focus=focus,
            coach_rating=self.coach_rating,
            facility_level=self.club.facility_level,
            summary=f"Gun {self.day} ({focus}): +{improved_count} gelisim, -{declined_count} dusus, Taktik Uyum %{self.tactical_familiarity}",
        )
        self.history.append(entry)
        self.logger.info(entry.summary)
        return entry

    def generate_youth_intake(self, count: int = 3) -> List[Player]:
        positions = ["GK", "CB", "LB", "RB", "CDM", "CM", "CAM", "LW", "RW", "ST"]
        first_names = ["Emre", "Kaan", "Arda", "Mert", "Kerem", "Ege", "Bora", "Deniz", "Cenk", "Tuna"]
        last_names = ["Yilmaz", "Kaya", "Demir", "Sahin", "Celik", "Aydin", "Ozturk", "Arslan", "Koc", "Kurt"]

        fac_bonus = (self.club.facility_level - 1) * 3
        created: List[Player] = []

        for idx in range(max(1, count)):
            age = self.rng.randint(16, 18)
            base_ovr = max(52, min(74, 56 + fac_bonus + self.rng.randint(-4, 6)))
            pot = max(base_ovr + 4, min(94, base_ovr + self.rng.randint(6, 18)))
            name = f"{self.rng.choice(first_names)} {self.rng.choice(last_names)}"
            pos = self.rng.choice(positions)
            prospect = Player(
                id=f"{self.club.id}_youth_{self.day}_{idx + 1}",
                name=name,
                age=age,
                nationality="TR",
                position=pos,
                ovr=base_ovr,
                potential=pot,
                market_value=base_ovr * 110_000,
                wage=5_000,
                contract_years=4,
            )
            self.youth_academy.append(prospect)
            created.append(prospect)

        self.logger.info("Altyapi jenerasyonu: %s icin %d genc oyuncu", self.club.name, len(created))
        return created

    def promote_youth_player(self, player_id: str) -> bool:
        prospect = next((p for p in self.youth_academy if p.id == player_id), None)
        if not prospect:
            return False
        self.youth_academy.remove(prospect)
        self.club.squad.append(prospect)
        self.squad_manager._sync_squad_states()
        self.individual_focus[prospect.id] = "Dengeli"
        return True
