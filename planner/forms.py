from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile, Event, Shift, Announcement

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=[("VOLUNTEER","Volunteer"),("ORGANIZER","Organizer")])
    class Meta:
        model = User
        fields = ["username","first_name","last_name","email","password1","password2"]
    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit: Profile.objects.create(user=user, role=self.cleaned_data["role"])
        return user

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title","description","location","start_date","end_date"]
        widgets = {"start_date": forms.DateInput(attrs={"type":"date"}), "end_date": forms.DateInput(attrs={"type":"date"})}
    def clean(self):
        data = super().clean()
        if data.get("start_date") and data.get("end_date") and data["end_date"] < data["start_date"]:
            self.add_error("end_date","End date must be on or after start date.")
        return data

class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ["event","zone","title","starts_at","ends_at","capacity","notes"]
        widgets = {"starts_at": forms.DateTimeInput(attrs={"type":"datetime-local"}), "ends_at": forms.DateTimeInput(attrs={"type":"datetime-local"})}
    def clean(self):
        data = super().clean()
        if data.get("starts_at") and data.get("ends_at") and data["ends_at"] <= data["starts_at"]:
            self.add_error("ends_at","Shift end must be after start.")
        if data.get("capacity") is not None and data["capacity"] < 1:
            self.add_error("capacity","Capacity must be at least 1.")
        event = data.get("event")
        starts_at, ends_at = data.get("starts_at"), data.get("ends_at")
        if event and starts_at and ends_at:
            if starts_at.date() < event.start_date or ends_at.date() > event.end_date:
                self.add_error("starts_at", "Shift must fall within the event dates.")
        return data

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["event","title","message"]
