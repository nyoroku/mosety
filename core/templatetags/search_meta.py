from django import template
from urllib.parse import urljoin

register = template.Library()


@register.simple_tag
def social_image(site, tour=None, article=None):
    for obj, field in (
        (tour, "og_image"),
        (article, "og_image"),
        (tour, "hero_image"),
        (article, "hero_image"),
        (site, "default_social_image"),
    ):
        image = getattr(obj, field, None)
        if image:
            return urljoin(site.base_url + "/", image.url)
    return ""
