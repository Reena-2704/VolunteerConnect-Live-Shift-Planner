from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError, PermissionDenied
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .models import Event, Shift, Signup, Zone, Announcement, AuditLog, Attendance
from .forms import RegisterForm, EventForm, ShiftForm, AnnouncementForm
from .services import signup_volunteer, cancel_signup, log_action

def role(user):
    return user.profile.role if hasattr(user, "profile") else ("ADMIN" if user.is_superuser else "VOLUNTEER")

def is_admin(user):
    return user.is_superuser or role(user) == "ADMIN"

def can_manage_events(user):
    return is_admin(user) or role(user) == "ORGANIZER"

def can_manage_announcements(user):
    return can_manage_events(user)

def can_mark_attendance(user, signup):
    if is_admin(user):
        return True
    return role(user) == "ZONE_LEAD" and signup.shift.zone.lead_id == user.id

def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created. Welcome to VolunteerConnect!")
            return redirect("dashboard")
    else: form = RegisterForm()
    return render(request, "registration/register.html", {"form":form})

@login_required
def dashboard(request):
    user_role = role(request.user)
    now = timezone.now()
    all_shifts = Shift.objects.select_related("event", "zone").annotate(
        confirmed=Count("signups", filter=Q(signups__status="CONFIRMED"))
    ).filter(ends_at__gte=now)

    context = {"role": user_role}
    context["announcements"] = Announcement.objects.select_related("created_by")[:8]
    context["my_signups"] = Signup.objects.filter(
        volunteer=request.user
    ).exclude(status="CANCELLED").select_related("shift", "shift__event", "shift__zone")

    if user_role == "ADMIN":
        context.update({
            "total_volunteers": User.objects.filter(profile__role="VOLUNTEER").count(),
            "total_organizers": User.objects.filter(profile__role="ORGANIZER").count(),
            "total_zone_leads": User.objects.filter(profile__role="ZONE_LEAD").count(),
            "total_events": Event.objects.count(),
            "total_shifts": Shift.objects.count(),
            "open_shifts": all_shifts.count(),
            "shifts": all_shifts.order_by("starts_at")[:30],
            "staff_signups": Signup.objects.filter(status="CONFIRMED").select_related(
                "volunteer", "shift", "shift__event", "shift__zone"
            ).order_by("shift__starts_at")[:100],
            "dashboard_heading": "System overview",
            "dashboard_intro": "Monitor users, events, shifts and attendance across VolunteerConnect.",
        })
    elif user_role == "ORGANIZER":
        my_events = Event.objects.filter(created_by=request.user)
        organizer_shifts = all_shifts.filter(event__created_by=request.user)
        context.update({
            "my_events": my_events.order_by("-start_date"),
            "total_events": my_events.count(),
            "total_shifts": Shift.objects.filter(event__created_by=request.user).count(),
            "open_shifts": organizer_shifts.count(),
            "shifts": organizer_shifts.order_by("starts_at")[:30],
            "organizer_signup_count": Signup.objects.filter(shift__event__created_by=request.user, status="CONFIRMED").count(),
            "dashboard_heading": "Organizer workspace",
            "dashboard_intro": "Create events, schedule shifts and keep volunteers informed.",
        })
    elif user_role == "ZONE_LEAD":
        my_zones = Zone.objects.filter(lead=request.user)
        zone_shifts = all_shifts.filter(zone__lead=request.user)
        zone_signups = Signup.objects.filter(shift__zone__lead=request.user, status="CONFIRMED").select_related(
            "volunteer", "shift", "shift__event", "shift__zone"
        ).order_by("shift__starts_at")
        context.update({
            "my_zones": my_zones,
            "total_zones": my_zones.count(),
            "total_shifts": Shift.objects.filter(zone__lead=request.user).count(),
            "open_shifts": zone_shifts.count(),
            "zone_volunteers": zone_signups.values("volunteer_id").distinct().count(),
            "shifts": zone_shifts.order_by("starts_at")[:30],
            "staff_signups": zone_signups[:100],
            "dashboard_heading": "Zone lead workspace",
            "dashboard_intro": "Coordinate your assigned zones and record volunteer attendance.",
        })
    else:
        volunteer_shifts = all_shifts.exclude(
            signups__volunteer=request.user, signups__status__in=["CONFIRMED", "WAITLISTED"]
        ).distinct()
        context.update({
            "total_volunteers": User.objects.filter(profile__role="VOLUNTEER").count(),
            "my_confirmed": Signup.objects.filter(volunteer=request.user, status="CONFIRMED").count(),
            "my_waitlisted": Signup.objects.filter(volunteer=request.user, status="WAITLISTED").count(),
            "shifts": volunteer_shifts.order_by("starts_at")[:30],
            "dashboard_heading": "Volunteer workspace",
            "dashboard_intro": "Find a shift, sign up and keep track of your volunteering activities.",
        })
    return render(request, "planner/dashboard.html", context)

