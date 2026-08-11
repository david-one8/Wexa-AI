# Understory

**See what's under your dependency canopy.**
A blast-radius explorer for the open-source supply chain, built on [CognoDB](https://console.cognodb.com).

> **Demo:** _(hosted link)_ · **Recording:** _(link)_
> Built for the Wexa AI take-home assignment.

---

## The problem

A modern service does not have dependencies. It has a **dependency closure**. A typical Node service declares 30–60 direct dependencies and, through them, installs 900–1,600 packages. The supply-chain incidents that actually happen — `event-stream`, `ua-parser-js`, `colors`, Log4Shell, the `xz` backdoor — all arrived through packages **nobody on the team had ever heard of, let alone chosen**.

So when an advisory lands, the question is never "do we use this package?". It's:

> **Does this reach us — where, how deep, through what, and what is the smallest change that makes it go away?**

Today that gets answered with `npm ls`, lockfile greps and a Slack thread. It takes hours, it's usually incomplete, and it goes stale the moment someone merges.

Understory answers it as a **path traversal**, in under a second, and shows you the chain.

---

## What it does

| | |
|---|---|
| **Blast radius** | Pick an advisory → every exposed service, ranked, each with its *shortest* chain to the vulnerable version |
| **Upgrade planner** | The minimum safe version bump, and whether your existing semver ranges already permit it |
| **Bus factor** | Single-maintainer, no-2FA packages inside critical closures — ranked so new accounts surface first |
| **Licence contamination** | Where copyleft enters, and **which direct dependency introduced it** |
| **Choke points** | The packages on the most service→advisory routes: patch these first |
| **Path finder** | "How am I even connected to this?" between any two nodes |
| **View Cypher** | Every screen shows the exact parameterised query that produced it |

---

## Why a graph database?

### The honest concession first

A relational schema models this data **perfectly well**. Five tables — `services`, `packages`, `versions`, `version_dependencies`, `advisories` — store every fact losslessly, with better constraint enforcement than a graph store gives you. **Storage is not the argument.**

The argument is about **what happens when you ask the question.**

### 1. Variable-length reachability is a first-class operator

The core question — *is there any chain of any length from this service to this version?* — is nine characters of intent:

```cypher
-[:DEPENDS_ON|REQUIRES*1..8]->
```

In SQL that's a recursive CTE. The problem isn't verbosity — it's that a recursive CTE materialises intermediate rows level by level. Level 4 across 42 services and ~15k edges produces hundreds of thousands of rows to filter down to seven answers. A native graph store follows pointers between records, so traversal cost scales with the size of the **result**, not the **dataset**.

### 2. The path is a value you can compute with

This is the point that actually decides it, and the one most often skipped. Every feature here needs more than *whether* a path exists:

| Feature needs | Cypher | SQL |
|---|---|---|
| How far? | `length(path)` | Carry a depth counter through the recursion |
| Through what? | `nodes(path)` | Carry a concatenated array through every level |
| Which direct dep let it in? | `nodes(path)[1]` | Split the array, index it, hope no package name contains the delimiter |
| **Runtime-only?** | `all(r IN relationships(path) WHERE r.scope='runtime')` | **No clean equivalent** |
| The shortest one | `shortestPath(...)` | `ROW_NUMBER()` over the full closure — compute everything, discard almost all |

That fourth row is the crux. A predicate over **every edge of a path** is the difference between *"your service depends on something vulnerable"* and *"your **production** service depends on something vulnerable"*. One is noise; the other is a page at 3am. Expressing it relationally means giving up the early-exit that made the query affordable.

**In this app it changes the answer.** `GHSA-ink7-p4rs-2qxv` exposes **0 services** on the runtime scope and **1** when dev dependencies are included. Only a path-scoped predicate can tell those apart.

### 3. New questions cost a query, not a migration

"Which advisories share a CWE with this one, and do they hit the same services?" is a new `MATCH` over existing nodes. Relationally it's another join table and another recursive CTE. In a domain where the interesting question changes every time an advisory drops, that's structural.

### Where a graph is the wrong tool

Being honest about this is part of the argument:

- **Aggregate reporting** — "total closure size by month" is a columnar workload. Postgres wins, badly. Understory sidesteps it by denormalising three counters, which is an admission, not a design win.
- **Transactional writes with strong invariants** — no `CHECK` constraints, no foreign keys. A billing ledger does not belong here.
- **Uniform, shallow lookups** — if every query were "one row by primary key", the graph buys nothing.

Understory chose a graph because its central question is *"what connects to what, how far, and by what route"* — a question about edges.

---

## Data model

**8 node labels · 12 relationship types.**

```
                            ┌──────────────┐
                            │ Organization │
                            └──────┬───────┘
                                   │ OWNS
                                   ▼
     ┌──────┐  RESPONSIBLE_FOR  ┌─────────┐
     │ Team │──────────────────▶│ Service │
     └──────┘                   └────┬────┘
                                     │ DEPENDS_ON {scope, declaredRange}
                                     ▼        ← direct dependencies
                              ┌─────────────┐
                     ┌───────▶│   Version   │◀────────┐
                     │        └──┬───┬───┬──┘         │ SUPERSEDED_BY
        REQUIRES     │           │   │   │            │ {isBreaking}
    {scope, range}   └───────────┘   │   │            │ (upgrade chain)
      ⟲ recursive, 1..8 hops         │   └────────────┘
                                     │
              ┌──────────────────────┘        │ AFFECTED_BY
              │ VERSION_OF                    ▼ {introducedIn, fixedIn}
              ▼                          ┌───────────┐
       ┌───────────┐   MAINTAINS   ┌────────────┐   │ Advisory  │
       │  Package  │◀──────────────│ Maintainer │   └─────┬─────┘
       └───────────┘  {role,since} └────────────┘         │ CLASSIFIED_AS
              ▲                                            ▼
              │ LATEST_VERSION                        ┌──────────┐
              └──────────▶ (Version)                  │ Weakness │
                                                      │  (CWE)   │
       (Version) ──LICENSED_UNDER──▶ ┌─────────┐      └──────────┘
                                     │ License │
                                     └─────────┘
```

### Three decisions worth defending

**1. Dependency edges terminate at `Version`, not `Package`.**
Advisories affect `lodash@4.17.20`, not `lodash`. A package-level model cannot express blast radius at all — it would report every lodash user as exposed. This is the single most consequential choice in the schema.

**2. `DEPENDS_ON` and `REQUIRES` are separate types.**
Structurally the same edge, but splitting them means `-[:DEPENDS_ON]->` alone answers "direct dependencies" with no property filter, the union reads like the sentence describing it, and the planner prunes by type before touching properties.

**3. `SUPERSEDED_BY` is an explicit chain, not a sort.**
"The next version that isn't affected" as a filter-and-sort requires loading every version and semver-comparing in application code. As a path, `length(path)` **is** the number of releases you're jumping — the database does work the application would otherwise do.

Every property, constraint and index is declared in
[`server/app/db/schema.cypher`](server/app/db/schema.cypher).

---

## Seed data

**Realistic, not real** — and the app says so in its footer. Package names, maintainer handles and semver histories are modelled on genuine npm/PyPI structures so the app is legible to anyone who has read a lockfile. The estate (Northwind Logistics, 42 services) is fictional.

Two advisories use **real identifiers** because they describe real vulnerabilities in real packages (`CVE-2021-23337` in lodash, `GHSA-hrpp-h998-j3pp` in qs). Every other advisory is fictional and uses a correctly-formatted but invented GHSA id — attaching a real CVE id to a fictional package would be actively misleading.

| | |
|---|---|
| Nodes | 4,333 |
| Relationships | 24,439 |
| Services | 42 (6 critical, 14 high, 22 standard) |
| Packages / versions | 600 / 3,281 |
| Advisories | 120 |
| Load time | **38.5 s** |

Generation is deterministic (`random.Random(20260805)`, no wall-clock reads): two runs produce an identical graph. That's what makes the fixture assertions meaningful.

**The dependency graph is a DAG by construction** — packages sit in layers 0–5 and an edge may only point to a strictly lower layer, so unbounded traversal cannot loop. A post-load check proves it (`MATCH (v)-[:REQUIRES*1..8]->(v)` returns 0).

### Nine hand-authored fixtures

Written *before* the random generator, because they're the demo script, the test oracle, and the UI-state coverage:

| Fixture | Forces |
|---|---|
| `CVE-2021-23337` → lodash | 7 services at depths 1/3/4/4/4/5/5 — the headline |
| `GHSA-ink7-p4rs-2qxv` → ink-parse | **0 runtime, 1 dev-only** — the negative result *and* the scope toggle |
| `GHSA-cb4t-9r7m-xk2d` → cobalt-crypt | 22 services — the estate-wide layout |
| `GHSA-vrn9-8ct2-hw5p` → varnish-log | No fix exists — the mitigation-only panel |
| `steno-fmt` | 1 maintainer, no 2FA, 4-month-old account, 4 critical services |
| `gutter-cli` | AGPL at depth 3 under a permissive direct dep |
| `tessellate` | In 31 of 42 closures — the choke point |
| `docs-site` | A genuinely clean service — the celebratory empty state |

---

## The main queries

All ten live in [`server/app/queries/`](server/app/queries/) as `.cypher` files, each with a header comment stating its purpose and parameters. **No Cypher is built by string concatenation anywhere in this codebase** — `ls server/app/queries/` is a complete audit of everything this app can ask the database.

### Q1 — Blast radius `multi-hop` `SQL-awkward`

```cypher
MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
WITH collect(DISTINCT vuln) AS vulnVersions

MATCH (s:Service)
MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(target:Version))
WHERE target IN vulnVersions
  AND all(r IN relationships(path) WHERE r.scope IN $scopes)

WITH s, path, target, length(path) AS hops
ORDER BY hops ASC
...
```

Anchor on the advisory (unique index, O(1)), collect affected versions, then ask the engine for the *shortest* path per service — a bidirectional BFS — constrained by a scope predicate that must hold on **every** relationship in the path.

**Measured: 656 ms p50 / 734 ms p95** on the free c0 tier, including a ~330 ms network floor.

### Q2 — Upgrade planner `multi-hop` `SQL-awkward`

```cypher
MATCH upgrade = (bad)-[:SUPERSEDED_BY*1..30]->(fix:Version)
WHERE NOT (fix)-[:AFFECTED_BY]->(adv) AND fix.isPrerelease = false
WITH fix, length(upgrade) AS releasesAhead
ORDER BY releasesAhead ASC
LIMIT 1                                -- the MINIMUM safe bump, never `latest`
```

Semver *range satisfaction* (`^1.19.0 ⊇ 1.20.0`?) is evaluated in Python, not Cypher — Cypher traverses; string-grammar parsing belongs in the application. Declaring that boundary is worth more than proving Cypher can be tortured into doing it.

### Q3 — Bus factor `multi-hop` `SQL-awkward`

The intersection of two traversals starting at **opposite ends** of the graph: `maintainer → package → versions` and `service → …closure… → versions`. Relationally that's aggregate, materialise every critical closure, join, re-aggregate — four passes over the largest table.

### Q4 — Licence contamination `multi-hop` `SQL-awkward`

Finding *which services* are contaminated is a closure query. Returning **which direct dependency introduced it** is the part that breaks relationally: that's `nodes(path)[1]`, a positional read off a path object. It's also the field that turns a compliance finding into a ticket, because it names the one line of `package.json` to change.

```
billing-api → report-kit → chart-render → gutter-cli (AGPL-3.0-only)
              └── entered here
```

**Coverage:** all 11 queries are multi-hop; 7 are ones a relational schema handles poorly.

---

## Architecture

```
client/  React 19 · Vite · TypeScript (strict) · TanStack Query · d3-force
server/  FastAPI · neo4j driver 6.2 · Bolt over TLS
   routers/      → HTTP only: validate, call service, shape response
   services/     → business logic: scoring, semver, graph assembly
   repositories/ → the ONLY layer that touches the driver
   db/           → driver lifecycle, health probe, schema
   queries/      → every Cypher statement, one per file
```

The layer direction is one-way and **enforced in CI** by an `import-linter` contract. `services/` cannot import `fastapi`; `routers/` cannot import `neo4j`. The payoff is concrete: every service is testable with a fake repository and no database, every repository with a database and no HTTP.

### Parameterisation

```python
session.run(load_query("blast_radius_by_advisory"),
            {"advisoryId": advisory_id, "scopes": scopes})
```

Queries load from `.cypher` files; execution takes a parameter dict. `ls server/app/queries/` is a complete audit of everything this app can ask the database.

**The one dynamic construct, and how it's contained.** openCypher cannot parameterise a variable-length bound (`*1..$depth` is invalid syntax). The response is *not* interpolation — it's a pre-generated variant map:

```python
_DEPTH_VARIANTS = {d: f"shortest_paths_between/depth_{d}" for d in range(2, 9)}
if max_depth not in _DEPTH_VARIANTS:
    raise InvalidParameterError("maxDepth", max_depth)
```

The user value is an **integer used as a dict key**. It never reaches query text. Tested against `9`, `-1`, `"8"`, `"8; MATCH (n) DETACH DELETE n"` and `None`.

All application sessions are `READ_ACCESS`, so a write cannot execute through the request path at all.

### Error handling

Seven exception classes, seven HTTP codes, seven UI treatments — because "unreachable", "timed out" and "not found" look identical in a stack trace and need completely different experiences.

| Scenario | HTTP | code | Retryable |
|---|---|---|---|
| Live | 200 | `OK` | — |
| Instance unreachable | **503** | `DB_UNREACHABLE` | ✅ yes |
| Bad credentials | **500** | `DB_CONFIG` | ❌ **no** |

That 503/500 split is the point: an asleep instance should be retried, a wrong password must not be. The client reads an explicit `retryable` field and never infers it from a status code.

**On outage the screen is never cleared.** Data already fetched stays, marked stale, while a status bar retries with backoff (5→10→20→30s). The bar *pushes content down* rather than overlaying — covering the answer during an outage is a second failure on top of the first.

Host and credentials are redacted from every error body: `bolt+s://***.databases.cognodb.com`. No traceback crosses the API boundary.

---

## Setup

### 1. Create a CognoDB instance

1. Sign up at [console.cognodb.com/signup](https://console.cognodb.com/signup) — free tier, no card.
2. Create a free **c0** instance and pick the region nearest you. *(Region matters: measured round-trip latency is the floor under every query — see Performance below.)*
3. **Copy the password immediately** — it is shown exactly once.
4. Note your URI: `bolt+s://<instance-id>.databases.cognodb.com`

### 2. Server

```bash
cd server
python -m venv .venv && .venv/Scripts/activate     # Linux/macOS: source .venv/bin/activate
pip install -e .

cp .env.example .env        # then paste your URI and password
python scripts/check_connection.py                 # verifies before anything else
python -m app.seed --reset --yes                   # ~40s
python -m uvicorn app.main:app --port 8000
```

`.env` is gitignored on **line 1** and the password is a `pydantic.SecretStr`, so it cannot be logged, echoed into an error response, or serialised into a debug dump.

### 3. Client

```bash
cd client
npm install
npm run dev        # http://localhost:5173
```

The dev server proxies `/api` to `:8000`, so the browser talks to one origin and CORS stays a production-only concern.

### Useful scripts

| Command | Purpose |
|---|---|
| `python scripts/check_connection.py` | Verify connectivity; distinguishes bad password from unreachable |
| `python scripts/probe_driver.py` | Confirm every Cypher construct the app needs is available |
| `python -m app.seed --dry-run` | Generate in memory, print counts, no writes |
| `python -m app.seed --verify-only` | Run the 29 correctness assertions |
| `python scripts/perf_spike.py` | Measure every query against the live instance |
| `python scripts/smoke_api.py` | Hit all 28 endpoints, report status/timing/rows |

---

## Performance on a free c0 (0.5 vCPU · 256 MB)

Measured, not estimated. Reproduce with `python scripts/perf_spike.py`.

| Query | Rows | p50 | p95 |
|---|---|---|---|
| `/api/health` | 1 | 265 ms | — |
| **Blast radius, depth 8** | 7 | **656 ms** | **734 ms** |
| Blast radius, estate-wide | 22 | 670 ms | 721 ms |
| Bus factor | 25 | 397 ms | 430 ms |
| Licence contamination | 3 | 732 ms | 778 ms |
| Choke points | 15 | 740 ms | 814 ms |
| Service profile | 1 | 296 ms | 312 ms |

**~330 ms of every number above is network round-trip** to the instance region — a fixed floor no index reduces. That finding drove a rule: any endpoint that would issue N queries must issue one. The service profile runs four `CALL { }` subqueries in a single round trip, which saves ~1 s.

### Three things measured rather than assumed

**1. `EXISTS { }` around a variable-length pattern always matches on CognoDB.** Verified against a package with provably zero paths: the ground-truth `OPTIONAL MATCH + count` returned 0, `EXISTS` returned 6 (every critical service). This silently inflated the bus-factor and choke-point lenses to "all services" before it was caught. Every semi/anti-join in the codebase now uses `OPTIONAL MATCH + count`.

**2. Anchoring on the "small side" backfired.** Starting the licence query from ~31 copyleft versions instead of 42 services was **10× slower** (11,488 ms vs 1,112 ms) — binding the target forces a service scan per version.

**3. `EXISTS`-style pre-filtering before path construction cut the licence lens 1,509 ms → 778 ms.** Proving a path does *not* exist costs a full exhaustive search; most service/licence pairs have no path at all.

Other CognoDB specifics found along the way: `round()` takes one argument (no precision parameter); `allShortestPaths` over 7 relationship types undirected exceeds a hard 5 s BFS budget, while the directed form answers in ~330 ms; and `execute_query` rejects a write with no `RETURN` clause, so the loader uses `session.run(...).consume()`.

---

## Correctness

`python -m app.seed --verify-only` runs **29 assertions** after every load, including exact fixture numbers:

```
[PASS] dependency graph is acyclic                    0 cycles
[PASS] CVE-2021-23337: exposed service count          7 exposed, expected 7
[PASS] CVE-2021-23337: checkout-web at 1 hops         actual 1
[PASS] CVE-2021-23337: order-router at 5 hops         actual 5
[PASS] GHSA-ink7-p4rs-2qxv: zero RUNTIME exposure     runtime 0, any-scope 1
[PASS] docs-site is genuinely clean                   0 advisories, closure 15
[PASS] AGPL contamination path present                report-kit → chart-render → gutter-cli
[PASS] bus-factor fixture reaches critical services   steno-fmt: 4 critical, 2FA=False
```

Asserting *exact numbers* rather than "returns rows" is the difference between "the query runs" and "the query is correct" — and it's what makes a refactor safe. When the `EXISTS` bug above was fixed, these numbers moved from 6→4 and 42→31, which is how it was caught.

---

## Screenshots

| | |
|---|---|
| ![Blast radius](screenshots/blast-radius.png) | **Blast radius** — 7 of 42 services, ranked, with the shortest chain per service |
| ![Zero exposure](screenshots/blast-zero.png) | **The negative result is designed too** — 0 exposed on runtime, with a route to the dev-scope check |
| ![Cypher drawer](screenshots/cypher-drawer.png) | **View Cypher** — the exact parameterised query, `$params` in ember |
| ![Licences](screenshots/risk-licenses.png) | **Licence contamination** — AGPL at depth 3, "entered here" on the actionable dependency |
| ![Offline](screenshots/offline.png) | **Database unreachable** — status bar pushes content down, retries with backoff, nav still works |

---

## Honest limitations

- **Dependency reachability ≠ call-graph reachability.** Understory reports that a vulnerable package is in your closure, not that the vulnerable *function* is called. This is stated on every remediation panel and in the app footer. Overstating certainty is how security tools lose their users.
- **Choke points are a path-restricted betweenness *proxy*** over shortest paths — not true betweenness centrality. Written in plain openCypher deliberately, so there's no hidden dependency on a graph-algorithms plugin that a managed tier may not have.
- **Seed data is realistic, not real.** No live ingestion from OSV or the npm registry.
- **Read-only.** No auth, no writes, single tenant — all deliberate. Auth and multi-tenancy would have consumed build budget while demonstrating nothing about graph modelling, which is what this assignment is assessing. Every application session is opened `READ_ACCESS`, so this is an enforced property rather than an unimplemented feature.

---

## Where to look in the code

| Path | What's there |
|---|---|
| [`server/app/queries/`](server/app/queries/) | Every Cypher statement, one per file. Start with `blast_radius_by_advisory.cypher`. |
| [`server/app/db/schema.cypher`](server/app/db/schema.cypher) | Constraints and indexes, each backing a named query |
| [`server/app/repositories/base.py`](server/app/repositories/base.py) | The only code that touches the driver — parameter binding, error translation, cache |
| [`server/app/repositories/graph_repo.py`](server/app/repositories/graph_repo.py) | The one place query text varies by input, and how it's contained |
| [`server/app/seed/narratives.py`](server/app/seed/narratives.py) | The hand-wired chains behind every claim in this README |
| [`server/app/seed/verify.py`](server/app/seed/verify.py) | The 29 assertions, including exact fixture depths |
| [`server/app/core/errors.py`](server/app/core/errors.py) | The seven-class error taxonomy |
| [`client/src/styles/tokens.css`](client/src/styles/tokens.css) | The single source of visual truth |
| [`client/src/routes/BlastRadius.tsx`](client/src/routes/BlastRadius.tsx) | The hero screen |
