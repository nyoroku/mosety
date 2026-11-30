"""Read-only anonymous HTML inventory. Public mode respects robots and rate limits."""

import argparse
import csv
import json
import os
import sys
import time
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "boats.settings")
BASE = "https://www.mosetyboatridesnaivasha.co.ke"
SKIP = (
    "/admin/",
    "/dashboard/",
    "/crew/dashboard/",
    "/loyalty/api/",
    "/tinymce/",
    "/static/",
    "/media/",
)
AGENT = "MosetyReadOnlyAudit/1.0"


def run(output, public=False, include_held=False):
    import django

    django.setup()
    from django.test import Client
    from seo.models import LocalPage, Redirect

    client = Client(HTTP_HOST=urlsplit(BASE).netloc, raise_request_exception=False)
    session = requests.Session()
    session.headers["User-Agent"] = AGENT
    robots = RobotFileParser()
    if public:
        resp = session.get(BASE + "/robots.txt", timeout=15)
        resp.raise_for_status()
        robots.parse(resp.text.splitlines())

    def get(path):
        if public:
            time.sleep(max(1, robots.crawl_delay(AGENT) or 0))
            if not robots.can_fetch(AGENT, BASE + path):
                return 0, {}, b""
            response = session.get(BASE + path, timeout=20, allow_redirects=False)
        else:
            response = client.get(path, secure=True)
        return response.status_code, response.headers, response.content

    def sitemap(path):
        status, _, body = get(path)
        if status != 200:
            raise RuntimeError(f"{path} returned {status}")
        root = ElementTree.fromstring(body)
        pages = {}
        for entry in root:
            location = entry.findtext("{*}loc")
            if urlsplit(location).netloc != urlsplit(BASE).netloc:
                raise ValueError(f"Foreign sitemap URL: {location}")
            target = urlsplit(location).path
            if root.tag.endswith("sitemapindex"):
                pages.update(sitemap(target))
            else:
                pages[target] = entry.findtext("{*}lastmod", "")
        return pages

    listed = sitemap("/sitemap.xml")
    queue = deque(["/", *listed])
    if include_held and not public:
        queue.extend(p.get_absolute_url() for p in LocalPage.objects.filter(is_active=True))
        queue.extend(Redirect.objects.filter(is_active=True).values_list("old_path", flat=True))
    rows, edges = {}, defaultdict(set)
    while queue:
        path = queue.popleft()
        if path in rows or not path.startswith("/") or path.startswith(SKIP):
            continue
        try:
            status, headers, body = get(path)
        except requests.RequestException as exc:
            status, headers, body = 0, {"X-Audit-Error": type(exc).__name__}, b""
        row = rows[path] = dict(
            url=BASE + path,
            status=status,
            final_url=BASE + path,
            content_type=headers.get("Content-Type", ""),
            error=headers.get("X-Audit-Error", ""),
            redirect=headers.get("Location", ""),
            canonical="",
            title="",
            description="",
            h1="",
            robots="",
            x_robots=headers.get("X-Robots-Tag", ""),
            words=0,
            schema="",
            invalid_json_ld=0,
            missing_alt=0,
            in_sitemap=path in listed,
            lastmod=listed.get(path, ""),
            inlinks=0,
            depth="",
            legacy_mentions="",
        )
        if row["redirect"]:
            target = urlsplit(urljoin(BASE + path, row["redirect"]))
            if target.netloc == urlsplit(BASE).netloc:
                queue.append(target.path + ("?" + target.query if target.query else ""))
        if status != 200 or "html" not in row["content_type"]:
            continue
        soup = BeautifulSoup(body, "html.parser")
        main = soup.select_one("main") or soup
        visible = main.get_text(" ", strip=True)
        row.update(
            title=soup.title.get_text(strip=True) if soup.title else "",
            h1=" | ".join(h.get_text(" ", strip=True) for h in soup.select("h1")),
            words=len(visible.split()),
            missing_alt=sum(not img.has_attr("alt") for img in soup.select("img")),
            legacy_mentions=";".join(
                word
                for word in ["paradiseboat", "nova boat rides", "katrue"]
                if word in soup.get_text(" ", strip=True).lower()
            ),
        )
        for field, selector, attr in [
            ("canonical", "link[rel=canonical]", "href"),
            ("description", "meta[name=description]", "content"),
            ("robots", "meta[name=robots]", "content"),
        ]:
            row[field] = " | ".join(tag.get(attr, "") for tag in soup.select(selector))
        types = []
        for node in soup.select('script[type="application/ld+json"]'):
            try:
                obj = json.loads(node.get_text())
                for item in obj if isinstance(obj, list) else [obj]:
                    if isinstance(item, dict):
                        types.append(str(item.get("@type", "graph")))
            except ValueError:
                row["invalid_json_ld"] += 1
        row["schema"] = ";".join(types)
        for a in soup.select("a[href]"):
            link = urlsplit(urljoin(BASE + path, a["href"]))
            if link.netloc != urlsplit(BASE).netloc or link.path.startswith(SKIP):
                continue
            target = link.path + ("?" + link.query if link.query else "")
            if target != path:
                edges[path].add(target)
                if target not in rows:
                    queue.append(target)
    depths = {"/": 0}
    queue = deque(["/"])
    while queue:
        path = queue.popleft()
        for dest in edges[path]:
            if dest not in depths:
                depths[dest] = depths[path] + 1
                queue.append(dest)
    for targets in edges.values():
        for target in targets:
            if target in rows:
                rows[target]["inlinks"] += 1
    for path, row in rows.items():
        row["depth"] = depths.get(path, "")
        current = row
        chain = set()
        while current["redirect"] and current["url"] not in chain:
            chain.add(current["url"])
            dest = urljoin(current["url"], current["redirect"])
            row["final_url"] = dest
            current = rows.get(dest.removeprefix(BASE), {"redirect": ""})
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=next(iter(rows.values())).keys())
        writer.writeheader()
        writer.writerows(rows.values())
    print(f"{len(rows)} URLs recorded in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--public", action="store_true")
    parser.add_argument("--include-held", action="store_true")
    args = parser.parse_args()
    run(args.output, args.public, args.include_held)
