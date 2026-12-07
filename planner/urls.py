from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
urlpatterns = [
 path("",views.dashboard,name="dashboard"),
 path("register/",views.register_view,name="register"),
 path("login/",auth_views.LoginView.as_view(template_name="registration/login.html"),name="login"),
 path("logout/",auth_views.LogoutView.as_view(),name="logout"),
 path("events/",views.event_list,name="events"),
 path("events/new/",views.event_create,name="event_create"),
 path("shifts/new/",views.shift_create,name="shift_create"),
 path("shifts/<int:shift_id>/signup/",views.signup_view,name="signup"),
 path("signups/<int:signup_id>/cancel/",views.cancel_view,name="cancel_signup"),
 path("announcements/new/",views.announcement_create,name="announcement_create"),
 path("signups/<int:signup_id>/attendance/",views.attendance_view,name="attendance"),
 path("audit/",views.audit_view,name="audit"),
 path("api/live/",views.live_updates,name="live_updates"),
]
