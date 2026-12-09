from dataclasses import dataclass, field
from typing import Dict, List

@dataclass
class PlayerAttributes:
    technical: int = 70
    physical: int = 70
    mental: int = 70

@dataclass
class Player:
    id: str
    name: str
    age: int
    nationality: str
    position: str
    ovr: int
    potential: int
    attributes: PlayerAttributes = field(default_factory=PlayerAttributes)
    form: int = 70
    morale: int = 75
    injury_history: List[str] = field(default_factory=list)
    market_value: int = 1_000_000
    wage: int = 15_000
    contract_years: int = 3

@dataclass
class Club:
    id: str
    name: str
    reputation: int = 70
    board_confidence: int = 75
    fan_satisfaction: int = 75
    balance: int = 10_000_000
    transfer_budget: int = 5_000_000
    wage_budget: int = 250_000
    stadium_level: int = 2
    facility_level: int = 2
    tactic: Dict[str, str] = field(default_factory=dict)
    squad: List[Player] = field(default_factory=list)
