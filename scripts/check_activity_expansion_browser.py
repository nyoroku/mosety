"""Exercise the gallery on a disposable database and temporary synthetic images."""

import argparse
from contextlib import closing
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright
import requests

ROOT = Path(__file__).resolve().parents[1]


def check(database, chromium):
    with tempfile.TemporaryDirectory(prefix="mosety-activity-browser-") as directory:
        folder = Path(directory)
        copy = folder / "browser.sqlite3"
        with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as source:
            with closing(sqlite3.connect(copy)) as destination:
                source.backup(destination)
        env = dict(
            os.environ,
            DJANGO_SETTINGS_MODULE="boats.settings",
            DEBUG="True",
            MOSETY_DATABASE_PATH=str(copy),
            MOSETY_TEST_MEDIA=str(folder / "media"),
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        seed = """
import io, os
from pathlib import Path
import django
django.setup()
from django.conf import settings
settings.MEDIA_ROOT = Path(os.environ["MOSETY_TEST_MEDIA"])
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from PIL import Image
from tours.models import Tour
from tours.listings import TourPhoto
tour = Tour.objects.create(slug="gallery-test-fixture", name="Gallery test fixture")
for position, color in enumerate(["#a98550", "#314f45"]):
    buffer = io.BytesIO()
    Image.new("RGB", (800, 440), color).save(buffer, format="PNG")
    TourPhoto.objects.create(tour=tour, position=position,
        image=SimpleUploadedFile(f"fixture-{position}.png", buffer.getvalue()),
        alt=f"Test photo {position}", caption=f"Test caption {position}",
        rights="Synthetic test fixture", approved=True, is_hero=position == 0)
call_command("runserver", "127.0.0.1:"+os.environ["MOSETY_BROWSER_PORT"], use_reloader=False)
"""
        process = subprocess.Popen(
            [sys.executable, "-c", seed],
            cwd=ROOT,
            env={**env, "MOSETY_BROWSER_PORT": str(port)},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        base = f"http://127.0.0.1:{port}"
        try:
            for _ in range(80):
                try:
                    if requests.get(base + "/robots.txt", timeout=1).ok:
                        break
                except requests.RequestException:
                    pass
                if process.poll() is not None:
                    raise RuntimeError("The fixture server exited.")
                time.sleep(0.25)
            return test_gallery(base, chromium)
        finally:
            process.terminate()
            process.wait(timeout=10)


def test_gallery(base, chromium):
    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium)
        for width, enabled in ((390, True), (390, False), (1440, True)):
            page = browser.new_page(
                viewport={"width": width, "height": 810}, java_script_enabled=enabled
            )
            page.route(
                "**/*",
                lambda route: (
                    route.continue_() if route.request.url.startswith(base) else route.abort()
                ),
            )
            response = page.goto(base + "/boat-rides/gallery-test-fixture/", wait_until="load")
            assert response.ok
            gallery = page.locator(".tour-gallery")
            assert gallery.locator("figure").count() == 2
            assert gallery.locator("figure img").first.get_attribute("alt") == "Test photo 0"
            assert (
                page.locator("img[fetchpriority=high]").first.get_attribute("alt") == "Test photo 0"
            )
            assert not page.evaluate("document.documentElement.scrollWidth > innerWidth+1")
            if enabled:
                track = gallery.locator(".tour-gallery-track")
                track.focus()
                page.keyboard.press("ArrowRight")
                page.wait_for_function(
                    "document.querySelector('.tour-gallery-track').scrollLeft > 0"
                )
                gallery.get_by_role("button", name="Previous photo").click()
                page.wait_for_function(
                    "document.querySelector('.tour-gallery-track').scrollLeft == 0"
                )
            else:
                assert gallery.locator("nav a").last.get_attribute("href") == "#tour-photo-2"
            results.append(
                {
                    "width": width,
                    "javascript": enabled,
                    "keyboard_or_native_links": "passed",
                    "alt_and_hero": "passed",
                }
            )
            page.close()
        browser.close()
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("--chromium")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = json.dumps(check(args.database, args.chromium), indent=2)
    if args.output:
        args.output.write_text(evidence + "\n", encoding="utf-8")
    print(evidence)
