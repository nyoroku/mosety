"""Read-only content inventory and configured internal-link validation."""
import collections
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'boats.settings')
import django
django.setup()
from bs4 import BeautifulSoup
from django.test import Client
from django.utils.html import strip_tags
from seo.models import LocalPage, FAQ, InternalLink
from content.models import GuideArticle
from tours.models import Tour
from core.models import SiteSettings

def run():
    pages = list(LocalPage.objects.filter(is_active=True, allow_indexing=True))
    lengths = [len(strip_tags(x.content).split()) for x in pages]
    client = Client(HTTP_HOST='www.mosetyboatridesnaivasha.co.ke', secure=True)
    links = []
    for url in sorted(set(InternalLink.objects.filter(is_active=True).values_list('url', flat=True))):
        if url.startswith('/'):
            response = client.get(url, secure=True)
            links.append({'url': url, 'status': response.status_code,
                          'redirect': response.get('Location')})
    site = SiteSettings.get_solo()
    report = {
        'indexable_local_pages': len(pages),
        'local_pages_under_200_words': sum(n < 200 for n in lengths),
        'local_page_samples': [{'url': x.get_absolute_url(), 'words': len(strip_tags(x.content).split()),
                               'excerpt': strip_tags(x.content)[:900]} for x in pages[:5]],
        'faq_records': FAQ.objects.count(),
        'active_articles': GuideArticle.objects.filter(is_active=True).count(),
        'active_tours': Tour.objects.filter(is_active=True).count(),
        'configured_internal_links': links,
        'ga4_configured_in_database': bool(site.ga4_measurement_id),
        'gsc_html_verification_in_database': bool(site.gsc_verification_code),
    }
    sitemap = client.get('/sitemap.xml', secure=True)
    from xml.etree import ElementTree as ET
    root = ET.fromstring(sitemap.content)
    locations = [x.text for x in root.iter() if x.tag.endswith('}loc')]
    report['sitemap'] = {'status': sitemap.status_code, 'urls': len(locations),
                         'unique_urls': len(set(locations)),
                         'duplicate_urls': {url: n for url, n in collections.Counter(locations).items() if n > 1}}
    routes = ['/', '/prices/', '/boat-rides/', '/questions/', '/destinations/', '/faq/',
              '/journal/', '/boat-rides/hippo-bird-safari/', pages[0].get_absolute_url() if pages else '/']
    report['pages'] = []
    for route in routes:
        response = client.get(route, secure=True)
        soup = BeautifulSoup(response.content, 'html.parser')
        invalid = []
        for node in soup.select('script[type="application/ld+json"]'):
            try:
                json.loads(node.get_text())
            except ValueError as exc:
                invalid.append(str(exc))
        report['pages'].append({'url': route, 'status': response.status_code,
            'bytes': len(response.content), 'invalid_json_ld': invalid,
            'canonical': [x.get('href') for x in soup.select('link[rel=canonical]')],
            'robots': [x.get('content') for x in soup.select('meta[name=robots]')]})
    output = ROOT / 'audit-evidence' / ('local-' + (sys.argv[1] if len(sys.argv) > 1 else 'current') + '.json')
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ['local_page_samples', 'configured_internal_links']}, indent=2))
    print('Broken configured links:', [x for x in links if x['status'] >= 400])

if __name__ == '__main__':
    run()
