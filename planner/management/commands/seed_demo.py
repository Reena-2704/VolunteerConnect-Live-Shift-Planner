from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta, time
from planner.models import Profile, Zone, Event, Shift, Announcement

class Command(BaseCommand):
    help = "Create demo users and sample VolunteerConnect data."
    def handle(self,*args,**kwargs):
        users=[
            ("admin","Admin123!","ADMIN"),("organizer","Organize123!","ORGANIZER"),
            ("zonelead","ZoneLead123!","ZONE_LEAD"),("volunteer","Volunteer123!","VOLUNTEER"),
            ("volunteer2","Volunteer123!","VOLUNTEER")]
        made={}
        for username,password,role in users:
            user,_=User.objects.get_or_create(username=username,defaults={"email":f"{username}@example.com"})
            user.set_password(password); user.save()
            Profile.objects.update_or_create(user=user,defaults={"role":role})
            made[username]=user
        zone,_=Zone.objects.get_or_create(name="Registration Desk",defaults={"description":"Welcome and check-in"})
        zone.lead=made["zonelead"]; zone.save()
        today=timezone.localdate()
        event,_=Event.objects.get_or_create(title="Community Service Day",defaults={
            "description":"A sample volunteer coordination event.","location":"Salem Community Hall",
            "start_date":today+timedelta(days=2),"end_date":today+timedelta(days=2),"created_by":made["organizer"]})
        start=timezone.make_aware(timezone.datetime.combine(today+timedelta(days=2),time(9,0)))
        Shift.objects.get_or_create(event=event,zone=zone,title="Morning Registration",defaults={
            "starts_at":start,"ends_at":start+timedelta(hours=3),"capacity":3,"notes":"Help participants check in."})
        Shift.objects.get_or_create(event=event,zone=zone,title="Afternoon Support",defaults={
            "starts_at":start+timedelta(hours=4),"ends_at":start+timedelta(hours=7),"capacity":2,"notes":"Guide visitors."})
        Announcement.objects.get_or_create(event=event,title="Welcome volunteers",defaults={
            "message":"Please arrive 15 minutes before your shift.","created_by":made["organizer"]})
        self.stdout.write(self.style.SUCCESS("Demo data ready. Login: admin / Admin123!"))
