"""Seed CLI.

    python -m app.seed                 # load (idempotent, safe to re-run)
    python -m app.seed --reset --yes   # wipe first, then load
    python -m app.seed --verify-only   # assertions only, no writes
    python -m app.seed --dry-run       # generate in memory, print counts
"""

from __future__ import annotations

import argparse
import sys
import time

from neo4j import GraphDatabase

from app.config import get_settings
from app.core.logging import configure_logging
from app.seed.generator import generate_estate
from app.seed.loader import GraphLoader
from app.seed.verify import Verifier


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.seed")
    parser.add_argument(
        "--reset", action="store_true",
        help="DELETE every node and relationship before loading.",
    )
    parser.add_argument(
        "--yes", action="store_true",
        help="Skip the confirmation prompt for --reset.",
    )
    parser.add_argument("--verify-only", action="store_true", help="Run assertions only.")
    parser.add_argument("--dry-run", action="store_true", help="Generate in memory only.")
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(settings.log_level, settings.environment)

    # ── dry run needs no database at all ────────────────────────────────
    if args.dry_run:
        started = time.perf_counter()
        estate = generate_estate()
        counts = estate.counts()
        print(f"\n  Generated in {time.perf_counter() - started:.1f}s")
        print(f"  {counts['nodes']:,} nodes, {counts['relationships']:,} relationships\n")
        for name in (
            "teams", "licenses", "weaknesses", "maintainers", "packages",
            "versions", "services", "advisories", "depends_on", "requires",
            "superseded_by", "affected_by", "maintains", "licensed_under",
        ):
            print(f"    {name:<16} {len(getattr(estate, name)):>7,}")
        print()
        return 0

    driver = GraphDatabase.driver(
        settings.cognodb_uri,
        auth=(settings.cognodb_user, settings.cognodb_password.get_secret_value()),
        max_connection_pool_size=settings.max_connection_pool_size,
    )

    try:
        driver.verify_connectivity()
    except Exception as exc:  # noqa: BLE001
        print(f"\n  Cannot reach the database: {type(exc).__name__}")
        print(f"  {settings.redacted_uri}")
        print("  Run `python scripts/check_connection.py` to diagnose.\n")
        return 2

    try:
        loader = GraphLoader(driver, settings.cognodb_database)

        if args.verify_only:
            return 0 if Verifier(driver, settings.cognodb_database).run_all() else 1

        if args.reset:
            # Loud and explicit. Never the default.
            print(f"\n  RESET will delete EVERY node in {settings.redacted_uri}")
            if not args.yes:
                if input("  Type 'yes' to continue: ").strip().lower() != "yes":
                    print("  Aborted.\n")
                    return 1
            deleted = loader.reset()
            print(f"  Deleted {deleted:,} nodes.\n")

        started = time.perf_counter()

        print("  Generating estate...")
        estate = generate_estate()
        counts = estate.counts()
        print(f"  {counts['nodes']:,} nodes, {counts['relationships']:,} relationships\n")

        print("  Applying schema...")
        loader.apply_schema()

        print("  Loading nodes...")
        loader.load_nodes(estate)

        print("  Loading relationships...")
        loader.load_relationships(estate)

        elapsed = time.perf_counter() - started
        print(f"\n  Loaded {loader.written:,} rows in {elapsed:.1f}s")

        print("\n  Verifying...")
        ok = Verifier(driver, settings.cognodb_database).run_all()
        return 0 if ok else 1

    finally:
        driver.close()


if __name__ == "__main__":
    sys.exit(main())
