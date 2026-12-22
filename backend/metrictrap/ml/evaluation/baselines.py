"""Fixed scheduling rule baseline descriptors."""
from ...simulation.agent import Policy


def baseline_policies() -> list[Policy]:
    return [Policy("priority", "Urgent first"), Policy("fifo", "Oldest first")]
