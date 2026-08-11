"""Static reference data for the seeded estate.

Everything here is a fixed table, never randomised, so two seed runs produce
an identical graph. Package names, maintainer handles and licence metadata
are modelled on genuine npm/PyPI/SPDX structures so the app is legible to
anyone who has read a lockfile; the estate itself is fictional.
"""

from __future__ import annotations

from typing import Final

# ─────────────────────────────────────────────────────────────────────────
#  Organisation & teams
# ─────────────────────────────────────────────────────────────────────────

ORG_ID: Final = "org_northwind"
ORG_NAME: Final = "Northwind Logistics"
ORG_SLUG: Final = "northwind"

TEAMS: Final[list[dict[str, object]]] = [
    {"id": "team_payments", "name": "Payments", "slackChannel": "#team-payments", "headcount": 8},
    {"id": "team_storefront", "name": "Storefront", "slackChannel": "#team-storefront", "headcount": 11},
    {"id": "team_fulfilment", "name": "Fulfilment", "slackChannel": "#team-fulfilment", "headcount": 9},
    {"id": "team_identity", "name": "Identity", "slackChannel": "#team-identity", "headcount": 6},
    {"id": "team_platform", "name": "Platform", "slackChannel": "#team-platform", "headcount": 7},
    {"id": "team_data", "name": "Data", "slackChannel": "#team-data", "headcount": 5},
    {"id": "team_growth", "name": "Growth", "slackChannel": "#team-growth", "headcount": 4},
    {"id": "team_support", "name": "Support Tools", "slackChannel": "#team-support-tools", "headcount": 3},
    {"id": "team_infra", "name": "Infrastructure", "slackChannel": "#team-infra", "headcount": 6},
]

# ─────────────────────────────────────────────────────────────────────────
#  Licences — SPDX identifiers and real obligation categories.
#  `category` is the field the contamination lens (Q4) filters on.
# ─────────────────────────────────────────────────────────────────────────

LICENSES: Final[list[dict[str, object]]] = [
    {"id": "MIT", "name": "MIT License", "category": "permissive", "osiApproved": True,
     "url": "https://spdx.org/licenses/MIT.html"},
    {"id": "Apache-2.0", "name": "Apache License 2.0", "category": "permissive", "osiApproved": True,
     "url": "https://spdx.org/licenses/Apache-2.0.html"},
    {"id": "BSD-3-Clause", "name": "BSD 3-Clause License", "category": "permissive", "osiApproved": True,
     "url": "https://spdx.org/licenses/BSD-3-Clause.html"},
    {"id": "BSD-2-Clause", "name": "BSD 2-Clause License", "category": "permissive", "osiApproved": True,
     "url": "https://spdx.org/licenses/BSD-2-Clause.html"},
    {"id": "ISC", "name": "ISC License", "category": "permissive", "osiApproved": True,
     "url": "https://spdx.org/licenses/ISC.html"},
    {"id": "MPL-2.0", "name": "Mozilla Public License 2.0", "category": "weak-copyleft", "osiApproved": True,
     "url": "https://spdx.org/licenses/MPL-2.0.html"},
    {"id": "LGPL-3.0-only", "name": "GNU Lesser GPL v3.0", "category": "weak-copyleft", "osiApproved": True,
     "url": "https://spdx.org/licenses/LGPL-3.0-only.html"},
    {"id": "GPL-3.0-only", "name": "GNU General Public License v3.0", "category": "strong-copyleft",
     "osiApproved": True, "url": "https://spdx.org/licenses/GPL-3.0-only.html"},
    {"id": "AGPL-3.0-only", "name": "GNU Affero General Public License v3.0", "category": "strong-copyleft",
     "osiApproved": True, "url": "https://spdx.org/licenses/AGPL-3.0-only.html"},
    {"id": "Unlicense", "name": "The Unlicense", "category": "permissive", "osiApproved": True,
     "url": "https://spdx.org/licenses/Unlicense.html"},
    {"id": "BUSL-1.1", "name": "Business Source License 1.1", "category": "proprietary", "osiApproved": False,
     "url": "https://spdx.org/licenses/BUSL-1.1.html"},
    {"id": "NOASSERTION", "name": "No licence declared", "category": "unknown", "osiApproved": False,
     "url": ""},
]

