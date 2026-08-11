"""Hand-authored narrative fixtures.

These are written BEFORE the random generator, deliberately. They are three
things at once:

  1. the demo script — every claim in the README and the screen recording
     traces back to one of these,
  2. the test oracle — integration tests assert exact numbers against them,
     which is the difference between "the query runs" and "the query is
     correct",
  3. the UI state coverage — each one forces a specific state (zero results,
     estate-wide, no fix available) to be designed rather than assumed.

Generated data fills in around them; it never overwrites them.

── On advisory identifiers ──────────────────────────────────────────────
Two advisories here use REAL identifiers because they describe real
vulnerabilities in real packages (CVE-2021-23337 in lodash, GHSA-hrpp-h998
in qs). Every other advisory in this dataset is fictional, and uses a
correctly-formatted but invented GHSA identifier. Attaching a real CVE id to
a fictional package would be actively misleading, so it is never done.
The estate — Northwind Logistics and its 42 services — is entirely fictional.
"""

from __future__ import annotations

from typing import Final, TypedDict


class AdvisoryFixture(TypedDict):
    id: str
    summary: str
    severity: str
    cvssScore: float
    cwe: str
    exploitKnown: bool
    publishedAt: str
    package: str
    ecosystem: str
    introducedIn: str
    fixedIn: str | None
    referenceUrl: str
    note: str


# ─────────────────────────────────────────────────────────────────────────
#  Advisory fixtures
# ─────────────────────────────────────────────────────────────────────────

ADVISORY_FIXTURES: Final[list[AdvisoryFixture]] = [
    {
        # ★ THE HEADLINE DEMO. Real CVE, real package.
        # Target: 4 exposed services, depths spanning 1 to 5.
        "id": "CVE-2021-23337",
        "summary": "Command injection in lodash template",
        "severity": "critical",
        "cvssScore": 7.2,
        "cwe": "CWE-77",
        "exploitKnown": True,
        "publishedAt": "2021-02-15T00:00:00Z",
        "package": "lodash",
        "ecosystem": "npm",
        "introducedIn": "4.0.0",
        "fixedIn": "4.17.21",
        "referenceUrl": "https://nvd.nist.gov/vuln/detail/CVE-2021-23337",
        "note": "Headline demo: multiple services, a range of depths, a one-release fix.",
    },
    {
        # Proves DEEP traversal works — exactly one service, five hops away.
        "id": "GHSA-hrpp-h998-j3pp",
        "summary": "Prototype pollution protection bypass in qs",
        "severity": "high",
        "cvssScore": 7.5,
        "cwe": "CWE-1321",
        "exploitKnown": False,
        "publishedAt": "2022-11-26T00:00:00Z",
        "package": "qs",
        "ecosystem": "npm",
        "introducedIn": "6.7.0",
        "fixedIn": "6.11.0",
        "referenceUrl": "https://github.com/advisories/GHSA-hrpp-h998-j3pp",
        "note": "Deep-traversal proof: a single service reachable only at depth 5.",
    },
    {
        # ★ ZERO EXPOSURE. Forces the negative-result state to be designed.
        # ink-parse is a fictional package that NO service depends on.
        "id": "GHSA-ink7-p4rs-2qxv",
        "summary": "Unbounded allocation in ink-parse document reader",
        "severity": "moderate",
        "cvssScore": 5.3,
        "cwe": "CWE-770",
        "exploitKnown": False,
        "publishedAt": "2026-08-03T00:00:00Z",
        "package": "ink-parse",
        "ecosystem": "npm",
        "introducedIn": "2.0.0",
        "fixedIn": "2.1.5",
        "referenceUrl": "",
        "note": (
            "Zero RUNTIME exposure; reachable only as a dev dependency of docs-site. "
            "Carries two demos at once: the negative-result state, and the moment the "
            "runtime/dev toggle changes the answer from 'safe' to 'one dev-only hit'."
        ),
    },
    {
        # ★ ESTATE-WIDE. Forces the "over half the estate" layout.
        # cobalt-crypt is a fictional layer-1 package used almost everywhere.
        "id": "GHSA-cb4t-9r7m-xk2d",
        "summary": "Use of a broken cryptographic algorithm in cobalt-crypt",
        "severity": "critical",
        "cvssScore": 9.1,
        "cwe": "CWE-327",
        "exploitKnown": True,
        "publishedAt": "2026-07-31T00:00:00Z",
        "package": "cobalt-crypt",
        "ecosystem": "npm",
        "introducedIn": "1.0.0",
        "fixedIn": "1.5.0",
        "referenceUrl": "",
        "note": "22+ exposed services. The UI must change shape when the answer changes character.",
    },
    {
        # ★ NO FIX AVAILABLE. Forces the mitigation-only remediation state.
        "id": "GHSA-vrn9-8ct2-hw5p",
        "summary": "Path traversal in varnish-log archive extraction",
        "severity": "high",
        "cvssScore": 7.8,
        "cwe": "CWE-22",
        "exploitKnown": False,
        "publishedAt": "2026-06-18T00:00:00Z",
        "package": "varnish-log",
        "ecosystem": "npm",
        "introducedIn": "0.9.0",
        "fixedIn": None,  # ← no fixed release exists
        "referenceUrl": "",
        "note": "Unfixed. The remediation panel must never be empty — options, not a shrug.",
    },
]


