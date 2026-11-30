from types import SimpleNamespace
from urllib.parse import urlsplit

from django.contrib.sitemaps import Sitemap
from accommodation.models import PartnerHotel
from django.http import Http404, HttpResponse
from django.template.loader import render_to_string
from django.urls import reverse

from core.models import SiteSettings
from resources.sitemaps import ResourceGuideSitemap, ResourceStaticSitemap
from .sitemaps import (
    BlogSitemap,
    GuideArticleSitemap,
    LocalPageSitemap,
    StaticViewSitemap,
    TourSitemap,
)


class HotelSitemap(Sitemap):
    def items(self):
        return PartnerHotel.objects.filter(
            is_active=True, logistics_reviewed_on__isnull=False
        ).exclude(logistics_evidence="")

    def lastmod(self, hotel):
        return hotel.updated_at


GROUPS = {
    "pages": StaticViewSitemap,
    "tours": TourSitemap,
    "journal": GuideArticleSitemap,
    "articles": BlogSitemap,
    "destinations": LocalPageSitemap,
    "guides": ResourceGuideSitemap,
    "resources": ResourceStaticSitemap,
    "hotels": HotelSitemap,
}


def sitemap_view(request, group=None, index=False):
    base = SiteSettings.get_solo().base_url.rstrip("/")
    if index:
        locations = [
            base + reverse("group_sitemap", args=[name])
            for name, cls in GROUPS.items()
            if name != "hotels" or cls().items().exists()
        ]
        return HttpResponse(
            render_to_string("seo/sitemap_index.xml", {"locations": locations}),
            content_type="application/xml",
        )
    if group and group not in GROUPS:
        raise Http404
    domain = urlsplit(base).netloc
    site = SimpleNamespace(domain=domain, name=domain)
    entries = {}
    for name, cls in GROUPS.items():
        if group and group != name:
            continue
        for entry in cls().get_urls(site=site, protocol="https"):
            entries.setdefault(entry["location"], entry)
    xml = render_to_string("sitemap.xml", {"urlset": entries.values()})
    return HttpResponse(xml, content_type="application/xml")