# Weighted licence pool: permissive dominates, exactly as it does in the real
# npm registry.
#
# STRONG COPYLEFT IS ABSENT HERE ON PURPOSE. GPL/AGPL in a JavaScript
# dependency tree is genuinely rare — well under 1% — and randomly sprinkling
# it produces depth-1 findings where "which dependency introduced this?"
# answers itself. The only strong-copyleft packages in the estate are the
# fixtures, which sit deep enough that the introducing dependency is a real
# question. Weak copyleft stays in the pool: it is common and less alarming.
LICENSE_WEIGHTS: Final[list[tuple[str, int]]] = [
    ("MIT", 620), ("ISC", 130), ("Apache-2.0", 110), ("BSD-3-Clause", 55),
    ("BSD-2-Clause", 30), ("MPL-2.0", 18), ("LGPL-3.0-only", 10),
    ("Unlicense", 6), ("BUSL-1.1", 4), ("NOASSERTION", 4),
]

# ─────────────────────────────────────────────────────────────────────────
#  CWE weaknesses — real identifiers and names
# ─────────────────────────────────────────────────────────────────────────

WEAKNESSES: Final[list[dict[str, str]]] = [
    {"id": "CWE-79", "name": "Cross-site Scripting"},
    {"id": "CWE-89", "name": "SQL Injection"},
    {"id": "CWE-77", "name": "Command Injection"},
    {"id": "CWE-78", "name": "OS Command Injection"},
    {"id": "CWE-94", "name": "Code Injection"},
    {"id": "CWE-22", "name": "Path Traversal"},
    {"id": "CWE-400", "name": "Uncontrolled Resource Consumption"},
    {"id": "CWE-1333", "name": "Inefficient Regular Expression Complexity"},
    {"id": "CWE-1321", "name": "Prototype Pollution"},
    {"id": "CWE-502", "name": "Deserialization of Untrusted Data"},
    {"id": "CWE-287", "name": "Improper Authentication"},
    {"id": "CWE-327", "name": "Broken or Risky Cryptographic Algorithm"},
    {"id": "CWE-798", "name": "Use of Hard-coded Credentials"},
    {"id": "CWE-918", "name": "Server-Side Request Forgery"},
    {"id": "CWE-352", "name": "Cross-Site Request Forgery"},
    {"id": "CWE-770", "name": "Allocation Without Limits"},
    {"id": "CWE-20", "name": "Improper Input Validation"},
    {"id": "CWE-200", "name": "Exposure of Sensitive Information"},
]

# ─────────────────────────────────────────────────────────────────────────
#  Package name pools, by dependency layer.
#
#  An edge may only point to a STRICTLY LOWER layer, which is what makes
#  the dependency graph a DAG by construction. See docs/Schema.md §7.2.
#
#  Layer 0  utilities        no dependencies at all
#  Layer 1  low-level libs   depend only on layer 0
#  Layer 2  frameworks       depend on layers 0-1
#  Layer 3  app-level libs   depend on layers 0-2
# ─────────────────────────────────────────────────────────────────────────

# Real, widely-recognised npm packages, placed at their true ecosystem
# depth. Recognisable names are what make the demo legible in five seconds.
REAL_NPM_LAYER_0: Final[list[str]] = [
    "ms", "bytes", "escape-html", "ee-first", "unpipe", "toidentifier",
    "setprototypeof", "statuses", "depd", "destroy", "inherits", "safe-buffer",
    "isarray", "object-assign", "vary", "cookie-signature", "utils-merge",
    "media-typer", "array-flatten", "path-to-regexp", "encodeurl", "fresh",
    "range-parser", "parseurl", "methods", "etag", "content-disposition",
    "side-channel", "call-bind", "get-intrinsic", "has-symbols", "function-bind",
    "has-proto", "object-inspect", "gopd", "define-data-property", "es-errors",
    "hasown", "set-function-length", "picocolors", "ansi-styles", "color-name",
    "color-convert", "has-flag", "supports-color", "escape-string-regexp",
    "js-tokens", "loose-envify", "scheduler", "tslib", "graceful-fs",
    "universalify", "sprintf-js", "argparse", "esprima", "wrappy", "once",
    "concat-map", "balanced-match", "brace-expansion", "path-is-absolute",
    "fs.realpath", "inflight", "safer-buffer", "yallist", "eastasianwidth",
]

