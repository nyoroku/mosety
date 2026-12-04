"""Price the selected departure using the current rate and explicit charges."""

from datetime import time
from decimal import Decimal, InvalidOperation

from django.db.models import Q
from django.utils import timezone


def validate_rate_choices(tier):
    if not isinstance(tier.departure_times, list) or not isinstance(tier.pickup_zones, list):
        raise ValueError("Enter departure times and pickup zones as lists.")
    try:
        for slot in tier.departure_times:
            if (
                not isinstance(slot, str)
                or len(slot) != 5
                or time.fromisoformat(slot).strftime("%H:%M") != slot
            ):
                raise ValueError
    except ValueError as exc:
        raise ValueError("Use local start times in HH:MM format.") from exc
    if any(
        not isinstance(zone, str) or not zone.strip() or len(zone) > 100
        for zone in tier.pickup_zones
    ):
        raise ValueError("Pickup zones need a short, nonempty name.")
    if tier.min_age is not None and not 0 <= tier.min_age <= 18:
        raise ValueError("Use an age limit from 0 through 18.")
    for value in (tier.duration_minutes, tier.vessel_limit, tier.max_boats, tier.vehicle_capacity):
        if value is not None and value < 1:
            raise ValueError("Capacity and duration limits must be positive.")


def charge_total(items, party_size, boats):
    if not isinstance(items, list):
        raise ValueError("Compulsory charges must be a list.")
    total = Decimal("0")
    counts = {"booking": 1, "person": party_size, "boat": boats}
    for item in items:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("name"), str)
            or not item["name"].strip()
            or not isinstance(item.get("basis"), str)
            or item["basis"] not in counts
            or type(item.get("included")) is not bool
        ):
            raise ValueError("Enter a name, amount, basis and inclusion flag for every charge.")
        try:
            amount = Decimal(str(item.get("amount")))
        except InvalidOperation as exc:
            raise ValueError("Invalid charge amount.") from exc
        if (
            not amount.is_finite()
            or amount < 0
            or amount > 99999999
            or amount.as_tuple().exponent < -2
        ):
            raise ValueError("Use nonnegative KES amounts with up to two decimal places.")
        if not item["included"]:
            total += amount * counts[item["basis"]]
    return total


def quote_option(
    tier,
    party_size,
    travel_date=None,
    *,
    visitor_type="ALL",
    pickup_zone="",
    selected_time="",
    extras=(),
):
    day = travel_date or timezone.localdate()
    tour = tier.tour
    validate_rate_choices(tier)
    if tour.requires_reviewed_rates and not tier.quote_approved:
        raise ValueError("Ask Mosety for the full price for this activity.")
    if (
        not tour.is_active
        or not tier.is_active
        or not 1 <= party_size <= 100
        or tier.amount_kes <= 0
        or (tier.valid_from and day < tier.valid_from)
        or (tier.valid_until and day > tier.valid_until)
    ):
        raise ValueError("That rate is unavailable for the requested date.")
    if tier.resident_type not in ("ALL", visitor_type):
        raise ValueError("Choose a visitor category eligible for this rate.")
    if (
        tier.pricing_mode == "PER_PERSON"
        and not tour.is_shared
        or tier.pricing_mode in ("PER_BOAT", "PER_GROUP")
        and not tour.is_private
    ):
        raise ValueError("That rate does not match a bookable ride type.")
    if (
        tier.departure_times
        and selected_time not in tier.departure_times
        or tier.pickup_zones
        and pickup_zone not in tier.pickup_zones
        or pickup_zone
        and pickup_zone not in tier.pickup_zones
    ):
        raise ValueError("Select an available start time and approved pickup zone.")
    if tier.vehicle_capacity and party_size > tier.vehicle_capacity:
        raise ValueError("The party exceeds the vehicle capacity.")
    minimum = max(tier.min_guests, tour.min_guests)
    capacity = min(tier.max_guests, tour.max_guests)
    boats = 1
    if tier.pricing_mode == "PER_BOAT":
        capacity = min(capacity, tier.vessel_limit or capacity)
        boats = (party_size + capacity - 1) // capacity
        if party_size < minimum * boats:
            raise ValueError("The party is too small for the required boats.")
        base = tier.amount_kes * boats
    else:
        if not minimum <= party_size <= capacity:
            raise ValueError("The party is outside the rate’s eligible size.")
        if tier.vessel_limit:
            boats = (party_size + tier.vessel_limit - 1) // tier.vessel_limit
        base = tier.amount_kes * (party_size if tier.pricing_mode == "PER_PERSON" else 1)
    if tier.max_boats and boats > tier.max_boats:
        raise ValueError("The party exceeds the available fleet capacity.")
    if tier.charge_items and not tier.charges_confirmed:
        raise ValueError("Ask for a quote including compulsory charges.")
    fees = charge_total(tier.charge_items, party_size, boats)
    extra_rows = []
    for extra in extras:
        if (
            not extra.is_active
            or extra.price_kes < 0
            or not extra.eligible_tours.filter(pk=tour.pk).exists()
        ):
            raise ValueError("An extra is unavailable for this ride.")
        amount = extra.price_kes * (party_size if extra.pricing_mode == "PER_PERSON" else 1)
        extra_rows.append({"name": extra.name, "amount_kes": str(amount)})
    total = base + fees + sum(Decimal(extra["amount_kes"]) for extra in extra_rows)
    if total > Decimal("99999999.99"):
        raise ValueError("Ask Mosety to quote this party.")
    return {
        "tier": tier,
        "total_kes": total,
        "per_person_kes": round(total / Decimal(party_size), 0),
        "boat_count": boats if tier.pricing_mode == "PER_BOAT" else None,
        "snapshot": {
            "option": tier.pk,
            "label": tier.label,
            "currency": "KES",
            "trip_date": day.isoformat(),
            "headcount": party_size,
            "basis": tier.pricing_mode,
            "departure": selected_time,
            "pickup_zone": pickup_zone,
            "base_kes": str(base),
            "charges": tier.charge_items,
            "compulsory_kes": str(fees),
            "extras": extra_rows,
            "total_kes": str(total),
            "charges_confirmed": tier.charges_confirmed,
        },
    }


def estimate_boat_price(tour, party_size, booking_type="PRIVATE", travel_date=None):
    if not tour or not 1 <= party_size <= 100 or booking_type not in ("PRIVATE", "SHARED"):
        raise ValueError("Choose an experience and a group size from 1 to 100.")
    day = travel_date or timezone.localdate()
    modes = ("PER_PERSON",) if booking_type == "SHARED" else ("PER_BOAT", "PER_GROUP")
    tiers = tour.price_tiers.filter(
        is_active=True, amount_kes__gt=0, pricing_mode__in=modes, resident_type="ALL"
    ).filter(
        Q(valid_from__isnull=True) | Q(valid_from__lte=day),
        Q(valid_until__isnull=True) | Q(valid_until__gte=day),
    )
    options = []
    for tier in tiers:
        try:
            options.append(quote_option(tier, party_size, day))
        except ValueError:
            continue
    if not options:
        raise ValueError("Please contact Mosety for a quote for this group and ride type.")
    return min(
        options,
        key=lambda option: (
            option["total_kes"],
            option["tier"].sort_order,
            option["tier"].pk,
        ),
    )
