from decimal import Decimal

from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from seo.models import SEOMixin
from utils import OptimizedImageMixin


class Tour(OptimizedImageMixin, SEOMixin, models.Model):
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=150, unique=True)
    short_name = models.CharField(max_length=80, blank=True, help_text="Concise name for chips and selectors")
    summary = models.CharField(max_length=255, help_text="One-sentence differentiator")
    description = models.TextField(help_text="Full editorial description")

    hero_image = models.ImageField(upload_to='tours/', blank=True, null=True)
    webp_image = models.ImageField(upload_to='tours/webp/', blank=True, null=True)
    webp_mobile = models.ImageField(upload_to='tours/webp/', blank=True, null=True)

    duration_minutes = models.PositiveIntegerField(default=60, help_text="Standard duration in minutes")
    min_guests = models.PositiveIntegerField(default=1)
    max_guests = models.PositiveIntegerField(default=7)

    is_private = models.BooleanField(default=True, help_text="Available as private charter")
    is_shared = models.BooleanField(default=True, help_text="Available as shared ride")

    departure_location = models.CharField(max_length=150, default="Karagita Public Beach, South Lake Road")
    best_for = models.CharField(max_length=200, default="Wildlife enthusiasts, families, couples")

    highlights = models.TextField(blank=True, help_text="Newline-separated bullet points of what makes this ride special")
    itinerary = models.TextField(blank=True, help_text="Timeline overview of the experience")
    structured_faqs = models.JSONField(default=list, blank=True, help_text="List question and answer objects.")
    structured_itinerary = models.JSONField(default=list, blank=True, help_text='List steps in order with heading, minutes, location and description.')

    included = models.TextField(default="Full boat charter, licensed local captain, fuel, Coast Guard approved life vests")
    excluded = models.TextField(default="Sanctuary walking fees (if visiting Crescent Island), personal snacks, optional captain gratuities")
    what_to_bring = models.TextField(default="Sunscreen, sun hat, light windbreaker or fleece, camera or smartphone, binoculars")
    safety_notes = models.TextField(default="Mandatory fitted life jackets for all passengers. Captain strictly maintains 30-50m buffer from hippo pods.")
    child_policy = models.TextField(default="Children of all ages welcome. Certified infant and toddler safety vests provided.")
    weather_policy = models.TextField(default="Tours operate in calm conditions and light drizzle. In case of high afternoon winds, rides are rescheduled at zero fee.")
    cancellation_policy = models.TextField(default="Free cancellation or schedule adjustment via WhatsApp up to 2 hours before departure.")

    schedule = models.TextField(blank=True)
    accessibility = models.TextField(blank=True)
    operating_evidence = models.TextField(blank=True)
    operating_reviewed_on = models.DateField(null=True, blank=True)
    intent_tag = models.CharField(max_length=50, blank=True, help_text="e.g. wildlife, crescent_island, sunset, family, private, birding")

    sort_order = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    last_verified_at = models.DateField(default=timezone.now)

    class Meta:
        ordering = ['sort_order', 'name']
        constraints = [
            models.CheckConstraint(condition=models.Q(duration_minutes__gt=0, min_guests__gte=1, max_guests__gte=models.F("min_guests")),name="mosety_tour_capacity_duration")
        ]
        verbose_name = "Mosety Tour"
        verbose_name_plural = "Mosety Tours"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        if not self.short_name:
            self.short_name = self.name
        super().save(*args, **kwargs)
        if self.hero_image and (not self.webp_image or not self.webp_mobile):
            self.convert_to_webp(source_field_name='hero_image')

    def get_absolute_url(self):
        return reverse('tours:tour_detail', kwargs={'slug': self.slug})

    @property
    def duration_display(self):
        if self.duration_minutes >= 60:
            hours = self.duration_minutes / 60.0
            if hours.is_integer():
                return f"{int(hours)} hr" if int(hours) == 1 else f"{int(hours)} hrs"
            return f"{hours:.1f} hrs"
        return f"{self.duration_minutes} mins"

    @property
    def highlights_list(self):
        return [line.strip() for line in self.highlights.splitlines() if line.strip()]

    @property
    def requires_reviewed_rates(self):
        listing = getattr(self, "listing", None)
        return bool(listing and listing.candidate_key)

    @property
    def active_rate_options(self):
        # Use the prefetch cache on catalog pages.
        today = timezone.localdate()
        reviewed_only = self.requires_reviewed_rates
        return [tier for tier in self.price_tiers.all() if tier.is_active and tier.amount_kes > 0
                  and (not reviewed_only or tier.quote_approved)
                and (not tier.valid_from or tier.valid_from <= today)
                and (not tier.valid_until or tier.valid_until >= today)
                and ((self.is_private and tier.pricing_mode in ("PER_BOAT", "PER_GROUP"))
                     or (self.is_shared and tier.pricing_mode == "PER_PERSON"))]

    @property
    def current_price_tiers(self):
        return [tier for tier in self.active_rate_options if tier.resident_type == "ALL"]

    @property
    def public_rate_options(self):
        return [tier for tier in self.active_rate_options if tier.verified_on and tier.source_record.strip()]

    @property
    def primary_price_tier(self):
        active = self.current_price_tiers
        boat_tier = min((t for t in active if t.pricing_mode == 'PER_BOAT'), key=lambda t: t.amount_kes, default=None)
        if boat_tier:
            return boat_tier
        return min(active, key=lambda t: t.amount_kes, default=None)

    @property
    def approved_starting_rate(self):
        tier = self.primary_price_tier
        return tier if tier and tier.verified_on and tier.source_record.strip() else None

    @property
    def starting_price_kes(self):
        tier = self.primary_price_tier
        return tier.amount_kes if tier else None

    @property
    def starting_price_usd(self):
        tier = self.primary_price_tier
        return tier.amount_usd if tier else None

    @property
    def pricing_mode_display(self):
        tier = self.primary_price_tier
        if tier and tier.pricing_mode == 'PER_PERSON':
            return "Per Person"
        return "Per Group" if tier and tier.pricing_mode == "PER_GROUP" else "Per Boat"

    @property
    def shared_tier(self):
        return min((t for t in self.current_price_tiers if t.pricing_mode == 'PER_PERSON'), key=lambda t: t.amount_kes, default=None)

    @property
    def private_tier(self):
        return min((t for t in self.current_price_tiers if t.pricing_mode == 'PER_BOAT'), key=lambda t: t.amount_kes, default=None)