# ─────────────────────────────────────────────────────────────────────────
#  Structural fixtures — packages whose SHAPE in the graph is fixed, so a
#  lens query has a guaranteed, hand-verified answer to find.
# ─────────────────────────────────────────────────────────────────────────

class PackageFixture(TypedDict):
    name: str
    ecosystem: str
    layer: int
    description: str
    license: str
    weeklyDownloads: int
    note: str


PACKAGE_FIXTURES: Final[list[PackageFixture]] = [
    {
        # ★ BUS FACTOR HERO. Single maintainer, no 2FA, brand-new account,
        # sitting at depth 4 inside critical services. This is the shape of
        # every real supply-chain takeover.
        "name": "steno-fmt",
        "ecosystem": "npm",
        "layer": 0,
        "description": "Deterministic formatter with no runtime dependencies.",
        "license": "MIT",
        "weeklyDownloads": 2_140_000,
        "note": "Bus factor 1, 2FA off, account 4 months old, reaches 3 critical services.",
    },
    {
        # ★ LICENCE CONTAMINATION HERO. AGPL at depth 3, entering through a
        # permissive direct dependency. The "entered here" marker is the
        # whole point of Q4.
        "name": "gutter-cli",
        "ecosystem": "npm",
        "layer": 1,
        "description": "Command-line companion for report generation.",
        "license": "AGPL-3.0-only",
        "weeklyDownloads": 88_000,
        "note": "Strong copyleft at depth 3 under a permissive direct dep.",
    },
    {
        # ★ CHOKE POINT HERO. Appears in most closures, so it tops the
        # remediation-priority ranking.
        "name": "tessellate",
        "ecosystem": "npm",
        "layer": 0,
        "description": "Layout primitives shared across rendering libraries.",
        "license": "MIT",
        "weeklyDownloads": 14_600_000,
        "note": "In ~31 of 42 closures. Fixing it removes the most exposure per unit of work.",
    },
    {
        "name": "cobalt-crypt",
        "ecosystem": "npm",
        "layer": 1,
        "description": "Cryptographic helpers for token signing and verification.",
        "license": "Apache-2.0",
        "weeklyDownloads": 5_300_000,
        "note": "Carrier of the estate-wide advisory.",
    },
    {
        "name": "varnish-log",
        "ecosystem": "npm",
        "layer": 1,
        "description": "Structured log shipping with archive rotation.",
        "license": "MIT",
        "weeklyDownloads": 41_000,
        "note": "Abandoned: no release since 0.9.0, maintainer inactive.",
    },
    {
        "name": "ink-parse",
        "ecosystem": "npm",
        "layer": 2,
        "description": "Rich-text document parser.",
        "license": "MIT",
        "weeklyDownloads": 210_000,
        "note": "Deliberately depended on by NOTHING, so its advisory exposes nobody.",
    },
    {
        "name": "report-kit",
        "ecosystem": "npm",
        "layer": 3,
        "description": "Report composition toolkit.",
        "license": "MIT",
        "weeklyDownloads": 62_000,
        "note": "The permissive gateway through which AGPL enters. `enteredVia` points here.",
    },
    {
        "name": "chart-render",
        "ecosystem": "npm",
        "layer": 2,
        "description": "Server-side chart rasteriser.",
        "license": "MIT",
        "weeklyDownloads": 74_000,
        "note": "Middle hop on the licence contamination path.",
    },
]


