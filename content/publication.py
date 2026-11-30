"""Controlled publication of the owner-approved SEO growth manuscripts."""

from urllib.parse import urlsplit

import markdown
from bs4 import BeautifulSoup
from django.utils.html import strip_tags

# Use the existing page when another manuscript covers part of the same intent.
CONSOLIDATED_PATHS = {
    "A29": "/journal/nairobi-to-lake-naivasha-day-trip-by-matatu-or-car/",
    "A36": "/boat-rides/groups-corporate/",
}
HUB_PATHS = {
    "/prices/",
    "/crescent-island/",
    "/naivasha-guide/wildlife/",
    "/naivasha-guide/",
    "/plan-your-visit/getting-here/",
    "/accommodation/",
    "/boat-rides/groups-corporate/",
}
ALLOWED_TAGS = {
    "a",
    "blockquote",
    "em",
    "h2",
    "h3",
    "h4",
    "li",
    "ol",
    "p",
    "strong",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "tr",
    "ul",
}


def safe_guide_link(value):
    if "\\" in value or any(ord(char) < 32 for char in value):
        return False
    try:
        parsed = urlsplit(value)
    except ValueError:
        return False
    return (value.startswith("/") and not value.startswith("//") and not parsed.netloc) or (
        parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username
    )


def compile_guide(manuscript, *, section=False):
    title, _, body = manuscript.strip().partition("\n")
    title = title.removeprefix("# ").strip()
    if not title or not body.strip():
        raise ValueError("Expected a guide title and a substantive body.")
    prefix = "## " + title + "\n\n" if section else ""
    if section:
        body = "\n".join(
            "#" + line if line.startswith("## ") else line for line in body.splitlines()
        )
    soup = BeautifulSoup(markdown.markdown(prefix + body, extensions=["tables"]), "html.parser")
    for node in soup.find_all(["iframe", "object", "script", "style", "svg", "template"]):
        node.decompose()
    for node in soup.find_all(True):
        if node.name not in ALLOWED_TAGS:
            node.unwrap()
            continue
        href = node.get("href", "") if node.name == "a" else ""
        node.attrs.clear()
        if href and safe_guide_link(href):
            node["href"] = href
        if node.name == "th":
            node["scope"] = "col"
    intro = soup.find("p")
    if not intro or len(strip_tags(str(soup)).split()) < 80:
        raise ValueError(f"Guide needs an introduction and substantive body: {title}")
    return title, str(soup), intro.get_text(" ", strip=True)
