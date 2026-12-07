# Generated initial migration for VolunteerConnect.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
from django.utils import timezone

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Profile", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("role", models.CharField(choices=[("VOLUNTEER","Volunteer"),("ORGANIZER","Organizer"),("ZONE_LEAD","Zone Lead"),("ADMIN","Administrator")], default="VOLUNTEER", max_length=20)),
            ("phone", models.CharField(blank=True,max_length=20)),
            ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="profile", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Zone", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("name",models.CharField(max_length=100,unique=True)),("description",models.TextField(blank=True)),
            ("lead",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="led_zones",to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Event", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("title",models.CharField(max_length=160)),("description",models.TextField(blank=True)),
            ("location",models.CharField(max_length=180)),("start_date",models.DateField()),("end_date",models.DateField()),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("created_by",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="created_events",to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Shift", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("title",models.CharField(max_length=160)),("starts_at",models.DateTimeField()),("ends_at",models.DateTimeField()),
            ("capacity",models.PositiveIntegerField(default=1)),("notes",models.TextField(blank=True)),("created_at",models.DateTimeField(auto_now_add=True)),
            ("event",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="shifts",to="planner.event")),
            ("zone",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="shifts",to="planner.zone")),
        ], options={"ordering":["starts_at"]}),
        migrations.CreateModel(name="Signup", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("status",models.CharField(choices=[("CONFIRMED","Confirmed"),("WAITLISTED","Waitlisted"),("CANCELLED","Cancelled")],default="CONFIRMED",max_length=12)),
            ("created_at",models.DateTimeField(auto_now_add=True)),("updated_at",models.DateTimeField(auto_now=True)),
            ("shift",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="signups",to="planner.shift")),
            ("volunteer",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="signups",to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Attendance", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("present",models.BooleanField(default=True)),("marked_at",models.DateTimeField(auto_now=True)),
            ("marked_by",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
            ("signup",models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name="attendance",to="planner.signup")),
        ]),
        migrations.CreateModel(name="Announcement", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("title",models.CharField(max_length=160)),("message",models.TextField()),("created_at",models.DateTimeField(auto_now_add=True)),
            ("created_by",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
            ("event",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.CASCADE,related_name="announcements",to="planner.event")),
        ], options={"ordering":["-created_at"]}),
        migrations.CreateModel(name="AuditLog", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("action",models.CharField(max_length=100)),("object_type",models.CharField(max_length=80)),
            ("object_id",models.CharField(max_length=40)),("details",models.TextField(blank=True)),
            ("created_at",models.DateTimeField(db_index=True,default=timezone.now)),
            ("actor",models.ForeignKey(null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),
        ], options={"ordering":["-created_at"]}),
        migrations.AddConstraint(model_name="shift",constraint=models.CheckConstraint(condition=models.Q(("ends_at__gt",models.F("starts_at"))),name="shift_end_after_start")),
        migrations.AddConstraint(model_name="shift",constraint=models.CheckConstraint(condition=models.Q(("capacity__gte",1)),name="shift_capacity_positive")),
        migrations.AddConstraint(model_name="signup",constraint=models.UniqueConstraint(fields=("shift","volunteer"),name="one_signup_per_shift")),
    ]
