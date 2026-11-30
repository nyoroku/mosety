"""Verify the approved Mosety publication without creating live bookings."""

import csv
import json
import time
from pathlib import Path
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "seo"
BASE = "https://www.mosetyboatridesnaivasha.co.ke"
CONSOLIDATED = {
    "A29": "/journal/nairobi-to-lake-naivasha-day-trip-by-matatu-or-car/",
    "A36": "/boat-rides/groups-corporate/",
}


def run():
    with (DOCS / "KEYWORD_MAPPING.csv").open(encoding="utf8", newline="") as source:
        pages = {
            CONSOLIDATED.get(row["asset"], row["primary_url"])
            for row in csv.DictReader(source)
            if row["asset"]
        }
    price_rows = json.loads((DOCS / "approved-publication-rates.json").read_text(encoding="utf8"))
    paths = pages | {"/boat-rides/" + row[0] + "/" for row in price_rows}
    checks = {}

    with requests.Session() as client:
        client.headers["User-Agent"] = "MosetyReadOnlyAudit/1.0"

        def get(path):
            for attempt in range(2):
                time.sleep(1)
                try:
                    response = client.get(BASE + path, timeout=18)
                    response.raise_for_status()
                    return response
                except requests.RequestException:
                    if attempt:
                        raise

        sitemap = get("/sitemap.xml")
        urls = [node.text for node in ElementTree.fromstring(sitemap.content).findall(".//{*}loc")]
        assert len(urls) == len(set(urls)) == 331
        assert all(BASE + path in urls for path in paths)

        for path in sorted(paths):
            response = get(path + "?utm_source=publication-check")
            page = BeautifulSoup(response.content, "html.parser")
            assert len(page.select("h1")) == 1, path
            assert [node.get("href") for node in page.select("link[rel=canonical]")] == [
                BASE + path
            ], path
            assert "noindex" not in page.select_one("meta[name=robots]")["content"], path
            text = page.get_text(" ", strip=True)
            if path.startswith("/journal/"):
                assert "By Mosety Editorial Team" in text, path
                assert page.select_one("article.article-content p"), path
            elif path.startswith("/boat-rides/"):
                assert page.select_one('[aria-label="Current rate options"]'), path
                for slug, label, _, _, _, _, _ in price_rows:
                    if path == "/boat-rides/" + slug + "/":
                        assert label in text, (path, label)
            if path == "/prices/":
                assert len(page.select("#planning-estimates dt")) == 13
                assert "Boat-only planning estimate" in text and "Kenyan Resident" in text
                for _, label, _, _, _, _, _ in price_rows:
                    assert label in text, label
            if path == "/accommodation/":
                assert "Lake Oloiden accommodation" in text and "Fisherman’s Camp" in text
                assert "Unpublished editorial draft" not in text
            if path == "/boat-rides/groups-corporate/":
                assert "guests per booking" in text and "Corporate team activities" in text
            checks[path] = {"status": response.status_code, "canonical": BASE + path}

        quote = get("/prices/estimate/?adults=8&booking_type=PRIVATE")
        assert "2 private boats" in quote.text and "7,000" in quote.text
        booking = BeautifulSoup(
            get("/book/?tour=hippo-bird-safari&adults=8").content, "html.parser"
        )
        assert booking.select_one("[name=adults]")["value"] == "8"
    return {
        "published_editorial_pages": len(pages),
        "tour_pages": 7,
        "price_rows": len(price_rows),
        "planning_options": 13,
        "unique_sitemap_urls": len(urls),
        "routes_checked": len(checks),
        "booking_and_calculator": "passed",
        "checks": checks,
    }


if __name__ == "__main__":
    report = run()
    (DOCS / "publication-live-checks.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "checks"}, indent=2))
