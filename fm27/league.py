from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from .logger import get_logger
from .match_engine import MatchEngine2D
from .models import Club


@dataclass
class FixtureMatch:
    week: int
    competition: str
    home_club_id: str
    away_club_id: str
    played: bool = False
    home_goals: Optional[int] = None
    away_goals: Optional[int] = None


@dataclass
class StandingRow:
    club_id: str
    club_name: str
    played: int = 0
    won: int = 0
    drawn: int = 0
    lost: int = 0
    goals_for: int = 0
    goals_against: int = 0
    points: int = 0

    @property
    def goal_diff(self) -> int:
        return self.goals_for - self.goals_against


class LeagueSystem:
    """Lig fiksturu, puan durumu, kume dusme/sampiyonluk ve kupa organizasyonlarini yonetir."""

    COMPETITIONS = [
        "Ulusal Lig",
        "Ulusal Kupa",
        "Lig Kupasi",
        "Avrupa Kupasi",
        "Milli Turnuva",
    ]

    def __init__(self, clubs: List[Club], league_name: str = "Super Lig 2026/27", double_round: bool = True):
        self.logger = get_logger("fm27.league")
        self.league_name = league_name
        self.clubs: Dict[str, Club] = {c.id: c for c in clubs}
        self.standings: Dict[str, StandingRow] = {
            c.id: StandingRow(club_id=c.id, club_name=c.name) for c in clubs
        }
        self.fixtures: List[FixtureMatch] = []
        self.cup_bracket: List[Tuple[str, str, str]] = []
        self.current_week: int = 1
        self.generate_fixtures(double_round=double_round)
        self.generate_cup_ties()

    def generate_fixtures(self, double_round: bool = True) -> List[FixtureMatch]:
        club_ids = list(self.clubs.keys())
        self.fixtures.clear()
        if len(club_ids) < 2:
            return self.fixtures

        rotating = list(club_ids)
        if len(rotating) % 2 == 1:
            rotating.append("BYE")

        n = len(rotating)
        rounds_per_half = n - 1
        half_matches: List[Tuple[int, str, str]] = []

        for r in range(rounds_per_half):
            week_num = r + 1
            for i in range(n // 2):
                t1 = rotating[i]
                t2 = rotating[n - 1 - i]
                if t1 != "BYE" and t2 != "BYE":
                    if r % 2 == 0:
                        half_matches.append((week_num, t1, t2))
                    else:
                        half_matches.append((week_num, t2, t1))
            fixed = rotating[0]
            rest = rotating[1:]
            rotating = [fixed] + [rest[-1]] + rest[:-1]

        for wk, h_id, a_id in half_matches:
            self.fixtures.append(FixtureMatch(week=wk, competition="Ulusal Lig", home_club_id=h_id, away_club_id=a_id))

        if double_round:
            offset = rounds_per_half
            for wk, h_id, a_id in half_matches:
                self.fixtures.append(
                    FixtureMatch(week=wk + offset, competition="Ulusal Lig", home_club_id=a_id, away_club_id=h_id)
                )

        self.logger.info("%s fiksturu olusturuldu: %d mac", self.league_name, len(self.fixtures))
        return self.fixtures

    def generate_cup_ties(self, competition: str = "Ulusal Kupa") -> List[Tuple[str, str, str]]:
        ids = list(self.clubs.keys())
        ties: List[Tuple[str, str, str]] = []
        for idx in range(0, len(ids) - 1, 2):
            ties.append((competition, ids[idx], ids[idx + 1]))
        self.cup_bracket = ties
        return ties

    def record_result(self, fixture: FixtureMatch, home_goals: int, away_goals: int) -> None:
        fixture.played = True
        fixture.home_goals = home_goals
        fixture.away_goals = away_goals

        h_row = self.standings.get(fixture.home_club_id)
        a_row = self.standings.get(fixture.away_club_id)
        if not h_row or not a_row:
            return

        h_row.played += 1
        a_row.played += 1
        h_row.goals_for += home_goals
        h_row.goals_against += away_goals
        a_row.goals_for += away_goals
        a_row.goals_against += home_goals

        if home_goals > away_goals:
            h_row.won += 1
            h_row.points += 3
            a_row.lost += 1
        elif away_goals > home_goals:
            a_row.won += 1
            a_row.points += 3
            h_row.lost += 1
        else:
            h_row.drawn += 1
            a_row.drawn += 1
            h_row.points += 1
            a_row.points += 1

    def simulate_current_week(self, seed: Optional[int] = None) -> List[FixtureMatch]:
        week_matches = [f for f in self.fixtures if f.week == self.current_week and not f.played]
        for idx, fx in enumerate(week_matches):
            home = self.clubs.get(fx.home_club_id)
            away = self.clubs.get(fx.away_club_id)
            if home and away:
                match_seed = None if seed is None else (seed + self.current_week * 100 + idx)
                engine = MatchEngine2D(home, away, seed=match_seed)
                report = engine.simulate_full_match()
                self.record_result(fx, report.home_goals, report.away_goals)
        if week_matches:
            self.current_week += 1
        return week_matches

    def get_table(self) -> List[StandingRow]:
        return sorted(
            self.standings.values(),
            key=lambda r: (r.points, r.goal_diff, r.goals_for, r.club_name),
            reverse=True,
        )

    def get_season_status(self, relegation_spots: int = 2) -> Dict[str, List[str]]:
        table = self.get_table()
        champion = [table[0].club_id] if table else []
        relegated = [r.club_id for r in table[-relegation_spots:]] if len(table) > relegation_spots else []
        return {"champion_contender": champion, "relegation_zone": relegated}
