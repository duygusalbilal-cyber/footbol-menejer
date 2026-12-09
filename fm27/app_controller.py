from typing import Any, Dict, List, Optional
from .ai_manager import AIClubManagerSystem
from .database import FootballDatabase
from .league import LeagueSystem
from .logger import get_logger
from .match_engine import MatchEngine2D, MatchReport
from .media_engine import MediaEngine
from .models import Club, Player
from .save_system import SaveSystem
from .squad_manager import SquadManager
from .tactics import TacticsEngine
from .training_engine import TrainingEngine
from .transfer_engine import TransferEngine


class FM27GameController:
    """Tum fm27 motorlarini tek oturumda koordine eden kontrolcu sinifi."""

    def __init__(self, json_path: Optional[str] = None, save_dir: Optional[str] = None, seed: int = 2027):
        self.logger = get_logger("fm27.controller")
        self.seed = seed
        self.season = "2026/27"
        self.db = FootballDatabase(json_path=json_path)
        self.save_system = SaveSystem(save_dir=save_dir)

        clubs = self.db.all_clubs()
        self.user_club: Club = clubs[0]
        self.squad_manager = SquadManager(self.user_club)
        self.tactics = TacticsEngine(self.user_club)
        self.training = TrainingEngine(self.user_club, self.squad_manager, coach_rating=80, seed=seed)
        self.transfer_engine = TransferEngine(
            self.db.clubs,
            free_agents=list(self.db.market_players),
            transfer_window_open=True,
        )
        self.ai_manager = AIClubManagerSystem(
            self.db.clubs,
            transfer_engine=self.transfer_engine,
            user_club_id=self.user_club.id,
            seed=seed,
        )
        self.media = MediaEngine(self.user_club)
        self.league = LeagueSystem(clubs, league_name="Super Lig 2026/27", double_round=True)

        self.live_match: Optional[MatchEngine2D] = None
        self.last_match_report: Optional[MatchReport] = None

    @property
    def current_week(self) -> int:
        return self.league.current_week

    def select_user_club(self, club_id: str) -> bool:
        club = self.db.get_club(club_id)
        if not club:
            return False
        self.user_club = club
        self.squad_manager = SquadManager(self.user_club)
        self.tactics = TacticsEngine(self.user_club)
        self.training = TrainingEngine(self.user_club, self.squad_manager, coach_rating=80, seed=self.seed)
        self.media = MediaEngine(self.user_club)
        self.ai_manager.user_club_id = self.user_club.id
        return True

    def next_fixture_opponent(self) -> Club:
        fx = next(
            (f for f in self.league.fixtures if f.week == self.current_week and not f.played and (f.home_club_id == self.user_club.id or f.away_club_id == self.user_club.id)),
            None,
        )
        if fx:
            opp_id = fx.away_club_id if fx.home_club_id == self.user_club.id else fx.home_club_id
            opp = self.db.get_club(opp_id)
            if opp:
                return opp
        return next((c for c in self.db.all_clubs() if c.id != self.user_club.id), self.user_club)

    def start_or_step_match(self, minutes: int = 15) -> MatchReport:
        if self.live_match is None or self.live_match.minute >= 90:
            opp = self.next_fixture_opponent()
            home, away = (self.user_club, opp)
            self.media.pre_match_statement(week=self.current_week, opponent_name=opp.name, bold=True)
            self.live_match = MatchEngine2D(home, away, seed=self.seed + self.current_week)

        for _ in range(max(1, minutes)):
            if self.live_match.minute >= 90:
                break
            self.live_match.step_minute()

        self.last_match_report = self.live_match.report
        if self.live_match.minute >= 90:
            self._commit_week_results()
        return self.last_match_report

    def simulate_full_week(self) -> MatchReport:
        if self.live_match is None or self.live_match.minute >= 90:
            self.start_or_step_match(minutes=1)
        assert self.live_match is not None
        self.last_match_report = self.live_match.simulate_full_match()
        self._commit_week_results()
        return self.last_match_report

    def _commit_week_results(self) -> None:
        wk = self.current_week
        self.ai_manager.step_world_week(week=wk, recent_ppm=1.35)
        self.league.simulate_current_week(seed=self.seed + wk * 37)
        row = self.league.standings.get(self.user_club.id)
        opp = self.next_fixture_opponent()
        if row:
            self.media.post_match_statement(week=wk, opponent_name=opp.name, goals_for=row.goals_for, goals_against=row.goals_against)
        self.live_match = None

    def save_slot(self, slot_name: str) -> str:
        return self.save_system.save_game(
            slot_name=slot_name,
            clubs=self.db.all_clubs(),
            season=self.season,
            week=self.current_week,
            user_club_id=self.user_club.id,
            standings=[r.__dict__ for r in self.league.get_table()],
            fixtures=[f.__dict__ for f in self.league.fixtures],
            transfer_history=[t.__dict__ for t in self.transfer_engine.history],
            news_feed=[n.__dict__ for n in self.media.feed],
        )

    def load_slot(self, slot_name: str) -> Dict[str, Any]:
        loaded = self.save_system.load_game(slot_name)
        clubs: List[Club] = loaded.get("clubs", [])
        if clubs:
            self.db.clubs = {c.id: c for c in clubs}
            self.db.players = {p.id: p for c in clubs for p in c.squad}
            user_id = loaded.get("meta", {}).get("user_club_id")
            target = self.db.get_club(user_id) if user_id else clubs[0]
            self.user_club = target or clubs[0]
            self.squad_manager = SquadManager(self.user_club)
            self.tactics = TacticsEngine(self.user_club)
            self.training = TrainingEngine(self.user_club, self.squad_manager, coach_rating=80, seed=self.seed)
            self.media = MediaEngine(self.user_club)
            self.transfer_engine = TransferEngine(self.db.clubs, transfer_window_open=True)
            self.ai_manager = AIClubManagerSystem(self.db.clubs, transfer_engine=self.transfer_engine, user_club_id=self.user_club.id, seed=self.seed)
            self.league = LeagueSystem(clubs, league_name="Super Lig 2026/27", double_round=True)
            saved_week = int(loaded.get("meta", {}).get("week", 1))
            self.league.current_week = max(1, saved_week)
        return loaded