class PriceTier(models.Model):
    PRICING_MODES = [
        ('PER_BOAT', 'Per Boat Charter'),
        ('PER_GROUP', 'Per Group'),
        ('PER_PERSON', 'Per Person'),
    ]
    RESIDENT_TYPES = [
        ('ALL', 'All Visitors'),
        ('RESIDENT', 'Kenyan Resident'),
        ('NON_RESIDENT', 'Non-Resident'),
    ]

    tour = models.ForeignKey(Tour, related_name='price_tiers', on_delete=models.CASCADE)
    label = models.CharField(max_length=100, default="Standard Boat Charter")
    min_guests = models.PositiveIntegerField(default=1)
    max_guests = models.PositiveIntegerField(default=7)
    pricing_mode = models.CharField(max_length=20, choices=PRICING_MODES, default='PER_BOAT')
    amount_kes = models.DecimalField(max_digits=10, decimal_places=2)
    resident_type = models.CharField(max_length=20, choices=RESIDENT_TYPES, default='ALL')

    valid_from = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['sort_order', 'amount_kes']
        constraints = [
            models.CheckConstraint(condition=models.Q(amount_kes__gt=0), name="mosety_tier_positive_kes"),
            models.CheckConstraint(condition=models.Q(max_guests__gte=models.F("min_guests"), min_guests__gte=1), name="mosety_tier_capacity"),
        ]
        verbose_name = "Price Tier"
        verbose_name_plural = "Price Tiers"

    amount_usd = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Separately approved USD rate. Leave empty for KES-only bookings.")
    mandatory_fees = models.TextField(blank=True, help_text="Specify whether compulsory charges are included.")
    verified_on = models.DateField(null=True, blank=True)
    source_record = models.CharField(max_length=255, blank=True)

    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    departure_times = models.JSONField(default=list, blank=True, help_text="Approved local start times, such as [08:30]")
    pickup_zones = models.JSONField(default=list, blank=True)
    charge_items = models.JSONField(default=list, blank=True,
        help_text='List name, amount (KES), basis (booking, boat or person), and included (true/false).')
    charges_confirmed = models.BooleanField(default=False)
    vessel_limit = models.PositiveIntegerField(null=True, blank=True)
    max_boats = models.PositiveIntegerField(null=True, blank=True)
    vehicle_capacity = models.PositiveIntegerField(null=True, blank=True)
    min_age = models.PositiveSmallIntegerField(null=True, blank=True)
    cancellation_terms = models.TextField(blank=True)
    included_items = models.TextField(blank=True, help_text="One item per line")
    excluded_items = models.TextField(blank=True, help_text="One item per line")

    @property
    def quote_approved(self):
        return bool(self.charges_confirmed and self.verified_on and self.source_record.strip()
                    and 0 <= (timezone.localdate() - self.verified_on).days <= 90)

    @property
    def minimum_payable(self):
        from .pricing import charge_total
        guests = max(self.min_guests, self.tour.min_guests)
        multiplier = guests if self.pricing_mode == "PER_PERSON" else 1
        boats = (guests + self.vessel_limit - 1) // self.vessel_limit if self.vessel_limit else 1
        if self.pricing_mode == "PER_BOAT":
            multiplier = boats
        fees = charge_total(self.charge_items, guests, boats)
        return (self.amount_kes * multiplier + fees).quantize(Decimal("0.01"))

    def clean(self):
        super().clean()
        from django.core.exceptions import ValidationError
        from .pricing import charge_total, validate_rate_choices
        try:
            charge_total(self.charge_items, 1, 1)
            validate_rate_choices(self)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        if self.amount_kes is not None and self.amount_kes <= 0:
            raise ValidationError({"amount_kes":"Enter a positive rate."})
        if self.amount_usd is not None and self.amount_usd <= 0:
            raise ValidationError({"amount_usd":"Enter a positive rate."})
        if self.min_guests is not None and self.max_guests is not None and not 1 <= self.min_guests <= self.max_guests:
            raise ValidationError({"max_guests":"Capacity must be at least the positive minimum."})
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValidationError({"valid_until":"End date precedes start date."})

    def __str__(self):
        return f"{self.tour.name} - {self.label} (KES {self.amount_kes:,.0f} {self.get_pricing_mode_display()})"


class AddOn(models.Model):
    PRICING_MODES = [
        ('PER_BOOKING', 'Per Booking'),
        ('PER_PERSON', 'Per Person'),
    ]

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)
    price_kes = models.DecimalField(max_digits=10, decimal_places=2)
    pricing_mode = models.CharField(max_length=20, choices=PRICING_MODES, default='PER_BOOKING')
    description = models.TextField(blank=True)
    eligible_tours = models.ManyToManyField(Tour, blank=True, related_name='addons')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} (+KES {self.price_kes:,.0f})"


from .listings import ActivityListing, TourPhoto  # Register related catalogue models.
