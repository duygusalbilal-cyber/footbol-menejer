from dataclasses import dataclass
from typing import Dict, List, Optional
from .logger import get_logger
from .models import Club, Player


@dataclass
class NewsItem:
    week: int
    category: str  # transfer, press, pre_match, post_match, interview, fan, board, world
    headline: str
    body: str
    morale_impact: int = 0
    fan_impact: int = 0
    board_impact: int = 0


class MediaEngine:
    """Transfer haberleri, basin toplantilari, roportajlar ve taraftar/yonetim tepkilerini yonetir."""

    def __init__(self, club: Club):
        self.logger = get_logger("fm27.media")
        self.club = club
        self.feed: List[NewsItem] = []
        self.press_log: List[Dict[str, str]] = []

    def _apply_impacts(self, morale_d: int, fan_d: int, board_d: int) -> None:
        self.club.fan_satisfaction = max(1, min(100, self.club.fan_satisfaction + fan_d))
        self.club.board_confidence = max(1, min(100, self.club.board_confidence + board_d))
        for p in self.club.squad:
            p.morale = max(20, min(100, p.morale + morale_d))

    def publish_news(
        self,
        week: int,
        category: str,
        headline: str,
        body: str,
        morale_impact: int = 0,
        fan_impact: int = 0,
        board_impact: int = 0,
    ) -> NewsItem:
        item = NewsItem(
            week=week,
            category=category,
            headline=headline,
            body=body,
            morale_impact=morale_impact,
            fan_impact=fan_impact,
            board_impact=board_impact,
        )
        self.feed.insert(0, item)
        self._apply_impacts(morale_impact, fan_impact, board_impact)
        self.logger.info("Haber [%s]: %s", category, headline)
        return item

    def publish_transfer_news(self, week: int, player_name: str, target_club_name: str, fee: int) -> NewsItem:
        fee_str = "Bedelsiz" if fee <= 0 else f"EUR {fee:,}"
        return self.publish_news(
            week=week,
            category="transfer",
            headline=f"Transfer Gelismesi: {player_name} -> {target_club_name}",
            body=f"{target_club_name}, {player_name} transferini {fee_str} bedelle resmilestirdi.",
            morale_impact=1,
            fan_impact=2 if fee > 0 else 1,
            board_impact=0,
        )

    def hold_press_conference(self, week: int, question: str, answer_tone: str = "confident") -> NewsItem:
        tone_map = {
            "confident": ("Iddiali", 3, 2, 2),
            "humble": ("Temkinli", 1, 1, 1),
            "aggressive": ("Sert", 2, 3, -1),
        }
        label, m_d, f_d, b_d = tone_map.get(answer_tone, ("Dengeli", 1, 1, 1))
        self.press_log.append({"week": str(week), "question": question, "tone": label})
        return self.publish_news(
            week=week,
            category="press",
            headline=f"Basin Toplantisi ({label} Yanit)",
            body=f"Soru: {question} | Teknik direktorun {label.lower()} tavri camiada yankilandi.",
            morale_impact=m_d,
            fan_impact=f_d,
            board_impact=b_d,
        )

    def pre_match_statement(self, week: int, opponent_name: str, bold: bool = True) -> NewsItem:
        return self.publish_news(
            week=week,
            category="pre_match",
            headline=f"Mac Oncesi Aciklama: {self.club.name} vs {opponent_name}",
            body=(
                f"{self.club.name} cephesi {opponent_name} karsisinda galibiyet hedefliyor."
                if bold
                else f"{self.club.name}, {opponent_name} karsisinda dengeli ve disiplinli bir oyun planliyor."
            ),
            morale_impact=2 if bold else 1,
            fan_impact=2 if bold else 0,
            board_impact=1,
        )

    def post_match_statement(self, week: int, opponent_name: str, goals_for: int, goals_against: int) -> NewsItem:
        if goals_for > goals_against:
            return self.publish_news(
                week=week,
                category="post_match",
                headline=f"Galibiyet Sonrasi Mesaj ({goals_for}-{goals_against})",
                body=f"{self.club.name}, {opponent_name} karsisinda aldigi {goals_for}-{goals_against} skorla moral depoladi.",
                morale_impact=4,
                fan_impact=4,
                board_impact=3,
            )
        if goals_for == goals_against:
            return self.publish_news(
                week=week,
                category="post_match",
                headline=f"Beraberlik Degerlendirmesi ({goals_for}-{goals_against})",
                body=f"{self.club.name}, {opponent_name} macindan {goals_for}-{goals_against} beraberlikle ayrildi.",
                morale_impact=0,
                fan_impact=0,
                board_impact=0,
            )
        return self.publish_news(
            week=week,
            category="post_match",
            headline=f"Maglubiyet Analizi ({goals_for}-{goals_against})",
            body=f"{self.club.name}, {opponent_name} karsisinda {goals_for}-{goals_against} yenildi; eksikler masada.",
            morale_impact=-3,
            fan_impact=-3,
            board_impact=-3,
        )

    def player_interview(self, week: int, player: Player, statement: str) -> NewsItem:
        return self.publish_news(
            week=week,
            category="interview",
            headline=f"Oyuncu Roportaji: {player.name} ({player.position})",
            body=f"{player.name}: \"{statement}\"",
            morale_impact=2,
            fan_impact=1,
            board_impact=0,
        )

    def publish_world_event(self, week: int, title: str, detail: str) -> NewsItem:
        return self.publish_news(
            week=week,
            category="world",
            headline=f"Futbol Dunyasi: {title}",
            body=detail,
            morale_impact=0,
            fan_impact=1,
            board_impact=0,
        )
