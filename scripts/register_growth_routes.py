"""Inventory the loaded URLconf, with safe local GET examples for legacy, CMS and booking routes."""

import csv
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "boats.settings")
import django

django.setup()
from django.test import Client
from django.urls import URLResolver, get_resolver
from bookings.models import Tour as LegacyTour
from tours.models import Tour
from accommodation.models import PartnerHotel
from reputation.models import StaffMember
from bs4 import BeautifulSoup


def patterns(nodes, prefix=""):
    for node in nodes:
        path = prefix + str(node.pattern)
        if isinstance(node, URLResolver) and not path.startswith(("admin/", "tinymce/")):
            yield from patterns(node.url_patterns, path)
        else:
            yield path, getattr(node, "name", None) or getattr(node, "namespace", "")


def run():
    folder = ROOT / "docs/seo"
    with (folder / "ROUTE_REGISTER.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["route_pattern", "route_name", "coverage"])
        for path, name in patterns(get_resolver().url_patterns):
            scope = "public route family"
            if path.startswith(
                ("admin/", "dashboard/", "crew/dashboard/", "loyalty/api/", "tinymce/")
            ):
                scope = "staff or editor surface; excluded from public crawl"
            elif path.startswith(
                ("loyalty/success/", "crew/success/", "bookings/booking-success/")
            ):
                scope = "transaction-specific result"
            elif path.startswith(("^", "static/", "media/")):
                scope = "development asset serving"
            writer.writerow(["/" + path, name, scope])
    client = Client(HTTP_HOST="www.mosetyboatridesnaivasha.co.ke", raise_request_exception=False)
    paths = {
        "/bookings/",
        "/bookings/booking-success/",
        "/loyalty/signup/",
        "/crew/leaderboard/",
        "/careers/",
        "/services/",
        "/tours/",
    }
    for tour in LegacyTour.objects.filter(is_active=True):
        paths.update(
            "/bookings/" + tour.slug + "/" + tail
            for tail in ("", "resident/", "international/", "book/")
        )
    paths.update("/book/" + t.slug + "/" for t in Tour.objects.filter(is_active=True))
    paths.update(h.get_absolute_url() for h in PartnerHotel.objects.filter(is_active=True))
    paths.update("/crew/" + s.slug + "/" for s in StaffMember.objects.all())
    with (folder / "supplemental-routes.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["path", "status", "redirect", "canonical", "title", "h1", "robots", "x_robots"]
        )
        for path in sorted(paths):
            r = client.get(path, secure=True)
            soup = BeautifulSoup(r.content, "html.parser")
            meta = soup.select_one("meta[name=robots]")
            link = soup.select_one("link[rel=canonical]")
            writer.writerow(
                [
                    path,
                    r.status_code,
                    r.get("Location", ""),
                    link.get("href") if link else "",
                    soup.title.get_text(strip=True) if soup.title else "",
                    " | ".join(n.get_text(" ", strip=True) for n in soup.select("h1")),
                    meta.get("content") if meta else "",
                    r.get("X-Robots-Tag", ""),
                ]
            )


if __name__ == "__main__":
    run()
