"""Boat portion of an enquiry, shared by the calculator and saved lead."""

from decimal import Decimal
from django.db.models import Q
from django.utils import timezone


def estimate_boat_price(tour, party_size, booking_type="PRIVATE", travel_date=None):
    if not tour or not 1 <= party_size <= 100 or booking_type not in ("PRIVATE", "SHARED"):
        raise ValueError("Choose an experience and a group size from 1 to 100.")
    shared = booking_type == "SHARED"
    if (shared and not tour.is_shared) or (not shared and not tour.is_private):
        raise ValueError("Please contact Mosety for an available booking option.")
    day = travel_date or timezone.localdate()
    tiers = tour.price_tiers.filter(
        is_active=True,
        amount_kes__gt=0,
        pricing_mode="PER_PERSON" if shared else "PER_BOAT",
        resident_type="ALL",
    ).filter(
        Q(valid_from__isnull=True) | Q(valid_from__lte=day),
        Q(valid_until__isnull=True) | Q(valid_until__gte=day),
    )
    options = []
    for tier in tiers:
        capacity = min(tier.max_guests, tour.max_guests)
        minimum = max(tier.min_guests, tour.min_guests)
        if shared:
            if minimum <= party_size <= capacity:
                options.append((tier.amount_kes * party_size, tier.sort_order, tier.pk, tier, None))
        elif capacity > 0:
            boats = (party_size + capacity - 1) // capacity
            if party_size >= boats * minimum:
                options.append((tier.amount_kes * boats, tier.sort_order, tier.pk, tier, boats))
    if not options:
        raise ValueError("Please contact Mosety for a quote for this group and ride type.")
    total, _, _, tier, boats = min(options)
    return {
        "tier": tier,
        "total_kes": total,
        "per_person_kes": round(total / Decimal(party_size), 0),
        "boat_count": boats,
    }
