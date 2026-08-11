"""Upgrade planning.

Semver range satisfaction is evaluated here, in Python, not in Cypher.
Cypher traverses; string-grammar parsing belongs in the application.
"""

from __future__ import annotations

import re
from typing import Any

_VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)")


def parse(version: str) -> tuple[int, int, int] | None:
    match = _VERSION.match(version.strip())
    if not match:
        return None
    return (int(match[1]), int(match[2]), int(match[3]))


def satisfies(version: str, declared_range: str | None) -> bool:
    """Does `version` fall inside an npm-style range?

    Supports the forms that actually appear in lockfiles: caret, tilde,
    exact, and simple comparators. Anything unrecognised returns False so the
    UI errs toward "you must change the manifest" rather than promising a
    lockfile-only fix that will not work.
    """
    target = parse(version)
    if target is None or not declared_range:
        return False

    spec = declared_range.strip()

    if spec.startswith("^"):
        base = parse(spec[1:])
        if base is None:
            return False
        if base[0] > 0:
            return target >= base and target[0] == base[0]
        if base[1] > 0:
            return target >= base and target[:2] == base[:2]
        return target == base

    if spec.startswith("~"):
        base = parse(spec[1:])
        if base is None:
            return False
        return target >= base and target[:2] == base[:2]

    if spec.startswith(">="):
        base = parse(spec[2:])
        return base is not None and target >= base

    if spec.startswith(">"):
        base = parse(spec[1:])
        return base is not None and target > base

    if spec in ("*", "x", "latest"):
        return True

    base = parse(spec)
    return base is not None and target == base


def build_plan(row: dict[str, Any]) -> dict[str, Any]:
    """Turn the raw Q2 result into an actionable plan."""
    to_version = row.get("toVersion")
    package = row.get("packageName")
    pinned = [p for p in (row.get("pinnedBy") or []) if p.get("parentId") != "unknown"]

    if not to_version:
        return {
            "action": "no-fix-available",
            "target": None,
            "toVersion": None,
            "releasesAhead": None,
            "crossesMajor": False,
            "satisfiedByExistingRange": False,
            "blockers": [],
            "steps": [
                f"No fixed release of {package} exists.",
                "Options: replace the dependency, vendor and patch it, or "
                "accept the risk with a documented exception.",
            ],
        }

    blockers = [
        p for p in pinned if not satisfies(to_version, p.get("range"))
    ]
    satisfied = bool(pinned) and not blockers

    if satisfied:
        steps = [
            f"Refresh the lockfile entry for {package}.",
            f"npm update {package}",
            "No package.json change needed — the existing range already allows it.",
        ]
        action = "lockfile-refresh"
    else:
        action = "manifest-change"
        steps = []
        for blocker in blockers[:3]:
            steps.append(
                f"Bump {blocker.get('parentName') or blocker.get('parentId')} — "
                f"its range {blocker.get('range')} does not allow {to_version}."
            )
        if not steps:
            steps.append(f"Add an explicit dependency on {package}@{to_version}.")
        steps.append("Reinstall and run the test suite.")

    return {
        "action": action,
        "target": row.get("toId"),
        "toVersion": to_version,
        "releasesAhead": row.get("releasesAhead"),
        "crossesMajor": bool(row.get("crossesMajor")),
        "satisfiedByExistingRange": satisfied,
        "blockers": blockers,
        "steps": steps,
    }