class MaintainerFixture(TypedDict):
    handle: str
    displayName: str
    twoFactorEnabled: bool
    accountCreatedAt: str
    packages: list[str]
    note: str


MAINTAINER_FIXTURES: Final[list[MaintainerFixture]] = [
    {
        "handle": "stenographer",
        "displayName": "stenographer",
        "twoFactorEnabled": False,
        "accountCreatedAt": "2026-04-02",  # ~4 months before "today"
        "packages": ["steno-fmt"],
        "note": "Sole maintainer, no 2FA, new account. The bus-factor lens turns on this row.",
    },
    {
        "handle": "gutterworks",
        "displayName": "gutterworks",
        "twoFactorEnabled": False,
        "accountCreatedAt": "2021-09-14",
        "packages": ["gutter-cli"],
        "note": "Sole maintainer of the AGPL package.",
    },
    {
        "handle": "varnish-abandoned",
        "displayName": "varnish (inactive)",
        "twoFactorEnabled": False,
        "accountCreatedAt": "2019-03-11",
        "packages": ["varnish-log"],
        "note": "Inactive account — supports the 'no fix will come' narrative.",
    },
]


# ─────────────────────────────────────────────────────────────────────────
#  The service that must come out CLEAN, so the celebratory empty state
#  gets designed rather than assumed.
# ─────────────────────────────────────────────────────────────────────────

CLEAN_SERVICE_SLUG: Final = "docs-site"

# Services exposed to the headline advisory, at these exact depths.
#
# ── Why seven and not four ───────────────────────────────────────────────
# The hand-wired chains SHARE intermediate packages, and sharing creates
# reachability nobody declared. `identity-svc` reaches lodash because its
# bus-factor chain runs through `fastify`, which `order-router`'s chain had
# already connected to `body-parser -> lodash`. Three services arrive this
# way: audit-log, identity-svc and report-builder.
#
# This was measured, not guessed (see scripts/measure_fixtures.py), and it
# is left in place deliberately: emergent transitive reach through shared
# packages is exactly the phenomenon this product exists to surface. A
# dataset where every path was explicitly declared would be a dataset that
# could not demonstrate the problem.
#
# The numbers are stable across runs — the fixture packages are excluded
# from random edge selection, so every path to lodash comes from a chain.
HEADLINE_ADVISORY_ID: Final = "CVE-2021-23337"
HEADLINE_EXPECTED_SERVICES: Final[dict[str, int]] = {
    "checkout-web": 1,      # direct dependency
    "billing-api": 3,       # -> express -> body-parser -> lodash
    "audit-log": 4,         # emergent, via dispatch-core -> fastify -> body-parser
    "notify-worker": 4,     # -> mailer-kit -> template-engine -> nodemailer
    "report-builder": 4,    # emergent, via report-kit -> chart-render -> nodemailer
    "identity-svc": 5,      # emergent, via routing-suite -> dispatch-core -> fastify
    "order-router": 5,      # -> routing-suite -> dispatch-core -> fastify -> body-parser
}

# Deep traversal is proven by the headline advisory's 5-hop reach above.
# This advisory adds a second, independent multi-hop case.
DEEP_ADVISORY_ID: Final = "GHSA-hrpp-h998-j3pp"
DEEP_EXPECTED_SERVICES: Final[dict[str, int]] = {
    "billing-api": 4,
    "checkout-web": 4,
    "report-builder": 4,
}

ZERO_EXPOSURE_ADVISORY_ID: Final = "GHSA-ink7-p4rs-2qxv"
ESTATE_WIDE_ADVISORY_ID: Final = "GHSA-cb4t-9r7m-xk2d"
UNFIXED_ADVISORY_ID: Final = "GHSA-vrn9-8ct2-hw5p"

# The exact chain the README and the recording walk through, hop by hop.
HEADLINE_CHAIN: Final[list[str]] = [
    "npm:express@4.17.1",
    "npm:body-parser@1.19.0",
    "npm:lodash@4.17.20",
]

# The licence contamination path, likewise fixed.
LICENSE_PATH_SERVICE: Final = "billing-api"
LICENSE_PATH: Final[list[str]] = [
    "npm:report-kit@2.0.1",
    "npm:chart-render@1.2.0",
    "npm:gutter-cli@3.0.1",
]
