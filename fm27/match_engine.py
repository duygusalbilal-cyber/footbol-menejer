from dataclasses import dataclass, field
import random
from typing import Dict, List, Optional, Tuple
from .logger import get_logger
from .models import Club, Player
from .tactics import TacticsEngine


@dataclass
class MatchEvent:
    minute: int
    event_type: str  # kick_off, pass, shot, goal, foul, yellow_card, red_card, offside, corner, free_kick, sub, full_time
    team_id: str
    description: str
    ball_pos: Tuple[float, float] = (0.5, 0.5)
    player_name: Optional[str] = None


@dataclass
class PlayerFieldState:
    player: Player
    x: float
    y: float
    stamina: float = 100.0
    rating: float = 6.5
    on_pitch: bool = True


@dataclass
class MatchReport:
    home_club_id: str
    away_club_id: str
    home_goals: int = 0
    away_goals: int = 0
    possession: Dict[str, float] = field(default_factory=dict)
    shots: Dict[str, int] = field(default_factory=dict)
    shots_on_target: Dict[str, int] = field(default_factory=dict)
    fouls: Dict[str, int] = field(default_factory=dict)
    yellow_cards: Dict[str, int] = field(default_factory=dict)
    red_cards: Dict[str, int] = field(default_factory=dict)
    offsides: Dict[str, int] = field(default_factory=dict)
    corners: Dict[str, int] = field(default_factory=dict)
    free_kicks: Dict[str, int] = field(default_factory=dict)
    events: List[MatchEvent] = field(default_factory=list)
    analysis: List[str] = field(default_factory=list)


