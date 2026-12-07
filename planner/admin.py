from django.contrib import admin
from .models import Profile, Zone, Event, Shift, Signup, Attendance, Announcement, AuditLog
admin.site.register([Profile, Zone, Event, Shift, Signup, Attendance, Announcement, AuditLog])
