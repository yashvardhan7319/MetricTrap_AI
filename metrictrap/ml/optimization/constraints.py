"""Service-level constraint definitions for single and multi-objective incentive optimization."""
from dataclasses import dataclass

MIN_URGENT_RESOLVED_PCT = 90.0


@dataclass(frozen=True)
class ConstraintSet:
    min_urgent_resolved_pct: float = 90.0
    max_routine_backlog: float = 3.0
    min_timely_pct: float = 50.0

    def is_feasible(self, candidate: dict) -> bool:
        return (
            candidate["worst_urgent_resolved"] >= self.min_urgent_resolved_pct
            and candidate["max_routine_backlog"] <= self.max_routine_backlog
            and candidate["mean_timely_pct"] >= self.min_timely_pct
        )