class MatchEngine2D:
    """Oyuncu nitelikleri, taktikler, kondisyon ve morali isleyen 2D mac motoru."""

    def __init__(self, home_club: Club, away_club: Club, seed: Optional[int] = None):
        self.logger = get_logger("fm27.match")
        self.rng = random.Random(seed)
        self.home_club = home_club
        self.away_club = away_club
        self.home_tactics = TacticsEngine(home_club)
        self.away_tactics = TacticsEngine(away_club)

        self.minute: int = 0
        self.ball_pos: Tuple[float, float] = (0.5, 0.5)
        self.home_states: List[PlayerFieldState] = self._init_states(home_club, is_home=True)
        self.away_states: List[PlayerFieldState] = self._init_states(away_club, is_home=False)

        self.report = MatchReport(
            home_club_id=home_club.id,
            away_club_id=away_club.id,
            possession={home_club.id: 50.0, away_club.id: 50.0},
            shots={home_club.id: 0, away_club.id: 0},
            shots_on_target={home_club.id: 0, away_club.id: 0},
            fouls={home_club.id: 0, away_club.id: 0},
            yellow_cards={home_club.id: 0, away_club.id: 0},
            red_cards={home_club.id: 0, away_club.id: 0},
            offsides={home_club.id: 0, away_club.id: 0},
            corners={home_club.id: 0, away_club.id: 0},
            free_kicks={home_club.id: 0, away_club.id: 0},
        )
        self.report.events.append(MatchEvent(0, "kick_off", home_club.id, f"{home_club.name} - {away_club.name} basladi!", (0.5, 0.5)))

    @staticmethod
    def _init_states(club: Club, is_home: bool) -> List[PlayerFieldState]:
        squad = club.squad[:11] if club.squad else []
        states: List[PlayerFieldState] = []
        for idx, p in enumerate(squad):
            row = idx // 4
            col = idx % 4
            base_x = 0.12 + row * 0.18 + (col * 0.02)
            x = base_x if is_home else (1.0 - base_x)
            y = 0.20 + col * 0.20
            states.append(PlayerFieldState(player=p, x=max(0.05, min(0.95, x)), y=max(0.08, min(0.92, y))))
        return states

    def _team_strength(self, club: Club, tactics: TacticsEngine, states: List[PlayerFieldState], attack_mode: bool) -> float:
        active = [s for s in states if s.on_pitch]
        if not active:
            return 50.0
        mods = tactics.get_tactical_modifiers()
        total = 0.0
        for st in active:
            p = st.player
            attr = p.attributes
            cond_mult = 0.65 + (st.stamina / 100.0) * 0.35
            morale_mult = 0.88 + (p.morale / 100.0) * 0.20
            form_mult = 0.90 + (p.form / 100.0) * 0.16
            skill = (p.ovr * 0.45) + (attr.technical * 0.20) + (attr.physical * 0.18) + (attr.mental * 0.17)
            total += skill * cond_mult * morale_mult * form_mult
        avg = total / len(active)
        tactic_mult = mods["attack"] if attack_mode else mods["defense"]
        return avg * tactic_mult

    def _move_players_2d(self, ball_x: float, ball_y: float) -> None:
        for idx, st in enumerate(self.home_states):
            if not st.on_pitch:
                continue
            drain = self.home_tactics.get_tactical_modifiers()["stamina_drain"] * 0.22
            st.stamina = max(25.0, st.stamina - drain)
            target_x = max(0.06, min(0.94, 0.5 * st.x + 0.5 * ball_x + ((idx % 3) - 1) * 0.04))
            target_y = max(0.08, min(0.92, 0.6 * st.y + 0.4 * ball_y))
            st.x = round(st.x + (target_x - st.x) * 0.35, 3)
            st.y = round(st.y + (target_y - st.y) * 0.35, 3)

        for idx, st in enumerate(self.away_states):
            if not st.on_pitch:
                continue
            drain = self.away_tactics.get_tactical_modifiers()["stamina_drain"] * 0.22
            st.stamina = max(25.0, st.stamina - drain)
            target_x = max(0.06, min(0.94, 0.5 * st.x + 0.5 * ball_x + ((idx % 3) - 1) * 0.04))
            target_y = max(0.08, min(0.92, 0.6 * st.y + 0.4 * ball_y))
            st.x = round(st.x + (target_x - st.x) * 0.35, 3)
            st.y = round(st.y + (target_y - st.y) * 0.35, 3)

    def substitute_in_match(self, club_id: str, out_player_id: str, in_player: Player) -> bool:
        states = self.home_states if club_id == self.home_club.id else self.away_states
        for st in states:
            if st.on_pitch and st.player.id == out_player_id:
                old_name = st.player.name
                st.player = in_player
                st.stamina = 96.0
                st.rating = 6.5
                self.report.events.append(
                    MatchEvent(self.minute, "sub", club_id, f"{self.minute}' Degisiklik: {in_player.name} <- {old_name}", self.ball_pos, in_player.name)
                )
                return True
        return False

    def step_minute(self) -> List[MatchEvent]:
        if self.minute >= 90:
            return []
        self.minute += 1
        step_events: List[MatchEvent] = []

        h_att = self._team_strength(self.home_club, self.home_tactics, self.home_states, True)
        h_def = self._team_strength(self.home_club, self.home_tactics, self.home_states, False)
        a_att = self._team_strength(self.away_club, self.away_tactics, self.away_states, True)
        a_def = self._team_strength(self.away_club, self.away_tactics, self.away_states, False)

        h_share = h_att / max(1.0, (h_att + a_att))
        home_has_ball = self.rng.random() < h_share

        att_club = self.home_club if home_has_ball else self.away_club
        def_club = self.away_club if home_has_ball else self.home_club
        att_states = self.home_states if home_has_ball else self.away_states
        def_states = self.away_states if home_has_ball else self.home_states
        att_power = h_att if home_has_ball else a_att
        def_power = a_def if home_has_ball else h_def

        bx = round(self.rng.uniform(0.55, 0.92) if home_has_ball else self.rng.uniform(0.08, 0.45), 3)
        by = round(self.rng.uniform(0.15, 0.85), 3)
        self.ball_pos = (bx, by)
        self._move_players_2d(bx, by)

        active_att = [s for s in att_states if s.on_pitch]
        actor = self.rng.choice(active_att).player if active_att else None
        actor_name = actor.name if actor else att_club.name

        roll = self.rng.random()
        if roll < 0.28:
            ev = MatchEvent(self.minute, "pass", att_club.id, f"{self.minute}' {actor_name} isabetli pas verdi.", self.ball_pos, actor_name)
            step_events.append(ev)
        elif roll < 0.44:
            self.report.shots[att_club.id] += 1
            ratio = att_power / max(1.0, (att_power + def_power))
            on_target = self.rng.random() < (0.35 + ratio * 0.30)
            if on_target:
                self.report.shots_on_target[att_club.id] += 1
            goal_prob = max(0.04, min(0.38, (ratio - 0.32) * 0.65))
            if on_target and self.rng.random() < goal_prob:
                if home_has_ball:
                    self.report.home_goals += 1
                else:
                    self.report.away_goals += 1
                if actor:
                    actor.form = min(99, actor.form + 2)
                ev = MatchEvent(self.minute, "goal", att_club.id, f"{self.minute}' GOL! {actor_name} ({att_club.name}) fileleri havalandirdi!", self.ball_pos, actor_name)
            else:
                ev = MatchEvent(self.minute, "shot", att_club.id, f"{self.minute}' {actor_name} sutunu cekti ({'isabetli' if on_target else 'disari'}).", self.ball_pos, actor_name)
            step_events.append(ev)
        elif roll < 0.53:
            self.report.fouls[def_club.id] += 1
            ev = MatchEvent(self.minute, "foul", def_club.id, f"{self.minute}' {def_club.name} savunmasinda faul.", self.ball_pos, actor_name)
            step_events.append(ev)
            if self.rng.random() < 0.25:
                self.report.yellow_cards[def_club.id] += 1
                step_events.append(MatchEvent(self.minute, "yellow_card", def_club.id, f"{self.minute}' Sari kart ({def_club.name}).", self.ball_pos, actor_name))
                if self.rng.random() < 0.08:
                    self.report.red_cards[def_club.id] += 1
                    step_events.append(MatchEvent(self.minute, "red_card", def_club.id, f"{self.minute}' Kirmizi kart! {def_club.name} 10 kisi.", self.ball_pos, actor_name))
        elif roll < 0.59:
            self.report.offsides[att_club.id] += 1
            step_events.append(MatchEvent(self.minute, "offside", att_club.id, f"{self.minute}' Ofsayt ({actor_name}).", self.ball_pos, actor_name))
        elif roll < 0.65:
            self.report.corners[att_club.id] += 1
            step_events.append(MatchEvent(self.minute, "corner", att_club.id, f"{self.minute}' Korner kazandi: {att_club.name}.", self.ball_pos, actor_name))
        elif roll < 0.70:
            self.report.free_kicks[att_club.id] += 1
            step_events.append(MatchEvent(self.minute, "free_kick", att_club.id, f"{self.minute}' Serbest vurus ({att_club.name}).", self.ball_pos, actor_name))

        prev_h = self.report.possession[self.home_club.id]
        new_h = round((prev_h * (self.minute - 1) + (100.0 if home_has_ball else 0.0)) / self.minute, 1)
        self.report.possession[self.home_club.id] = new_h
        self.report.possession[self.away_club.id] = round(100.0 - new_h, 1)

        self.report.events.extend(step_events)
        if self.minute == 90:
            self._finalize_report()
        return step_events

    def _finalize_report(self) -> None:
        ft = MatchEvent(90, "full_time", self.home_club.id, f"MS: {self.home_club.name} {self.report.home_goals} - {self.report.away_goals} {self.away_club.name}", (0.5, 0.5))
        self.report.events.append(ft)
        h_poss = self.report.possession[self.home_club.id]
        self.report.analysis = [
            f"Topa sahip olma: {self.home_club.name} %{h_poss} - %{self.report.possession[self.away_club.id]} {self.away_club.name}",
            f"Toplam sut: {self.home_club.name} {self.report.shots[self.home_club.id]} - {self.report.shots[self.away_club.id]} {self.away_club.name}",
            f"Taktik etki: {self.home_club.name} ({self.home_tactics.settings['formation']}) vs {self.away_club.name} ({self.away_tactics.settings['formation']})",
        ]

    def simulate_full_match(self) -> MatchReport:
        while self.minute < 90:
            self.step_minute()
        return self.report
