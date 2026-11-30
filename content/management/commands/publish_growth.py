import csv
import json
import re
from collections import defaultdict
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import Truncator

from content.editorial import EditorialRevision
from content.models import GuideArticle
from content.publication import CONSOLIDATED_PATHS, HUB_PATHS, compile_guide, safe_guide_link
from tours.models import PriceTier, Tour

OWNER_APPROVAL = "Mosety owner approved publication and the existing rate card in chat."
FOCUS = {
    "Crescent Island": "DESTINATION",
    "Wildlife and conditions": "WILDLIFE",
}
CASE_GUIDANCE = {
    "A16": (
        " Avoid attributing an observation to a captain unless that person has checked the account.",
        "",
    ),
    "A17": (
        " A captain can add named field notes after reviewing a dated account of the actual outing.",
        "",
    ),
}


class Command(BaseCommand):
    help = "Publish the reviewed growth manuscripts and existing tour copy. Report-only without --apply."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR) / "docs" / "seo"
        today = timezone.localdate()
        with (root / "KEYWORD_MAPPING.csv").open(encoding="utf8", newline="") as file:
            rows = [row for row in csv.DictReader(file) if row["asset"]]
        groups = defaultdict(list)
        for row in rows:
            original = (root / "editorial" / (row["asset"] + ".md")).read_text(encoding="utf8")
            path = CONSOLIDATED_PATHS.get(row["asset"], row["primary_url"])
            groups[path].append((row, original))
        groups["/accommodation/"].append(
            (
                {
                    "asset": "H01-H10",
                    "keyword_cluster": "Travel planning",
                    "primary_query": "",
                    "supporting_urls": "",
                },
                (root / "HOTEL_AREA_GUIDES.md").read_text(encoding="utf8"),
            )
        )

        revisions = {
            row.asset_id: row for row in EditorialRevision.objects.select_for_update().all()
        }
        compile_groups = {}
        for path, entries in groups.items():
            blocks = []
            for row, file in entries:
                asset = row["asset"]
                rev = revisions.get(asset)
                manuscript, _, notes = file.partition("\n## Editorial record")
                if not rev or rev.manuscript.strip() != manuscript.strip():
                    raise CommandError(
                        f"Review staged manuscript {asset} before applying this batch."
                    )
                if asset == "H01-H10":
                    manuscript = re.sub(
                        r"^Unpublished editorial draft[^\n]*\n\n", "", manuscript, flags=re.M
                    )
                    manuscript = manuscript.split("**Editorial decision.**", 1)[0]
                    manuscript = manuscript.replace(
                        "Confirm the lodge pin directly before publishing an exact route.",
                        "Confirm the lodge pin with reception before setting out.",
                    )
                if asset in CASE_GUIDANCE:
                    old, new = CASE_GUIDANCE[asset]
                    manuscript = manuscript.replace(old, new)
                section = path in HUB_PATHS or len(blocks) > 0
                title, html, intro = compile_guide(manuscript, section=section)
                sources = set(re.findall(r"\]\((https://[^)]+)\)", notes))
                if path in HUB_PATHS:
                    sources.update(re.findall(r"\]\((https://[^)]+)\)", manuscript))
                sources = sorted(url for url in sources if safe_guide_link(url))
                blocks.append((row, rev, title, html, intro, sources))
            compile_groups[path] = blocks

        expected_rates = json.loads(
            (root / "approved-publication-rates.json").read_text(encoding="utf8")
        )
        rates = list(
            PriceTier.objects.select_for_update()
            .filter(is_active=True, tour__is_active=True)
            .select_related("tour")
        )
        actual_rates = [
            [
                r.tour.slug,
                r.label,
                float(r.amount_kes),
                r.pricing_mode,
                r.resident_type,
                r.min_guests,
                r.max_guests,
            ]
            for r in rates
        ]
        if sorted(actual_rates) != sorted(expected_rates):
            raise CommandError(
                "The live rate card differs from the approved snapshot. Confirm the changed rows."
            )

        tours = json.loads((root / "activities.json").read_text(encoding="utf8"))
        matched = [row for row in tours if row["existing_tour"]]
        slugs = {row["existing_tour"] for row in matched}
        live_tours = Tour.objects.filter(slug__in=slugs, is_active=True, noindex=False)
        if set(live_tours.values_list("slug", flat=True)) != slugs:
            raise CommandError(
                "Expected existing active tours. Candidate products cannot be created here."
            )

        touched = []
        journal_pages = 0
        if options["apply"]:
            for path, blocks in compile_groups.items():
                if all(block[1].status == "published" for block in blocks):
                    continue
                if path in HUB_PATHS:
                    for _, rev, title, html, _, _ in blocks:
                        self.record(rev, path, None, title, html, today)
                    touched.append(path)
                else:
                    if not re.fullmatch(r"/journal/[a-z0-9-]+/", path):
                        raise CommandError(f"Unknown public destination: {path}")
                    article = self.publish_journal(path, blocks, today)
                    for _, rev, title, _, _, _ in blocks:
                        self.record(rev, path, article, title, "", today)
                    journal_pages += 1
                    touched.append(path)

            for tier in rates:
                if not tier.verified_on or not tier.source_record.strip():
                    tier.verified_on = today
                    tier.source_record = OWNER_APPROVAL
                    tier.save(update_fields=["verified_on", "source_record"])
            if touched:
                for row in matched:
                    self.publish_existing_tour(row)
        self.stdout.write(
            json.dumps(
                {
                    "applied": options["apply"],
                    "manuscripts": len(rows) + 1,
                    "target_pages": len(compile_groups),
                    "rates": len(rates),
                    "existing_tours": len(matched),
                    "journal_pages_changed": journal_pages,
                    "changed_paths": touched,
                    "planning_estimates": 13,
                    "new_activity_rows": 0,
                },
                indent=2,
            )
        )

    @staticmethod
    def record(rev, path, article, title, html, today):
        rev.target_path = path
        rev.article = article
        rev.title = title
        rev.published_html = html
        rev.status = "published"
        rev.reviewer = "Mosety site owner"
        rev.reviewed_on = today
        if not rev.source_notes:
            rev.source_notes = OWNER_APPROVAL
        rev.full_clean()
        rev.save()

    @staticmethod
    def publish_journal(path, blocks, today):
        row, _, title, _, intro, _ = blocks[0]
        slug = path.strip("/").split("/")[-1]
        article, created = GuideArticle.objects.select_for_update().get_or_create(
            slug=slug,
            defaults={
                "title": title,
                "content_type": FOCUS.get(row["keyword_cluster"], "PLANNING"),
                "is_active": False,
            },
        )
        if not created and (not article.is_active or article.noindex or article.canonical_override):
            raise CommandError(f"Editorial hold or alternate canonical must be resolved on {path}.")
        article.title = title
        article.seo_title = Truncator(title).chars(69)
        article.meta_description = Truncator(intro).chars(157)
        article.excerpt = Truncator(intro).chars(250)
        article.og_title = Truncator(title).chars(99)
        article.og_description = Truncator(intro).chars(198)
        article.body = "\n".join(b[3] for b in blocks)
        article.author_name = "Mosety Editorial Team"
        article.author_bio = ""
        article.reviewer_name = ""
        article.primary_query = Truncator(row["primary_query"]).chars(159)
        article.reviewed_on = today
        article.last_verified_at = today
        article.source_notes = "\n".join(sorted(set().union(*(b[5] for b in blocks))))
        article.review_notes = (
            OWNER_APPROVAL + " Visitor guidance and sourced facts; no field observations claimed."
        )
        article.is_active = True
        article.updated_at = timezone.now()
        fields = (
            "title",
            "seo_title",
            "meta_description",
            "excerpt",
            "body",
            "author_name",
            "og_title",
            "og_description",
            "author_bio",
            "reviewer_name",
            "primary_query",
            "reviewed_on",
            "last_verified_at",
            "source_notes",
            "review_notes",
            "is_active",
            "updated_at",
        )
        GuideArticle.objects.filter(pk=article.pk).update(
            **{field: getattr(article, field) for field in fields}
        )
        related_slugs = set(re.findall(r"/boat-rides/([a-z0-9-]+)/", article.body))
        article.related_tours.add(
            *Tour.objects.filter(slug__in=related_slugs, is_active=True, noindex=False)
        )
        return article

    @staticmethod
    def publish_existing_tour(row):
        slug = row["existing_tour"]
        if slug == "groups-corporate":
            summary = "Plan a group boat ride on Lake Naivasha with a confirmed headcount and boat allocation."
            description = (
                summary
                + " Give one coordinator the passenger list and meeting time. Ask Mosety to confirm the group rate, the arrival window and the number of boats before the outing."
            )
        else:
            summary = row["short_description"]
            description = row["full_description"]
        included = "Boat and skipper for the rate option and time confirmed in writing."
        excluded = (
            "Road transport, optional extras and third-party charges unless separately agreed."
        )
        if slug == "crescent-island":
            excluded = "Sanctuary admission is paid directly to Crescent Island. Agree the boat’s return and waiting arrangements before leaving."
        Tour.objects.filter(slug=slug, is_active=True, noindex=False).update(
            summary=summary,
            description=description,
            included=included,
            excluded=excluded,
        )
