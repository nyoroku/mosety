import csv
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from content.models import GuideArticle
from content.editorial import EditorialRevision


class Command(BaseCommand):
    help = "Stage private revisions without changing any public URL or overwriting editorial work."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    @transaction.atomic
    def handle(self, *args, **opts):
        root = Path(settings.BASE_DIR) / "docs" / "seo"
        with (root / "KEYWORD_MAPPING.csv").open(encoding="utf8", newline="") as stream:
            files = [
                (r["asset"], r["primary_url"], root / "editorial" / (r["asset"] + ".md"))
                for r in csv.DictReader(stream)
                if r["asset"]
            ]
        files.append(("H01-H10", "/accommodation/", root / "HOTEL_AREA_GUIDES.md"))
        for asset, target, file in files:
            if EditorialRevision.objects.filter(asset_id=asset).exists():
                continue
            text = file.read_text(encoding="utf8")
            manuscript, _, editorial_notes = text.partition("\n## Editorial record")
            title = manuscript.splitlines()[0].removeprefix("# ")
            article = None
            if target.startswith("/journal/"):
                article = GuideArticle.objects.filter(slug=target.strip("/").split("/")[-1]).first()
            if opts["apply"]:
                EditorialRevision.objects.create(
                    asset_id=asset,
                    target_path=target,
                    title=title,
                    article=article,
                    manuscript=manuscript.strip(),
                    source_notes=editorial_notes.strip(),
                    status="draft",
                )
            self.stdout.write(f"{asset} -> {target}")
