from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum


class Unit(str, Enum):
    HOURS = "h"
    MINUTES = "min"
    TIMES = "vez"


class Frequency(str, Enum):
    DAILY = "diário"
    WEEKLY = "semanal"


@dataclass
class Goal:
    name: str
    target_value: float
    unit: Unit
    year: int
    month: int
    description: str = ""
    frequency: Frequency = Frequency.DAILY
    active: bool = True
    id: int | None = None
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def target_label(self) -> str:
        value = int(self.target_value) if self.target_value == int(self.target_value) else self.target_value
        return f"{value}{self.unit.value}"

    @property
    def period_label(self) -> str:
        months = {
            1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
            5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
            9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
        }
        return f"{months[self.month]}/{self.year}"


@dataclass
class CheckIn:
    goal_id: int
    date: date
    done: bool = True
    notes: str = ""
    id: int | None = None
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class GoalProgress:
    goal: Goal
    total_days: int
    completed_days: int
    check_ins: list[CheckIn] = field(default_factory=list)

    @property
    def completion_rate(self) -> float:
        if self.total_days == 0:
            return 0.0
        return (self.completed_days / self.total_days) * 100

    @property
    def streak(self) -> int:
        """Sequência atual de dias consecutivos."""
        if not self.check_ins:
            return 0
        sorted_checkins = sorted(
            [c for c in self.check_ins if c.done],
            key=lambda c: c.date,
            reverse=True,
        )
        if not sorted_checkins:
            return 0
        streak = 0
        expected = date.today()
        for checkin in sorted_checkins:
            if checkin.date == expected:
                streak += 1
                expected = date.fromordinal(expected.toordinal() - 1)
            else:
                break
        return streak
