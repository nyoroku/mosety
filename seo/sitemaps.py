from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from blog.models import Post
from tours.models import Tour as MosetyTour
from content.models import GuideArticle
from .models import LocalPage, FAQ

# ---------------- Static Pages ----------------
class StaticViewSitemap(Sitemap):
    protocol = 'https'
    priority = 0.8
    changefreq = 'weekly'

    def items(self):
        return [
            'pages:home',
            'pages:sitemap',
            'pages:privacy',
            'pages:terms',
            'tours:tour_list',
            'tours:activity_plans',
            'tours:prices',
            'content:crescent_island',
            'content:safety',
            'content:captains',
            'content:reviews',
            'content:about',
            'content:contact',
            'content:questions',
            'content:plan_hub',
            'content:plan_getting_here',
            'content:plan_best_time',
            'content:plan_what_to_bring',
            'content:plan_children',
            'content:guide_hub',
            'content:guide_hippos',
            'content:guide_birds',
            'content:guide_wildlife',
            'content:journal_list',
            'seo:faq',
            'seo:list',
            'accommodation:hotel_list',
        ]

    def location(self, item):
        return reverse(item)


# ---------------- Tours ----------------
class CanonicalObjectSitemap(Sitemap):
    def items(self):
        from core.models import SiteSettings
        from .utils import canonical_path
        base = SiteSettings.get_solo().base_url.rstrip("/")
        return [obj for obj in self.model.objects.filter(is_active=True, noindex=False)
                if canonical_path(base, obj.get_absolute_url(), obj.canonical_override) == base + obj.get_absolute_url()]


class TourSitemap(CanonicalObjectSitemap):
    model = MosetyTour
    protocol = 'https'
    changefreq = 'weekly'
    priority = 1.0

    def location(self, obj):
        return obj.get_absolute_url()


# ---------------- Guide Articles / Field Journal ----------------
class GuideArticleSitemap(CanonicalObjectSitemap):
    model = GuideArticle
    protocol = 'https'
    changefreq = 'weekly'
    priority = 0.8

    def location(self, obj):
        return obj.get_absolute_url()

    def lastmod(self, obj):
        return obj.updated_at


# ---------------- Blog Posts ----------------
class BlogSitemap(Sitemap):
    protocol = 'https'
    changefreq = 'weekly'
    priority = 0.7

    def items(self):
        return Post.objects.filter(status='published')

    def lastmod(self, obj):
        return obj.updated_at


# ---------------- Local Pages ----------------
class LocalPageSitemap(Sitemap):
    protocol = 'https'
    changefreq = 'monthly'
    priority = 0.9

    def items(self):
        return LocalPage.objects.filter(is_active=True, allow_indexing=True)

    def lastmod(self, obj):
        return obj.updated_at


# ---------------- FAQ ----------------
class FAQSitemap(Sitemap):
    protocol = 'https'
    changefreq = 'monthly'
    priority = 0.6

    def items(self):
        return FAQ.objects.filter(is_active=True, allow_indexing=True)

    def lastmod(self, obj):
        return obj.updated_at
