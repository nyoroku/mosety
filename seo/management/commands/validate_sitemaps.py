import json
from urllib.parse import urlsplit
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand, CommandError
from django.test import Client
from core.models import SiteSettings


class Command(BaseCommand):
    help = (
        "Validate sitemap index, uniqueness, canonical and robots using anonymous local rendering."
    )

    def add_arguments(self, parser):
        parser.add_argument("--group")

    def handle(self, *args, **opts):
        base = SiteSettings.get_solo().base_url.rstrip("/")
        client = Client(HTTP_HOST=urlsplit(base).netloc, raise_request_exception=False)

        def locations(path):
            response = client.get(path, secure=True)
            if response.status_code != 200:
                raise CommandError(f"{path} returned {response.status_code}")
            return [
                node.text for node in ElementTree.fromstring(response.content).findall(".//{*}loc")
            ]

        groups = locations("/sitemaps/index.xml")
        if opts["group"]:
            groups = [u for u in groups if urlsplit(u).path == f"/sitemaps/{opts['group']}.xml"]
            if not groups:
                raise CommandError("Unknown group.")
        seen = set()
        errors = []
        for group in groups:
            if not group.startswith(base + "/"):
                raise CommandError("Unexpected group host.")
            for url in locations(urlsplit(group).path):
                if url in seen or not url.startswith(base + "/"):
                    errors.append({"url": url, "issue": "duplicate or foreign URL"})
                    continue
                seen.add(url)
                response = client.get(urlsplit(url).path, secure=True)
                soup = BeautifulSoup(response.content, "html.parser")
                canon = [link.get("href") for link in soup.select("link[rel=canonical]")]
                robots = (
                    " ".join(n.get("content", "") for n in soup.select("meta[name=robots]"))
                    + " "
                    + response.get("X-Robots-Tag", "")
                )
                if response.status_code != 200 or canon != [url] or "noindex" in robots.lower():
                    errors.append(
                        dict(url=url, status=response.status_code, canonical=canon, robots=robots)
                    )
        if not opts["group"] and seen != set(locations("/sitemap.xml")):
            errors.append({"issue": "aggregate differs from grouped sitemap"})
        self.stdout.write(
            json.dumps({"groups": len(groups), "urls": len(seen), "errors": errors}, indent=2)
        )
        if errors:
            raise CommandError("Sitemap validation failed.")
