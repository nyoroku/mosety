import csv
import io
import json
from datetime import timedelta
from pathlib import Path
from xml.etree import ElementTree

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from bs4 import BeautifulSoup

from bookings.models import BookingLead
from core.models import SiteSettings
from content.models import GuideArticle, Testimonial
from resources.models import GuidePage, ResourceCategory
from tours.models import Tour, PriceTier
from tours.listings import ActivityListing, TourPhoto, export_listings


class GrowthJourneyTests(TestCase):
    def setUp(self):
        self.site = SiteSettings.get_solo()
        self.tour = Tour.objects.create(
            name="Fixture safari",
            slug="hippo-bird-safari",
            summary="Fixture circuit",
            description="A lake circuit.",
            schedule="Fixture window",
            accessibility="Fixture boarding",
            operating_evidence="Fixture",
            operating_reviewed_on=timezone.localdate(),
        )
        self.tier = PriceTier.objects.create(
            tour=self.tour,
            amount_kes=3500,
            verified_on=timezone.localdate(),
            mandatory_fees="No extra fee for this fixture.",
            source_record="Fixture approval",
        )
        self.today = timezone.localdate()

    def test_resource_canonical_and_noindex_apply_to_full_html(self):
        category = ResourceCategory.objects.create(name="Guides", slug="guides")
        page = GuidePage.objects.create(
            category=category, title="Held", slug="held", allow_indexing=False
        )
        soup = BeautifulSoup(
            self.client.get(
                page.get_absolute_url() + "?utm_medium=test", HTTP_HOST="preview.example"
            ).content,
            "html.parser",
        )
        self.assertEqual(
            soup.select_one("link[rel=canonical]")["href"],
            self.site.base_url + page.get_absolute_url(),
        )
        self.assertIn("noindex", soup.select_one("meta[name=robots]")["content"])
        self.assertNotContains(self.client.get("/sitemap.xml"), page.get_absolute_url())

    def test_sitemap_index_matches_aggregate_and_only_canonical_urls(self):
        self.tour.canonical_override = self.tour.get_absolute_url()
        self.tour.save()

        def locs(path):
            return [
                n.text
                for n in ElementTree.fromstring(self.client.get(path).content).findall(".//{*}loc")
            ]

        urls = [
            url
            for group in locs("/sitemaps/index.xml")
            for url in locs(group.removeprefix(self.site.base_url))
        ]
        self.assertEqual(set(urls), set(locs("/sitemap.xml")))
        self.assertEqual(len(urls), len(set(urls)))
        self.assertIn(self.site.base_url + self.tour.get_absolute_url(), urls)
        self.assertEqual(self.client.get("/sitemaps/missing.xml").status_code, 404)

    def test_alias_preserves_query_and_fragments_are_isolated(self):
        response = self.client.get(
            "/prices/?utm_medium=activities", HTTP_HOST="mosetyboatridesnaivasha.co.ke"
        )
        self.assertEqual(response.status_code, 301)
        self.assertEqual(
            response["Location"], self.site.base_url + "/prices/?utm_medium=activities"
        )
        for hx in ("true", "false"):
            response = self.client.get("/prices/estimate/", HTTP_HX_REQUEST=hx)
            self.assertIn("HX-Request", response["Vary"])
            self.assertIn("noindex", response["X-Robots-Tag"])

    def test_internal_operations_require_staff(self):
        self.client.force_login(get_user_model().objects.create_user(username="visitor"))
        for path in (
            "/dashboard/",
            "/dashboard/add-sale/",
            "/dashboard/add-expense/",
            "/loyalty/api/manual-signup/",
            "/crew/dashboard/",
        ):
            self.assertEqual(self.client.get(path).status_code, 302)

    def test_quote_and_enquiry_use_same_headcount(self):
        self.client.get(
            self.tour.get_absolute_url(),
            {"utm_source": "google", "utm_medium": "activities", "utm_content": "mosety-t01"},
        )
        params = dict(tour=self.tour.pk, booking_type="PRIVATE", adults=6, children=2)
        self.assertContains(
            self.client.get("/prices/estimate/", dict(tour_id=self.tour.pk, adults=6, children=2)),
            "7,000",
        )
        resp = self.client.post(
            "/book/",
            dict(
                **params,
                trip_date=self.today + timedelta(days=3),
                preferred_time="Mid-Morning (08:30 - 11:30)",
                name="Test traveller",
                phone="+254700000001",
            ),
            HTTP_HX_REQUEST="true",
        )
        self.assertContains(resp, "Booking Request Received")
        lead = BookingLead.objects.get()
        self.assertEqual(
            (lead.estimated_total, lead.party_size, lead.utm_content), (7000, 8, "mosety-t01")
        )
        self.assertIsNone(lead.first_confirmed_at)
        lead.status = "CONFIRMED"
        lead.save(update_fields=["status"])
        stamp = lead.first_confirmed_at
        lead.save()
        lead.refresh_from_db()
        self.assertEqual(stamp, lead.first_confirmed_at)

    def test_expired_or_unverified_currency_not_advertised(self):
        PriceTier.objects.create(
            tour=self.tour, amount_kes=1, amount_usd=1, valid_until=self.today - timedelta(days=1)
        )
        self.assertEqual(self.tour.private_tier.pk, self.tier.pk)
        self.assertIsNone(self.tour.starting_price_usd)
        self.assertNotContains(self.client.get(self.tour.get_absolute_url()), "gyg-currency-switch")
        self.assertEqual(
            self.client.get("/prices/estimate/", {"tour_id": "9999999"}).status_code, 400
        )

    def test_anonymous_draft_visibility_and_editorial_preview(self):
        draft = GuideArticle.objects.create(
            title="Private working copy", slug="pending", is_active=False
        )
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)
        url = f"/admin/content/guidearticle/{draft.pk}/preview/"
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(
            get_user_model().objects.create_superuser(username="editor", password="test-only")
        )
        resp = self.client.get(url)
        self.assertContains(resp, draft.title)
        self.assertIn("noindex", resp["X-Robots-Tag"])

    def test_answers_use_current_tier_and_visible_schema(self):
        soup = BeautifulSoup(self.client.get("/questions/").content, "html.parser")
        decisions = soup.select("section[aria-labelledby=decisions] details")
        self.assertEqual(len(decisions), 20)
        self.assertIn("3,500", decisions[0].get_text())
        faq = next(
            json.loads(s.string)
            for s in soup.select('script[type="application/ld+json"]')
            if json.loads(s.string).get("@type") == "FAQPage"
        )
        for item in faq["mainEntity"]:
            self.assertIn(item["acceptedAnswer"]["text"], soup.get_text(" ", strip=True))

    def test_feedback_needs_permission_evidence(self):
        review = Testimonial.objects.create(
            display_name="Test guest", review_text="A memorable test ride", verified_import=True
        )
        self.assertNotContains(self.client.get("/reviews/"), review.review_text)
        review.publication_evidence = "Fixture permission record"
        review.save()
        self.assertContains(self.client.get("/reviews/"), review.review_text)

    def test_candidate_staging_is_idempotent_and_does_not_publish(self):
        out = io.StringIO()
        call_command("stage_activity_candidates", stdout=out)
        self.assertFalse(ActivityListing.objects.exists())
        call_command("stage_activity_candidates", apply=True, stdout=out)
        call_command("stage_activity_candidates", apply=True, stdout=out)
        self.assertEqual(ActivityListing.objects.count(), 20)
        self.assertEqual(Tour.objects.count(), 1)
        self.assertEqual(json.loads(call_command("export_google_activities", stdout=out)), [])
        obj = ActivityListing.objects.first()
        obj.status = "published"
        with self.assertRaises(ValidationError):
            obj.save()

    def test_ready_only_export_and_invalidation_after_price_change(self):
        call_command("stage_activity_candidates", apply=True, stdout=io.StringIO())
        obj = ActivityListing.objects.get(activity_id="mosety-t01")
        # A real file in isolated temporary storage represents an owner-cleared fixture.
        from tempfile import TemporaryDirectory
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image

        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            pixels = io.BytesIO()
            Image.new("RGB", (4, 4), "green").save(pixels, "PNG")
            TourPhoto.objects.create(
                tour=self.tour,
                image=SimpleUploadedFile("fixture.png", pixels.getvalue()),
                alt="Fixture landscape",
                caption="Fixture",
                rights="Test fixture",
                approved=True,
            )
            obj.blockers = ""
            obj.availability = "On request for fixture dates."
            obj.public_check = "Fixture URL verification."
            obj.mandatory_fees = self.tier.mandatory_fees
            obj.approval_evidence = "Fixture operational approval"
            obj.reviewed_at = self.today
            obj.title = "=Fixture export"
            for state in ("awaiting_approval", "content_ready", "google_ready"):
                obj.status = state
                obj.save()
            self.assertTrue(obj.ready)
            exported_json = json.loads(
                call_command("export_google_activities", stdout=io.StringIO())
            )
            self.assertEqual([row["activity_id"] for row in exported_json], [obj.activity_id])
            exported = list(csv.DictReader(io.StringIO(export_listings([obj], "csv"))))[0]
            self.assertEqual(exported["title"], "'=Fixture export")
            self.assertIn("utm_content=mosety-t01", exported["tracking_url"])
            self.assertEqual(
                self.client.get(
                    exported["booking_url"].removeprefix(self.site.base_url)
                ).status_code,
                200,
            )
            self.assertContains(self.client.get(self.tour.get_absolute_url()), "Fixture landscape")
            obj.status = "submitted"
            with self.assertRaises(ValidationError):
                obj.save()
            self.tier.amount_kes = 5000
            self.tier.save()
            self.assertFalse(ActivityListing.objects.get(pk=obj.pk).ready)

    def test_editorial_deliverables_cover_the_approved_map(self):
        root = Path(settings.BASE_DIR) / "docs/seo"
        with (root / "KEYWORD_MAPPING.csv").open(encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["asset"]]
        self.assertEqual(len(rows), 40)
        self.assertEqual(len({r["primary_url"] for r in rows}), 40)
        for row in rows:
            draft = (root / "editorial" / (row["asset"] + ".md")).read_text(encoding="utf-8")
            self.assertIn(row["primary_url"], draft)
            self.assertIn("## Editorial record", draft)
            self.assertIn("/book/", draft)
            self.assertGreater(len(draft.split("## Editorial record")[0].split()), 95)
        self.assertEqual(
            (root / "HOTEL_AREA_GUIDES.md").read_text(encoding="utf-8").count("### "), 10
        )

    def test_private_editorial_queue_keeps_existing_pages_and_edits(self):
        from content.editorial import EditorialRevision

        article = GuideArticle.objects.create(
            title="Original", slug="hippo-viewing-guide-naivasha", body="Prior content"
        )
        call_command("stage_editorial", apply=True, stdout=io.StringIO())
        self.assertEqual(EditorialRevision.objects.count(), 41)
        revision = EditorialRevision.objects.get(asset_id="A17")
        self.assertEqual(revision.article, article)
        revision.manuscript = "Editor's working copy"
        revision.save()
        call_command("stage_editorial", apply=True, stdout=io.StringIO())
        revision.refresh_from_db()
        self.assertEqual(revision.manuscript, "Editor's working copy")
        revision.status = "approved"
        with self.assertRaises(ValidationError):
            revision.full_clean()
        article.refresh_from_db()
        self.assertEqual(article.body, "Prior content")
        self.assertNotContains(self.client.get("/sitemap.xml"), "editorialrevision")

    def test_travel_date_selects_rate_and_supports_no_js_estimate(self):
        self.tier.valid_until = self.today
        self.tier.save()
        tomorrow = self.today + timedelta(days=1)
        PriceTier.objects.create(tour=self.tour, amount_kes=8000, valid_from=tomorrow)
        result = self.client.get(
            "/prices/estimate/", dict(trip_date=tomorrow.isoformat(), adults=8)
        )
        self.assertContains(result, "16,000")
        self.assertContains(result, "<h1>")
        self.assertIn("noindex", result["X-Robots-Tag"])

    def test_hotel_enquiry_prefills_only_an_enquiry(self):
        result = self.client.get("/book/", {"request": "hotel", "property": "Example Lodge"})
        self.assertEqual(
            result.context["form"].initial["notes"],
            "Please confirm pickup options from Example Lodge.",
        )
        self.assertFalse(BookingLead.objects.exists())

    def test_audit_dashboard_requires_permission_and_does_not_crawl(self):
        from seo.health import AuditRun

        run = AuditRun.objects.create(source="fixture.csv", metrics={"in_sitemap": 8})
        url = f"/admin/seo/auditrun/{run.pk}/change/"
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(
            get_user_model().objects.create_superuser(username="auditor", password="fixture-only")
        )
        self.assertContains(self.client.get(url), "fixture.csv")
        self.assertEqual(AuditRun.objects.count(), 1)

    def test_legacy_booking_persists_for_html_and_htmx(self):
        from bookings.models import Booking, Tour as LegacyTour

        tour = LegacyTour.objects.create(
            name="Legacy trip",
            slug="legacy-trip",
            duration_hours=1,
            price_resident=1500,
            price_international=25,
            max_people=7,
        )
        url = f"/bookings/{tour.slug}/book/"
        self.assertEqual(self.client.get(url).status_code, 200)
        data = dict(
            customer_name="Fixture traveller",
            customer_email="test@example.org",
            customer_phone="+254700000001",
            number_of_people=2,
            visitor_type="RESIDENT",
            currency="KES",
        )
        html = self.client.post(url, data)
        self.assertEqual(html.status_code, 302)
        fragment = self.client.post(url, data, HTTP_HX_REQUEST="true")
        self.assertEqual(fragment.status_code, 200)
        self.assertEqual(
            list(Booking.objects.filter(tour=tour).values_list("total_price", flat=True)),
            [3000, 3000],
        )
        self.assertEqual(self.client.get("/bookings/booking-success/").status_code, 200)

    def test_invalid_htmx_enquiry_returns_one_form_without_page_chrome(self):
        response = self.client.post("/book/", {}, HTTP_HX_REQUEST="true")
        self.assertContains(response, "Please check these entries")
        self.assertNotContains(response, "<!doctype html>")
        self.assertEqual(response.content.count(b"<form "), 1)
        self.assertFalse(BookingLead.objects.exists())

    def test_admin_needs_operating_and_editorial_approval_to_activate(self):
        from tours.admin import TourPublicationForm
        from content.admin import ArticlePublicationForm
        for form_class in (TourPublicationForm, ArticlePublicationForm):
            form = form_class(data={"is_active": True})
            self.assertFalse(form.is_valid())
            self.assertIn("is_active", form.errors)
        # A normal change to an already active legacy record is still possible.
        form = TourPublicationForm(data={"is_active": True},instance=self.tour)
        form.is_valid()
        self.assertNotIn("is_active",form.errors)
