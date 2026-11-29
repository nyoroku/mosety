from django.db import migrations
from django.db.models import Q


def hold_remaining(apps, schema_editor):
    Page = apps.get_model('seo', 'LocalPage')
    Page.objects.filter(
        Q(slug__startswith='lake-naivasha-boat-ride-price-per-person-from-') |
        Q(slug__startswith='pontoon-boat-rides-naivasha-for-groups-from-') |
        Q(slug__startswith='lake-naivasha-boat-safari-from-')
    ).update(allow_indexing=False)


class Migration(migrations.Migration):
    dependencies = [('seo', '0014_hold_templated_town_pages_from_index')]
    operations = [migrations.RunPython(hold_remaining, migrations.RunPython.noop)]
