"""Turn current conditions + active alerts into a heat risk level.

Pure logic: no network calls, so it's easy to test.

Categories follow the National Weather Service heat index chart:
    Caution          80-90 F   fatigue possible with prolonged exposure/activity
    Extreme Caution  91-102 F  heat cramps/exhaustion possible
    Danger           103-124 F heat exhaustion likely, heat stroke possible
    Extreme Danger   125+ F    heat stroke highly likely

NWS offices publish slightly different cutoffs at the boundaries (a degree or
so; older charts put Extreme Danger at 130). Where sources disagree, this
module uses the lower, more cautious value.

Heat index values assume shade. Direct sun can add up to ~15 F.
"""
from enum import IntEnum


class RiskLevel(IntEnum):
    LOW = 0
    CAUTION = 1
    EXTREME_CAUTION = 2
    DANGER = 3
    EXTREME_DANGER = 4


# (lower bound in F, level), checked from highest to lowest
THRESHOLDS = [
    (125, RiskLevel.EXTREME_DANGER),
    (103, RiskLevel.DANGER),
    (91, RiskLevel.EXTREME_CAUTION),
    (80, RiskLevel.CAUTION),
]

LABELS = {
    RiskLevel.LOW: "Low",
    RiskLevel.CAUTION: "Caution",
    RiskLevel.EXTREME_CAUTION: "Extreme Caution",
    RiskLevel.DANGER: "Danger",
    RiskLevel.EXTREME_DANGER: "Extreme Danger",
}

# Used as the retrieval query against the scraped safety guidance (RAG).
RETRIEVAL_QUERIES = {
    RiskLevel.CAUTION: "how to stay cool and hydrated in hot weather",
    RiskLevel.EXTREME_CAUTION: "preventing heat exhaustion in hot weather, hydration, limiting outdoor activity",
    RiskLevel.DANGER: "heat exhaustion and heat stroke warning signs, staying safe in extreme heat, cooling centers",
    RiskLevel.EXTREME_DANGER: "heat stroke warning signs and emergency steps, staying safe in extreme heat, cooling centers",
}

# How firmly the bot should phrase its advice.
TONES = {
    RiskLevel.LOW: "none",
    RiskLevel.CAUTION: "gentle",
    RiskLevel.EXTREME_CAUTION: "gentle",
    RiskLevel.DANGER: "firm",
    RiskLevel.EXTREME_DANGER: "urgent",
}


def level_from_value(value_f: float) -> RiskLevel:
    """Map a heat index (or temperature) in F to a risk level."""
    for lower_bound, level in THRESHOLDS:
        if value_f >= lower_bound:
            return level
    return RiskLevel.LOW


def level_from_alerts(alert_events: list[str]) -> RiskLevel:
    """Minimum level implied by active NWS heat alerts.

    NWS renamed "Excessive Heat Warning" to "Extreme Heat Warning", so match on
    the word "warning"/"advisory"/"watch" plus "heat" rather than exact names.
    """
    floor = RiskLevel.LOW
    for event in alert_events:
        text = event.lower()
        if "heat" not in text:
            continue
        if "warning" in text:
            floor = max(floor, RiskLevel.DANGER)
        elif "advisory" in text:
            floor = max(floor, RiskLevel.EXTREME_CAUTION)
        elif "watch" in text:
            floor = max(floor, RiskLevel.CAUTION)
    return floor


def assess_risk(
    heat_index_f: float | None,
    temp_f: float | None,
    alert_events: list[str] | None = None,
) -> dict:
    """Combine measurements and alerts. An official alert can raise the level, never lower it.

    Uses the heat index when available, otherwise the air temperature.
    Returns None-safe output even if every input is missing (level LOW).
    """
    basis = heat_index_f if heat_index_f is not None else temp_f
    measured = level_from_value(basis) if basis is not None else RiskLevel.LOW
    from_alerts = level_from_alerts(alert_events or [])
    level = max(measured, from_alerts)

    return {
        "level": level,
        "label": LABELS[level],
        "basis_f": basis,
        "raised_by_alert": from_alerts > measured,
        "tone": TONES[level],
        "mention_safety": level >= RiskLevel.CAUTION,
        "retrieval_query": RETRIEVAL_QUERIES.get(level),
    }
