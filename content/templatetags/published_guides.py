from django import template
from content.editorial import EditorialRevision

register = template.Library()


@register.inclusion_tag("content/published_guide_sections.html")
def growth_guides(path):
    revisions = EditorialRevision.objects.filter(
        target_path=path, status="published", article__isnull=True
    ).exclude(published_html="")
    return {"revisions": revisions.order_by("asset_id")}
