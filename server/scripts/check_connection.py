"""Phase 1.1 gate: prove we can reach CognoDB before writing anything else.

    python scripts/check_connection.py

Reports each failure mode distinctly, because "wrong password" and "instance
asleep" need completely different responses from you.
"""

from __future__ import annotations

import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from neo4j import GraphDatabase  # noqa: E402
from neo4j.exceptions import AuthError, ConfigurationError, ServiceUnavailable  # noqa: E402

from app.config import get_settings  # noqa: E402


def main() -> int:
    try:
        settings = get_settings()
    except Exception as exc:
        print("✗ Configuration error\n")
        print(f"  {exc}\n")
        print("  Check server/.env against server/.env.example.")
        return 2

    print(f"  URI       {settings.redacted_uri}")
    print(f"  User      {settings.cognodb_user}")
    print(f"  Database  {settings.cognodb_database}")
    print(f"  Password  {'set (' + str(len(settings.cognodb_password.get_secret_value())) + ' chars)' if settings.cognodb_password.get_secret_value() else 'MISSING'}")
    print()

    if not settings.cognodb_password.get_secret_value():
        print("✗ COGNODB_PASSWORD is empty.")
        print("  It is shown exactly once at instance creation.")
        print("  If lost, rotate it in the CognoDB console.")
        return 2

    driver = GraphDatabase.driver(
        settings.cognodb_uri,
        auth=(settings.cognodb_user, settings.cognodb_password.get_secret_value()),
        connection_acquisition_timeout=settings.connection_acquisition_timeout,
    )

    try:
        started = perf_counter()
        driver.verify_connectivity()
        connect_ms = round((perf_counter() - started) * 1000, 1)
        print(f"✓ Connected                    {connect_ms} ms")

        started = perf_counter()
        records, _, _ = driver.execute_query(
            "RETURN 1 AS ok",
            database_=settings.cognodb_database,
        )
        query_ms = round((perf_counter() - started) * 1000, 1)
        print(f"✓ Query round trip             {query_ms} ms   (RETURN 1 -> {records[0]['ok']})")

        # What is already in there? Should be 0/0 on a fresh instance.
        records, _, _ = driver.execute_query(
            "MATCH (n) RETURN count(n) AS nodes",
            database_=settings.cognodb_database,
        )
        nodes = records[0]["nodes"]
        records, _, _ = driver.execute_query(
            "MATCH ()-[r]->() RETURN count(r) AS rels",
            database_=settings.cognodb_database,
        )
        rels = records[0]["rels"]
        print(f"✓ Current contents             {nodes} nodes, {rels} relationships")

        # Confirm the server speaks a Bolt version we expect.
        records, _, _ = driver.execute_query(
            "CALL dbms.components() YIELD name, versions, edition "
            "RETURN name, versions, edition",
            database_=settings.cognodb_database,
        )
        for rec in records:
            print(f"✓ Server                       {rec['name']} {rec['versions']} ({rec['edition']})")

    except AuthError:
        print("✗ Authentication failed\n")
        print(f"  The database rejected user '{settings.cognodb_user}'.")
        print("  • The username is 'cognodb' — check for a typo.")
        print("  • The password is shown exactly once; rotate it in the console if lost.")
        return 1
    except ConfigurationError as exc:
        print(f"✗ Configuration error\n\n  {exc}")
        return 1
    except (ServiceUnavailable, OSError) as exc:
        print("✗ Cannot reach the instance\n")
        print(f"  {type(exc).__name__}: {exc}\n")
        print("  • Is the instance running in console.cognodb.com?")
        print("  • Free instances can sleep — open the console to wake it.")
        print("  • Check the URI host is exactly as shown in the console.")
        return 1
    except Exception as exc:  # noqa: BLE001
        # dbms.components() may not be exposed on a managed tier; that is not fatal.
        if "dbms.components" in str(exc):
            print("  (server version not exposed on this tier — not a problem)")
        else:
            print(f"✗ Unexpected: {type(exc).__name__}: {exc}")
            return 1
    finally:
        driver.close()

    print("\n  Connection verified. Phase 1.1 complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
