"""Explicitly wired dependency chains.

Random edges cannot guarantee "billing-api reaches lodash at exactly 3 hops".
The narrative fixtures in fixtures.py make that promise, the README repeats
it, and the integration tests assert it — so the chains that carry those
promises are wired by hand here, and the packages they touch are excluded
from random edge selection entirely.

── The DAG invariant ────────────────────────────────────────────────────
A dependency edge may only point to a STRICTLY LOWER layer. That single
rule is what makes the graph acyclic by construction, so an unbounded
variable-length pattern cannot loop. Every chain below is validated as
strictly descending at generation time; a violation raises rather than
producing a subtly broken graph. See docs/Schema.md §7.2.

Layer 0 = leaf utility, layer 5 = application-level. Services depend on
layers 1-5, so the deepest possible closure is 6 hops.
"""

from __future__ import annotations

from typing import Final

MAX_LAYER: Final = 5

# ─────────────────────────────────────────────────────────────────────────
#  Layer assignment for every hand-wired package.
#
#  Real packages sit at their true ecosystem depth: lodash genuinely has no
#  dependencies (layer 0), express genuinely sits near the top (layer 3).
# ─────────────────────────────────────────────────────────────────────────

FIXTURE_LAYERS: Final[dict[str, int]] = {
    # ── layer 0 — no dependencies at all ─────────────────────────────────
    "lodash": 0,
    "mime-db": 0,
    "side-channel": 0,
    "tessellate": 0,       # choke-point hero: in most closures
    "steno-fmt": 0,        # bus-factor hero: single unverified maintainer
    "bytes": 0,
    # ── layer 1 ──────────────────────────────────────────────────────────
    "qs": 1,
    "cookie": 1,
    "mime-types": 1,
    "cobalt-crypt": 1,     # estate-wide advisory carrier
    "varnish-log": 1,      # abandoned, no fix available
    "gutter-cli": 1,       # AGPL contamination source
    # ── layer 2 ──────────────────────────────────────────────────────────
    "body-parser": 2,
    "fastify-cookie": 2,
    "pino": 2,
    "nodemailer": 2,
    "ink-parse": 2,        # deliberately depended on by NOTHING
    # ── layer 3 ──────────────────────────────────────────────────────────
    "express": 3,
    "fastify": 3,
    "chart-render": 3,
    "template-engine": 3,
    # ── layer 4 ──────────────────────────────────────────────────────────
    "report-kit": 4,
    "pdf-core": 4,
    "dispatch-core": 4,
    "mailer-kit": 4,
    # ── layer 5 — application level ──────────────────────────────────────
    "invoice-suite": 5,
    "routing-suite": 5,
}

# Pinned versions for the chain hops. The README and the screen recording
# quote these strings exactly, so they are not allowed to drift.
FIXTURE_VERSIONS: Final[dict[str, str]] = {
    "lodash": "4.17.20",
    "qs": "6.7.0",
    "express": "4.17.1",
    "body-parser": "1.19.0",
    "cookie": "0.4.0",
    "mime-types": "2.1.35",
    "mime-db": "1.52.0",
    "side-channel": "1.0.4",
    "bytes": "3.1.0",
    "fastify": "4.10.0",
    "fastify-cookie": "5.3.0",
    "pino": "8.14.1",
    "nodemailer": "6.9.1",
    "gutter-cli": "3.0.1",
    "chart-render": "1.2.0",
    "report-kit": "2.0.1",
    "cobalt-crypt": "1.4.2",
    "varnish-log": "0.9.0",
    "steno-fmt": "2.1.0",
    "tessellate": "3.4.1",
    "ink-parse": "2.1.0",
    "template-engine": "4.2.0",
    "pdf-core": "3.1.0",
    "dispatch-core": "2.2.0",
    "mailer-kit": "1.8.0",
    "invoice-suite": "5.0.2",
    "routing-suite": "4.1.0",
}


def vid(package: str) -> str:
    """Version id for a hand-wired package, e.g. `npm:lodash@4.17.20`."""
    return f"npm:{package}@{FIXTURE_VERSIONS[package]}"


# ─────────────────────────────────────────────────────────────────────────
#  The chains.
#
#  Each entry is: service -> [hop, hop, ...]. The service DEPENDS_ON the
#  first hop; each subsequent hop is REQUIRES from the one before. Length
#  of the list IS the hop count, which is what the fixtures assert.
# ─────────────────────────────────────────────────────────────────────────

NarrativeChain = tuple[str, list[str], str]  # (service slug, packages, scope)

