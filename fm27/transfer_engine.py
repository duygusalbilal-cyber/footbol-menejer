from dataclasses import dataclass
from typing import Dict, List, Optional
from .logger import get_logger
from .models import Club, Player


@dataclass
class ScoutReport:
    player_id: str
    player_name: str
    position: str
    age: int
    ovr: int
    potential: int
    estimated_value: int
    agent_fee_rate: float
    recommendation: str
    summary: str


@dataclass
class TransferRecord:
    week: int
    transfer_type: str  # permanent, loan, free_agent, sale
    player_id: str
    player_name: str
    from_club_id: Optional[str]
    to_club_id: Optional[str]
    fee: int
    wage: int
    contract_years: int
    agent_commission: int


class TransferEngine:
    """Oyuncu arama, scout, pazarlik, kiralik/serbest transfer ve transfer gecmisini yonetir."""

    def __init__(
        self,
        clubs: Dict[str, Club],
        free_agents: Optional[List[Player]] = None,
        transfer_window_open: bool = True,
    ):
        self.logger = get_logger("fm27.transfer")
        self.clubs: Dict[str, Club] = clubs
        self.free_agents: List[Player] = list(free_agents) if free_agents else []
        self.transfer_window_open: bool = transfer_window_open
        self.scout_reports: Dict[str, ScoutReport] = {}
        self.history: List[TransferRecord] = []

    def set_window_status(self, is_open: bool) -> None:
        self.transfer_window_open = bool(is_open)
        self.logger.info("Transfer donemi durumu: %s", "ACIK" if self.transfer_window_open else "KAPALI")

    def search_players(
        self,
        position: Optional[str] = None,
        min_ovr: int = 0,
        max_ovr: int = 99,
        max_age: int = 45,
        max_value: Optional[int] = None,
        include_free_agents: bool = True,
    ) -> List[Dict[str, object]]:
        results: List[Dict[str, object]] = []
        pool: List[tuple[Player, Optional[Club]]] = []

        for club in self.clubs.values():
            for player in club.squad:
                pool.append((player, club))

        if include_free_agents:
            for fa in self.free_agents:
                pool.append((fa, None))

        for player, owner_club in pool:
            if position and player.position.upper() != position.upper():
                continue
            if not (min_ovr <= player.ovr <= max_ovr):
                continue
            if player.age > max_age:
                continue
            if max_value is not None and player.market_value > max_value:
                continue

            results.append(
                {
                    "player": player,
                    "club_id": owner_club.id if owner_club else None,
                    "club_name": owner_club.name if owner_club else "Serbest Oyuncu",
                    "value": player.market_value,
                    "wage": player.wage,
                }
            )

        results.sort(key=lambda item: item["player"].ovr, reverse=True)
        return results

    def scout_player(self, player: Player, scout_quality: int = 75) -> ScoutReport:
        quality = max(40, min(99, int(scout_quality)))
        noise_factor = 1.0 + ((100 - quality) * 0.002)
        est_val = int(player.market_value * noise_factor)
        agent_rate = round(0.05 + ((100 - min(95, player.ovr)) * 0.001), 3)

        if player.potential - player.ovr >= 6 and player.age <= 23:
            rec = "Oncelikli Yatirim (Genc Yetenek)"
        elif player.ovr >= 80:
            rec = "Direkt Katki (A Takim)"
        else:
            rec = "Kadro Derinligi"

        summary = (
            f"{player.name} ({player.position}, {player.age}y) | OVR {player.ovr} / POT {player.potential} | "
            f"Tahmini Deger: EUR {est_val:,} | Menajer Komisyonu: %{agent_rate * 100:.1f}"
        )
        report = ScoutReport(
            player_id=player.id,
            player_name=player.name,
            position=player.position,
            age=player.age,
            ovr=player.ovr,
            potential=player.potential,
            estimated_value=est_val,
            agent_fee_rate=agent_rate,
            recommendation=rec,
            summary=summary,
        )
        self.scout_reports[player.id] = report
        return report

    def _find_player_and_club(self, player_id: str) -> tuple[Optional[Player], Optional[Club], bool]:
        for club in self.clubs.values():
            for p in club.squad:
                if p.id == player_id:
                    return p, club, False
        for fa in self.free_agents:
            if fa.id == player_id:
                return fa, None, True
        return None, None, False

    def negotiate_and_sign(
        self,
        buyer_club_id: str,
        player_id: str,
        offered_fee: int,
        offered_wage: int,
        contract_years: int = 3,
        week: int = 1,
        loan: bool = False,
    ) -> tuple[bool, str]:
        if not self.transfer_window_open:
            return False, "Transfer donemi kapali."

        buyer = self.clubs.get(buyer_club_id)
        if not buyer:
            return False, "Alici kulup bulunamadi."

        player, seller, is_free = self._find_player_and_club(player_id)
        if not player:
            return False, "Oyuncu bulunamadi."
        if seller and seller.id == buyer.id:
            return False, "Oyuncu zaten bu kulubun kadrosunda."

        report = self.scout_reports.get(player.id) or self.scout_player(player)
        agent_commission = 0 if loan else int(max(0, offered_fee) * report.agent_fee_rate)
        total_upfront = (0 if is_free else max(0, offered_fee)) + agent_commission

        if total_upfront > buyer.transfer_budget or total_upfront > buyer.balance:
            return False, "Transfer butcesi veya kulup bakiyesi yetersiz."
        if offered_wage > buyer.wage_budget:
            return False, "Maas butcesi yetersiz."

        # Bonservis ve maas pazarligi degerlendirmesi
        min_acceptable_wage = int(player.wage * 0.90)
        if offered_wage < min_acceptable_wage:
            player.morale = max(25, player.morale - 2)
            return False, "Oyuncu ve menajeri sunulan maasi kabul etmedi."

        if not is_free and not loan and seller is not None:
            asking_fee = int(player.market_value * (1.15 if seller.reputation >= buyer.reputation else 1.0))
            if offered_fee < int(asking_fee * 0.85):
                return False, f"Kulubu bonservis teklifini dusuk buldu (Beklenen ~EUR {asking_fee:,})."

        # Transferi gerceklestir
        if seller is not None and player in seller.squad:
            seller.squad.remove(player)
            if not loan:
                seller.transfer_budget += max(0, offered_fee)
                seller.balance += max(0, offered_fee)
        elif is_free and player in self.free_agents:
            self.free_agents.remove(player)

        buyer.transfer_budget -= total_upfront
        buyer.balance -= total_upfront
        player.wage = offered_wage
        player.contract_years = max(1, min(6, int(contract_years)))
        player.morale = min(100, player.morale + 5)
        buyer.squad.append(player)

        t_type = "free_agent" if is_free else ("loan" if loan else "permanent")
        rec = TransferRecord(
            week=week,
            transfer_type=t_type,
            player_id=player.id,
            player_name=player.name,
            from_club_id=seller.id if seller else None,
            to_club_id=buyer.id,
            fee=0 if is_free else max(0, offered_fee),
            wage=offered_wage,
            contract_years=player.contract_years,
            agent_commission=agent_commission,
        )
        self.history.append(rec)
        self.logger.info("Transfer tamamlandi (%s): %s -> %s", t_type, player.name, buyer.name)
        return True, f"Transfer onaylandi: {player.name} -> {buyer.name}."

    def sell_player(self, seller_club_id: str, player_id: str, fee: int, week: int = 1) -> tuple[bool, str]:
        seller = self.clubs.get(seller_club_id)
        if not seller:
            return False, "Satici kulup bulunamadi."

        player = next((p for p in seller.squad if p.id == player_id), None)
        if not player:
            return False, "Oyuncu kadroda bulunamadi."

        clean_fee = max(0, int(fee))
        seller.squad.remove(player)
        seller.transfer_budget += clean_fee
        seller.balance += clean_fee
        self.free_agents.append(player)

        self.history.append(
            TransferRecord(
                week=week,
                transfer_type="sale",
                player_id=player.id,
                player_name=player.name,
                from_club_id=seller.id,
                to_club_id=None,
                fee=clean_fee,
                wage=player.wage,
                contract_years=0,
                agent_commission=0,
            )
        )
        return True, f"{player.name} EUR {clean_fee:,} bedelle satildi."
