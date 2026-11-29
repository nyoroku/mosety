"""Crawl public sitemap pages and their internal hrefs using the local app.

No external requests, booking POSTs, or database mutations. A sitemap presence
alone does not count as an HTML inlink or prove search-engine indexing.
"""
import collections
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit, urljoin
from xml.etree import ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'boats.settings')
import django
django.setup()
from bs4 import BeautifulSoup
from django.test import Client

client = Client(HTTP_HOST='www.mosetyboatridesnaivasha.co.ke')
root = ET.fromstring(client.get('/sitemap.xml', secure=True).content)
paths = sorted({urlsplit(n.text).path for n in root.iter() if n.tag.endswith('}loc')})
queue = collections.deque(paths)
seen = set()
results = {}
edges = collections.defaultdict(set)
while queue:
    path = queue.popleft()
    if path in seen or path.startswith(('/admin/', '/dashboard/', '/crew/', '/bookings/', '/loyalty/', '/static/', '/media/')):
        continue
    seen.add(path)
    response = client.get(path, secure=True)
    results[path] = {'status': response.status_code, 'redirect': response.get('Location')}
    if response.status_code != 200 or 'text/html' not in response.get('Content-Type', ''):
        continue
    soup = BeautifulSoup(response.content, 'html.parser')
    results[path]['title'] = soup.title.get_text(strip=True) if soup.title else ''
    for a in soup.select('a[href]'):
        parsed = urlsplit(urljoin('https://www.mosetyboatridesnaivasha.co.ke' + path, a['href']))
        if parsed.scheme not in ('', 'http', 'https') or parsed.netloc not in ('', 'www.mosetyboatridesnaivasha.co.ke', 'mosetyboatridesnaivasha.co.ke'):
            continue
        if not parsed.path.startswith('/'):
            continue
        target = parsed.path + ('?' + parsed.query if parsed.query else '')
        edges[target].add(path)
        if target not in seen:
            queue.append(target)
    if len(seen) % 100 == 0:
        print('Crawled',len(seen),'pages',flush=True)

report = {
    'sitemap_unique_pages': len(paths), 'crawled_urls': len(results),
    'broken_links': [{'url': p, **r, 'sources': sorted(edges[p])[:12]} for p, r in results.items() if r['status'] >= 400],
    'redirected_links': [{'url': p, **r, 'sources': sorted(edges[p])[:5]} for p, r in results.items() if 300 <= r['status'] < 400],
    'sitemap_pages_without_html_inlinks': [p for p in paths if p != '/' and not edges[p]],
    'important_page_inlinks': {p: len(edges[p]) for p in paths if p.startswith('/boat-rides/') or p in ['/prices/', '/contact/', '/journal/', '/crescent-island/']},
}
(ROOT / 'audit-evidence' / 'internal-link-crawl.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ('redirected_links', 'sitemap_pages_without_html_inlinks')},indent=2))
print('Pages without HTML inlinks:',len(report['sitemap_pages_without_html_inlinks']))