REAL_NPM_LAYER_1: Final[list[str]] = [
    "lodash", "qs", "debug", "semver", "chalk", "mime-types", "mime-db",
    "on-finished", "raw-body", "http-errors", "iconv-lite", "type-is",
    "content-type", "accepts", "negotiator", "cookie", "finalhandler",
    "send", "serve-static", "minimatch", "glob", "rimraf", "js-yaml",
    "uuid", "nanoid", "dotenv", "cross-spawn", "which", "isexe",
    "string-width", "strip-ansi", "wrap-ansi", "cliui", "ansi-regex",
    "readable-stream", "string_decoder", "util-deprecate", "minipass",
    "jsonfile", "fs-extra", "picomatch", "fast-glob", "globby", "ignore",
    "resolve", "is-core-module", "path-parse", "camelcase", "decamelize",
]

REAL_NPM_LAYER_2: Final[list[str]] = [
    "body-parser", "express", "fastify", "koa", "cors", "helmet", "morgan",
    "compression", "multer", "pino", "winston", "bunyan", "axios",
    "node-fetch", "got", "undici", "ws", "socket.io", "ioredis", "pg",
    "mysql2", "mongodb", "knex", "sequelize", "zod", "yup", "joi", "ajv",
    "jsonwebtoken", "bcrypt", "argon2", "passport", "commander", "yargs",
    "inquirer", "ora", "prom-client", "nodemailer",
]

REAL_NPM_LAYER_3: Final[list[str]] = [
    "next", "react", "react-dom", "vue", "svelte", "@tanstack/react-query",
    "react-router-dom", "redux", "zustand", "apollo-server", "graphql",
    "nestjs-core", "typeorm", "prisma", "bullmq", "agenda", "stripe",
    "twilio", "aws-sdk", "@aws-sdk/client-s3", "googleapis", "openai",
]

REAL_PYPI_LAYER_0: Final[list[str]] = [
    "six", "certifi", "idna", "charset-normalizer", "pycparser", "packaging",
    "typing-extensions", "zipp", "attrs", "iniconfig", "pluggy", "toml",
]

REAL_PYPI_LAYER_1: Final[list[str]] = [
    "urllib3", "requests", "cffi", "cryptography", "pyyaml", "python-dateutil",
    "jinja2", "markupsafe", "click", "itsdangerous", "werkzeug", "pydantic-core",
]

REAL_PYPI_LAYER_2: Final[list[str]] = [
    "flask", "fastapi", "starlette", "pydantic", "sqlalchemy", "alembic",
    "celery", "redis", "boto3", "botocore", "httpx", "uvicorn",
]

REAL_PYPI_LAYER_3: Final[list[str]] = [
    "django", "pandas", "numpy", "scikit-learn", "airflow", "dbt-core",
]

# Morphemes for filling out the long tail. Combined deterministically, they
# produce names that read like real registry entries rather than `pkg-0042`.
NAME_STEMS: Final[list[str]] = [
    "amber", "basalt", "cobalt", "dovetail", "ember", "fathom", "gutter",
    "harrow", "indigo", "jetty", "kestrel", "lattice", "marlin", "nickel",
    "onyx", "plinth", "quarry", "ripple", "steno", "tessel", "umber",
    "varnish", "willow", "xenon", "yarrow", "zephyr", "alcove", "bramble",
    "cinder", "drift", "elmwood", "flint", "granite", "hollow", "ironwood",
    "juniper", "kindling", "loam", "mica", "nettle", "orchard", "pumice",
    "quill", "rowan", "sable", "thistle", "underbrush", "vellum", "warren",
    "yew", "ash", "birch", "cedar", "dogwood", "elder", "fern", "gorse",
    "hazel", "ivy", "larch", "moss", "oak", "pine", "reed", "sorrel",
]

