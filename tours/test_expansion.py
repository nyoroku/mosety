import io
import json
from datetime import timedelta
from decimal import Decimal
from tempfile import TemporaryDirectory
from uuid import uuid4

from PIL import Image
from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from bookings.models import BookingLead
from tours.expansion import prepare_landing
from tours.listings import ActivityListing, TourPhoto, eligible_records, export_listings
from tours.models import AddOn, PriceTier, Tour
from tours.pricing import quote_option


class ActivityExpansionTests(TestCase):
    def setUp(self):
        self.day = timezone.localdate()
        self.tour = Tour.objects.create(slug="hippo-bird-safari", name="Hippo and Bird Safari")
        self.rate = PriceTier.objects.create(
            tour=self.tour,
            label="Extended Private Boat (2 Hours)",
            amount_kes=6000,
            verified_on=self.day,
            source_record="Fixture approval",
        )
        call_command("stage_activity_expansion", stdout=io.StringIO(), stderr=io.StringIO())
        self.assertEqual(ActivityListing.objects.count(), 0)
        call_command(
            "stage_activity_expansion", apply=True, stdout=io.StringIO(), stderr=io.StringIO()
        )

    def test_twenty_candidates_preserve_parent_ids_and_edits(self):
        self.assertEqual(ActivityListing.objects.filter(catalogue_scope=True).count(), 20)
        self.assertEqual(ActivityListing.objects.exclude(candidate_key=None).count(), 13)
        self.assertFalse(ActivityListing.objects.get(activity_id="mosety-t20").catalogue_scope)
        self.assertEqual(Tour.objects.count(), 1)
        extended = ActivityListing.objects.get(candidate_key="M09")
        self.assertEqual(extended.activity_id, "mosety-t02")
        self.assertEqual(extended.selected_rate, self.rate)
        self.assertEqual(extended.variant_of, self.tour)
        extended.title = "Owner-edit fixture"
        extended.save()
        call_command(
            "stage_activity_expansion", apply=True, stdout=io.StringIO(), stderr=io.StringIO()
        )
        extended.refresh_from_db()
        self.assertEqual(extended.title, "Owner-edit fixture")
        self.assertEqual(ActivityListing.objects.filter(catalogue_scope=True).count(), 20)
        self.assertEqual(eligible_records(ActivityListing.objects.all()), [])

    def test_draft_preview_and_landing_are_not_public(self):
        listing = ActivityListing.objects.get(candidate_key="M18")
        draft = prepare_landing(listing)
        self.assertEqual(prepare_landing(listing).pk, draft.pk)
        self.assertFalse(draft.is_active)
        self.assertIsNone(draft.primary_price_tier)
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)
        self.assertNotContains(self.client.get("/sitemap.xml"), draft.get_absolute_url())
        preview = reverse("admin:tours_activitylisting_preview", args=[listing.pk])
        self.assertEqual(self.client.get(preview).status_code, 302)
        self.client.force_login(
            get_user_model().objects.create_superuser("editor", password="fixture")
        )
        response = self.client.get(preview)
        self.assertContains(response, "Internal rate proposal")
        self.assertContains(response, "Illustrative itinerary")
        self.assertIn("noindex", response["X-Robots-Tag"])
        with self.assertRaises(ValidationError):
            prepare_landing(ActivityListing.objects.get(candidate_key="M09"))

    def test_all_twenty_appear_in_the_main_catalogue_without_creating_offers(self):
        for slug in ('crescent-island', 'sunset-cruise', 'private-boat', 'family-boat-ride',
                     'photography-birding', 'groups-corporate'):
            Tour.objects.create(slug=slug, name=slug)
        response = self.client.get(reverse('tours:tour_list'), {'utm_source': 'fixture'})
        self.assertEqual(response.status_code, 200)
        soup = BeautifulSoup(response.content, 'html.parser')
        grid = soup.select_one('.gyg-card-grid')
        self.assertEqual(len(grid.find_all('article', recursive=False)), 20)
        self.assertContains(response, 'Showing 20 experiences')
        cards = grid.select('[data-activity]')
        self.assertEqual([card['data-activity'] for card in cards], [f'M{n:02}' for n in range(8, 21)])
        self.assertTrue(all('KES' in card.get_text() for card in cards))
        self.assertIn('Current boat rate', soup.select_one('[data-activity="M09"]').get_text())
        self.assertIn('Planning estimate', soup.select_one('[data-activity="M11"]').get_text())
        self.assertEqual(soup.select_one('[data-activity="M11"]')['data-filters'], 'adventure')
        self.assertTrue(soup.select_one('link[rel=canonical]')['href'].endswith('/boat-rides/'))
        sitemap = self.client.get('/sitemap.xml')
        self.assertContains(sitemap, '/boat-rides/</loc>', count=1)
        self.assertNotContains(sitemap, '/activities/</loc>')
        self.assertRedirects(self.client.get('/activities/?utm_source=fixture'),
                             '/boat-rides/?utm_source=fixture', status_code=301)
        self.assertEqual(eligible_records(ActivityListing.objects.all()), [])
        self.assertEqual(Tour.objects.count(), 7)

    def test_planning_enquiry_preserves_activity_without_creating_a_numeric_quote(self):
        url = reverse('book_lead')
        page = self.client.get(url, {'activity': 'M11'})
        self.assertContains(page, 'Request an Activity Quote')
        self.assertNotContains(page, 'name="tour"')
        data = {
            'activity': 'M11', 'request_key': page.context['form'].initial['request_key'],
            'name': 'Example traveller', 'phone': '+254700123456',
            'trip_date': self.day.isoformat(), 'preferred_time': 'Flexible', 'adults': 4,
            'notes': 'Please advise on bike sizes.', 'tour': self.tour.pk, 'option': self.rate.pk,
        }
        response = self.client.post(url, data)
        self.assertContains(response, 'Quote Request Received')
        lead = BookingLead.objects.get()
        self.assertIn('[M11]', lead.notes)
        self.assertIsNone(lead.tour_id)
        self.assertIsNone(lead.option_id)
        self.assertIsNone(lead.estimated_total)
        self.assertEqual(lead.quote_snapshot, {'planning_activity': 'M11'})
        self.assertContains(self.client.post(url, data, HTTP_HX_REQUEST='true'), lead.reference)
        self.assertEqual(BookingLead.objects.count(), 1)
        self.assertEqual(self.client.get(url, {'activity': 'M99'}).status_code, 404)

    def test_candidate_slug_and_key_cannot_be_reused(self):
        existing = ActivityListing.objects.get(candidate_key="M18")
        other = ActivityListing.objects.get(candidate_key="M16")
        other.candidate_slug = existing.candidate_slug
        with self.assertRaises(ValidationError):
            other.save()
        existing.candidate_key = "M99"
        with self.assertRaises(ValidationError):
            existing.save()

    def test_selected_pricing_adds_only_unbundled_charges_and_checks_limits(self):
        self.rate.charge_items = [
            {"name": "Admission", "amount": "500", "basis": "person", "included": False},
            {"name": "Fuel", "amount": "200", "basis": "boat", "included": True},
        ]
        self.rate.charges_confirmed = True
        self.rate.max_boats = 2
        self.rate.vehicle_capacity = 10
        self.rate.departure_times = ["09:00"]
        self.rate.pickup_zones = ["Karagita"]
        self.rate.save()
        extra = AddOn.objects.create(slug="fixture-water", name="Water", price_kes=150)
        extra.eligible_tours.add(self.tour)
        q = quote_option(
            self.rate, 8, self.day, selected_time="09:00", pickup_zone="Karagita", extras=[extra]
        )
        self.assertEqual(q["total_kes"], Decimal("16150"))
        self.assertEqual(q["snapshot"]["compulsory_kes"], "4000")
        for kwargs in ({"selected_time": "09:31"}, {"pickup_zone": "Unapproved zone"}):
            fields = {"selected_time": "09:00", "pickup_zone": "Karagita", **kwargs}
            with self.assertRaises(ValueError):
                quote_option(self.rate, 8, self.day, **fields)
        with self.assertRaises(ValueError):
            quote_option(self.rate, 11, self.day, selected_time="09:00", pickup_zone="Karagita")

    def test_group_minimum_and_per_person_totals(self):
        self.rate.pricing_mode = "PER_GROUP"
        self.rate.min_guests = 4
        self.rate.amount_kes = Decimal("3400")
        with self.assertRaises(ValueError):
            quote_option(self.rate, 3, self.day)
        self.assertEqual(quote_option(self.rate, 4, self.day)["total_kes"], 3400)
        self.rate.pricing_mode = "PER_PERSON"
        self.assertEqual(quote_option(self.rate, 4, self.day)["total_kes"], 13600)

    def test_booking_preserves_attribution_price_snapshot_and_idempotency(self):
        path = f"/book/{self.tour.slug}/"
        response = self.client.get(
            path,
            {
                "option": self.rate.pk,
                "utm_source": "google",
                "utm_medium": "activities",
                "utm_campaign": "mosety",
                "utm_content": self.tour.slug,
            },
        )
        self.assertEqual(response.context["form"].initial["option"], self.rate)
        data = dict(
            tour=self.tour.pk,
            option=self.rate.pk,
            booking_type="PRIVATE",
            adults=2,
            children=1,
            child_ages="8",
            trip_date=self.day + timedelta(days=1),
            preferred_time="Mid-Morning (08:30 - 11:30)",
            name="Fixture traveller",
            phone="+254700000001",
            request_key=str(uuid4()),
        )
        for _ in range(2):
            response = self.client.post(path, data)
            self.assertContains(response, "Booking Request Received")
        booking = BookingLead.objects.get()
        self.assertEqual(booking.option, self.rate)
        self.assertEqual(booking.estimated_total, 6000)
        self.assertEqual(booking.utm_campaign, "mosety")
        self.assertEqual(booking.quote_snapshot["headcount"], 3)
        self.assertEqual(booking.child_ages, [8])
        self.assertEqual(booking.status, "NEW")
        response = self.client.post(path, {**data, "adults": 3})
        self.assertContains(response, "already used")
        self.assertEqual(BookingLead.objects.count(), 1)

    def test_foreign_expired_and_age_ineligible_options_are_rejected(self):
        foreign = Tour.objects.create(slug="unrelated", name="Unrelated")
        tier = PriceTier.objects.create(
            tour=foreign, amount_kes=100, verified_on=self.day, source_record="Fixture"
        )
        data = dict(
            tour=self.tour.pk,
            booking_type="PRIVATE",
            adults=2,
            children=1,
            child_ages="4",
            trip_date=self.day + timedelta(days=1),
            preferred_time="Mid-Morning (08:30 - 11:30)",
            name="Fixture traveller",
            phone="+254700000001",
        )
        self.assertContains(
            self.client.post("/book/", {**data, "option": tier.pk}), "Select a valid choice"
        )
        self.rate.min_age = 6
        self.rate.save()
        self.assertContains(
            self.client.post("/book/", {**data, "option": self.rate.pk}), "Minimum age"
        )
        self.rate.valid_until = self.day
        self.rate.save()
        self.assertContains(
            self.client.post("/book/", {**data, "option": self.rate.pk}),
            "unavailable for the requested date",
        )
        self.assertFalse(BookingLead.objects.exists())

    def test_approved_distinct_product_exports_only_its_verified_total(self):
        listing = ActivityListing.objects.get(candidate_key="M18")
        tour = prepare_landing(listing)
        tour.is_active = True
        tour.noindex = False
        tour.schedule = "Fixture start window"
        tour.accessibility = "Fixture access review"
        tour.departure_location = "Fixture landing"
        tour.cancellation_policy = "Fixture cancellation terms"
        tour.operating_evidence = "Fixture owner approval"
        tour.operating_reviewed_on = self.day
        tour.save()
        rate = PriceTier.objects.create(
            tour=tour,
            amount_kes=8000,
            verified_on=self.day,
            source_record="Fixture rate",
            mandatory_fees="Fixture fee",
            charges_confirmed=True,
            charge_items=[
                {"name": "Fixture fee", "amount": "300", "basis": "booking", "included": False}
            ],
        )
        buffer = io.BytesIO()
        Image.new("RGB", (24, 24)).save(buffer, format="PNG")
        rate.charges_confirmed = False
        rate.save()
        self.assertIsNone(tour.primary_price_tier)
        with self.assertRaises(ValueError):
            quote_option(rate, 2, self.day)
        rate.charges_confirmed = True
        rate.save()
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = SimpleUploadedFile(
                "staff-fixture.png", buffer.getvalue(), content_type="image/png"
            )
            TourPhoto.objects.create(
                tour=tour,
                image=image,
                alt="Fixture boat",
                caption="Fixture",
                rights="Fixture permission record",
                approved=True,
                is_hero=True,
            )
            listing.refresh_from_db()
            listing.selected_rate = rate
            listing.title = tour.name
            listing.blockers = ""
            listing.availability = "Fixture enquiry window"
            listing.approval_evidence = "Fixture approval evidence"
            listing.public_check = "Fixture public checks"
            listing.mandatory_fees = rate.mandatory_fees
            listing.reviewed_at = self.day
            for state in ("awaiting_approval", "content_ready", "google_ready"):
                listing.status = state
                listing.save()
            records = eligible_records(ActivityListing.objects.all())
            self.assertEqual(records, [listing])
            payload = json.loads(export_listings(records, "json"))[0]
            self.assertEqual(payload["price"], "8300.00")
            self.assertIn("utm_campaign=mosety&", payload["tracking_booking_url"])
            self.assertIn(f"option={rate.pk}", payload["tracking_booking_url"])
            self.assertTrue(payload["image_urls"])
            self.assertIn("Itinerary", payload["full_description"])
            rate.charges_confirmed = False
            rate.save()
            self.assertEqual(eligible_records(ActivityListing.objects.all()), [])
