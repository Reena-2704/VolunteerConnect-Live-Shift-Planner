from datetime import timedelta
from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import Profile, Event, Zone, Shift, Signup
from .services import signup_volunteer, cancel_signup

class SignupRulesTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user("volunteer",password="Testpass123!")
        Profile.objects.create(user=self.user,role="VOLUNTEER")
        self.organizer=User.objects.create_user("organizer",password="Testpass123!")
        Profile.objects.create(user=self.organizer,role="ORGANIZER")
        self.event=Event.objects.create(title="Community Day",location="Salem",start_date=timezone.localdate(),
            end_date=timezone.localdate()+timedelta(days=3),created_by=self.organizer)
        self.zone=Zone.objects.create(name="Help Desk")
        start=timezone.now()+timedelta(days=1)
        self.shift=Shift.objects.create(event=self.event,zone=self.zone,title="Morning",starts_at=start,
            ends_at=start+timedelta(hours=2),capacity=1)
    def make_volunteer(self, username):
        user=User.objects.create_user(username,password="Testpass123!")
        Profile.objects.create(user=user,role="VOLUNTEER")
        return user
    def test_signup_confirmed(self):
        signup=signup_volunteer(self.shift.id,self.user)
        self.assertEqual(signup.status,"CONFIRMED")
    def test_capacity_waitlist(self):
        other=self.make_volunteer("other")
        signup_volunteer(self.shift.id,self.user)
        signup=signup_volunteer(self.shift.id,other)
        self.assertEqual(signup.status,"WAITLISTED")
    def test_overlapping_shift_rejected(self):
        signup_volunteer(self.shift.id,self.user)
        second=Shift.objects.create(event=self.event,zone=self.zone,title="Overlap",
            starts_at=self.shift.starts_at+timedelta(minutes=30),ends_at=self.shift.ends_at+timedelta(hours=1),capacity=2)
        with self.assertRaises(ValidationError): signup_volunteer(second.id,self.user)
    def test_cancel_promotes_waitlisted_volunteer(self):
        other=self.make_volunteer("other")
        first=signup_volunteer(self.shift.id,self.user)
        waiting=signup_volunteer(self.shift.id,other)
        self.assertEqual(waiting.status,"WAITLISTED")
        cancel_signup(first,self.user)
        waiting.refresh_from_db()
        self.assertEqual(waiting.status,"CONFIRMED")
    def test_non_volunteer_cannot_signup(self):
        with self.assertRaises(ValidationError):
            signup_volunteer(self.shift.id,self.organizer)
    def test_cancel_other_volunteers_signup_denied(self):
        signup=signup_volunteer(self.shift.id,self.user)
        other=self.make_volunteer("other")
        with self.assertRaises(ValidationError):
            cancel_signup(signup,other)
