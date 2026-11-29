from django.views.generic import ListView, DetailView
from django.utils import timezone
from .models import FAQ, LocalPage
from .utils import clean_canonical_url, render_json_ld


class FAQView(ListView):
    model = FAQ
    template_name = 'seo/faq.html'
    context_object_name = 'faqs'
    paginate_by = 20  # Improves crawlability for large FAQ sets

    def get_queryset(self):
        return FAQ.objects.filter(is_active=True, allow_indexing=True).order_by('order')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        latest_faq = FAQ.objects.filter(is_active=True, allow_indexing=True).order_by('-updated_at').first()
        context.update({
            "meta_title": "Frequently Asked Questions | Lake Naivasha Boat Rides",
            "meta_description": "Answers to common questions about boat rides in Lake Naivasha, Crescent Island tours, hippo safaris, safety, pricing, and bookings.",
            "canonical_url": clean_canonical_url(self.request),
            "last_updated": latest_faq.updated_at if latest_faq else None,
            "schema_type": "FAQPage",  # Used in template for JSON-LD
        })

        return context


class LocalPageListView(ListView):
    model = LocalPage
    template_name = 'seo/list.html'
    context_object_name = 'pages'
    paginate_by = 24

    def get_queryset(self):
        return LocalPage.objects.filter(is_active=True, allow_indexing=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context.update({
            "meta_title": "Boat Rides & Tours in Lake Naivasha | Mosety Boat Rides",
            "meta_description": "Explore boat rides, Crescent Island tours, hippo safaris, sunset cruises, and family-friendly experiences on Lake Naivasha.",
            "canonical_url": clean_canonical_url(self.request),
        })

        return context


class LocalPageDetailView(DetailView):
    model = LocalPage
    template_name = 'seo/detail.html'
    context_object_name = 'page'

    def get_queryset(self):
        return LocalPage.objects.filter(is_active=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        candidates = LocalPage.objects.filter(
            is_active=True,
            allow_indexing=True,
        ).exclude(id=self.object.id)
        stop_words = {'boat', 'boats', 'ride', 'rides', 'naivasha', 'lake', 'best', 'near', 'the', 'and', 'in', 'for'}
        tokens = {word for word in self.object.slug.split('-') if len(word) > 2} - stop_words
        scored = [(len(tokens & (set(p.slug.split('-')) - stop_words)), p) for p in candidates]
        related_pages = [p for score, p in sorted(scored, key=lambda pair: (-pair[0], pair[1].title)) if score > 0][:6]

        context.update({
            "meta_title": self.object.title,
            "meta_description": self.object.meta_description,
            "canonical_url": clean_canonical_url(self.request),
            "last_updated": self.object.updated_at,
            "related_pages": related_pages,  # Internal linking boost
            "schema_type": "Article",
            "page_schema": render_json_ld({
                '@context': 'https://schema.org', '@type': 'Article',
                'headline': self.object.title,
                'description': self.object.meta_description,
                'datePublished': self.object.created_at.isoformat(),
                'dateModified': self.object.updated_at.isoformat(),
                'mainEntityOfPage': clean_canonical_url(self.request),
                'author': {'@type': 'Organization', 'name': 'Mosety Boat Rides Naivasha'},
            }),
        })

        return context

