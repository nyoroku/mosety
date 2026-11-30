import csv
from itertools import combinations
import re
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand
from content.models import GuideArticle
from resources.models import GuidePage
from blog.models import Post


class Command(BaseCommand):
    help = "Compare visible body shingles across journal, blog and resources. No content changes."

    def handle(self, *args, **opts):
        records = []

        def add(obj, body, live, updated, cluster):
            soup = BeautifulSoup(body or "", "html.parser")
            words = re.findall(r"\w+", soup.get_text(" ", strip=True).lower())
            shingles = set(zip(words, words[1:], words[2:], words[3:]))
            links = [a["href"] for a in soup.select("a[href]")]
            records.append(
                (
                    dict(
                        url=obj.get_absolute_url(),
                        title=obj.title,
                        cluster=cluster,
                        intent=getattr(obj, "primary_query", "")
                        or getattr(obj, "target_keyword", "")
                        or obj.title,
                        status="live" if live else "held",
                        updated=updated,
                        words=len(words),
                        sources=" ".join(x for x in links if x.startswith("http")),
                        authored_links=" ".join(x for x in links if x.startswith("/")),
                        commercial_context="linked"
                        if any("/boat-rides/" in x or "/prices/" in x for x in links)
                        else "review CTA",
                        original_value="Requires human review of firsthand evidence",
                        clicks="unavailable",
                        backlinks="unavailable",
                        nearest="",
                        body_similarity=0.0,
                        decision="Keep for review",
                    ),
                    shingles,
                )
            )

        for a in GuideArticle.objects.all():
            add(a, a.body, a.is_active, a.updated_at, a.content_type)
        for p in Post.objects.all():
            add(p, p.content, p.status == "published", p.updated_at, "blog")
        for g in GuidePage.objects.select_related("category"):
            add(g, g.body, g.is_active and g.allow_indexing, g.updated_at, g.category.name)
        for (a, wa), (b, wb) in combinations(records, 2):
            shared = len(wa & wb)
            score = round(shared / max(1, len(wa) + len(wb) - shared), 3)
            for row, other in ((a, b), (b, a)):
                if score > row["body_similarity"]:
                    row.update(body_similarity=score, nearest=other["url"])
        writer = csv.DictWriter(
            self.stdout, fieldnames=records[0][0] if records else ["url"], lineterminator="\n"
        )
        writer.writeheader()
        for row, _ in records:
            if row["body_similarity"] >= 0.65:
                row["decision"] = "Consolidate candidate; verify query and link evidence first"
            elif row["words"] < 250 or row["commercial_context"] == "review CTA":
                row["decision"] = "Improve"
            writer.writerow(row)
