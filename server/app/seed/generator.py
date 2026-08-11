"""Deterministic estate generation.

Fixed RNG seed, fixed constant tables, no wall-clock reads: two runs produce
a byte-identical graph. That property is what makes the fixture assertions in
the test suite meaningful — if the data could shift between runs, "exactly 4
exposed services" would be a coin flip rather than a check.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any

from app.seed import constants as C
from app.seed import fixtures as F
from app.seed import narratives as N

# Fixed seed and fixed "today". Nothing here reads the clock.
RNG_SEED = 20260805
TODAY = date(2026, 8, 5)
EPOCH = datetime(2018, 1, 1, tzinfo=timezone.utc)

TARGET_PACKAGE_COUNT = 600


@dataclass
class Estate:
    """Everything the loader needs, already shaped as flat row dicts."""

    organization: dict[str, Any] = field(default_factory=dict)
    teams: list[dict[str, Any]] = field(default_factory=list)
    licenses: list[dict[str, Any]] = field(default_factory=list)
    weaknesses: list[dict[str, Any]] = field(default_factory=list)
    maintainers: list[dict[str, Any]] = field(default_factory=list)
    packages: list[dict[str, Any]] = field(default_factory=list)
    versions: list[dict[str, Any]] = field(default_factory=list)
    services: list[dict[str, Any]] = field(default_factory=list)
    advisories: list[dict[str, Any]] = field(default_factory=list)

    # relationships
    owns: list[dict[str, Any]] = field(default_factory=list)
    responsible_for: list[dict[str, Any]] = field(default_factory=list)
    version_of: list[dict[str, Any]] = field(default_factory=list)
    latest_version: list[dict[str, Any]] = field(default_factory=list)
    superseded_by: list[dict[str, Any]] = field(default_factory=list)
    licensed_under: list[dict[str, Any]] = field(default_factory=list)
    published_by: list[dict[str, Any]] = field(default_factory=list)
    maintains: list[dict[str, Any]] = field(default_factory=list)
    depends_on: list[dict[str, Any]] = field(default_factory=list)
    requires: list[dict[str, Any]] = field(default_factory=list)
    affected_by: list[dict[str, Any]] = field(default_factory=list)
    classified_as: list[dict[str, Any]] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        nodes = (
            1
            + len(self.teams)
            + len(self.licenses)
            + len(self.weaknesses)
            + len(self.maintainers)
            + len(self.packages)
            + len(self.versions)
            + len(self.services)
            + len(self.advisories)
        )
        rels = sum(
            len(getattr(self, name))
            for name in (
                "owns", "responsible_for", "version_of", "latest_version",
                "superseded_by", "licensed_under", "published_by", "maintains",
                "depends_on", "requires", "affected_by", "classified_as",
            )
        )
        return {"nodes": nodes, "relationships": rels}


class EstateGenerator:
    def __init__(self, seed: int = RNG_SEED) -> None:
        self.rng = random.Random(seed)
        self.estate = Estate()
        # name -> layer, for every package in the graph
        self._layers: dict[str, int] = {}
        # name -> ordered list of version dicts
        self._versions_by_package: dict[str, list[dict[str, Any]]] = {}
        # packages eligible as RANDOM dependency targets, bucketed by layer
        self._random_pool: dict[int, list[str]] = {i: [] for i in range(N.MAX_LAYER + 1)}

    # ── entry point ─────────────────────────────────────────────────────
    def generate(self) -> Estate:
        N.validate_chains()

        self._build_organization()
        self._build_licenses_and_weaknesses()
        self._build_maintainers()
        self._build_packages()
        self._build_versions()
        self._build_random_requires()
        self._build_services()
        self._wire_narrative_chains()
        self._build_advisories()
        self._compute_derived_counters()
        return self.estate

    # ── organisation & teams ────────────────────────────────────────────
    def _build_organization(self) -> None:
        self.estate.organization = {
            "id": C.ORG_ID,
            "name": C.ORG_NAME,
            "slug": C.ORG_SLUG,
            "createdAt": "2019-04-01T00:00:00Z",
        }
        self.estate.teams = [dict(team) for team in C.TEAMS]

    def _build_licenses_and_weaknesses(self) -> None:
        self.estate.licenses = [dict(lic) for lic in C.LICENSES]
        self.estate.weaknesses = [dict(cwe) for cwe in C.WEAKNESSES]

    # ── maintainers ─────────────────────────────────────────────────────
    def _build_maintainers(self) -> None:
        seen: set[str] = set()

        # Fixture maintainers first — their properties are asserted by tests.
        for fixture in F.MAINTAINER_FIXTURES:
            handle = fixture["handle"]
            seen.add(handle)
            self.estate.maintainers.append(
                {
                    "id": f"npm:{handle}",
                    "handle": handle,
                    "displayName": fixture["displayName"],
                    "twoFactorEnabled": fixture["twoFactorEnabled"],
                    "accountCreatedAt": fixture["accountCreatedAt"],
                }
            )

        while len(self.estate.maintainers) < 250:
            first = self.rng.choice(C.MAINTAINER_FIRST)
            second = self.rng.choice(C.MAINTAINER_SECOND)
            handle = f"{first}{second}" if second else first
            if handle in seen:
                handle = f"{handle}{self.rng.randint(2, 99)}"
            if handle in seen:
                continue
            seen.add(handle)

            created = EPOCH.date() + timedelta(days=self.rng.randint(0, 2400))
            self.estate.maintainers.append(
                {
                    "id": f"npm:{handle}",
                    "handle": handle,
                    "displayName": handle,
                    # ~22% without 2FA, mirroring observed registry data.
                    "twoFactorEnabled": self.rng.random() > 0.22,
                    "accountCreatedAt": created.isoformat(),
                }
            )

    # ── packages ────────────────────────────────────────────────────────
    @property
    def _generic_maintainers(self) -> list[dict[str, Any]]:
        reserved = {f["handle"] for f in F.MAINTAINER_FIXTURES}
        return [m for m in self.estate.maintainers if m["handle"] not in reserved]

    def _build_packages(self) -> None:
        added: set[str] = set()

        def add(name: str, ecosystem: str, layer: int, *, random_pool: bool) -> None:
            if name in added:
                return
            added.add(name)
            self._layers[name] = layer

            fixture = next(
                (f for f in F.PACKAGE_FIXTURES if f["name"] == name), None
            )
            downloads = (
                fixture["weeklyDownloads"]
                if fixture
                else int(self.rng.lognormvariate(10.5, 2.2))
            )
            description = (
                fixture["description"]
                if fixture
                else self.rng.choice(C.PACKAGE_DESCRIPTIONS)
            )
            first_published = EPOCH.date() + timedelta(days=self.rng.randint(0, 1800))

            self.estate.packages.append(
                {
                    "id": f"{ecosystem}:{name}",
                    "name": name,
                    "ecosystem": ecosystem,
                    "description": description,
                    "repoUrl": f"https://github.com/{name.strip('@').replace('/', '-')}/{name.strip('@').replace('/', '-')}",
                    "weeklyDownloads": max(120, downloads),
                    "firstPublishedAt": first_published.isoformat(),
                    "isDeprecated": name == "varnish-log",
                    "layer": layer,  # stripped before load; generation only
                }
            )
            if random_pool and name not in N.MANUALLY_WIRED:
                self._random_pool[layer].append(name)

        # 1. Hand-wired fixture packages, at their declared layers.
        for name, layer in N.FIXTURE_LAYERS.items():
            add(name, "npm", layer, random_pool=False)

        # 2. Real, recognisable packages at their true ecosystem depth.
        #    Recognisable names are what make the demo legible in seconds.
        real_npm = [
            (C.REAL_NPM_LAYER_0, 0), (C.REAL_NPM_LAYER_1, 1),
            (C.REAL_NPM_LAYER_2, 3), (C.REAL_NPM_LAYER_3, 5),
        ]
        for names, layer in real_npm:
            for name in names:
                add(name, "npm", layer, random_pool=True)

        real_pypi = [
            (C.REAL_PYPI_LAYER_0, 0), (C.REAL_PYPI_LAYER_1, 1),
            (C.REAL_PYPI_LAYER_2, 3), (C.REAL_PYPI_LAYER_3, 5),
        ]
        for names, layer in real_pypi:
            for name in names:
                add(name, "pypi", layer, random_pool=True)

        # 3. Fill the long tail with plausible generated names, weighted so
        #    the layer distribution mirrors a real registry: many leaves,
        #    few application-level packages.
        layer_weights = [(0, 30), (1, 26), (2, 18), (3, 14), (4, 8), (5, 4)]
        suffixes = {
            0: C.NAME_SUFFIXES_L0, 1: C.NAME_SUFFIXES_L1,
            2: C.NAME_SUFFIXES_L1, 3: C.NAME_SUFFIXES_L2,
            4: C.NAME_SUFFIXES_L3, 5: C.NAME_SUFFIXES_L3,
        }
        guard = 0
        while len(self.estate.packages) < TARGET_PACKAGE_COUNT and guard < 20_000:
            guard += 1
            layer = self._weighted_choice(layer_weights)
            name = self.rng.choice(C.NAME_STEMS) + self.rng.choice(suffixes[layer])
            if name in added:
                continue
            ecosystem = "npm" if self.rng.random() < 0.85 else "pypi"
            add(name, ecosystem, layer, random_pool=True)

    # ── versions ────────────────────────────────────────────────────────
    def _build_versions(self) -> None:
        for package in self.estate.packages:
            name = package["name"]
            ecosystem = package["ecosystem"]
            versions: list[dict[str, Any]] = []

            count = self.rng.randint(3, 8)
            major, minor, patch = self._starting_semver(name)
            published = datetime.fromisoformat(
                package["firstPublishedAt"] + "T00:00:00+00:00"
            )

            pinned = N.FIXTURE_VERSIONS.get(name)
            # Place the pinned version in the middle of the history, so the
            # upgrade planner always has somewhere to walk forward to.
            pinned_index = count // 2 if pinned else -1

            for index in range(count):
                if index == pinned_index and pinned:
                    major, minor, patch = (int(p) for p in pinned.split("."))
                elif index > 0:
                    roll = self.rng.random()
                    if roll < 0.08:
                        major, minor, patch = major + 1, 0, 0
                    elif roll < 0.35:
                        minor, patch = minor + 1, 0
                    else:
                        patch += 1

                published = published + timedelta(days=self.rng.randint(20, 200))
                version = f"{major}.{minor}.{patch}"
                version_id = f"{ecosystem}:{name}@{version}"

                row = {
                    "id": version_id,
                    "version": version,
                    "packageName": name,      # denormalised: see docs/Schema.md §3.5
                    "ecosystem": ecosystem,
                    "major": major,
                    "minor": minor,
                    "patch": patch,
                    "publishedAt": published.isoformat().replace("+00:00", "Z"),
                    "isDeprecated": package["isDeprecated"] and index == count - 1,
                    "hasInstallScript": self.rng.random() < 0.06,
                    "unpackedSizeKb": max(4, int(self.rng.lognormvariate(3.6, 1.4))),
                    "isPrerelease": False,
                }
                versions.append(row)
                self.estate.versions.append(row)
                self.estate.version_of.append(
                    {"versionId": version_id, "packageId": package["id"]}
                )

            self._versions_by_package[name] = versions

            # SUPERSEDED_BY: the ordered upgrade chain. This is what turns
            # "find the nearest safe version" into a path query where
            # length(path) IS the answer. docs/Schema.md §4
            for earlier, later in zip(versions, versions[1:], strict=False):
                self.estate.superseded_by.append(
                    {
                        "fromId": earlier["id"],
                        "toId": later["id"],
                        "isBreaking": later["major"] > earlier["major"],
                    }
                )

            self.estate.latest_version.append(
                {"packageId": package["id"], "versionId": versions[-1]["id"]}
            )

            # Licence per version — licences do change between releases.
            license_id = self._license_for(name)
            for row in versions:
                self.estate.licensed_under.append(
                    {"versionId": row["id"], "licenseId": license_id}
                )

            self._assign_maintainers(package, versions)

    def _starting_semver(self, name: str) -> tuple[int, int, int]:
        pinned = N.FIXTURE_VERSIONS.get(name)
        if pinned:
            major, minor, patch = (int(p) for p in pinned.split("."))
            # Start a little below the pinned version so it lands mid-history.
            return max(0, major - 1 if major > 0 else 0), 0, 0
        return self.rng.choice([0, 1, 1, 2, 3, 4]), self.rng.randint(0, 9), 0

    def _license_for(self, name: str) -> str:
        fixture = next((f for f in F.PACKAGE_FIXTURES if f["name"] == name), None)
        if fixture:
            return fixture["license"]
        return self._weighted_choice(C.LICENSE_WEIGHTS)

    def _assign_maintainers(
        self, package: dict[str, Any], versions: list[dict[str, Any]]
    ) -> None:
        fixture = next(
            (f for f in F.MAINTAINER_FIXTURES if package["name"] in f["packages"]),
            None,
        )
        if fixture:
            owners = [
                next(
                    m for m in self.estate.maintainers
                    if m["handle"] == fixture["handle"]
                )
            ]
        else:
            # Most packages have 1-2 maintainers; a few have more. The
            # long tail of bus-factor-1 packages is the point of Q3.
            owner_count = self._weighted_choice([(1, 55), (2, 28), (3, 12), (4, 5)])
            # Fixture maintainers own only their fixture packages, so the
            # bus-factor lens shows a spread of handles rather than the same
            # name five times.
            owners = self.rng.sample(self._generic_maintainers, owner_count)

        for index, owner in enumerate(owners):
            self.estate.maintains.append(
                {
                    "maintainerId": owner["id"],
                    "packageId": package["id"],
                    "role": "owner" if index == 0 else "collaborator",
                    "since": owner["accountCreatedAt"],
                }
            )

        for row in versions:
            publisher = self.rng.choice(owners)
            self.estate.published_by.append(
                {"versionId": row["id"], "maintainerId": publisher["id"]}
            )

    # ── random REQUIRES edges ───────────────────────────────────────────
    def _build_random_requires(self) -> None:
        """Wire package-to-package dependencies, strictly downward.

        Only the LATEST version of a package receives incoming edges from a
        given parent, which keeps the edge count proportional to packages
        rather than to versions squared.
        """
        seen: set[tuple[str, str]] = set()

        for package in self.estate.packages:
            name = package["name"]
            layer = package["layer"]
            if layer == 0:
                continue  # leaves have no dependencies, by definition

            # Higher layers declare more dependencies, as they do in reality.
            fanout = {1: (1, 3), 2: (2, 5), 3: (3, 7), 4: (4, 8), 5: (5, 10)}[layer]
            target_count = self.rng.randint(*fanout)

            candidates: list[str] = []
            for lower in range(layer):
                candidates.extend(self._random_pool[lower])
            if not candidates:
                continue

            targets = self.rng.sample(
                candidates, min(target_count, len(candidates))
            )

            for parent_version in self._versions_by_package[name]:
                for target in targets:
                    target_version = self._versions_by_package[target][-1]
                    key = (parent_version["id"], target_version["id"])
                    if key in seen:
                        continue
                    seen.add(key)
                    self.estate.requires.append(
                        {
                            "fromId": parent_version["id"],
                            "toId": target_version["id"],
                            "scope": "runtime",
                            "declaredRange": self._range_for(target_version),
                            "optional": self.rng.random() < 0.04,
                        }
                    )

    def _range_for(self, version_row: dict[str, Any]) -> str:
        prefix = self.rng.choice(["^", "^", "^", "~", ""])
        return f"{prefix}{version_row['version']}"

    # ── services ────────────────────────────────────────────────────────
    def _build_services(self) -> None:
        for slug, description, team_id, tier, internet_facing, language in C.SERVICE_SPECS:
            service_id = f"svc_{slug.replace('-', '_')}"
            self.estate.services.append(
                {
                    "id": service_id,
                    "name": slug,
                    "slug": slug,
                    "description": description,
                    "tier": tier,
                    "environment": "production",
                    "internetFacing": internet_facing,
                    "language": language,
                    "repoUrl": f"https://github.com/northwind/{slug}",
                    "lastDeployedAt": (
                        datetime(2026, 8, 5, tzinfo=timezone.utc)
                        - timedelta(days=self.rng.randint(0, 60))
                    ).isoformat().replace("+00:00", "Z"),
                    "directDependencyCount": 0,   # filled in _compute_derived_counters
                    "closureSize": 0,
                    "maxDepth": 0,
                }
            )
            self.estate.owns.append({"orgId": C.ORG_ID, "serviceId": service_id})
            self.estate.responsible_for.append(
                {"teamId": team_id, "serviceId": service_id, "since": "2023-01-01"}
            )

            if slug == F.CLEAN_SERVICE_SLUG:
                # Must come out genuinely clean, so the celebratory empty
                # state gets designed rather than assumed. Only leaf
                # packages that never carry an advisory.
                for dep_name in N.CLEAN_SERVICE_DEPS:
                    if dep_name not in self._versions_by_package:
                        continue
                    version_row = self._versions_by_package[dep_name][-1]
                    self.estate.depends_on.append(
                        {
                            "serviceId": service_id,
                            "versionId": version_row["id"],
                            "scope": "runtime",
                            "declaredRange": self._range_for(version_row),
                            "addedAt": "2024-06-01",
                        }
                    )
                continue

            self._wire_service_dependencies(service_id, language)

    def _wire_service_dependencies(self, service_id: str, language: str) -> None:
        ecosystem = "npm" if language == "typescript" else "pypi"
        direct_count = self.rng.randint(18, 34)

        candidates = [
            package["name"]
            for package in self.estate.packages
            if package["ecosystem"] == ecosystem
            and package["layer"] >= 1
            and package["name"] not in N.MANUALLY_WIRED
        ]
        if not candidates:
            candidates = [
                p["name"] for p in self.estate.packages
                if p["name"] not in N.MANUALLY_WIRED
            ]

        chosen = self.rng.sample(candidates, min(direct_count, len(candidates)))
        for name in chosen:
            version_row = self._versions_by_package[name][-1]
            self.estate.depends_on.append(
                {
                    "serviceId": service_id,
                    "versionId": version_row["id"],
                    # ~18% dev-only, so the runtime/dev toggle has something
                    # real to filter and the scope-diff query is meaningful.
                    "scope": "dev" if self.rng.random() < 0.18 else "runtime",
                    "declaredRange": self._range_for(version_row),
                    "addedAt": (
                        EPOCH.date() + timedelta(days=self.rng.randint(400, 3000))
                    ).isoformat(),
                }
            )

    # ── narrative chains ────────────────────────────────────────────────
    def _wire_narrative_chains(self) -> None:
        """Overlay the hand-wired chains that carry the fixture promises."""
        service_ids = {s["slug"]: s["id"] for s in self.estate.services}
        existing_depends = {
            (row["serviceId"], row["versionId"]) for row in self.estate.depends_on
        }
        existing_requires = {
            (row["fromId"], row["toId"]) for row in self.estate.requires
        }

        def link_service(service_slug: str, package: str, scope: str) -> None:
            version_row = self._versions_by_package[package][-1]
            version_id = N.vid(package)
            version_row = self._find_version(package, version_id)
            key = (service_ids[service_slug], version_row["id"])
            if key in existing_depends:
                return
            existing_depends.add(key)
            self.estate.depends_on.append(
                {
                    "serviceId": service_ids[service_slug],
                    "versionId": version_row["id"],
                    "scope": scope,
                    "declaredRange": self._range_for(version_row),
                    "addedAt": "2024-03-12",
                }
            )

        def link_versions(parent: str, child: str, scope: str) -> None:
            parent_row = self._find_version(parent, N.vid(parent))
            child_row = self._find_version(child, N.vid(child))
            key = (parent_row["id"], child_row["id"])
            if key in existing_requires:
                return
            existing_requires.add(key)
            self.estate.requires.append(
                {
                    "fromId": parent_row["id"],
                    "toId": child_row["id"],
                    "scope": scope,
                    "declaredRange": self._range_for(child_row),
                    "optional": False,
                }
            )

        for service_slug, chain, scope in N.CHAINS:
            link_service(service_slug, chain[0], scope)
            for parent, child in zip(chain, chain[1:], strict=False):
                link_versions(parent, child, scope)

        # Estate-wide advisory carrier and the choke point, wired one hop
        # beneath a directly-declared package so the lens reports real depth
        # rather than a wall of direct dependencies.
        for service_slug in N.COBALT_CRYPT_SERVICES:
            if service_slug in service_ids:
                link_service(service_slug, "cobalt-crypt", "runtime")

        for service_slug in N.TESSELLATE_SERVICES:
            if service_slug in service_ids:
                link_service(service_slug, "tessellate", "runtime")

    def _find_version(self, package: str, version_id: str) -> dict[str, Any]:
        for row in self._versions_by_package[package]:
            if row["id"] == version_id:
                return row
        raise KeyError(
            f"Pinned version {version_id} was not generated for {package!r}. "
            "FIXTURE_VERSIONS and the semver walk have drifted apart."
        )

    # ── advisories ──────────────────────────────────────────────────────
    def _build_advisories(self) -> None:
        used_ids: set[str] = set()

        # 1. Fixture advisories — exact ids, severities and affected ranges.
        for fixture in F.ADVISORY_FIXTURES:
            used_ids.add(fixture["id"])
            self.estate.advisories.append(
                {
                    "id": fixture["id"],
                    "summary": fixture["summary"],
                    "details": fixture["note"],
                    "severity": fixture["severity"],
                    "cvssScore": fixture["cvssScore"],
                    "cvssVector": "",
                    "publishedAt": fixture["publishedAt"],
                    "exploitKnown": fixture["exploitKnown"],
                    "referenceUrl": fixture["referenceUrl"],
                }
            )
            self.estate.classified_as.append(
                {"advisoryId": fixture["id"], "weaknessId": fixture["cwe"]}
            )
            self._attach_advisory(
                fixture["id"],
                fixture["package"],
                fixture["introducedIn"],
                fixture["fixedIn"],
            )

        # 2. Generated advisories over the rest of the estate.
        eligible = [
            package["name"]
            for package in self.estate.packages
            if package["name"] not in N.MANUALLY_WIRED
            and package["name"] not in N.CLEAN_SERVICE_DEPS
        ]

        counter = 0
        while len(self.estate.advisories) < 120:
            counter += 1
            package_name = self.rng.choice(eligible)
            severity = self._weighted_choice(
                [(band[0], band[3]) for band in C.SEVERITY_BANDS]
            )
            low, high = next(
                (b[1], b[2]) for b in C.SEVERITY_BANDS if b[0] == severity
            )
            template, cwe = self.rng.choice(C.ADVISORY_SUMMARIES)

            advisory_id = self._fictional_ghsa(counter)
            if advisory_id in used_ids:
                continue
            used_ids.add(advisory_id)

            published = EPOCH + timedelta(days=self.rng.randint(400, 3100))
            versions = self._versions_by_package[package_name]
            start = self.rng.randrange(0, max(1, len(versions) - 1))
            # ~5% have no fix, forcing the mitigation-only UI state.
            fixed_index = (
                None if self.rng.random() < 0.05
                else self.rng.randrange(start + 1, len(versions))
                if start + 1 < len(versions)
                else None
            )

            self.estate.advisories.append(
                {
                    "id": advisory_id,
                    "summary": template.format(pkg=package_name),
                    "details": "",
                    "severity": severity,
                    "cvssScore": round(self.rng.uniform(low, high), 1),
                    "cvssVector": "",
                    "publishedAt": published.isoformat().replace("+00:00", "Z"),
                    "exploitKnown": self.rng.random() < 0.12,
                    "referenceUrl": "",
                }
            )
            self.estate.classified_as.append(
                {"advisoryId": advisory_id, "weaknessId": cwe}
            )

            for index in range(start, fixed_index if fixed_index else len(versions)):
                self.estate.affected_by.append(
                    {
                        "versionId": versions[index]["id"],
                        "advisoryId": advisory_id,
                        "introducedIn": versions[start]["version"],
                        "fixedIn": (
                            versions[fixed_index]["version"] if fixed_index else None
                        ),
                        "isWithdrawn": False,
                    }
                )

    def _fictional_ghsa(self, counter: int) -> str:
        """A correctly-formatted but clearly invented GHSA identifier.

        Attaching a REAL advisory id to a fictional package would be
        actively misleading, so generated advisories never reuse one.
        """
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
        parts = [
            "".join(self.rng.choice(alphabet) for _ in range(4)) for _ in range(3)
        ]
        return f"GHSA-{parts[0]}-{parts[1]}-{parts[2]}"

    def _attach_advisory(
        self, advisory_id: str, package: str, introduced: str, fixed: str | None
    ) -> None:
        versions = self._versions_by_package.get(package)
        if not versions:
            raise KeyError(f"Advisory {advisory_id} targets unknown package {package!r}")

        def as_tuple(value: str) -> tuple[int, int, int]:
            parts = value.split(".")
            return (int(parts[0]), int(parts[1]), int(parts[2]))

        low = as_tuple(introduced)
        high = as_tuple(fixed) if fixed else None

        attached = 0
        for row in versions:
            current = (row["major"], row["minor"], row["patch"])
            if current < low:
                continue
            if high and current >= high:
                continue
            attached += 1
            self.estate.affected_by.append(
                {
                    "versionId": row["id"],
                    "advisoryId": advisory_id,
                    "introducedIn": introduced,
                    "fixedIn": fixed,
                    "isWithdrawn": False,
                }
            )

        if attached == 0:
            raise ValueError(
                f"Advisory {advisory_id} matched no version of {package!r} "
                f"in range [{introduced}, {fixed}). The generated semver walk "
                "and the fixture range have drifted apart."
            )

    # ── derived counters ────────────────────────────────────────────────
    def _compute_derived_counters(self) -> None:
        """Fill the three denormalised counters on Service.

        Single writer, by design: request handlers never write these.
        docs/Schema.md §3.3
        """
        edges: dict[str, list[str]] = {}
        for row in self.estate.requires:
            edges.setdefault(row["fromId"], []).append(row["toId"])

        direct: dict[str, list[str]] = {}
        for row in self.estate.depends_on:
            direct.setdefault(row["serviceId"], []).append(row["versionId"])

        for service in self.estate.services:
            roots = direct.get(service["id"], [])
            service["directDependencyCount"] = len(roots)

            seen: set[str] = set()
            frontier = list(roots)
            depth = 0
            while frontier and depth < 8:
                depth += 1
                nxt: list[str] = []
                for version_id in frontier:
                    if version_id in seen:
                        continue
                    seen.add(version_id)
                    nxt.extend(edges.get(version_id, []))
                frontier = [v for v in nxt if v not in seen]

            service["closureSize"] = len(seen)
            service["maxDepth"] = depth

    # ── helpers ─────────────────────────────────────────────────────────
    def _weighted_choice(self, weighted: list[tuple[Any, int]]) -> Any:
        population = [item for item, _ in weighted]
        weights = [weight for _, weight in weighted]
        return self.rng.choices(population, weights=weights, k=1)[0]


def generate_estate(seed: int = RNG_SEED) -> Estate:
    return EstateGenerator(seed).generate()
