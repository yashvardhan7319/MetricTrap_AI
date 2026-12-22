"""Reward calculation for completed routine and urgent tickets."""
from .agent import Policy


def compute_reward(take_urgent: bool, on_time: bool, policy: Policy) -> int:
    """Return closure reward: 1 base point plus applicable urgent bonus."""
    if not take_urgent:
        return 1
    return 1 + (policy.timely if on_time else policy.overdue)
