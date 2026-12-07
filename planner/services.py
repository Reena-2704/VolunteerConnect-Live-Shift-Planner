from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Shift, Signup, AuditLog

def log_action(actor, action, obj, details=""):
    AuditLog.objects.create(actor=actor, action=action, object_type=obj.__class__.__name__,
                            object_id=str(obj.pk), details=details)

def actor_is_staff_role(user):
    return user.is_superuser or (hasattr(user, "profile") and user.profile.role in ["ORGANIZER","ZONE_LEAD","ADMIN"])

@transaction.atomic
def signup_volunteer(shift_id, volunteer):
    if not hasattr(volunteer, "profile") or volunteer.profile.role != "VOLUNTEER":
        raise ValidationError("Only volunteer accounts can register for shifts.")
    shift = Shift.objects.select_for_update().select_related("event").get(pk=shift_id)
    if shift.ends_at <= timezone.now():
        raise ValidationError("Registration is closed because this shift has ended.")
    existing = Signup.objects.filter(shift=shift, volunteer=volunteer).first()
    if existing and existing.status != "CANCELLED":
        raise ValidationError("You have already signed up for this shift.")
    conflicts = Signup.objects.filter(
        volunteer=volunteer, status="CONFIRMED",
        shift__starts_at__lt=shift.ends_at, shift__ends_at__gt=shift.starts_at
    ).exclude(shift=shift)
    if conflicts.exists():
        raise ValidationError("This shift overlaps with another confirmed assignment.")
    count = Signup.objects.filter(shift=shift, status="CONFIRMED").count()
    status = "CONFIRMED" if count < shift.capacity else "WAITLISTED"
    if existing:
        existing.status = status
        existing.save(update_fields=["status","updated_at"])
        signup = existing
    else:
        signup = Signup.objects.create(shift=shift, volunteer=volunteer, status=status)
    log_action(volunteer, "SIGNUP_" + status, signup, f"Shift: {shift.title}")
    return signup

@transaction.atomic
def cancel_signup(signup, actor):
    signup = Signup.objects.select_for_update().select_related("shift").get(pk=signup.pk)
    if signup.volunteer_id != actor.id and not actor_is_staff_role(actor):
        raise ValidationError("You cannot cancel another volunteer's signup.")
    was_confirmed = signup.status == "CONFIRMED"
    if signup.status == "CANCELLED":
        raise ValidationError("This signup is already cancelled.")
    signup.status = "CANCELLED"
    signup.save(update_fields=["status","updated_at"])
    if was_confirmed:
        # Promote the earliest waitlisted volunteer only if the new assignment
        # does not overlap another confirmed shift.
        waiting = Signup.objects.select_for_update().filter(
            shift=signup.shift, status="WAITLISTED"
        ).select_related("volunteer").order_by("created_at")
        for next_one in waiting:
            overlap = Signup.objects.filter(
                volunteer=next_one.volunteer, status="CONFIRMED",
                shift__starts_at__lt=signup.shift.ends_at,
                shift__ends_at__gt=signup.shift.starts_at
            ).exclude(shift=signup.shift).exists()
            if overlap:
                continue
            next_one.status = "CONFIRMED"
            next_one.save(update_fields=["status","updated_at"])
            log_action(actor, "WAITLIST_PROMOTED", next_one, "Promoted after cancellation.")
            break
    log_action(actor, "SIGNUP_CANCELLED", signup, "Signup cancelled.")
    return signup
