"""Read-only public-page comparison. Run with the project's Python environment."""
import concurrent.futures
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]

def schema_types(value):
    found = set()
    if isinstance(value, dict):
        kind = value.get('@type', [])
        found.update(kind if isinstance(kind, list) else [kind])
        for item in value.values():
            found.update(schema_types(item))
    elif isinstance(value, list):
        for item in value:
            found.update(schema_types(item))
    return found
HOSTS = {
    'mosety': 'https://www.mosetyboatridesnaivasha.co.ke',
    'nova': 'https://www.novaboatridesnaivasha.co.ke',
    'vela': 'https://www.velaboatridesnaivasha.co.ke',
    'salambo': 'https://www.salamboboatridesnaivasha.co.ke',
    'tranquility': 'https://www.tranquilitynaivasha.co.ke',
    'paradise': 'https://www.paradiseboatridesnaivasha.com',
}

def inspect(item):
    name, url = item
    result = {'site': name, 'url': url}
    try:
        r = requests.get(url, timeout=30)
        r.encoding = 'utf-8'
        result.update(status=r.status_code, final_url=r.url, bytes=len(r.content),
                      seconds=round(r.elapsed.total_seconds(), 2),
                      x_robots_tag=r.headers.get('X-Robots-Tag'))
        if 'text/html' in r.headers.get('Content-Type', ''):
            s = BeautifulSoup(r.text, 'html.parser')
            result.update(
                title=s.title.get_text(strip=True) if s.title else None,
                canonical=[x.get('href') for x in s.select('link[rel=canonical]')],
                robots=[x.get('content') for x in s.select('meta[name=robots]')],
                h1=[x.get_text(' ', strip=True) for x in s.select('h1')],
                h2=[x.get_text(' ', strip=True) for x in s.select('h2')],
                links=len(s.select('a[href]')),
                schema_types=[], invalid_json_ld=0,
            )
            for node in s.select('script[type="application/ld+json"]'):
                try:
                    result['schema_types'] = sorted(set(result['schema_types']) | schema_types(json.loads(node.get_text())))
                except (ValueError, TypeError):
                    result['invalid_json_ld'] += 1
            result['internal_paths'] = sorted({urlparse(urljoin(url, a['href'])).path
                for a in s.select('a[href]')
                if urlparse(urljoin(url, a['href'])).netloc == urlparse(url).netloc})
        elif 'xml' in r.headers.get('Content-Type', ''):
            root = ET.fromstring(r.content)
            locations = [x.text for x in root.iter() if x.tag.rsplit('}', 1)[-1] == 'loc']
            result.update(locations=len(locations), unique_locations=len(set(locations)),
                          hosts=sorted({urlparse(x).netloc for x in locations}))
        else:
            result['text'] = r.text[:1500]
    except requests.RequestException as exc:
        result['error'] = str(exc)
    return result

if __name__ == '__main__':
    targets = [(name, host + path) for name, host in HOSTS.items()
               for path in (['/', '/robots.txt', '/sitemap.xml', '/prices/', '/boat-rides/']
                            if name in ('mosety', 'nova') else ['/'])]
    targets += [('mosety-apex', 'https://mosetyboatridesnaivasha.co.ke/'),
                ('mosety-http', 'http://www.mosetyboatridesnaivasha.co.ke/')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(inspect, targets))
    output = ROOT / 'audit-evidence' / 'public-sites.json'
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf-8')
    for row in rows:
        print(row['site'], row['url'], row.get('status', row.get('error')), row.get('locations', ''), flush=True)
