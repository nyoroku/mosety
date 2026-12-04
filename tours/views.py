from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView, TemplateView, View
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from .models import AddOn, Tour, PriceTier, TourPhoto
from core.models import SiteSettings
from content.models import GuideArticle
from django.db.models import Prefetch, Q
from seo.utils import build_breadcrumb_schema, build_faq_schema, render_json_ld, clean_canonical_url, build_tour_schema


class ActivityPlansView(TemplateView):
    template_name = 'tours/activity_plans.html'

    def get_context_data(self, **kwargs):
        from .activity_plans import get_activity_plans

        context = super().get_context_data(**kwargs)
        site = SiteSettings.get_solo()
        canonical = clean_canonical_url(self.request)
        context.update(
            activities=get_activity_plans(),
            canonical_url=canonical,
            meta_title='Lake Naivasha Activities & Planning Prices | Mosety',
            meta_description='Compare 13 Lake Naivasha activities, from early wildlife cruises to cycling, birding and hotel pickup. See KES planning prices and request a quote.',
            breadcrumb_schema=render_json_ld(build_breadcrumb_schema([
                {'name': 'Home', 'url': '/'}, {'name': 'Lake Naivasha activities', 'url': canonical},
            ], site)),
        )
        return context


class TourListView(ListView):
    model = Tour
    template_name = 'tours/tour_list.html'
    context_object_name = 'tours'

    def get_queryset(self):
        images = TourPhoto.objects.filter(approved=True, is_hero=True).exclude(alt="").exclude(rights="")
        return Tour.objects.filter(is_active=True).prefetch_related(
            "price_tiers", Prefetch("gallery", queryset=images, to_attr="card_photos"),
        ).order_by("sort_order", "name")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        site = SiteSettings.get_solo()
        context.update({
            'meta_title': f"Lake Naivasha Boat Rides & Safaris — {site.business_name}",
            'meta_description': (
                "Compare guided boat ride experiences on Lake Naivasha. "
                "Hippo safaris, Crescent Island transfers, sunset cruises and private charters with clear dock pricing."
            ),
        })
        return context


class TourDetailView(DetailView):
    model = Tour
    template_name = 'tours/tour_detail.html'
    context_object_name = 'tour'

    def get_queryset(self):
        return Tour.objects.filter(is_active=True).prefetch_related("price_tiers")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tour = self.object
        site = SiteSettings.get_solo()
        
        # Prefilled WhatsApp message for this specific tour
        starting_price = tour.starting_price_kes
        price_str = f"KES {starting_price:,.0f}" if starting_price else "standard dock rate"
        wa_message = f"Hi Mosety. I'm interested in booking the {tour.name} ({tour.duration_display}). Starting rate: {price_str}. Please let me know availability."
        context["meta_title"] = tour.seo_title or tour.name
        context["meta_description"] = tour.meta_description or tour.summary
        context['tour_whatsapp_url'] = site.build_whatsapp_url(wa_message)

        context['gallery'] = list(tour.gallery.filter(approved=True).exclude(alt="").exclude(rights=""))
        context['activity_hero'] = next((photo for photo in context["gallery"] if photo.is_hero), None)
        context['related_tours'] = Tour.objects.filter(is_active=True).exclude(id=tour.id).order_by('sort_order')[:3]
        context['faqs'] = tour.faqs.filter(is_active=True)
        context['related_articles'] = tour.guide_articles.filter(is_active=True).order_by('-is_featured', '-published_at')[:4]
        context['canonical_url'] = clean_canonical_url(self.request, tour.canonical_override or None)
        context['tour_schema'] = render_json_ld(build_tour_schema(tour, site))
        context['breadcrumb_schema'] = render_json_ld(build_breadcrumb_schema([
            {"name":"Home","url":"/"}, {"name":"Boat rides","url":"/boat-rides/"},
            {"name":tour.name,"url":context["canonical_url"]}],site))
        context['trip_schema'] = render_json_ld({
            "@context":"https://schema.org","@type":"TouristTrip","@id":context["canonical_url"]+"#trip",
            "name":tour.name,"description":tour.summary,"url":context["canonical_url"],
            "provider":{"@id":site.base_url.rstrip("/")+"/#business"},
            "image":[{"@type":"ImageObject","contentUrl":site.base_url.rstrip("/")+p.image.url,"caption":p.caption}
                     for p in context["gallery"] if p.image]})

        return context


