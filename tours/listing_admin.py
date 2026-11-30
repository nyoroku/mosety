import json
from django.contrib import admin, messages
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html_join
from .listings import ActivityListing, TourPhoto, export_listings, eligible_records


class TourPhotoInline(admin.TabularInline):
    model = TourPhoto
    extra = 0


@admin.register(ActivityListing)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ("activity_id", "title", "status", "tour", "reviewed_at", "ready")
    list_filter = ("status", "category")
    search_fields = ("activity_id", "title", "blockers")
    readonly_fields = ("copy_panel", "validation", "last_exported_at")
    actions = ("download_csv", "download_json")

    class Media:
        js = ("js/listing-copy.js",)

    @admin.display(description="Listing preview and copy fields")
    def copy_panel(self, obj):
        if not obj or not obj.pk:
            return "Save a draft to preview."
        return format_html_join(
            "",
            "<p><label>{}<br><textarea readonly rows='2' cols='72'>{}</textarea></label> <button type='button' data-copy-field>Copy</button></p>",
            (
                (k, json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v)
                for k, v in obj.payload().items()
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