NAME_SUFFIXES_L0: Final[list[str]] = [
    "-util", "-is", "-eq", "-clone", "-merge", "-pad", "-trim", "-case",
    "-slug", "-hash", "-uid", "-cmp",
]
NAME_SUFFIXES_L1: Final[list[str]] = [
    "-core", "-parse", "-fmt", "-stream", "-buffer", "-codec", "-walk",
    "-glob", "-diff", "-lru", "-queue", "-retry",
]
NAME_SUFFIXES_L2: Final[list[str]] = [
    "-client", "-server", "-router", "-schema", "-orm", "-cache", "-metrics",
    "-logger", "-auth", "-crypt", "-mailer", "-worker",
]
NAME_SUFFIXES_L3: Final[list[str]] = [
    "-kit", "-suite", "-studio", "-console", "-cli", "-dashboard", "-sdk",
    "-platform", "-engine", "-hub",
]

PACKAGE_DESCRIPTIONS: Final[list[str]] = [
    "Minimal helpers with no runtime dependencies.",
    "Fast, spec-compliant parser with a streaming API.",
    "Zero-config utilities for everyday work.",
    "Tiny, focused, well-tested primitive.",
    "Ergonomic wrapper with sensible defaults.",
    "Battle-tested implementation used in production.",
    "Composable building blocks for larger systems.",
    "Drop-in replacement with a smaller footprint.",
    "Type-safe interface over a common protocol.",
    "Opinionated toolkit for application developers.",
    "Low-level bindings with a high-level façade.",
    "Deterministic, dependency-light implementation.",
]

# ─────────────────────────────────────────────────────────────────────────
#  Maintainer handles
# ─────────────────────────────────────────────────────────────────────────

MAINTAINER_FIRST: Final[list[str]] = [
    "ada", "bram", "cass", "dev", "eli", "fen", "gil", "hana", "ines", "jo",
    "kai", "lena", "mo", "nils", "ola", "pax", "quinn", "rui", "sam", "tam",
    "uma", "vik", "wren", "xan", "yuki", "zed", "arden", "bex", "cleo",
    "dara", "esa", "fitz", "gus", "hollis", "ira", "jules", "kit", "lior",
    "mira", "noor", "oren", "pia", "reza", "sol", "tova", "ume", "vale",
]

MAINTAINER_SECOND: Final[list[str]] = [
    "dev", "codes", "builds", "js", "io", "labs", "works", "hq", "sh",
    "makes", "ships", "hacks", "", "", "",
]

# ─────────────────────────────────────────────────────────────────────────
#  Services
# ─────────────────────────────────────────────────────────────────────────

