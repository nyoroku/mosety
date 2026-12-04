"""The website planning catalogue is separate from bookable rates and Google exports."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.urls import reverse

from .listings import ActivityListing


PLAN_FILTERS = {
    'M08': 'wildlife private', 'M09': 'wildlife private', 'M10': 'crescent_island',
    'M11': 'adventure', 'M12': 'crescent_island wildlife', 'M13': 'wildlife private',
    'M14': 'wildlife private', 'M15': 'adventure private', 'M16': 'wildlife group',
    'M17': 'sunset private', 'M18': 'private group', 'M19': 'wildlife group',
    'M20': 'wildlife private',
}


@lru_cache(maxsize=1)
def public_estimates():
    path = Path(settings.BASE_DIR) / 'docs/seo/activity-public-estimates.json'
    return json.loads(path.read_text(encoding='utf-8'))


@dataclass(frozen=True)
class ActivityPlan:
    listing: ActivityListing
    estimate: dict

    @property
    def profile(self):
        return self.listing.candidate_profile

    @property
    def title(self):
        return self.profile.get('proposed_title') or self.listing.title

    @property
    def categories(self):
        return PLAN_FILTERS.get(self.listing.candidate_key, '')

    @property
    def current_option(self):
        option = self.listing.selected_rate
        parent = self.listing.variant_of
        if (option and option.pricing_mode == 'PER_BOAT' and parent and parent.is_active
                and option in parent.public_rate_options):
            return option
        return None

    @property
    def tour_url(self):
        tour = self.listing.variant_of
        return tour.get_absolute_url() if tour and tour.is_active else ''

    @property
    def enquiry_url(self):
        return reverse('book_lead', query={'activity': self.listing.candidate_key})


def get_activity_plans(key=None):
    estimates = public_estimates()
    if key is not None and key not in estimates:
        return []
    keys = estimates if key is None else [key]
    listings = ActivityListing.objects.filter(catalogue_scope=True, candidate_key__in=keys).exclude(
        status='inactive'
    ).select_related('variant_of', 'variant_of__listing', 'selected_rate').prefetch_related(
        'variant_of__price_tiers'
    ).order_by('candidate_key')
    return [ActivityPlan(listing, estimates[listing.candidate_key]) for listing in listings]
