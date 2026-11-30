"""Exercise real browser submissions using a temporary copy of a migrated staging DB."""

import argparse
from datetime import date, timedelta
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit
import requests
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def run(source, chromium):
    result = []
    with tempfile.TemporaryDirectory(prefix="mosety-booking-") as temp:
        db = Path(temp) / "test.sqlite3"
        with (
            sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True) as src,
            sqlite3.connect(db) as conn,
        ):
            src.backup(conn)
            conn.execute("update core_sitesettings set ga4_measurement_id='G-FIXTURE' where id=1")
        src.close()
        conn.close()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = dict(os.environ, MOSETY_DATABASE_PATH=str(db), DEBUG="True")
        server = subprocess.Popen(
            [sys.executable, "manage.py", "runserver", f"127.0.0.1:{port}", "--noreload"],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            for _ in range(80):
                try:
                    if requests.get(base + "/robots.txt", timeout=1).ok:
                        break
                except requests.RequestException:
                    pass
                if server.poll() is not None:
                    raise RuntimeError("Test server exited")
                time.sleep(0.25)
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=chromium)
                for js in [True, False]:
                    page = browser.new_page(
                        java_script_enabled=js, viewport={"width": 390, "height": 844}
                    )

                    def intercept(route):
                        # Keep analytics synthetic and avoid third-party contact during checkout.
                        if urlsplit(route.request.url).hostname == "127.0.0.1":
                            route.continue_()
                        else:
                            route.fulfill(
                                status=200, body="", content_type="application/javascript"
                            )

                    page.route("**/*", intercept)
                    path = "/book/hippo-bird-safari/?utm_source=google&utm_medium=activities&utm_content=mosety-t01&adults=8"
                    page.goto(base + path, wait_until="networkidle")
                    page.locator("#id_name").fill("Local acceptance fixture")
                    page.locator("#id_phone").fill("0700000001")
                    page.locator("#id_trip_date").fill(
                        (date.today() + timedelta(days=5)).isoformat()
                    )
                    page.locator("#id_booking_type").select_option("PRIVATE")
                    if js:
                        page.wait_for_function("Boolean(window.htmx)")
                    with page.expect_response(
                        lambda r: r.request.method == "POST" and urlsplit(r.url).path == "/book/"
                    ) as pending:
                        page.get_by_role("button", name="Submit Booking Request").click()
                    response = pending.value
                    page.locator("#booking-success-box").wait_for()
                    assert (
                        response.status == 200
                        and (response.request.headers.get("hx-request") == "true") == js
                    )
                    assert page.get_by_role("heading", level=1).count() == 1
                    events = (
                        page.evaluate(
                            "() => Array.from(window.dataLayer||[]).filter(e=>e[0]==='event').map(e=>e[1])"
                        )
                        if js
                        else []
                    )
                    if js:
                        assert events.count("booking_submitted") == 1, events
                    with sqlite3.connect(db) as conn:
                        count, party, total, medium = conn.execute(
                            "select count(*),max(party_size),max(estimated_total),max(utm_medium) from bookings_bookinglead where name='Local acceptance fixture'"
                        ).fetchone()
                    conn.close()
                    assert (count, party, medium) == (
                        len(result) + 1,
                        8,
                        "activities",
                    ) and total > 0
                    result.append(
                        dict(
                            javascript=js,
                            htmx=js,
                            status=response.status,
                            saved_party=party,
                            boat_estimate=total,
                            attribution=medium,
                            events=events,
                            whatsapp_link=page.locator(
                                '#booking-success-box a[href^="https://wa.me/"]'
                            ).count()
                            > 0,
                        )
                    )
                    if js:
                        page.goto(base + "/prices/", wait_until="networkidle")
                        option = page.locator("#calc-tour option").filter(has_text="Hippo & Bird Safari").first
                        page.select_option("#calc-tour", value=option.get_attribute("value"))
                        page.fill("#calc-adults", "8")
                        page.locator("#calc-type").select_option("PRIVATE")
                        page.get_by_role("button", name="Calculate boat estimate").click()
                        page.locator("#quote-result-target").get_by_text("7,000", exact=False).wait_for()
                        page.locator("#calc-type").select_option("SHARED")
                        error = page.locator("#quote-result-target [role=status]")
                        error.wait_for()
                        assert "Please contact Mosety" in error.inner_text()
                        result[-1]["invalid_estimate_replaces_stale_price"] = True
                    page.close()
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=15)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("database", type=Path)
    p.add_argument("--chromium")
    args = p.parse_args()
    report = run(args.database, args.chromium)
    (ROOT / "docs/seo/booking-browser-checks.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )
    print(json.dumps(report, indent=2))
