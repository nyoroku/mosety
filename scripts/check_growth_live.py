"""Read-only production smoke checks for the Mosety SEO growth release."""
import json
import time
from pathlib import Path
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

BASE = "https://www.mosetyboatridesnaivasha.co.ke"
ROOT = Path(__file__).resolve().parents[1]


def check():
    checks = {}
    previous = 0
    with requests.Session() as client:
        client.headers["User-Agent"] = "MosetyReadOnlyAudit/1.0"

        def get(path, **kwargs):
            nonlocal previous
            time.sleep(max(0, 1 - (time.monotonic() - previous)))
            previous = time.monotonic()
            return client.get(path if path.startswith("http") else BASE + path, timeout=20, **kwargs)

        def sitemap(path):
            response = get(path)
            response.raise_for_status()
            assert not response.headers.get("X-Robots-Tag"), path
            return [n.text for n in ElementTree.fromstring(response.content).findall(".//{*}loc")]

        index = sitemap("/sitemaps/index.xml")
        grouped = [url for group in index for url in sitemap(group)]
        aggregate = sitemap("/sitemap.xml")
        assert len(grouped) == len(set(grouped)) and set(grouped) == set(aggregate)
        assert all(url.startswith(BASE + "/") for url in grouped)
        checks["sitemap"] = {"groups": len(index), "unique_canonical_urls": len(grouped)}

        for path in ("/", "/prices/", "/boat-rides/", "/boat-rides/hippo-bird-safari/",
                     "/journal/", "/questions/", "/accommodation/", "/plan-your-visit/getting-here/",
                     "/resources/pricing/"):
            response = get(path, params={"utm_source":"release-check"})
            response.raise_for_status()
            page = BeautifulSoup(response.content,"html.parser")
            assert len(page.select("h1")) == 1, path
            assert [a.get("href") for a in page.select("link[rel=canonical]")] == [BASE + path], path
            assert page.select_one('meta[property="og:url"]')["content"] == BASE + path
            schemas = [json.loads(node.get_text()) for node in page.select('script[type="application/ld+json"]')]
            checks[path] = {"status":response.status_code,"schema_count":len(schemas),"canonical":BASE+path}
            if path == "/questions/":
                assert len(page.select("section[aria-labelledby=decisions] details")) == 20

        booking = get("/book/",params={"tour":"hippo-bird-safari","adults":8})
        form = BeautifulSoup(booking.content,"html.parser")
        assert booking.ok and "HX-Request" in booking.headers["Vary"]
        assert form.select_one("[name=adults]")["value"] == "8"
        assert "Hippo" in form.select_one("select[name=tour] option[selected]").get_text()
        checks["booking_prefill"] = booking.status_code

        quote = get("/prices/estimate/?adults=8&booking_type=PRIVATE",headers={"HX-Request":"true"})
        invalid = get("/prices/estimate/?adults=999&booking_type=PRIVATE",headers={"HX-Request":"true"})
        assert quote.ok and "2 private boats" in quote.text and "7,000" in quote.text
        assert "noindex" in quote.headers["X-Robots-Tag"] and "HX-Request" in quote.headers["Vary"]
        assert invalid.status_code == 400
        checks["pricing"] = {"quote_status":quote.status_code,"boats":2,"estimate_kes":7000,"invalid_party_status":400}

        hold = get("/best-boat-rides-naivasha-near-ahero/")
        assert hold.ok and "noindex" in BeautifulSoup(hold.content,"html.parser").select_one("meta[name=robots]")["content"]
        assert BASE+"/best-boat-rides-naivasha-near-ahero/" not in grouped
        checks["held_route"] = hold.status_code

        for path in ("/admin/content/editorialrevision/", "/admin/tours/activitylisting/", "/dashboard/"):
            response = get(path,allow_redirects=False)
            assert response.status_code == 302 and "/admin/login/" in response.headers["Location"]
        checks["private_admin_requires_login"] = True

        for path in ("/static/images/gallery/mosety-boat-safari-640.webp",
                     "/static/js/vendor/htmx.org-2.0.4.min.js",
                     "/static/js/price-estimate.js","/static/fonts/manrope-latin-normal.woff2"):
            response = get(path)
            assert response.status_code == 200 and response.content, path
            if path.endswith(".webp"):
                assert response.content[:4] == b"RIFF" and response.content[8:12] == b"WEBP", path
            checks[path] = {"status":response.status_code,"content_type":response.headers.get("Content-Type"),
                            "bytes":len(response.content)}

        redirect = get("http://www.mosetyboatridesnaivasha.co.ke/prices/?utm_source=release-check", allow_redirects=False)
        checks["http_www_redirect"] = {"status":redirect.status_code,"location":redirect.headers.get("Location")}
        try:
            apex = get("https://mosetyboatridesnaivasha.co.ke/", allow_redirects=False)
            checks["apex_https"] = {"status":apex.status_code,"location":apex.headers.get("Location")}
        except requests.exceptions.SSLError:
            checks["apex_https"] = {"status":"TLS verification failed"}
    return checks


if __name__ == "__main__":
    result = check()
    (ROOT/"docs/seo/production-smoke-checks.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
