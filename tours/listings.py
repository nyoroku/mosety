"""Owner-reviewed activity records. Existing Tour and PriceTier remain the booking authority."""

import csv
import hashlib
import io
import json
from urllib.parse import urlencode

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.models import SiteSettings


from utils import OptimizedImageMixin


class TourPhoto(OptimizedImageMixin, models.Model):
    tour = models.ForeignKey("tours.Tour", related_name="gallery", on_delete=models.CASCADE)
    image = models.ImageField(
        upload_to="tours/gallery/", width_field="width", height_field="height"
    )
    webp_image = models.ImageField(upload_to="tours/gallery/webp/", blank=True, editable=False)
    webp_mobile = models.ImageField(upload_to="tours/gallery/webp/", blank=True, editable=False)

    def save(self, *args, **kwargs):
        if self.image and not self.image._committed:
            self.webp_image = ""
            self.webp_mobile = ""
        super().save(*args, **kwargs)
        if self.image and not self.webp_mobile:
            self.convert_to_webp()

    width = models.PositiveIntegerField(default=0, editable=False)
    height = models.PositiveIntegerField(default=0, editable=False)
    alt = models.CharField(max_length=220)
    caption = models.CharField(max_length=250)
    rights = models.CharField(max_length=200, help_text="Owner or licence record")
    approved = models.BooleanField(default=False)
    is_hero = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["tour"], condition=models.Q(is_hero=True), name="one_activity_hero_per_tour"
            )
        ]


