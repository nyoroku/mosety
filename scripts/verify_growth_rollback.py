"""Rehearse this release on a disposable online backup. Never migrate the supplied source."""

import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
APPS = ("accommodation", "bookings", "content", "core", "seo", "tours")


def evidence():
    source = ROOT / "db.sqlite3"
    with tempfile.TemporaryDirectory(prefix="mosety-rollback-") as folder:
        target = Path(folder) / "copy.sqlite3"
        with (
            sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as original,
            sqlite3.connect(target) as copy,
        ):
            original.backup(copy)
        original.close()
        copy.close()
        os.environ["MOSETY_DATABASE_PATH"] = str(target)
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "boats.settings")
        import django

        django.setup()
        from django.core.management import call_command
        from django.db import connection

        if Path(connection.settings_dict["NAME"]).resolve() != target.resolve():
            raise RuntimeError("The active database must be the disposable copy.")
        with connection.cursor() as cursor:

            def migration_state():
                cursor.execute("SELECT app,name FROM django_migrations ORDER BY app,name")
                return cursor.fetchall()

            initial = migration_state()
            tables = [
                t
                for t in connection.introspection.table_names()
                if t.startswith(
                    (
                        "accommodation_",
                        "bookings_",
                        "content_",
                        "core_",
                        "seo_",
                        "tours_",
                        "blog_",
                        "resources_",
                    )
                )
            ]
            columns = {
                t: [x.name for x in connection.introspection.get_table_description(cursor, t)]
                for t in tables
            }

            def fingerprint():
                sums = {}
                for table, names in columns.items():
                    fields = ", ".join(connection.ops.quote_name(n) for n in names)
                    cursor.execute(
                        "SELECT "
                        + fields
                        + " FROM "
                        + connection.ops.quote_name(table)
                        + " ORDER BY 1"
                    )
                    h = hashlib.sha256()
                    for row in cursor:
                        h.update(repr(row).encode("utf8"))
                    sums[table] = h.hexdigest()
                return sums

            before = fingerprint()
        call_command("migrate", interactive=False, verbosity=0)
        with connection.cursor() as cursor:
            after_forward = fingerprint()
            released = migration_state()
        for app in APPS:
            versions = [name for label, name in initial if app == label]
            call_command(
                "migrate",
                app,
                max(versions) if versions else "zero",
                interactive=False,
                verbosity=0,
            )
        with connection.cursor() as cursor:
            after_reverse = fingerprint()
            reverted = migration_state()
            cursor.execute("PRAGMA integrity_check")
            integrity = cursor.fetchone()[0]
        connection.close()
        report = dict(
            database="disposable SQLite online backup",
            apps=list(APPS),
            original_business_tables=len(tables),
            release_migrations=[list(m) for m in released if m not in initial],
            original_columns_equal_after_forward=before == after_forward,
            original_columns_equal_after_reverse=before == after_reverse,
            migration_graph_restored=initial == reverted,
            sqlite_integrity=integrity,
        )
        if not (
            before == after_forward == after_reverse and initial == reverted and integrity == "ok"
        ):
            raise RuntimeError(report)
        return report


if __name__ == "__main__":
    result = evidence()
    (ROOT / "docs/seo/rollback-rehearsal.json").write_text(
        json.dumps(result, indent=2), encoding="utf8"
    )
    print(json.dumps(result, indent=2))
