import json
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
from django.utils.safestring import mark_safe
from core.models import SiteSettings


TRACKING_PARAMS = {
    'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
    'gclid', 'fbclid', 'msclkid', 'ref', 'source', 'mc_cid', 'mc_eid'
}


def canonical_path(base, path, override=""):
    parsed = urlparse(override or "")
    if parsed.netloc and parsed.netloc.lower() != urlparse(base).netloc.lower():
        return base.rstrip("/") + path
    target = parsed.path if parsed.path.startswith("/") and not parsed.path.startswith("//") else path
    return base.rstrip("/") + target

def clean_canonical_url(request, override_url=None):
    """
    Builds a pristine canonical URL by stripping all marketing and click tracking query parameters.
    Only explicit pagination (?page=N where N > 1) is preserved.
    """
    site = SiteSettings.get_solo()
    base_url = (site.base_url or "https://www.mosetyboatridesnaivasha.co.ke").rstrip('/')

    if override_url:
        return canonical_path(base_url, request.path, override_url)

    parsed_path = request.path
    query_params = request.GET.copy()

    # Strip all tracking parameters
    for param in TRACKING_PARAMS:
        query_params.pop(param, None)

    # Clean query string
    page = query_params.get('page')
    clean_query = {}
    if parsed_path in ('/journal/','/blog/','/faq/','/destinations/','/resources/faq/') and page and page.isascii() and page.isdecimal() and len(page) < 9 and int(page) > 1:
        clean_query['page'] = str(int(page))

    query_str = urlencode(clean_query)
    if query_str:
        return f"{base_url}{parsed_path}?{query_str}"
    return f"{base_url}{parsed_path}"


def render_json_ld(data):
    """
    Safely serializes a Python dictionary to JSON for embedding in <script type="application/ld+json">.
    """
    return mark_safe(json.dumps(data, indent=2, ensure_ascii=False)
                     .replace('<', '\\u003C').replace('>', '\\u003E').replace('&', '\\u0026'))


def build_local_business_schema(site):
    """
    Generates structured data for Mosety Boat Rides Naivasha LocalBusiness entity.
    """
    base_url = (site.base_url or "https://www.mosetyboatridesnaivasha.co.ke").rstrip('/')
    schema = {
        "@context": "https://schema.org",
        "@type": ["Organization", "LocalBusiness"],
        "@id": f"{base_url}/#business",
        "name": site.business_name,
        "legalName": site.legal_name,
        "description": site.tagline,
        "url": f"{base_url}/",
        "telephone": site.phone_e164,
        "email": site.email,
        "address": {
            "@type": "PostalAddress",
            "streetAddress": site.address_text,
            "addressLocality": "Naivasha",
            "addressRegion": "Nakuru County",
            "addressCountry": "KE"
        },
        "geo": {
            "@type": "GeoCoordinates",
            "latitude": float(site.latitude),
            "longitude": float(site.longitude)
        },
        "areaServed": {
            "@type": "Place",
            "name": "Lake Naivasha, Nakuru County, Kenya"
        }
    }
    if site.opening_hours:
        schema["openingHours"] = site.opening_hours
    if site.google_business_url:
        schema["sameAs"] = [site.google_business_url]
    if site.logo:
        schema["logo"] = f"{base_url}{site.logo.url}"
    return schema


def build_faq_schema(faq_list):
    """
    Builds FAQPage JSON-LD schema from question/answer tuples or objects.
    """
    items = []
    for item in faq_list:
        if isinstance(item, dict):
            q, a = item.get('question'), item.get('answer')
        elif hasattr(item, 'question') and hasattr(item, 'answer'):
            q, a = item.question, getattr(item, 'plain_answer', None) or item.answer
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            q, a = item[0], item[1]
        else:
            continue
        if q and a:
            items.append({
                "@type": "Question",
                "name": str(q),
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": str(a)
                }
            })
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": items
    }


def build_breadcrumb_schema(breadcrumb_list, site):
    """
    Builds BreadcrumbList schema from a list of {'name': ..., 'url': ...}.
    """
    base_url = (site.base_url or "https://www.mosetyboatridesnaivasha.co.ke").rstrip('/')
    elements = []
    for i, item in enumerate(breadcrumb_list, 1):
        url = item.get('url') or ""
        if url and not url.startswith('http'):
            url = f"{base_url}{url}"
        element = {
            "@type": "ListItem",
            "position": i,
            "name": item.get('name', '')
        }
        if url:
            element["item"] = url
        elements.append(element)

    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": elements
    }


def build_article_schema(article, site):
    """
    Builds Article JSON-LD structured data optimized for SEO and GEO/AEO citation.
    """
    base_url = (site.base_url or "https://www.mosetyboatridesnaivasha.co.ke").rstrip('/')
    override = article.canonical_override
    article_url = canonical_path(base_url, article.get_absolute_url(), override)
    schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": article_url,
        },
        "headline": article.seo_title or article.title,
        "description": article.meta_description or article.excerpt,
        "datePublished": article.published_at.isoformat() if article.published_at else "",
        "dateModified": article.updated_at.isoformat() if article.updated_at else "",
        "author": {
            "@type": "Person" if "Captain" in (article.author_name or "") else "Organization",
            "name": article.author_name or site.business_name,
        },
        "publisher": {
            "@type": "Organization",
            "@id": base_url + "/#business",
            "name": site.business_name,
            "url": f"{base_url}/",
        },
    }
    if article.reviewer_name and article.reviewed_on:
        schema["reviewedBy"] = {
            "@type": "Person",
            "name": article.reviewer_name,
        }
    if article.hero_image:
        schema["image"] = f"{base_url}{article.hero_image.url}"
    return schema


def build_tour_schema(tour, site):
    base = site.base_url.rstrip('/')
    url = canonical_path(base, tour.get_absolute_url(), tour.canonical_override)
    data = {
        '@context': 'https://schema.org', '@type': 'Service',
        '@id': url + '#experience',
        'name': tour.name, 'description': tour.summary,
        'url': url,
        'serviceType': 'Lake Naivasha boat ride',
        'provider': {'@id': f'{base}/#business'},
        'areaServed': {'@type': 'Place', 'name': 'Lake Naivasha, Kenya'},
    }
    tier = tour.primary_price_tier
    if tier:
        price = tier.amount_kes
        basis = tour.pricing_mode_display.lower()
        if tier.charges_confirmed:
            price = tier.minimum_payable
            basis = "minimum payable per booking"
        data['offers'] = {
            '@type': 'Offer', 'url': url,
            'price': str(price), 'priceCurrency': 'KES',
            'description': f'{tier.label}: {basis}. Availability confirmed by Mosety.',
            'priceSpecification': {'@type': 'UnitPriceSpecification',
                'price': str(price), 'priceCurrency': 'KES',
                'unitText': basis},
        }
    return data
