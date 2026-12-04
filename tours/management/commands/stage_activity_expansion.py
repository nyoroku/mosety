import json
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from tours.expansion import validate_candidate_profile
from tours.listings import ActivityListing
from tours.models import Tour


class Command(BaseCommand):
    help = "Plan or stage the authoritative M08–M20 private activity briefs."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR) / "docs" / "seo"
        records = json.loads((root / "activities-expansion.json").read_text(encoding="utf-8"))
        if len(records) != 13 or {row["key"] for row in records} != {
            f"M{number:02}" for number in range(8, 21)
        }:
            raise CommandError("The expansion source must include M08 through M20 exactly once.")
        if options["apply"]:
            call_command("stage_activity_candidates", apply=True, stdout=self.stderr)
            # Retain the historical stable ID without counting this separate Nairobi product.
            ActivityListing.objects.filter(activity_id="mosety-t20").update(catalogue_scope=False)
        for row in records:
            validate_candidate_profile(row["profile"])
            existing = ActivityListing.objects.filter(activity_id=row["id"]).first()
            if existing and existing.candidate_key:
                if existing.candidate_key != row["key"]:
                    raise CommandError(f"Stable identity conflict for {row['id']}.")
                self.stdout.write(f"{row['key']} already staged")
                continue
            if existing and existing.status != "draft":
                raise CommandError(
                    f"Review the existing {row['id']} record before changing its scope."
                )
            self.stdout.write(
                f"{row['key']} -> {row['id']} ({row['variant'] or 'standalone to review'})"
            )
            if not options["apply"]:
                continue
            self.stage(row, existing)

    def stage(self, row, existing):
        profile = {**row["profile"], "overlap_slug": row["variant"]}
        variant = Tour.objects.filter(slug=row["variant"]).first() if row["variant"] else None
        rate = None
        if variant and row["rate"]:
            rate = (
                variant.price_tiers.filter(
                    label=row["rate"],
                    amount_kes=profile["proposed_kes"],
                    pricing_mode="PER_BOAT",
                    is_active=True,
                    verified_on__isnull=False,
                )
                .exclude(source_record="")
                .first()
            )
        fields = dict(
            candidate_key=row["key"],
            candidate_slug=row["slug"],
            candidate_profile=profile,
            variant_of=variant,
            selected_rate=rate,
        )
        if existing:
            for name, value in fields.items():
                setattr(existing, name, value)
            existing.save(update_fields=fields)
            return
        ActivityListing.objects.create(
            activity_id=row["id"],
            title=row["title"],
            category=row["category"],
            short_description=profile["summary"],
            full_description=profile["description"],
            itinerary="\n".join(step["heading"] for step in profile["steps"]),
            highlights="\n".join(profile["highlights"]),
            inclusions="\n".join(profile["included"]),
            exclusions="\n".join(profile["excluded"]),
            frequently_asked="\n".join(
                f"{item['question']} {item['answer']}" for item in profile["faqs"]
            ),
            blockers=row["blocker"],
            proposed_duration=f"{profile['minutes']} min",
            booking_options="Request to book after approval of scope, rates and logistics.",
            **fields,
        )
