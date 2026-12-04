from django import forms
from django.utils import timezone
from tours.pricing import quote_option
from .models import Booking, BookingLead
from tours.models import AddOn, PriceTier, Tour


class BookingLeadForm(forms.ModelForm):
    TIME_SLOT_CHOICES = [
        ('Early Morning (06:30 - 08:30)', 'Early Morning (06:30 - 08:30) — Best for calm water & raptors'),
        ('Mid-Morning (08:30 - 11:30)', 'Mid-Morning (08:30 - 11:30) — Great for families & Crescent Island'),
        ('Afternoon (13:00 - 16:00)', 'Afternoon (13:00 - 16:00) — Scenic cruising'),
        ('Sunset Golden Hour (16:30 - 18:30)', 'Sunset Golden Hour (16:30 - 18:30) — Best for sunset & hippos'),
    ]

    preferred_time = forms.ChoiceField(choices=TIME_SLOT_CHOICES, required=True)
    adults = forms.IntegerField(min_value=1, initial=2, required=True)
    children = forms.IntegerField(min_value=0, initial=0, required=False)
    option = forms.ModelChoiceField(queryset=PriceTier.objects.none(), required=False, label="Rate option")
    visitor_type = forms.ChoiceField(choices=PriceTier.RESIDENT_TYPES, required=False, label="Visitor category")
    child_ages = forms.CharField(max_length=160, required=False, label="Children’s ages, separated by commas")
    pickup_zone = forms.ChoiceField(choices=(), required=False)
    extras = forms.ModelMultipleChoiceField(queryset=AddOn.objects.none(), required=False)
    request_key = forms.UUIDField(required=False, widget=forms.HiddenInput)
    activity = forms.CharField(max_length=12, required=False, widget=forms.HiddenInput)


    class Meta:
        model = BookingLead
        fields = [
            'name', 'phone', 'email', 'tour', 'trip_date',
            'preferred_time', 'adults', 'children', 'booking_type', 'notes',
            'option', 'visitor_type', 'pickup_zone', 'child_ages'
        ]
        widgets = {
            'trip_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Special requests, photography focus, or arrival queries...'}),
        }

    def clean_children(self):
        return self.cleaned_data.get('children') or 0

    def clean_activity(self):
        activity = self.cleaned_data['activity']
        if activity and self.activity_plan is None:
            raise forms.ValidationError('Choose an available activity from the planning catalogue.')
        return activity

    def clean_trip_date(self):
        day = self.cleaned_data["trip_date"]
        if day < timezone.localdate():
            raise forms.ValidationError("Choose today or a future date.")
        return day

    def clean_child_ages(self):
        raw = self.cleaned_data["child_ages"]
        if not raw.strip():
            return []
        try:
            ages = [int(value.strip()) for value in raw.split(",")]
            if any(not 0 <= age < 18 for age in ages):
                raise ValueError
        except ValueError as exc:
            raise forms.ValidationError("Enter ages from 0 to 17, separated by commas.") from exc
        return ages

    def clean(self):
        values = super().clean()
        if self.errors:
            return values
        headcount = values["adults"] + values["children"]
        if headcount > 100:
            self.add_error("adults", "Enter at most 100 passengers for an enquiry.")
        ages = values["child_ages"]
        if ages and len(ages) != values["children"]:
            self.add_error("child_ages", "Give one age per child.")
        option = values.get("option")
        extras = values.get("extras")
        if not option and (extras or values.get("pickup_zone")):
            self.add_error("option", "Select a rate option before adding extras or pickup.")
        if option:
            if option.min_age is not None and values["children"] and (
                not ages or any(age < option.min_age for age in ages)
            ):
                self.add_error("child_ages", f"Give each child’s age. Minimum age for this option is {option.min_age}.")
            try:
                self.option_quote = quote_option(
                    option, headcount, values["trip_date"], visitor_type=values.get("visitor_type") or "ALL",
                    pickup_zone=values.get("pickup_zone") or "", selected_time=values["preferred_time"],
                    extras=extras or (),
                )
                values["booking_type"] = "SHARED" if option.pricing_mode == "PER_PERSON" else "PRIVATE"
            except ValueError as exc:
                self.add_error("option", str(exc))
        return values

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        activity = self.data.get('activity') if self.is_bound else self.initial.get('activity')
        self.activity_plan = None
        if activity and len(activity) <= 12:
            from tours.activity_plans import get_activity_plans

            self.activity_plan = next(iter(get_activity_plans(activity)), None)
        self.fields['tour'].queryset = Tour.objects.filter(is_active=True).order_by('sort_order')
        self.fields['tour'].empty_label = "Select a Lake Naivasha Experience"

        if self.activity_plan:
            for name in ('tour', 'option', 'extras', 'pickup_zone', 'booking_type'):
                self.fields[name].disabled = True
            self.fields['tour'].required = False
            self.fields['preferred_time'].choices = [
                ('Morning', 'Morning'), ('Afternoon', 'Afternoon'), ('Flexible', 'Flexible'),
            ]
        
        tour = None if self.activity_plan else (
            self.data.get('tour') if self.is_bound else self.initial.get('tour')
        )
        tour_id = getattr(tour, "pk", tour)
        try:
            tour_id = int(tour_id or 0)
            if not 1 <= tour_id < 2**63:
                tour_id = 0
        except (ValueError, TypeError):
            tour_id = 0
        options = PriceTier.objects.filter(tour_id=tour_id, tour__is_active=True, is_active=True,
            verified_on__isnull=False, amount_kes__gt=0).exclude(source_record="")
        if options.filter(tour__listing__candidate_key__isnull=False).exists():
            from datetime import timedelta
            today = timezone.localdate()
            options = options.filter(charges_confirmed=True, verified_on__range=(today-timedelta(days=90), today))
        self.fields["option"].queryset = options
        self.fields["extras"].queryset = AddOn.objects.filter(eligible_tours=tour_id, is_active=True)
        chosen = self.data.get("option") if self.is_bound else self.initial.get("option")
        try:
            option_id = int(getattr(chosen, "pk", chosen) or 0)
            current = options.filter(pk=option_id).first() if 1 <= option_id < 2**63 else None
        except (ValueError, TypeError):
            current = None
        if current:
            if current.departure_times:
                self.fields["preferred_time"].choices = [(slot, slot) for slot in current.departure_times]
            self.fields["pickup_zone"].choices = [("", "No pickup selected")] + [
                (zone, zone) for zone in current.pickup_zones
            ]
        self.show_option_fields = bool(tour_id and options.exists())

        # Style all form fields consistently
        for name, field in self.fields.items():
            classes = "form-input"
            if isinstance(field.widget, forms.Select):
                classes = "form-select"
            elif isinstance(field.widget, forms.Textarea):
                classes = "form-textarea"
            field.widget.attrs.update({'class': classes})


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['customer_name', 'customer_email', 'customer_phone', 'number_of_people', 'visitor_type', 'currency', 'referral_code', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }
