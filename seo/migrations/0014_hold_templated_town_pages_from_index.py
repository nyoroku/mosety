from django.db import migrations


PREFIXES = (
    'best-boat-rides-naivasha-near-',
    'crescent-island-boat-ride-and-walking-safari-near-',
    'lake-naivasha-boat-rides-near-',
    'hippo-boat-safari-lake-naivasha-near-',
    'sunset-cruise-lake-naivasha-near-',
)


def hold_town_templates(apps, schema_editor):
    Page = apps.get_model('seo', 'LocalPage')
    # Five audited template families repeat destination names without local
    # departure/route evidence. Preserve every URL and all editorial content;
    # keep them out of Search until each has been substantively reviewed.
    from django.db.models import Q
    query = Q()
    for prefix in PREFIXES:
        query |= Q(slug__startswith=prefix)
    Page.objects.filter(query).update(allow_indexing=False)
    Page.objects.filter(slug='test-image-page').update(allow_indexing=False)


class Migration(migrations.Migration):
    dependencies = [('seo', '0013_repair_internal_link_destinations')]
    operations = [migrations.RunPython(hold_town_templates, migrations.RunPython.noop)]
