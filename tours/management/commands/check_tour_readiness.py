import json
from django.core.management.base import BaseCommand, CommandError
from tours.listings import ActivityListing


class Command(BaseCommand):
    help = "Report current blockers without changing listings."

    def add_arguments(self, parser):
        parser.add_argument("--id")
        parser.add_argument("--include-archive", action="store_true")
        parser.add_argument("--strict", action="store_true")

    def handle(self, *args, **opts):
        qs = ActivityListing.objects.select_related("tour").order_by("activity_id")
        if opts["id"]:
            qs = qs.filter(activity_id=opts["id"])
        elif not opts["include_archive"]:
            qs = qs.filter(catalogue_scope=True)
        rows = [
            dict(
                id=r.activity_id,
                candidate_key=r.candidate_key,
                variant_of=r.variant_of.slug if r.variant_of_id else None,
                status=r.status,
                ready=r.ready,
                blockers=r.blockers,
                checks=r.problems(),
            )
            for r in qs
        ]
        self.stdout.write(json.dumps(rows, ensure_ascii=False, indent=2))
        if opts["strict"] and (not rows or any(not r["ready"] for r in rows)):
            raise CommandError("Unready or missing records.")
