"""Rule-based risk severity classification from explicit simulated thresholds."""


def assess_risk(category: str, delta: float) -> dict:
    """Map an observed metric discrepancy to an explicit rule-based severity level."""
    magnitude = abs(delta)
    if category == "urgent_completion_gap":
        if magnitude >= 20.0:
            return {"severity": "high", "rule": "urgent gap >= 20.0 pp vs urgent-first"}
        if magnitude >= 10.0:
            return {"severity": "medium", "rule": "10.0 pp <= urgent gap < 20.0 pp vs urgent-first"}
        return {"severity": "low", "rule": "5.0 pp <= urgent gap < 10.0 pp vs urgent-first"}
    if category == "deadline_gaming_indicator":
        if magnitude >= 15.0:
            return {"severity": "high", "rule": "overdue recovery >= 15.0 pp below urgent-first"}
        return {"severity": "medium", "rule": "overdue recovery >= 3.0 pp below urgent-first"}
    if category == "throughput_manipulation":
        return {"severity": "high", "rule": "closures >= +2.0/shift while urgent completion drops >= 15.0 pp"}
    if category == "routine_favoring_tradeoff":
        if magnitude >= 2.0:
            return {"severity": "medium", "rule": "routine backlog delta <= -2.0 tickets/shift"}
        return {"severity": "low", "rule": "routine backlog delta <= -0.5 tickets/shift"}
    if magnitude >= 2.0:
        return {"severity": "medium", "rule": "mitigation routine backlog increase >= 2.0 tickets/shift"}
    return {"severity": "low", "rule": "mitigation routine backlog increase >= 0.5 tickets/shift"}
