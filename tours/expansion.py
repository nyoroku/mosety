"""Validation and draft preparation for the marketplace catalogue."""

from django.core.exceptions import ValidationError
from django.db import transaction


def validate_candidate_profile(profile):
    if not isinstance(profile, dict):
        raise ValidationError({"candidate_profile": "Enter a product brief as an object."})
    required = (
        "summary",
        "description",
        "meeting",
        "gallery_brief",
        "seo_title",
        "meta_description",
    )
    if any(not isinstance(profile.get(key), str) or not profile[key].strip() for key in required):
        raise ValidationError(
            {"candidate_profile": "Fill all description, meeting and gallery fields."}
        )
    sequence = profile.get("steps")
    if (
        not isinstance(sequence, list)
        or not sequence
        or any(
            not isinstance(step, dict)
            or not isinstance(step.get("heading"), str)
            or not step["heading"].strip()
            or (
                step.get("minutes") is not None
                and (type(step["minutes"]) is not int or step["minutes"] < 1)
            )
            for step in sequence
        )
    ):
        raise ValidationError(
            {"candidate_profile": "Add ordered itinerary steps with positive durations."}
        )
    for name in ("highlights", "included", "excluded", "faqs"):
        if not isinstance(profile.get(name), list) or not profile[name]:
            raise ValidationError({"candidate_profile": f"Provide {name} for the draft."})
    if any(
        not isinstance(item, dict)
        or not all(
            isinstance(item.get(key), str) and item[key].strip() for key in ("question", "answer")
        )
        for item in profile["faqs"]
    ):
        raise ValidationError({"candidate_profile": "Every FAQ needs a question and an answer."})
    if type(profile.get("minutes")) is not int or profile["minutes"] <= 0:
        raise ValidationError({"candidate_profile": "Enter a positive working duration."})
    if (
        all(step.get("minutes") for step in sequence)
        and sum(step["minutes"] for step in sequence) != profile["minutes"]
    ):
        raise ValidationError(
            {"candidate_profile": "The illustrative steps must match the working duration."}
        )
    minimum, maximum = profile.get("min"), profile.get("max")
    if (minimum is not None or maximum is not None) and not (
        type(minimum) is int and type(maximum) is int and 1 <= minimum <= maximum <= 100
    ):
        raise ValidationError(
            {"candidate_profile": "Provide positive capacity bounds or leave both open."}
        )
    price = profile.get("proposed_kes")
    if price is not None and (type(price) is not int or price < 1):
        raise ValidationError(
            {"candidate_profile": "Use a positive KES proposal or leave the price open."}
        )


@transaction.atomic
def prepare_landing(listing):
    """Attach an inactive draft in the regular tour editor without creating prices."""
    from .listings import ActivityListing
    from .models import Tour

    listing = ActivityListing.objects.select_for_update().get(pk=listing.pk)
    if (
        not listing.catalogue_scope
        or not listing.candidate_key
        or listing.variant_of_id
        or listing.candidate_profile.get("overlap_slug")
    ):
        raise ValidationError("Resolve the overlap and choose a standalone candidate first.")
    if listing.tour_id:
        return listing.tour
    listing.full_clean()
    brief = listing.candidate_profile
    if not brief.get("min") or not brief.get("max"):
        raise ValidationError(
            "Enter confirmed capacity bounds before preparing a standalone landing."
        )
    if Tour.objects.filter(slug=listing.candidate_slug).exists():
        raise ValidationError(
            "The proposed URL already belongs to a tour. Review it before linking."
        )
    tour = Tour.objects.create(
        slug=listing.candidate_slug,
        name=brief.get("proposed_title", listing.title)[:150],
        summary=brief["summary"][:255],
        description=brief["description"],
        duration_minutes=brief["minutes"],
        min_guests=brief["min"],
        max_guests=brief["max"],
        is_active=False,
        noindex=True,
        departure_location="",
        schedule="",
        accessibility="",
        safety_notes="",
        child_policy="",
        what_to_bring=brief.get("important_information", ""),
        cancellation_policy="",
        weather_policy="",
        intent_tag=listing.category,
        structured_itinerary=brief["steps"],
        structured_faqs=brief["faqs"],
        highlights="\n".join(brief["highlights"]),
        included="\n".join(brief["included"]),
        excluded="\n".join(brief["excluded"]),
        seo_title=brief["seo_title"][:70],
        meta_description=brief["meta_description"][:160],
        is_shared=False,
    )
    listing.tour = tour
    listing.save(update_fields=["tour"])
    return tour
