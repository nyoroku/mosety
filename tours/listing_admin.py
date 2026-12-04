from django.contrib import admin, messages
from django.http import Http404, HttpResponse
from django.core.exceptions import ValidationError
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils import timezone
from django.utils.html import format_html_join
from .listings import ActivityListing, TourPhoto, export_listings, eligible_records
from .expansion import prepare_landing


class TourPhotoInline(admin.TabularInline):
    model = TourPhoto
    extra = 0


@admin.register(ActivityListing)
class ActivityAdmin(admin.ModelAdmin):
    list_display = (
        "activity_id",
        "candidate_key",
        "title",
        "status",
        "tour",
        "reviewed_at",
        "ready",
    )
    list_filter = ("status", "category", "catalogue_scope")
    search_fields = ("activity_id", "candidate_key", "title", "blockers")
    readonly_fields = ("copy_panel", "validation", "candidate_preview", "last_exported_at")
    actions = ("download_csv", "download_json", "prepare_draft_tours")

    class Media:
        js = ("js/listing-copy.js",)

    def get_urls(self):
        return [
            path(
                "<int:listing_id>/preview/",
                self.admin_site.admin_view(self.preview),
                name="tours_activitylisting_preview",
            )
        ] + super().get_urls()

    def preview(self, request, listing_id):
        listing = self.get_object(request, listing_id)
        if (
            not listing
            or not listing.candidate_key
            or not self.has_view_permission(request, listing)
        ):
            raise Http404
        response = TemplateResponse(
            request,
            "admin/tours/activitylisting/candidate_preview.html",
            {
                **self.admin_site.each_context(request),
                "title": listing.title,
                "listing": listing,
                "brief": listing.candidate_profile,
            },
        )
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response

    @admin.display(description="Editorial preview")
    def candidate_preview(self, obj):
        if obj and obj.pk and obj.candidate_key:
            from .activity_plans import public_estimates

            preview_url = reverse('admin:tours_activitylisting_preview', args=[obj.pk])
            if obj.catalogue_scope and obj.status != 'inactive' and obj.candidate_key in public_estimates():
                return format_html(
                    '<a href="{}">Open private activity brief</a> · <a href="{}#{}">View public planning entry</a>',
                    preview_url, reverse('tours:activity_plans'), obj.candidate_slug,
                )
            return format_html(
                '<a href="{}">Open private activity brief</a>',
                preview_url,
            )
        return "No expansion brief attached."

    @admin.action(
        description="Prepare an inactive tour from each selected standalone brief",
        permissions=["change"],
    )
    def prepare_draft_tours(self, request, queryset):
        if not request.user.has_perm("tours.add_tour"):
            self.message_user(request, "Tour creation permission is required.", messages.ERROR)
            return
        for listing in queryset:
            try:
                draft = prepare_landing(listing)
            except ValidationError as exc:
                self.message_user(request, str(exc), messages.WARNING)
            else:
                self.message_user(request, f"Draft attached: {draft.name}.")

    @admin.display(description="Listing preview and copy fields")
    def copy_panel(self, obj):
        if not obj or not obj.pk:
            return "Save a draft to preview."
        if not obj.ready:
            return "Copy fields become available after readiness checks pass."
        data = obj.payload()
        fields = (
            "title",
            "short_description",
            "full_description",
            "price",
            "price_basis",
            "visitor_type",
            "minimum_party",
            "base_price",
            "base_price_basis",
            "image_urls",
            "landing_page_url",
            "booking_url",
            "tracking_booking_url",
            "tracking_url",
        )
        return format_html_join(
            "",
            "<p><label>{}<br><textarea readonly rows='2' cols='72'>{}</textarea></label> <button type='button' data-copy-field>Copy</button></p>",
            (
                (
                    k.replace("_", " ").title(),
                    "\n".join(data[k]) if k == "image_urls" else data[k] or "",
                )
                for k in fields
            ),
        )

    @admin.display(description="Readiness checks")
    def validation(self, obj):
        return (
            " ".join(obj.problems())
            if obj and obj.pk and obj.problems()
            else "Review the listing and approval stage."
        )

    def download(self, request, queryset, fmt):
        rows = eligible_records(queryset.select_related("tour"))
        if not rows:
            self.message_user(
                request, "No selected records passed ready-only validation.", messages.WARNING
            )
            return None
        data = export_listings(rows, fmt)
        ActivityListing.objects.filter(pk__in=[x.pk for x in rows]).update(
            last_exported_at=timezone.now()
        )
        response = HttpResponse(
            data,
            content_type=("text/csv" if fmt == "csv" else "application/json") + "; charset=utf-8",
        )
        response["Content-Disposition"] = f'attachment; filename="mosety-activities.{fmt}"'
        return response

    @admin.action(description="Export selected ready listings as CSV", permissions=["change"])
    def download_csv(self, request, queryset):
        return self.download(request, queryset, "csv")

    @admin.action(description="Export selected ready listings as JSON", permissions=["change"])
    def download_json(self, request, queryset):
        return self.download(request, queryset, "json")