@login_required
def event_list(request):
    return render(request,"planner/events.html",{"events":Event.objects.all().order_by("-start_date")})

@login_required
def event_create(request):
    if not can_manage_events(request.user): raise PermissionDenied
    form = EventForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False); event.created_by=request.user; event.save()
        log_action(request.user,"EVENT_CREATED",event,event.title)
        messages.success(request,"Event created."); return redirect("events")
    return render(request,"planner/form.html",{"form":form,"heading":"Create event"})

@login_required
def shift_create(request):
    if not can_manage_events(request.user): raise PermissionDenied
    form = ShiftForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        shift=form.save()
        log_action(request.user,"SHIFT_CREATED",shift,shift.title)
        messages.success(request,"Shift created."); return redirect("dashboard")
    return render(request,"planner/form.html",{"form":form,"heading":"Create shift"})

@login_required
def signup_view(request, shift_id):
    if request.method != "POST": return redirect("dashboard")
    try:
        item=signup_volunteer(shift_id,request.user)
        messages.success(request, "Signup confirmed!" if item.status=="CONFIRMED" else "Shift is full. You are on the waitlist.")
    except (ValidationError, Shift.DoesNotExist) as exc:
        messages.error(request, str(exc))
    return redirect("dashboard")

@login_required
def cancel_view(request, signup_id):
    if request.method != "POST": return redirect("dashboard")
    item=get_object_or_404(Signup.objects.select_related("shift", "shift__zone"),pk=signup_id)
    if role(request.user) == "ORGANIZER":
        raise PermissionDenied
    if role(request.user) == "ZONE_LEAD" and item.shift.zone.lead_id != request.user.id:
        raise PermissionDenied
    try: cancel_signup(item,request.user); messages.success(request,"Signup cancelled.")
    except ValidationError as exc: messages.error(request,str(exc))
    return redirect("dashboard")

@login_required
def announcement_create(request):
    if not can_manage_announcements(request.user): raise PermissionDenied
    form=AnnouncementForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        obj=form.save(commit=False); obj.created_by=request.user; obj.save()
        log_action(request.user,"ANNOUNCEMENT_CREATED",obj,obj.title)
        messages.success(request,"Announcement published."); return redirect("dashboard")
    return render(request,"planner/form.html",{"form":form,"heading":"Publish announcement"})

@login_required
def attendance_view(request, signup_id):
    signup=get_object_or_404(Signup.objects.select_related("shift", "shift__zone"),pk=signup_id)
    if not can_mark_attendance(request.user, signup): raise PermissionDenied
    if signup.status != "CONFIRMED":
        messages.error(request, "Attendance can only be recorded for confirmed signups.")
        return redirect("dashboard")
    if request.method=="POST":
        present=request.POST.get("present")=="yes"
        Attendance.objects.update_or_create(signup=signup,defaults={"marked_by":request.user,"present":present})
        log_action(request.user,"ATTENDANCE_UPDATED",signup,f"Present={present}")
        messages.success(request,"Attendance saved.")
    return redirect("dashboard")

@login_required
def audit_view(request):
    if not is_admin(request.user): raise PermissionDenied
    logs=AuditLog.objects.select_related("actor")[:150]
    return render(request,"planner/audit.html",{"logs":logs})

@login_required
def live_updates(request):
    # Browser polls this endpoint every 5 seconds for fresh shift counts and announcements.
    shifts=Shift.objects.select_related("event","zone").filter(ends_at__gte=timezone.now())
    if role(request.user) == "ORGANIZER":
        shifts = shifts.filter(event__created_by=request.user)
    elif role(request.user) == "ZONE_LEAD":
        shifts = shifts.filter(zone__lead=request.user)
    elif role(request.user) == "VOLUNTEER":
        shifts = shifts.exclude(signups__volunteer=request.user, signups__status__in=["CONFIRMED", "WAITLISTED"])
    shifts = shifts.order_by("starts_at")[:30]
    data=[{"id":s.id,"title":s.title,"event":s.event.title,"zone":s.zone.name,
           "starts":timezone.localtime(s.starts_at).strftime("%d %b %Y, %I:%M %p"),
           "capacity":s.capacity,"confirmed":s.signups.filter(status="CONFIRMED").count(),
           "waitlisted":s.signups.filter(status="WAITLISTED").count()} for s in shifts]
    latest=AuditLog.objects.order_by("-created_at").first()
    return JsonResponse({"shifts":data,"last_updated":timezone.localtime(latest.created_at).isoformat() if latest else None,
                         "server_time":timezone.localtime().isoformat()})
