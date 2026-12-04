"""Replay the previous release, stage the expansion, and validate without touching the source DB."""

import io
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run(folder):
    database = Path(folder) / "rehearsal.sqlite3"
    with closing(sqlite3.connect((ROOT / "db.sqlite3").as_uri() + "?mode=ro", uri=True)) as src:
        with closing(sqlite3.connect(database)) as dst:
            src.backup(dst)
    os.environ["MOSETY_DATABASE_PATH"] = str(database)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "boats.settings")
    import django

    django.setup()
    from django.core.management import call_command
    from django.db import connection
    from django.test import Client
    from tours.models import Tour, PriceTier
    from tours.listings import ActivityListing
    from bookings.models import BookingLead
    from core.models import SiteSettings

    def command(name, *args, **kwargs):
        result = io.StringIO()
        call_command(name, *args, stdout=result, stderr=io.StringIO(), **kwargs)
        return result.getvalue()

    def snapshot():
        return (
            list(
                Tour.objects.order_by("pk").values(
                    "pk", "slug", "is_active", "min_guests", "max_guests"
                )
            ),
            list(
                PriceTier.objects.order_by("pk").values(
                    "pk", "tour_id", "amount_kes", "resident_type", "is_active"
                )
            ),
            list(
                BookingLead.objects.order_by("pk").values_list("pk", "reference", "estimated_total")
            ),
        )

    try:
        command("migrate", interactive=False, verbosity=0)
        command("stage_editorial", apply=True)
        command("stage_activity_candidates", apply=True)
        command("publish_growth", apply=True)
        old = snapshot()
        base = SiteSettings.get_solo().base_url.rstrip("/")
        client = Client(HTTP_HOST=base.split("://", 1)[1])
        before = client.get("/sitemap.xml", secure=True).content
        command("stage_activity_expansion", apply=True)
        count = ActivityListing.objects.filter(catalogue_scope=True).count()
        second = command("stage_activity_expansion", apply=True)
        assert snapshot() == old
        assert count == ActivityListing.objects.filter(catalogue_scope=True).count() == 20
        assert second.count("already staged") == 13
        assert (
            ActivityListing.objects.filter(
                candidate_key__in=["M09", "M10", "M13"], selected_rate__isnull=False
            ).count()
            == 3
        )
        after = client.get("/sitemap.xml", secure=True).content
        assert before == after
        urls = [node.text for node in ElementTree.fromstring(after).findall(".//{*}loc")]
        checks = {}
        for tour in Tour.objects.filter(is_active=True):
            public = client.get(tour.get_absolute_url(), secure=True)
            book = client.get(f"/book/{tour.slug}/", secure=True)
            assert public.status_code == book.status_code == 200
            checks[tour.get_absolute_url()] = {
                "detail": public.status_code,
                "enquiry": book.status_code,
            }
        assert len(checks) == 7
        docs = ROOT / "docs/seo"
        worksheet = json.loads(command("export_google_activities", format="json"))
        assert worksheet == []
        (docs / "activity-expansion-ready.json").write_text("[]\n", encoding="utf8")
        (docs / "activity-expansion-ready.csv").write_text(
            command("export_google_activities", format="csv"), encoding="utf8", newline=""
        )
        (docs / "activity-expansion-readiness.json").write_text(
            command("check_tour_readiness"), encoding="utf8"
        )
        command("migrate", "bookings", "0007", interactive=False, verbosity=0)
        command("migrate", "tours", "0004", interactive=False, verbosity=0)
        assert snapshot() == old
        with connection.cursor() as cursor:
            assert cursor.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        connection.close()
    return {
        "catalogue": 20,
        "expansion_briefs": 13,
        "second_seed": "no duplicate rows",
        "original_prices": len(old[1]),
        "existing_bookings_preserved": True,
        "original_tours": checks,
        "public_sitemap_unchanged": True,
        "sitemap_urls": len(urls),
        "verified_existing_option_links": 3,
        "ready_exports": 0,
        "schema_rollback": "preserved original tours, rate rows and enquiries; integrity ok",
    }


if __name__ == "__main__":
    with TemporaryDirectory(prefix="mosety-expansion-rehearsal-") as folder:
        result = run(folder)
    evidence = json.dumps(result, indent=2) + "\n"
    (ROOT / "docs/seo/activity-expansion-rehearsal.json").write_text(evidence, encoding="utf8")
    print(evidence)
