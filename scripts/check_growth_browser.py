"""Mobile and desktop smoke checks on the local staging instance, without creating an enquiry."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright


def run(base, executable, output):
    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable, headless=True)
        for width, js in [(390, True), (390, False), (1440, True)]:
            page = browser.new_page(
                viewport={"width": width, "height": 844}, java_script_enabled=js
            )
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            if width == 390 and js:
                cd = page.context.new_cdp_session(page)
                cd.send("Network.enable")
                cd.send(
                    "Network.emulateNetworkConditions",
                    {
                        "offline": False,
                        "latency": 120,
                        "downloadThroughput": 200000,
                        "uploadThroughput": 100000,
                    },
                )
            page.add_init_script(
                """window.lab={lcp:null,cls:0};new PerformanceObserver(list=>{for(const e of list.getEntries())window.lab.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput)window.lab.cls+=e.value}).observe({type:'layout-shift',buffered:true});"""
            )
            for path in [
                "/",
                "/prices/",
                "/boat-rides/hippo-bird-safari/",
                "/questions/",
                "/book/?tour=hippo-bird-safari&adults=8",
            ]:
                response = page.goto(base + path, wait_until="domcontentloaded", timeout=60000)
                page.locator("h1").first.wait_for(timeout=20000)
                if not js:
                    # DOMContentLoaded can fire before CSS if scripting is disabled.
                    page.wait_for_load_state("load", timeout=60000)
                if path == "/" and js:
                    page.locator(".lake-hero-photo").evaluate("(im)=>im.decode()")
                    try:
                        page.wait_for_function(
                            "window.lab && window.lab.lcp !== null", timeout=6000
                        )
                    except Exception:
                        pass
                data = {
                    "path": path,
                    "width": width,
                    "javascript": js,
                    "status": response.status,
                    "h1": page.locator("h1").count(),
                    "overflow": page.evaluate(
                        "document.documentElement.scrollWidth > innerWidth+1"
                    ),
                    "lab": page.evaluate("window.lab || null"),
                }
                if path.startswith("/book/"):
                    data["adults"] = page.locator("[name=adults]").input_value()
                    data["selected_tour"] = (
                        page.locator("select[name=tour] option:checked").inner_text().strip()
                    )
                if path == "/" and width == 390 and js:
                    screenshot = "mobile.png" if base.startswith("https://") else "staging-mobile.png"
                    page.screenshot(path=str(output.with_name(screenshot)))
                if path == "/" and width == 390:
                    menu = page.locator("header details summary:visible").first
                    if menu.count():
                        menu.focus()
                        page.keyboard.press("Enter")
                        data["keyboard_menu_open"] = menu.evaluate("s=>s.parentElement.open")
                data["js_errors"] = errors.copy()
                results.append(data)
            page.close()
        browser.close()
    output.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf8")
    for r in results:
        assert r["status"] == 200 and r["h1"] == 1 and not r["overflow"], r
        if "adults" in r:
            assert r["adults"] == "8" and "Hippo" in r["selected_tour"], r
        assert r.get("keyboard_menu_open", True) and not r["js_errors"], r


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://127.0.0.1:8742")
    p.add_argument("--chromium")
    p.add_argument("--output", type=Path, default=Path("docs/seo/browser-checks.json"))
    a = p.parse_args()
    if urlsplit(a.base).hostname not in ("127.0.0.1", "localhost"):
        p.error("Use a local staging server.")
    run(a.base, a.chromium, a.output)
