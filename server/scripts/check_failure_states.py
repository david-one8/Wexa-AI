"""Verify the failure paths are graceful.

The brief requires graceful handling when the database is unreachable, so it
gets tested before the happy path is built on top of it. Run two API
instances -- one pointed at the real instance, one at a dead host -- and
compare what the client actually receives.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402

# The tokens we scan responses for are read from configuration at runtime,
# never hardcoded. Pasting even a prefix of a live credential into a tracked
# file to use as a test fixture is how secrets end up in git history.
_settings = get_settings()
_SECRETS = [
    _settings.cognodb_password.get_secret_value(),
    _settings.cognodb_uri.partition("://")[2].partition(".")[0],  # instance id
]
_TRACEBACK_MARKERS = ["Traceback (most recent call last)", 'File "']

CASES = [
    (8000, "live instance"),
    (8001, "unreachable host"),
    (8002, "wrong password"),
]


def probe(port: int, label: str) -> None:
    url = f"http://127.0.0.1:{port}/api/health"
    try:
        response = urllib.request.urlopen(url, timeout=90)  # noqa: S310
        status, body = response.status, response.read().decode()
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read().decode()
    except Exception as exc:  # noqa: BLE001
        print(f"--- {label:<20} not running ({type(exc).__name__})\n")
        return

    print(f"--- {label:<20} HTTP {status}")
    try:
        parsed = json.loads(body)
        print(json.dumps(parsed, indent=2))
        leaked: list[str] = []
        for secret in _SECRETS:
            if secret and secret in body:
                leaked.append(f"credential ({len(secret)} chars)")
        leaked += [m for m in _TRACEBACK_MARKERS if m in body]
        print(f"    leak check: {'LEAKED ' + str(leaked) if leaked else 'clean'}")
    except json.JSONDecodeError:
        print(body[:400])
    print()


if __name__ == "__main__":
    for port, label in CASES:
        probe(port, label)
    sys.exit(0)
