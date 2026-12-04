from django.contrib import admin
from .models import Tour, Booking

@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
    list_display = ('name', 'duration_hours', 'price_resident', 'price_international', 'is_active')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'tour', 'booking_date', 'number_of_people', 'total_price', 'status')
    list_filter = ('status', 'tour', 'booking_date')
    search_fields = ('customer_name', 'customer_email')
    readonly_fields = ('booking_date',)

from .models import BookingLead

@admin.register(BookingLead)
class BookingLeadAdmin(admin.ModelAdmin):
    list_display = ("reference","tour","trip_date","party_size","status","utm_medium","first_confirmed_at")
    list_filter = ("status","utm_medium","trip_date")
    search_fields = ("reference",)
    readonly_fields = ("reference","estimated_total","option","quote_snapshot","request_key","first_confirmed_at","utm_source","utm_medium","utm_campaign","utm_content","utm_term","created_at","consent_at")