CHAINS: Final[list[NarrativeChain]] = [
    # ═══ CVE-2021-23337 in lodash@4.17.20 — the headline demo ═══════════
    # Four services, depths 1 / 3 / 4 / 5. Every depth in the range is
    # represented so the ranking, the breadcrumb and the depth filter all
    # have something real to show.
    ("checkout-web", ["lodash"], "runtime"),                                    # 1 hop, direct
    ("billing-api", ["express", "body-parser", "lodash"], "runtime"),           # 3 hops
    ("notify-worker", ["mailer-kit", "template-engine", "nodemailer", "lodash"], "runtime"),  # 4
    ("order-router", ["routing-suite", "dispatch-core", "fastify", "body-parser", "lodash"], "runtime"),  # 5

    # ═══ GHSA-hrpp-h998-j3pp in qs@6.7.0 — deep-traversal proof ═════════
    # Exactly one service, reachable only at depth 5. Note body-parser does
    # NOT depend on qs here, which is what keeps the shortest path long.
    ("billing-api", ["invoice-suite", "pdf-core", "chart-render", "fastify-cookie", "qs"], "runtime"),

    # ═══ AGPL contamination — the licence lens hero ═════════════════════
    # report-kit is permissive and directly declared; the AGPL package
    # arrives two hops beneath it. `enteredVia` points at report-kit, which
    # is the one line of package.json anyone actually has to change.
    ("billing-api", ["report-kit", "chart-render", "gutter-cli"], "runtime"),
    ("report-builder", ["report-kit", "chart-render", "gutter-cli"], "runtime"),

    # ═══ Bus factor — steno-fmt at depth 4 inside critical services ═════
    ("billing-api", ["invoice-suite", "pdf-core", "chart-render", "steno-fmt"], "runtime"),
    ("checkout-web", ["report-kit", "chart-render", "nodemailer", "steno-fmt"], "runtime"),
    ("identity-svc", ["routing-suite", "dispatch-core", "fastify", "steno-fmt"], "runtime"),

    # ═══ Abandoned package, no fix available ════════════════════════════
    ("log-shipper", ["varnish-log"], "runtime"),
    ("audit-log", ["dispatch-core", "varnish-log"], "runtime"),
    ("metrics-collector", ["pino", "varnish-log"], "runtime"),

    # ═══ Dev-only exposure — proves the runtime/dev toggle changes the ══
    # ═══ answer, which is the moment the tool proves its worth ══════════
    ("docs-site", ["ink-parse"], "dev"),
]

# Services that carry the estate-wide advisory (cobalt-crypt). Deliberately
# more than half the estate, so the blast-radius UI has to change shape.
COBALT_CRYPT_SERVICES: Final[list[str]] = [
    "billing-api", "checkout-web", "identity-svc", "order-router",
    "payment-gateway", "api-gateway", "inventory-svc", "notify-worker",
    "catalog-api", "search-svc", "pricing-engine", "shipment-tracker",
    "refund-processor", "session-store", "webhook-dispatcher", "audit-log",
    "fraud-scorer", "customer-portal", "admin-console", "warehouse-sync",
    "tax-calculator", "gift-card-svc",
]

# Services whose closures contain the choke point. Highest count in the
# estate, so it tops the remediation-priority ranking.
TESSELLATE_SERVICES: Final[list[str]] = [
    "billing-api", "checkout-web", "identity-svc", "order-router",
    "payment-gateway", "api-gateway", "inventory-svc", "notify-worker",
    "catalog-api", "search-svc", "pricing-engine", "shipment-tracker",
    "refund-processor", "session-store", "webhook-dispatcher", "audit-log",
    "fraud-scorer", "customer-portal", "admin-console", "warehouse-sync",
    "etl-pipeline", "report-builder", "metrics-collector", "log-shipper",
    "config-service", "feature-flags", "email-templates", "image-resizer",
    "sitemap-gen", "ab-test-svc", "recommendation-svc",
]

# Reached through an intermediate rather than directly, so the choke-point
# lens has real depth to report instead of a wall of direct dependencies.
COBALT_VIA: Final[str] = "cobalt-crypt"
TESSELLATE_VIA: Final[str] = "tessellate"

# ─────────────────────────────────────────────────────────────────────────
#  Packages excluded from RANDOM edge generation.
#
#  Their incoming edges are wired only by the chains above, which is what
#  keeps the asserted hop counts stable. If a random edge could also reach
#  lodash, the shortest path might silently become 2 and every fixture
#  assertion would be wrong.
# ─────────────────────────────────────────────────────────────────────────

MANUALLY_WIRED: Final[frozenset[str]] = frozenset(FIXTURE_LAYERS)

# `docs-site` must come out genuinely clean so the celebratory empty state
# gets designed. It receives only these layer-0 packages, none of which ever
# carry an advisory, plus one dev-only dependency on ink-parse.
CLEAN_SERVICE_DEPS: Final[list[str]] = [
    "escape-html", "ee-first", "unpipe", "toidentifier", "setprototypeof",
    "isarray", "object-assign", "vary", "media-typer", "array-flatten",
]


def validate_chains() -> None:
    """Assert every chain descends strictly through the layers.

    Called at generation time. A violation would create a cycle or a
    same-layer edge, which would make unbounded traversal unsafe — so it
    raises rather than producing a subtly broken graph.
    """
    for service, chain, _scope in CHAINS:
        layers = [FIXTURE_LAYERS[package] for package in chain]
        for index in range(len(layers) - 1):
            if layers[index] <= layers[index + 1]:
                raise ValueError(
                    f"Chain for {service!r} is not strictly descending: "
                    f"{chain[index]}(L{layers[index]}) -> "
                    f"{chain[index + 1]}(L{layers[index + 1]}). "
                    "Adjust FIXTURE_LAYERS or reorder the chain."
                )
