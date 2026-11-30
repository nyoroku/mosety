from django.core.management.base import BaseCommand
from tours.listings import ActivityListing, export_listings, eligible_records


class Command(BaseCommand):
    help = "Produce a ready-only owner worksheet. No external submission."

    def add_arguments(self, parser):
        parser.add_argument("--format", choices=["json", "csv"], default="json")
        parser.add_argument("--id", action="append", dest="ids")

    def handle(self, *args, **opts):
        records = ActivityListing.objects.select_related("tour").order_by("activity_id")
        if opts["ids"]:
            records = records.filter(activity_id__in=opts["ids"])
        return export_listings(eligible_records(records), opts["format"])
