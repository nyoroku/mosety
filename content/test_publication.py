import io
import json
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

from content.editorial import EditorialRevision
from content.models import GuideArticle
from content.publication import compile_guide
from tours.listings import ActivityListing
from tours.models import PriceTier, Tour


class GuideMarkupTests(SimpleTestCase):
    def test_manuscript_uses_safe_headings_and_strips_executable_markup(self):
        body = "A family can look out across Lake Naivasha before choosing the exact date. " * 9
        manuscript = f"# Plan a visit\n\n{body}\n\n[Prices](/prices/)\n\n[x](javascript:alert())\n\n<script>bad()</script>\n\n<h1>Duplicate heading</h1>"
        title, html, _ = compile_guide(manuscript, section=True)
        self.assertEqual(title, "Plan a visit")
        self.assertIn("<h2>Plan a visit</h2>", html)
        self.assertIn('href="/prices/"', html)
        for value in ("<h1>", "javascript:", "<script", "bad()"):
            self.assertNotIn(value, html)


class GrowthPublicationTests(TestCase):
    def setUp(self):
        root = Path(settings.BASE_DIR) / "docs" / "seo"
        rates = json.loads((root / "approved-publication-rates.json").read_text(encoding="utf8"))
        by_slug = {}
        for slug, label, amount, mode, resident, minimum, maximum in rates:
            if slug not in by_slug:
                by_slug[slug] = Tour.objects.create(slug=slug, name=slug.replace("-", " ").title())
            PriceTier.objects.create(
                tour=by_slug[slug],
                label=label,
                amount_kes=amount,
                pricing_mode=mode,
                resident_type=resident,
                min_guests=minimum,
                max_guests=maximum,
            )
        call_command("stage_editorial", apply=True, stdout=io.StringIO())
        call_command("stage_activity_candidates", apply=True, stdout=io.StringIO())

    def test_publishes_approved_pages_and_keeps_proposed_activities_private(self):
        self.assertNotContains(self.client.get("/accommodation/"), "Lake Oloiden accommodation")
        call_command("publish_growth", stdout=io.StringIO())
        self.assertFalse(EditorialRevision.objects.filter(status="published").exists())
        call_command("publish_growth", apply=True, stdout=io.StringIO())
        self.assertEqual(EditorialRevision.objects.filter(status="published").count(), 41)
        self.assertEqual(GuideArticle.objects.filter(is_active=True).count(), 32)
        self.assertEqual(Tour.objects.count(), 7)
        self.assertEqual(ActivityListing.objects.filter(status="draft").count(), 20)
        self.assertEqual(PriceTier.objects.exclude(source_record="").count(), 11)
        self.assertContains(self.client.get("/prices/"), "Boat-only planning estimate")
        self.assertContains(self.client.get("/prices/"), "Kenyan Resident")
        self.assertContains(self.client.get("/accommodation/"), "Lake Oloiden accommodation")
        self.assertContains(self.client.get("/boat-rides/groups-corporate/"), "guests per booking")
        self.assertContains(
            self.client.get("/boat-rides/groups-corporate/"), "Corporate team activities"
        )
        self.assertEqual(self.client.get("/journal/naivasha-without-a-car/").status_code, 404)
        original = GuideArticle.objects.get(slug="crocodiles-lake-naivasha-evidence")
        original.body += "<p>Owner follow-up edit</p>"
        original.save(update_fields=["body"])
        call_command("publish_growth", apply=True, stdout=io.StringIO())
        original.refresh_from_db()
        self.assertIn("Owner follow-up edit", original.body)

    def test_changed_rate_rolls_back_whole_batch(self):
        PriceTier.objects.filter(pk=PriceTier.objects.first().pk).update(amount_kes=1234)
        with self.assertRaisesMessage(CommandError, "differs from the approved snapshot"):
            call_command("publish_growth", apply=True, stdout=io.StringIO())
        self.assertFalse(EditorialRevision.objects.filter(status="published").exists())
        self.assertEqual(GuideArticle.objects.count(), 0)