class FindYourRideView(View):
    """
    HTMX-driven intent recommendation engine.
    Maps visitor intent chips to curated Lake Naivasha boat rides.
    """
    INTENT_MAP = {
        'wildlife': {
            'slug': 'hippo-bird-safari',
            'reason': 'Best for close observation of wild hippo pods and watching African fish eagles hunt in the shallows.'
        },
        'crescent_island': {
            'slug': 'crescent-island',
            'reason': 'Combines a scenic lake cruise with an unhurried walking safari among giraffes and zebras.'
        },
        'sunset': {
            'slug': 'sunset-cruise',
            'reason': 'Depart during golden hour for mirror-calm waters and dramatic amber skies over the Mau Escarpment.'
        },
        'private': {
            'slug': 'private-boat',
            'reason': 'Exclusive boat charter with dedicated captain, customized itinerary, and complete privacy.'
        },
        'family': {
            'slug': 'family-boat-ride',
            'reason': 'Designed for all ages with fitted infant/child life jackets and gentle, educational wildlife guiding.'
        },
        'birding': {
            'slug': 'photography-birding',
            'reason': 'Dawn departure at 6:30 AM with drift positioning for serious raptor and waterbird photography.'
        }
    }

    def get(self, request, *args, **kwargs):
        intent = request.GET.get('intent', 'wildlife')
        return self.render_recommendation(request, intent)

    def post(self, request, *args, **kwargs):
        intent = request.POST.get('intent', 'wildlife')
        return self.render_recommendation(request, intent)

    def render_recommendation(self, request, intent):
        site = SiteSettings.get_solo()
        mapping = self.INTENT_MAP.get(intent, self.INTENT_MAP['wildlife'])
        tour = Tour.objects.filter(slug=mapping['slug'], is_active=True).first()
        
        if not tour:
            tour = Tour.objects.filter(is_active=True).first()

        context = {
            'tour': tour,
            'reason': mapping['reason'],
            'intent': intent,
            'site': site,
        }

        if request.headers.get('HX-Request'):
            return render(request, 'tours/partials/ride_recommendation.html', context)
        return render(request, 'tours/partials/ride_recommendation.html', context)


class PriceEstimateView(View):
    """
    HTMX Price Calculator endpoint.
    Computes accurate price estimates based on tour, party size, and private/shared mode.
    """
    def get(self, request, *args, **kwargs):
        return self.calculate(request, request.GET)

    def post(self, request, *args, **kwargs):
        return self.calculate(request, request.POST)

    def calculate(self, request, params):
        site = SiteSettings.get_solo()
        tour_id = params.get('tour_id')
        try:
            adults = int(params.get('adults', 2) or 2)
            children = int(params.get('children', 0) or 0)
            if adults < 1 or children < 0 or adults + children > 100:
                raise ValueError
        except (ValueError, TypeError):
            return HttpResponse('Enter a valid group size from 1 to 100.', status=400)
        party_size = adults + children
        booking_type = params.get('booking_type', 'PRIVATE')

        tour = None
        if tour_id:
            try:
                tour = Tour.objects.filter(id=int(tour_id), is_active=True).first()
            except (ValueError, TypeError):
                return HttpResponse('Choose a valid experience.', status=400)
        if tour_id and not tour:
            return HttpResponse('Choose an available experience.', status=400)
        if not tour:
            tour = Tour.objects.filter(is_active=True).order_by('sort_order').first()

        from .pricing import estimate_boat_price, quote_option
        try:
            from datetime import date
            travel_date = date.fromisoformat(params["trip_date"]) if params.get("trip_date") else None
            option_id = params.get("option")
            if option_id:
                if not option_id.isascii() or not option_id.isdecimal() or len(option_id) > 18:
                    raise ValueError("Choose a valid rate option.")
                option = PriceTier.objects.filter(pk=int(option_id),tour=tour, tour__is_active=True,
                    verified_on__isnull=False, is_active=True).exclude(source_record="").first()
                if not option:
                    raise ValueError("That rate option is unavailable.")
                ids = params.getlist("extras")
                if any(not item.isascii() or not item.isdecimal() or len(item)>18 for item in ids):
                    raise ValueError("Choose valid extras.")
                extras = list(AddOn.objects.filter(pk__in={int(i) for i in ids}, eligible_tours=tour, is_active=True))
                if len(extras) != len(set(ids)):
                    raise ValueError("An extra is unavailable.")
                quote = quote_option(option, party_size, travel_date, visitor_type=params.get("visitor_type","ALL"),
                    selected_time=params.get("preferred_time",""), pickup_zone=params.get("pickup_zone",""), extras=extras)
            else:
                quote = estimate_boat_price(tour, party_size, booking_type, travel_date)
        except ValueError as exc:
            return HttpResponse(str(exc), status=400)
        chosen_tier = quote['tier']
        total_kes = quote['total_kes']
        per_person_kes = quote['per_person_kes']

        # Build contextual WhatsApp booking URL
        wa_message = (
            f"Hi Mosety. I calculated a website quote for {tour.name} for {party_size} guests "
            f"({booking_type.lower()}). Estimated quote: KES {total_kes:,.0f}. "
            f"Please confirm availability for my date."
        )
        whatsapp_url = site.build_whatsapp_url(wa_message)

        context = {
            'tour': tour,
            'tier': chosen_tier,
            'boat_count': quote['boat_count'],
            'quote_snapshot': quote['snapshot'],
            'party_size': party_size,
            'adults': adults,
            'children': children,
            'booking_type': booking_type,
            'total_kes': total_kes,
            'per_person_kes': per_person_kes,
            'whatsapp_url': whatsapp_url,
            'site': site,
        }

        if request.headers.get('HX-Request'):
            return render(request, 'tours/partials/quote_result.html', context)
        return render(request, 'tours/quote_page.html', context)


class PricesPageView(TemplateView):
    template_name = 'tours/prices.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        site = SiteSettings.get_solo()
        tours = Tour.objects.filter(is_active=True).prefetch_related('price_tiers').order_by('sort_order')
        
        pricing_articles = GuideArticle.objects.filter(is_active=True).filter(
            Q(slug__icontains='price') | Q(slug__icontains='cost') | Q(slug__icontains='fee') | Q(slug__icontains='budget') | Q(slug__icontains='mpesa')
        ).order_by('-is_featured', '-published_at')[:6]

        from .planning_options import planned_prices
        context["planning_options"] = planned_prices(tours)
        context.update({
            'site': site,
            'tours': tours,
            'prices_schema': render_json_ld({
                '@context': 'https://schema.org', '@type': 'ItemList',
                'name': 'Mosety Lake Naivasha boat ride prices',
                'itemListElement': [{'@type': 'ListItem', 'position': n,
                    'item': build_tour_schema(tour, site)} for n, tour in enumerate(tours, 1)],
            }),
            'pricing_articles': pricing_articles,
            'meta_title': f"Lake Naivasha Boat Ride Prices & Calculator — {site.business_name}",
            'meta_description': (
                "Transparent, dock-direct Lake Naivasha boat ride prices. "
                "Estimate your boat cost and check which admission charges to confirm separately."
            ),
        })
        return context
