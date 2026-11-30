import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from seo.health import inspect_inventory


class Command(BaseCommand):
    help = "Read a crawl CSV, report broken HTML links and unreachable sitemap entries."

    def add_arguments(self, parser):
        parser.add_argument("inventory", type=Path)

    def handle(self, *args, **opts):
        with opts["inventory"].open(encoding="utf-8-sig", newline="") as stream:
            _, findings = inspect_inventory(stream)
        issues = {
            k: findings[k] for k in ("broken_links", "unreachable_sitemap_pages", "request_errors")
        }
        self.stdout.write(json.dumps(issues, indent=2))
        if any(issues.values()):
            raise CommandError("Review link findings.")
