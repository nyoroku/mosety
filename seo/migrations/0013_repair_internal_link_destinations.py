from django.db import migrations


# Concrete broken destinations confirmed by the November 2026 crawl.
DESTINATIONS = {
    '/blog/best-places-visit-naivasha-friends/': '/naivasha-guide/',
    '/blog/naivasha-tour-packages-lake-naivasha-experience/': '/boat-rides/',
    '/blog/things-to-do-naivasha-madaraka-day-holidays/': '/plan-your-visit/',
    '/seo/birthday-boat-ride-lake-naivasha/': '/boat-rides/private-boat/',
    '/seo/hippo-point-naivasha-boat-safari/': '/naivasha-guide/hippos/',
    '/seo/lake-naivasha-boat-ride-with-kids/': '/plan-your-visit/children/',
    '/seo/lake-naivasha-corporate-team-building/': '/boat-rides/groups-corporate/',
    '/seo/lake-naivasha-photography-tour/': '/boat-rides/photography-birding/',
    '/seo/private-boat-hire-lake-naivasha/': '/boat-rides/private-boat/',
    '/seo/romantic-boat-ride-lake-naivasha-honeymoon/': '/boat-rides/sunset-cruise/',
}


def repair(apps, schema_editor):
    Link = apps.get_model('seo', 'InternalLink')
    Redirect = apps.get_model('seo', 'Redirect')
    LocalPage = apps.get_model('seo', 'LocalPage')
    for old, new in DESTINATIONS.items():
        Link.objects.filter(url=old).update(url=new)
        Redirect.objects.get_or_create(old_path=old, defaults={'new_path': new, 'status_code': 301})
    # Preserve genuine destination pages if the old prefix is the only defect.
    for link in Link.objects.filter(url__startswith='/seo/'):
        slug = link.url.strip('/').split('/')[-1]
        if LocalPage.objects.filter(slug=slug, is_active=True).exists():
            new = f'/{slug}/'
            Redirect.objects.get_or_create(old_path=link.url, defaults={'new_path': new, 'status_code': 301})
            Link.objects.filter(pk=link.pk).update(url=new)
        else:
            # Do not invent fishing or hotel services to keep an anchor alive.
            Link.objects.filter(pk=link.pk).update(is_active=False)
    Link.objects.filter(keyword__iexact='family boat ride').update(url='/boat-rides/family-boat-ride/')
    Link.objects.filter(keyword__in=['boat ride in naivasha price', 'boat ride naivasha prices']).update(url='/prices/')


class Migration(migrations.Migration):
    dependencies = [('seo', '0012_redirect')]
    operations = [migrations.RunPython(repair, migrations.RunPython.noop)]
