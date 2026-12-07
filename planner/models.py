from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Profile(models.Model):
    ROLES = [("VOLUNTEER","Volunteer"),("ORGANIZER","Organizer"),("ZONE_LEAD","Zone Lead"),("ADMIN","Administrator")]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLES, default="VOLUNTEER")
    phone = models.CharField(max_length=20, blank=True)
    def __str__(self): return f"{self.user.username} ({self.get_role_display()})"

class Zone(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    lead = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="led_zones")
    def __str__(self): return self.name

class Event(models.Model):
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=180)
    start_date = models.DateField()
    end_date = models.DateField()
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_events")
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.title

class Shift(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="shifts")
    zone = models.ForeignKey(Zone, on_delete=models.PROTECT, related_name="shifts")
    title = models.CharField(max_length=160)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField(default=1)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["starts_at"]
        constraints = [models.CheckConstraint(condition=models.Q(ends_at__gt=models.F("starts_at")), name="shift_end_after_start"),
                       models.CheckConstraint(condition=models.Q(capacity__gte=1), name="shift_capacity_positive")]
    def __str__(self): return f"{self.title} - {self.event.title}"
    @property
    def confirmed_count(self): return self.signups.filter(status="CONFIRMED").count()
    @property
    def vacancies(self): return max(0, self.capacity - self.confirmed_count)

class Signup(models.Model):
    STATUS = [("CONFIRMED","Confirmed"),("WAITLISTED","Waitlisted"),("CANCELLED","Cancelled")]
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="signups")
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="signups")
    status = models.CharField(max_length=12, choices=STATUS, default="CONFIRMED")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["shift","volunteer"], name="one_signup_per_shift")]
    def __str__(self): return f"{self.volunteer} - {self.shift}"

class Attendance(models.Model):
    signup = models.OneToOneField(Signup, on_delete=models.CASCADE, related_name="attendance")
    marked_by = models.ForeignKey(User, on_delete=models.PROTECT)
    present = models.BooleanField(default=True)
    marked_at = models.DateTimeField(auto_now=True)

class Announcement(models.Model):
    event = models.ForeignKey(Event, null=True, blank=True, on_delete=models.CASCADE, related_name="announcements")
    title = models.CharField(max_length=160)
    message = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]

class AuditLog(models.Model):
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=100)
    object_type = models.CharField(max_length=80)
    object_id = models.CharField(max_length=40)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    class Meta: ordering = ["-created_at"]
