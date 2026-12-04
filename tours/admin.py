from django import forms
from django.contrib import admin
from .listing_admin import TourPhotoInline
from .models import Tour, PriceTier, AddOn


class PriceTierInline(admin.TabularInline):
    model = PriceTier
    extra = 1
    show_change_link = True
    fields = ('label', 'min_guests', 'max_guests', 'pricing_mode', 'amount_kes', 'amount_usd', 'resident_type', 'valid_from', 'valid_until', 'is_active', 'sort_order')


class TourPublicationForm(forms.ModelForm):
    class Meta:
        model = Tour
        fields = "__all__"

    def clean(self):
        values = super().clean()
        publishing = values.get("is_active") and (self.instance._state.adding or not self.instance.is_active)
        if publishing and not all(values.get(key) for key in ("operating_evidence","operating_reviewed_on","schedule","accessibility")):
            self.add_error("is_active","Record operational approval, schedule and accessibility before publishing this tour.")
        listing = getattr(self.instance, "listing", None)
        if publishing and listing and listing.candidate_key and (
            listing.blockers or listing.variant_of_id or not values.get("departure_location")
            or not values.get("structured_itinerary") or not values.get("structured_faqs") or not values.get("cancellation_policy")
            or not self.instance.gallery.filter(approved=True, is_hero=True).exclude(rights="").exclude(alt="").exists()
        ):
            self.add_error("is_active", "Resolve the candidate blockers, review the itinerary and approve a hero before publishing.")
        if publishing and listing and listing.candidate_profile.get("proposed_kes") and (
            not listing.selected_rate_id or not listing.selected_rate.is_active
            or not listing.selected_rate.verified_on or not listing.selected_rate.source_record.strip()
            or not listing.selected_rate.charges_confirmed
        ):
            self.add_error("is_active", "Review an active rate and compulsory charges before publishing a priced activity.")
        return values


@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
    form = TourPublicationForm

    def get_changeform_initial_data(self,request):
        return {**super().get_changeform_initial_data(request),"is_active":False,"noindex":True}

    list_display = ('name', 'duration_minutes', 'starting_price_kes', 'intent_tag', 'is_featured', 'is_active', 'last_verified_at')
    list_filter = ('is_featured', 'is_active', 'intent_tag')
    search_fields = ('name', 'summary', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [PriceTierInline, TourPhotoInline]

    fieldsets = (
        ("Core Identity", {
            "fields": ("name", "slug", "short_name", "summary", "description", "hero_image")
        }),
        ("Operation & Logistics", {
            "fields": ("duration_minutes", "min_guests", "max_guests", "is_private", "is_shared", "departure_location", "best_for", "intent_tag")
        }),
        ("Experience Details", {
            "fields": ("highlights", "structured_itinerary", "structured_faqs", "itinerary", "included", "excluded", "what_to_bring")
        }),
        ("Safety & Policies", {
            "fields": ("schedule", "accessibility", "safety_notes", "child_policy", "weather_policy", "cancellation_policy", "operating_evidence", "operating_reviewed_on")
        }),
        ("SEO & Social Metadata", {
            "fields": ("seo_title", "meta_description", "canonical_override", "og_title", "og_description", "og_image", "noindex", "nofollow")
        }),
        ("Publication & Verification", {
            "fields": ("sort_order", "is_featured", "is_active", "last_verified_at")
        }),
    )


@admin.register(PriceTier)
class PriceTierAdmin(admin.ModelAdmin):
    list_display = ('tour', 'label', 'pricing_mode', 'amount_kes', 'resident_type', 'min_guests', 'max_guests', 'is_active')
    list_filter = ('pricing_mode', 'resident_type', 'is_active', 'tour')
    search_fields = ('tour__name', 'label', 'notes')


@admin.register(AddOn)
class AddOnAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_kes', 'pricing_mode', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