SERVICE_SPECS: Final[list[dict[str, object]]] = [
    # tier, internetFacing and language drive risk weighting and the UI.
    ("billing-api", "Invoicing and payment orchestration", "team_payments", "critical", True, "typescript"),
    ("checkout-web", "Customer-facing checkout flow", "team_storefront", "critical", True, "typescript"),
    ("identity-svc", "Authentication, sessions and tokens", "team_identity", "critical", True, "typescript"),
    ("order-router", "Routes orders to fulfilment centres", "team_fulfilment", "critical", False, "typescript"),
    ("payment-gateway", "Card network integration", "team_payments", "critical", True, "typescript"),
    ("api-gateway", "Public API edge and rate limiting", "team_platform", "critical", True, "typescript"),
    ("inventory-svc", "Stock levels and reservations", "team_fulfilment", "high", False, "typescript"),
    ("notify-worker", "Transactional email and SMS", "team_support", "high", False, "typescript"),
    ("catalog-api", "Product catalogue read API", "team_storefront", "high", True, "typescript"),
    ("search-svc", "Product search and ranking", "team_storefront", "high", True, "python"),
    ("pricing-engine", "Dynamic pricing and promotions", "team_growth", "high", False, "python"),
    ("shipment-tracker", "Carrier tracking ingestion", "team_fulfilment", "high", False, "typescript"),
    ("refund-processor", "Refunds and chargebacks", "team_payments", "high", False, "typescript"),
    ("session-store", "Distributed session cache", "team_identity", "high", False, "typescript"),
    ("webhook-dispatcher", "Outbound webhook delivery", "team_platform", "high", False, "typescript"),
    ("audit-log", "Immutable audit trail", "team_platform", "high", False, "python"),
    ("fraud-scorer", "Transaction risk scoring", "team_payments", "high", False, "python"),
    ("customer-portal", "Self-service account area", "team_support", "high", True, "typescript"),
    ("admin-console", "Internal operations console", "team_support", "high", False, "typescript"),
    ("warehouse-sync", "WMS synchronisation", "team_fulfilment", "high", False, "python"),
    ("etl-pipeline", "Nightly analytics load", "team_data", "standard", False, "python"),
    ("report-builder", "Scheduled business reports", "team_data", "standard", False, "python"),
    ("metrics-collector", "Application metrics ingestion", "team_infra", "standard", False, "typescript"),
    ("log-shipper", "Log forwarding agent", "team_infra", "standard", False, "typescript"),
    ("config-service", "Runtime configuration", "team_platform", "standard", False, "typescript"),
    ("feature-flags", "Flag evaluation service", "team_platform", "standard", False, "typescript"),
    ("email-templates", "Template rendering service", "team_support", "standard", False, "typescript"),
    ("image-resizer", "On-the-fly image transforms", "team_storefront", "standard", True, "typescript"),
    ("sitemap-gen", "SEO sitemap generation", "team_growth", "standard", False, "typescript"),
    ("ab-test-svc", "Experiment assignment", "team_growth", "standard", False, "typescript"),
    ("recommendation-svc", "Related product suggestions", "team_growth", "standard", False, "python"),
    ("review-moderator", "Review content moderation", "team_support", "standard", False, "python"),
    ("tax-calculator", "Jurisdictional tax rules", "team_payments", "standard", False, "typescript"),
    ("currency-svc", "FX rates and conversion", "team_payments", "standard", False, "typescript"),
    ("address-validator", "Postal address normalisation", "team_fulfilment", "standard", False, "typescript"),
    ("returns-portal", "Customer returns workflow", "team_support", "standard", True, "typescript"),
    ("loyalty-svc", "Points and rewards", "team_growth", "standard", False, "typescript"),
    ("gift-card-svc", "Gift card issuance", "team_payments", "standard", False, "typescript"),
    ("backup-runner", "Scheduled database backups", "team_infra", "standard", False, "python"),
    ("cert-rotator", "TLS certificate rotation", "team_infra", "standard", False, "python"),
    ("status-page", "Public incident status", "team_infra", "standard", True, "typescript"),
    # Deliberately clean — forces the celebratory empty state to be designed.
    ("docs-site", "Static developer documentation", "team_platform", "standard", True, "typescript"),
]

ADVISORY_SUMMARIES: Final[list[tuple[str, str]]] = [
    ("Prototype pollution in {pkg}", "CWE-1321"),
    ("Regular expression denial of service in {pkg}", "CWE-1333"),
    ("Command injection via unsanitised argument in {pkg}", "CWE-77"),
    ("Path traversal when extracting archives in {pkg}", "CWE-22"),
    ("Cross-site scripting in {pkg} template output", "CWE-79"),
    ("Improper input validation in {pkg}", "CWE-20"),
    ("Uncontrolled resource consumption in {pkg}", "CWE-400"),
    ("Deserialization of untrusted data in {pkg}", "CWE-502"),
    ("Server-side request forgery in {pkg}", "CWE-918"),
    ("Use of a broken cryptographic algorithm in {pkg}", "CWE-327"),
    ("Sensitive information exposure in {pkg} error output", "CWE-200"),
    ("Authentication bypass in {pkg}", "CWE-287"),
    ("Code injection through dynamic evaluation in {pkg}", "CWE-94"),
    ("Cross-site request forgery in {pkg}", "CWE-352"),
    ("Unbounded allocation in {pkg} parser", "CWE-770"),
]

SEVERITY_BANDS: Final[list[tuple[str, float, float, int]]] = [
    # (severity, cvss_low, cvss_high, weight)
    ("critical", 9.0, 10.0, 10),
    ("high", 7.0, 8.9, 30),
    ("moderate", 4.0, 6.9, 50),
    ("low", 0.1, 3.9, 30),
]
