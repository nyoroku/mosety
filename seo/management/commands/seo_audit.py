import json
from datetime import timedelta
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db.models import Q
from content.models import GuideArticle
from seo.health import inspect_inventory, AuditRun
from tours.models import PriceTier
from tours.listings import ActivityListing


class Command(BaseCommand):
    help = "Read an inventory CSV from inventory_growth.py and report on-page and catalogue health."

    def add_arguments(self, parser):
        parser.add_argument("inventory", type=Path)
        parser.add_argument(
            "--save", action="store_true", help="Save this report to the staff dashboard"
        )
        parser.add_argument("--strict", action="store_true")

    def handle(self, *args, **opts):
        with opts["inventory"].open(encoding="utf-8-sig", newline="") as stream:
            metrics, findings = inspect_inventory(stream)
        cutoff = timezone.localdate() - timedelta(days=365)
        metrics.update(
            rates_needing_approval=PriceTier.objects.filter(is_active=True)
            .filter(
                Q(verified_on__isnull=True)
                | Q(verified_on__lt=timezone.localdate() - timedelta(days=90))
                | Q(source_record="")
            )
            .count(),
            expired_active_tiers=PriceTier.objects.filter(
                is_active=True, valid_until__lt=timezone.localdate()
            ).count(),
            articles_due_for_review=GuideArticle.objects.filter(
                is_active=True, last_verified_at__lt=cutoff
            ).count(),
            activities_ready=sum(x.ready for x in ActivityListing.objects.select_related("tour")),
            field_vitals="unavailable",
            gsc="unavailable",
        )
        if opts["save"]:
            AuditRun.objects.create(
                source=opts["inventory"].name, metrics=metrics, findings=findings
            )
        self.stdout.write(json.dumps({"metrics": metrics, "findings": findings}, indent=2))
        if opts["strict"] and any(
            metrics[k]
            for k in ("sitemap_errors", "broken_links", "invalid_json_ld", "missing_required_schema", "request_errors")
        ):
            raise CommandError("Inventory has critical crawl findings.")
