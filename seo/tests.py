import datetime
import json
from xml.etree import ElementTree as ET
from django.test import TestCase, RequestFactory
from django.utils import timezone
from core.models import SiteSettings
from content.models import GuideArticle
from tours.models import Tour
from .models import LocalPage, FAQ, InternalLink
from .utils import render_json_ld


class SearchIntegrityTests(TestCase):
    def setUp(self):
        site = SiteSettings.get_solo()
        site.base_url = 'https://www.mosetyboatridesnaivasha.co.ke'
        site.save()

    def test_sitemap_is_unique_and_uses_public_host(self):
        FAQ.objects.create(question='Where do we meet?', answer='Karagita')
        FAQ.objects.create(question='When do we meet?', answer='Please ask')
        Tour.objects.create(name='Hidden tour', slug='hidden-tour', noindex=True)
        GuideArticle.objects.create(title='Hidden article', slug='hidden-article', noindex=True)
        response = self.client.get('/sitemap.xml', HTTP_HOST='preview.example')
        root = ET.fromstring(response.content)
        urls = [n.text for n in root.iter() if n.tag.endswith('}loc')]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual(sum(u.endswith('/faq/') and '/resources/' not in u for u in urls), 1)
        self.assertTrue(all(u.startswith('https://www.mosetyboatridesnaivasha.co.ke/') for u in urls))
        self.assertFalse(any('hidden-' in u for u in urls))

    def test_local_page_obeys_indexing_and_cleans_canonical(self):
        page = LocalPage.objects.create(title='A local guide', slug='local-guide', content='<p>Plan a trip.</p>', allow_indexing=False)
        response = self.client.get(page.get_absolute_url() + '?utm_source=test', HTTP_HOST='preview.example')
        self.assertContains(response, 'content="noindex, follow, max-image-preview:large"')
        self.assertContains(response, 'href="https://www.mosetyboatridesnaivasha.co.ke/local-guide/"')
        self.assertNotIn(page.get_absolute_url(), self.client.get('/sitemap.xml').content.decode())

    def test_tour_and_article_robots_follow_editor_settings(self):
        tour = Tour.objects.create(name='Private', slug='private', noindex=True, nofollow=True,
                                   canonical_override='/boat-rides/')
        article = GuideArticle.objects.create(title='Guide', slug='guide', noindex=True, nofollow=True)
        for url in [tour.get_absolute_url(), article.get_absolute_url()]:
            self.assertContains(self.client.get(url), 'content="noindex, nofollow, max-image-preview:large"')
        self.assertContains(self.client.get(tour.get_absolute_url()), 'href="https://www.mosetyboatridesnaivasha.co.ke/boat-rides/"')

    def test_contextual_links_do_not_link_to_the_same_local_page(self):
        page = LocalPage.objects.create(title='Bird guide', slug='bird-guide', content='<p>Bird watching here.</p>')
        InternalLink.objects.create(keyword='Bird watching', url=page.get_absolute_url())
        self.assertNotIn('<a ', page.linked_content)

    def test_related_pages_match_subject(self):
        page = LocalPage.objects.create(title='Photography', slug='photography-on-water')
        related = LocalPage.objects.create(title='Photography light', slug='photography-in-morning')
        LocalPage.objects.create(title='Children', slug='children-on-boats')
        response = self.client.get(page.get_absolute_url())
        self.assertEqual(list(response.context['related_pages']), [related])

    def test_planner_preserves_valid_inputs_and_ignores_bad_inputs(self):
        tour = Tour.objects.create(name='Safari', slug='safari')
        date = timezone.localdate() + datetime.timedelta(days=3)
        response = self.client.get('/book/', {'tour': tour.slug, 'trip_date': date.isoformat(), 'adults': '5'})
        initial = response.context['form'].initial
        self.assertEqual(initial['tour'], tour)
        self.assertEqual(initial['trip_date'], date)
        self.assertEqual(initial['adults'], 5)
        response = self.client.get('/book/', {'trip_date': 'bad', 'adults': '-4'})
        self.assertNotIn('trip_date', response.context['form'].initial)
        self.assertNotIn('adults', response.context['form'].initial)

    def test_journal_has_crawlable_pagination_and_searches_all_pages(self):
        for n in range(14):
            GuideArticle.objects.create(title=f'Guide {n}', slug=f'guide-{n}', excerpt='Birds' if n == 13 else 'Planning')
        first = self.client.get('/journal/')
        self.assertEqual(len(first.context['articles']), 12)
        self.assertContains(first, 'href="?page=2"')
        second = self.client.get('/journal/?page=2')
        self.assertContains(second, 'Page 2')
        result = self.client.get('/journal/?q=Birds')
        self.assertEqual(len(result.context['articles']), 1)
        self.assertContains(result, 'Guide 13')

    def test_json_ld_cannot_close_its_script(self):
        data = {'name': '</script><script>alert(1)</script>'}
        rendered = render_json_ld(data)
        self.assertNotIn('</script>', rendered)
        self.assertEqual(json.loads(rendered), data)

    def test_migration_repairs_links_and_holds_only_known_town_templates(self):
        from importlib import import_module
        from django.apps import apps
        repair = import_module('seo.migrations.0013_repair_internal_link_destinations').repair
        hold = import_module('seo.migrations.0014_hold_templated_town_pages_from_index').hold_town_templates
        link = InternalLink.objects.create(keyword='Private charter', url='/seo/private-boat-hire-lake-naivasha/')
        town = LocalPage.objects.create(title='Town template', slug='best-boat-rides-naivasha-near-ahero')
        guide = LocalPage.objects.create(title='A real route', slug='nairobi-to-lake-naivasha-drive')
        repair(apps, None)
        hold(apps, None)
        link.refresh_from_db(); town.refresh_from_db(); guide.refresh_from_db()
        self.assertEqual(link.url, '/boat-rides/private-boat/')
        self.assertFalse(town.allow_indexing)
        self.assertTrue(guide.allow_indexing)