class ActivityListing(models.Model):
    STATES = [
        (s, s.replace("_", " ").title())
        for s in (
            "draft",
            "awaiting_approval",
            "content_ready",
            "google_ready",
            "submitted",
            "published",
            "correction",
            "inactive",
        )
    ]
    TRANSITIONS = {
        "draft": {"awaiting_approval", "inactive"},
        "awaiting_approval": {"draft", "content_ready", "inactive"},
        "content_ready": {"awaiting_approval", "google_ready", "inactive"},
        "google_ready": {"submitted", "correction", "inactive"},
        "submitted": {"published", "correction", "inactive"},
        "published": {"correction", "inactive"},
        "correction": {"awaiting_approval", "inactive"},
        "inactive": {"draft"},
    }
    activity_id = models.SlugField(unique=True, help_text="Permanent identifier, e.g. mosety-t01")
    tour = models.OneToOneField(
        "tours.Tour", null=True, blank=True, on_delete=models.PROTECT, related_name="listing"
    )
    candidate_key = models.CharField(max_length=12, unique=True, null=True, blank=True)
    candidate_slug = models.SlugField(max_length=150, unique=True, null=True, blank=True)
    catalogue_scope = models.BooleanField(default=True)
    candidate_profile = models.JSONField(default=dict, blank=True)
    variant_of = models.ForeignKey(
        "tours.Tour",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="activity_variants",
    )
    selected_rate = models.ForeignKey(
        "tours.PriceTier",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="activity_listings",
    )
    title = models.CharField(max_length=180)
    short_description = models.CharField(max_length=255)
    full_description = models.TextField()
    category = models.CharField(max_length=100)
    proposed_duration = models.CharField(
        max_length=80, blank=True, help_text="Planning only, pending operational confirmation"
    )
    booking_options = models.TextField(blank=True)
    itinerary = models.TextField()
    highlights = models.TextField()
    inclusions = models.TextField()
    exclusions = models.TextField()
    frequently_asked = models.TextField()
    availability = models.TextField(blank=True)
    mandatory_fees = models.TextField(
        blank=True, help_text="Record all compulsory charges, or verified absence"
    )
    attractions = models.CharField(max_length=220, blank=True)
    approval_evidence = models.TextField(
        blank=True,
        help_text="Confirm permits, guide, capacity, equipment, access, current price and safety",
    )
    public_check = models.TextField(
        blank=True,
        help_text="Record date, anonymous HTTP 200 checks for canonical, photos and booking, plus content parity",
    )
    reviewed_at = models.DateField(null=True, blank=True)
    submission_reference = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=24, choices=STATES, default="draft")
    blockers = models.TextField(blank=True)
    approved_digest = models.CharField(max_length=64, blank=True, editable=False)
    last_exported_at = models.DateTimeField(null=True, blank=True, editable=False)

    def __str__(self):
        return f"{self.activity_id} · {self.title}"

    def payload(self):
        tour = self.tour
        site = SiteSettings.get_solo()
        base = site.base_url.rstrip("/")
        landing = base + tour.get_absolute_url() if tour else ""
        tier = self.selected_rate or (tour.primary_price_tier if tour else None)
        from django.urls import reverse
        from urllib.parse import urljoin

        booking = base + reverse("book_tour_lead", kwargs={"slug": tour.slug}) if tour else ""
        if self.selected_rate_id and booking:
            booking += "?" + urlencode({"option": self.selected_rate_id})
        images = (
            [
                urljoin(base + "/", photo.image.url)
                for photo in tour.gallery.filter(approved=True)
                .exclude(rights="")
                .exclude(alt="")
                .order_by("-is_hero", "position", "pk")
                if photo.image and photo.image.storage.exists(photo.image.name)
            ]
            if tour
            else []
        )
        params = {
            "utm_source": "google",
            "utm_medium": "activities",
            "utm_campaign": "mosety_tours",
            "utm_content": self.activity_id,
        }
        if self.candidate_key and tour:
            params.update(utm_campaign="mosety", utm_content=tour.slug)
        try:
            complete_price = tier.minimum_payable if tier else None
        except ValueError:
            complete_price = None
        details = self.full_description
        for label, text in (
            ("Highlights", self.highlights),
            ("Itinerary", self.itinerary),
            ("Included", self.inclusions),
            ("Excluded", self.exclusions),
        ):
            if text:
                details += f"\n\n{label}\n{text}"
        return dict(
            activity_id=self.activity_id,
            candidate_key=self.candidate_key or "",
            title=self.title,
            short_description=self.short_description,
            full_description=details,
            operator_name=site.business_name,
            category=self.category,
            landing_page_url=landing,
            booking_url=booking,
            tracking_booking_url=(booking + ("&" if "?" in booking else "?") + urlencode(params))
            if booking
            else "",
            tracking_url=landing + "?" + urlencode(params) if landing else "",
            image_urls=images,
            price=str(complete_price) if complete_price is not None else "",
            base_price=format(tier.amount_kes, ".2f") if tier else "",
            minimum_party=max(tier.min_guests, tier.tour.min_guests) if tier else None,
            visitor_type=tier.get_resident_type_display() if tier else "",
            charge_items=tier.charge_items if tier else [],
            currency="KES" if tier else "",
            price_basis=(
                "Minimum payable per booking"
                if self.candidate_key
                else tier.get_pricing_mode_display()
            )
            if tier
            else "",
            base_price_basis=tier.get_pricing_mode_display() if tier else "",
            mandatory_fees=self.mandatory_fees,
            duration=(tier.duration_minutes if tier else None)
            or (tour.duration_minutes if tour else None),
            capacity=tour.max_guests if tour else None,
            location=tour.departure_location if tour else "",
            coordinates=[str(site.latitude), str(site.longitude)],
            highlights=self.highlights,
            itinerary=self.itinerary,
            inclusions=self.inclusions,
            exclusions=self.exclusions,
            availability=self.availability,
            option_schedule=tier.departure_times if tier else [],
            booking_options=self.booking_options,
            cancellation_policy=tour.cancellation_policy if tour else "",
            related_attractions=self.attractions,
            readiness_status=self.status,
            last_reviewed_at=self.reviewed_at.isoformat() if self.reviewed_at else "",
        )

    def digest(self):
        data = self.payload()
        data.pop("readiness_status")
        if self.tour:
            data["public_copy"] = [
                self.tour.name,
                self.tour.summary,
                self.tour.description,
                self.tour.safety_notes,
                self.tour.child_policy,
                self.tour.itinerary,
                self.tour.structured_itinerary,
                self.tour.structured_faqs,
                self.tour.included,
                self.tour.excluded,
            ]
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

    def problems(self):
        errors = []
        if (
            not self.catalogue_scope
            or self.variant_of_id
            or self.candidate_profile.get("overlap_slug")
        ):
            errors.append("This brief is out of scope or belongs to another product’s options.")
        if self.candidate_key:
            if len(self.full_description) > 16000:
                errors.append("Keep the listing description within Google’s length limit.")
            if not self.selected_rate_id:
                errors.append("Select the approved rate for this product.")
            if len(self.title) > 150 or (self.tour_id and self.title != self.tour.name):
                errors.append(
                    "The listing title must match the landing page and fit 150 characters."
                )
            if (
                self.tour_id
                and not self.tour.gallery.filter(approved=True, is_hero=True)
                .exclude(rights="")
                .exclude(alt="")
                .exists()
            ):
                errors.append("Approve a rights-cleared hero for this candidate.")
        if self.blockers.strip():
            errors.append("Resolve recorded operational blockers.")
        if not self.tour_id or not self.tour.is_active or self.tour.noindex:
            errors.append("Link a published indexable tour.")
        elif self.tour.canonical_override and self.tour.canonical_override not in (
            self.tour.get_absolute_url(),
            self.payload()["landing_page_url"],
        ):
            errors.append("Resolve the landing page canonical.")
        if self.tour_id:
            if (
                not self.tour.operating_evidence
                or not self.tour.operating_reviewed_on
                or not self.tour.schedule
                or not self.tour.accessibility
            ):
                errors.append(
                    "Approve the public tour schedule, accessibility, safety and cancellation terms."
                )
            tier = self.selected_rate or self.tour.primary_price_tier
            if (
                not tier
                or tier.tour_id != self.tour_id
                or tier.pk not in {r.pk for r in self.tour.active_rate_options}
                or not tier.verified_on
                or not tier.source_record.strip()
                or not 0 <= (timezone.localdate() - tier.verified_on).days <= 90
            ):
                errors.append("Record current dated price approval on the selected tier.")
            if tier and self.candidate_key and not tier.charges_confirmed:
                errors.append("Reconcile compulsory charges and confirm the total before export.")
            if tier and (
                not tier.mandatory_fees
                or self.mandatory_fees.strip() != tier.mandatory_fees.strip()
            ):
                errors.append("Match the mandatory charges to the approved tier.")
        data = self.payload()
        for field in (
            "operator_name",
            "title",
            "short_description",
            "full_description",
            "price",
            "price_basis",
            "location",
            "availability",
            "mandatory_fees",
            "image_urls",
            "cancellation_policy",
            "duration",
            "capacity",
            "highlights",
            "itinerary",
            "inclusions",
            "exclusions",
        ):
            if not data[field]:
                errors.append(f"Missing {field.replace('_', ' ')}.")
        if not self.reviewed_at or not 0 <= (timezone.localdate() - self.reviewed_at).days <= 90:
            errors.append("Record a current operating and pricing review (within 90 days).")
        if not self.public_check.strip() or not self.approval_evidence.strip():
            errors.append("Record checks of public URLs, media rights and operating approval.")
        return errors

    def clean(self):
        super().clean()
        from .expansion import validate_candidate_profile

        if self.candidate_key:
            validate_candidate_profile(self.candidate_profile)
            if not self.candidate_slug:
                raise ValidationError({"candidate_slug": "Supply a stable proposed slug."})
        if self.selected_rate_id and self.selected_rate.tour_id != (
            self.tour_id or self.variant_of_id
        ):
            raise ValidationError({"selected_rate": "The selected rate belongs to another tour."})
        if self.variant_of_id and self.tour_id and self.variant_of_id == self.tour_id:
            raise ValidationError({"variant_of": "Use a parent option or a standalone tour."})
        old = (
            type(self)
            .objects.filter(pk=self.pk)
            .values("activity_id", "status", "candidate_key")
            .first()
            if self.pk
            else None
        )
        if old and self.activity_id != old["activity_id"]:
            raise ValidationError({"activity_id": "A listing ID is permanent."})
        if old and old["candidate_key"] and old["candidate_key"] != self.candidate_key:
            raise ValidationError({"candidate_key": "The candidate key is permanent."})
        previous = old["status"] if old else "draft"
        if previous != self.status and self.status not in self.TRANSITIONS[previous]:
            raise ValidationError({"status": "Choose the next permitted review stage."})
        if (
            self.status in ("content_ready", "google_ready", "submitted", "published")
            and self.problems()
        ):
            raise ValidationError({"status": self.problems()})
        if self.status in ("submitted", "published") and not self.submission_reference.strip():
            raise ValidationError(
                {"submission_reference": "Record owner evidence for this external status."}
            )
        if previous == self.status == "google_ready" and self.approved_digest != self.digest():
            raise ValidationError(
                {
                    "status": "Listing facts changed. Reopen for correction and obtain approval again."
                }
            )
        if self.status in ("submitted", "published") and self.approved_digest != self.digest():
            raise ValidationError(
                {"status": "Listing facts changed. Return to correction and reapprove."}
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.status == "google_ready":
            self.approved_digest = self.digest()
        super().save(*args, **kwargs)

    @property
    def ready(self):
        return (
            self.status in ("google_ready", "submitted", "published")
            and not self.problems()
            and self.approved_digest == self.digest()
        )


def eligible_records(records):
    """Recheck anonymous Django responses immediately before preparing an export."""
    from urllib.parse import urlsplit
    from bs4 import BeautifulSoup
    from django.test import Client

    approved = []
    for record in records:
        if not record.ready:
            continue
        payload = record.payload()
        landing = urlsplit(payload["landing_page_url"])
        client = Client(HTTP_HOST=landing.netloc, raise_request_exception=False)
        response = client.get(landing.path, secure=True)
        if response.status_code != 200:
            continue
        soup = BeautifulSoup(response.content, "html.parser")
        canonical = [tag.get("href") for tag in soup.select("link[rel=canonical]")]
        robots = response.get("X-Robots-Tag", "") + " ".join(
            tag.get("content", "") for tag in soup.select("meta[name=robots]")
        )
        if record.candidate_key and not soup.select_one(
            f'[data-option-price="{record.selected_rate_id}"]'
        ):
            continue
        if canonical != [payload["landing_page_url"]] or "noindex" in robots.lower():
            continue
        from urllib.parse import urlparse

        booking_url = urlparse(payload["tracking_booking_url"])
        booking = client.get(
            booking_url.path + ("?" + booking_url.query if booking_url.query else ""), secure=True
        )
        if booking.status_code != 200:
            continue
        form = BeautifulSoup(booking.content, "html.parser")
        selected = form.select_one('select[name="tour"] option[selected]')
        selected_option = form.select_one('select[name="option"] option[selected]')
        option_ok = not record.selected_rate_id or (
            selected_option and selected_option.get("value") == str(record.selected_rate_id)
        )
        if selected and selected.get("value") == str(record.tour_id) and option_ok:
            approved.append(record)
    return approved


def export_listings(records, fmt):
    rows = [record.payload() for record in records]
    if fmt == "json":
        return json.dumps(rows, ensure_ascii=False, indent=2)
    fields = list(rows[0]) if rows else list(ActivityListing().payload())
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, quoting=csv.QUOTE_ALL)
    writer.writeheader()
    for row in rows:
        cells = {}
        for key, value in row.items():
            text = (
                json.dumps(value, ensure_ascii=False)
                if isinstance(value, list)
                else str(value if value is not None else "")
            )
            if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(
                ("\t", "\r", "\n")
            ):
                text = "'" + text
            cells[key] = text
        writer.writerow(cells)
    return stream.getvalue()
