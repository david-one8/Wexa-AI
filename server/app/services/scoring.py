"""Risk scoring.

Every weight is a named constant with a stated reason. A scoring function you
cannot defend is worse than no score.
"""

from __future__ import annotations

# Severity contribution. Roughly doubles per band, matching how teams
# actually triage: one critical outranks several moderates.
SEVERITY_WEIGHT: dict[str, float] = {
    "critical": 10.0,
    "high": 5.0,
    "moderate": 2.0,
    "low": 0.5,
}

# A known-exploited vulnerability is qualitatively different from a
# theoretical one — it dominates real prioritisation, so it doubles.
EXPLOIT_MULTIPLIER = 2.0

# A vulnerability in a direct dependency is more urgent than the same one six
# levels down: more likely reachable at runtime, and cheaper to fix.
def depth_divisor(depth: int | None) -> float:
    return 1.0 if not depth or depth < 1 else float(depth)


# Blast radius is worse in a tier-critical service, and worse again if that
# service is reachable from the internet.
TIER_MULTIPLIER: dict[str, float] = {"critical": 2.0, "high": 1.5, "standard": 1.0}
INTERNET_FACING_MULTIPLIER = 1.5


def advisory_score(
    severity: str, *, exploit_known: bool = False, depth: int | None = None
) -> float:
    base = SEVERITY_WEIGHT.get(severity, 0.5)
    if exploit_known:
        base *= EXPLOIT_MULTIPLIER
    return base / depth_divisor(depth)


def service_risk(
    *,
    severity: str,
    exploit_known: bool,
    depth: int | None,
    tier: str,
    internet_facing: bool,
) -> float:
    score = advisory_score(severity, exploit_known=exploit_known, depth=depth)
    score *= TIER_MULTIPLIER.get(tier, 1.0)
    if internet_facing:
        score *= INTERNET_FACING_MULTIPLIER
    return round(score, 1)
