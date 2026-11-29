"""Shared boat-price calculation for the estimator and booking requests."""
from decimal import Decimal
from django.db.models import Q
from django.utils import timezone


def estimate_boat_price(tour, party_size, booking_type='PRIVATE'):
    if not tour or not 1 <= party_size <= 100 or booking_type not in ('PRIVATE', 'SHARED'):
        raise ValueError('Choose an experience and a group size from 1 to 100.')
    today = timezone.localdate()
    mode = 'PER_PERSON' if booking_type == 'SHARED' else 'PER_BOAT'
    tiers = tour.price_tiers.filter(is_active=True, pricing_mode=mode, resident_type='ALL').filter(
        Q(valid_from__isnull=True) | Q(valid_from__lte=today),
        Q(valid_until__isnull=True) | Q(valid_until__gte=today),
    )
    if mode == 'PER_PERSON':
        tiers = tiers.filter(min_guests__lte=party_size, max_guests__gte=party_size)
    else:
        tiers = tiers.filter(min_guests__lte=min(party_size, tour.max_guests))
    tier = tiers.order_by('sort_order', 'amount_kes', 'pk').first()
    if tier is None:
        raise ValueError('Please contact Mosety for a quote for this group and ride type.')
    if mode == 'PER_PERSON':
        boats = None
        total = tier.amount_kes * party_size
    else:
        capacity = max(1, min(tier.max_guests, tour.max_guests))
        boats = (party_size + capacity - 1) // capacity
        total = tier.amount_kes * boats
    return {'tier': tier, 'total_kes': total,
            'per_person_kes': round(total / Decimal(party_size), 0), 'boat_count': boats}
