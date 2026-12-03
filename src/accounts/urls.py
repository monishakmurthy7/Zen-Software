from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import profile_views

urlpatterns = [
    path(
        "login/",
        LoginView.as_view(
            template_name="accounts/login.html", redirect_authenticated_user=True
        ),
        name="login",
    ),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("profile/", profile_views.profile, name="profile"),
    path("profile/edit/", profile_views.profile_edit, name="profile_edit"),
    path(
        "profile/password/",
        profile_views.password_change,
        name="password_change_profile",
    ),
]
