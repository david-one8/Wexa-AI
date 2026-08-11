"""Hit every endpoint and report status, timing and row counts."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000/api"

ENDPOINTS: list[tuple[str, str]] = [
    ("health", "/health"),
    ("meta stats", "/meta/stats"),
    ("search", "/search?q=lodash"),
    ("advisories list", "/advisories?pageSize=5"),
    ("advisories critical", "/advisories?severity=critical&pageSize=5"),
    ("advisory detail", "/advisories/CVE-2021-23337"),
    ("BLAST RADIUS", "/advisories/CVE-2021-23337/blast-radius?scopes=runtime"),
    ("blast radius +dev", "/advisories/CVE-2021-23337/blast-radius?scopes=runtime,dev"),
    ("blast zero-exposure", "/advisories/GHSA-ink7-p4rs-2qxv/blast-radius?scopes=runtime"),
    ("blast estate-wide", "/advisories/GHSA-cb4t-9r7m-xk2d/blast-radius?scopes=runtime"),
    ("upgrade plan", "/advisories/CVE-2021-23337/upgrade/npm:lodash@4.17.20"),
    ("upgrade no-fix", "/advisories/GHSA-vrn9-8ct2-hw5p/upgrade/npm:varnish-log@0.9.0"),
    ("services list", "/services"),
    ("service profile", "/services/billing-api"),
    ("service deps", "/services/billing-api/dependencies"),
    ("service advisories", "/services/billing-api/advisories"),
    ("clean service", "/services/docs-site/advisories"),
    ("packages list", "/packages?pageSize=5"),
    ("package detail", "/packages/npm:lodash"),
    ("package dependents", "/packages/npm:lodash/dependents"),
    ("package co-occurring", "/packages/npm:lodash/co-occurring"),
    ("risk bus factor", "/risk/maintainers"),
    ("risk licenses", "/risk/licenses"),
    ("risk choke points", "/risk/choke-points"),
    ("path finder", "/graph/path?from=svc_billing_api&to=npm:qs&maxDepth=8"),
    ("cypher source", "/meta/query/blast_radius_by_advisory"),
    ("404 advisory", "/advisories/CVE-9999-0000"),
    ("422 bad depth", "/graph/path?from=a&to=b&maxDepth=99"),
]

failures = 0
print()
print(f"  {'endpoint':<24} {'status':>6} {'ms':>7} {'rows':>5}  note")
print(f"  {'-' * 24} {'-' * 6} {'-' * 7} {'-' * 5}  {'-' * 30}")

for label, path in ENDPOINTS:
    url = BASE + path
    try:
        response = urllib.request.urlopen(url, timeout=60)  # noqa: S310
        status, raw = response.status, response.read().decode()
    except urllib.error.HTTPError as exc:
        status, raw = exc.code, exc.read().decode()
    except Exception as exc:  # noqa: BLE001
        print(f"  {label:<24} {'ERR':>6} {'':>7} {'':>5}  {type(exc).__name__}")
        failures += 1
        continue

    note, ms, rows = "", "", ""
    try:
        body = json.loads(raw)
        if "meta" in body:
            ms = f"{body['meta']['elapsedMs']:.0f}"
            rows = str(body["meta"]["rowCount"])
        if "error" in body:
            note = body["error"]["code"]
        data = body.get("data")
        if isinstance(data, dict):
            if "summary" in data and "servicesExposed" in data.get("summary", {}):
                s = data["summary"]
                note = f"{s['servicesExposed']}/{s['servicesTotal']} exposed"
            elif "plan" in data:
                note = data["plan"]["action"]
            elif "items" in data:
                note = f"{len(data['items'])} items"
            elif "paths" in data:
                note = f"{len(data['paths'])} paths"
    except json.JSONDecodeError:
        note = "non-JSON"

    expected_fail = label.startswith(("404", "422"))
    ok = (200 <= status < 300) or expected_fail
    if not ok:
        failures += 1
    print(f"  {label:<24} {status:>6} {ms:>7} {rows:>5}  {note}")

print()
print(f"  {'all endpoints OK' if failures == 0 else f'{failures} FAILED'}\n")
sys.exit(1 if failures else 0)
