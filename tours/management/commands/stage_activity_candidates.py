import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from tours.models import Tour
from tours.listings import ActivityListing


class Command(BaseCommand):
    help = "Stage private listing briefs. Never creates or changes a public Tour. Existing edits are preserved."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    @transaction.atomic
    def handle(self, *args, **opts):
        rows = json.loads(
            (Path(settings.BASE_DIR) / "docs/seo/activities.json").read_text(encoding="utf-8")
        )
        for row in rows:
            slug = row.pop("existing_tour")
            activity_id = row.pop("activity_id")
            existing = ActivityListing.objects.filter(activity_id=activity_id).first()
            if existing:
                # Older staged drafts may predate these two planning fields. Preserve every editor change.
                updates = {
                    name: row[name]
                    for name in ("proposed_duration", "booking_options")
                    if not getattr(existing, name)
                }
                if opts["apply"] and existing.status == "draft" and updates:
                    ActivityListing.objects.filter(
                        pk=existing.pk, status="draft", **{name: "" for name in updates}
                    ).update(**updates)
                continue
            tour = Tour.objects.filter(slug=slug).first() if slug else None
            if opts["apply"]:
                ActivityListing.objects.create(activity_id=activity_id, tour=tour, **row)
            self.stdout.write(activity_id)
