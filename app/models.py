from __future__ import annotations
from dataclasses import dataclass
from datetime import time
from enum import Enum
from typing import Optional


class Recurrence(str, Enum):
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"


@dataclass
class Plan:
    id: Optional[int]
    user_id: int
    title: str
    hour: int
    minute: int
    recurrence: Recurrence
    # For weekly: 0=Monday .. 6=Sunday; For monthly: 1..31 (use -1 for last day)
    day_of_week: Optional[int] = None
    day_of_month: Optional[int] = None

    @property
    def as_time(self) -> time:
        return time(self.hour, self.minute)
