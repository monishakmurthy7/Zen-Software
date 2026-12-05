from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from dashboard.landing import landing
from django.urls import re_path
from django.views.static import serve
from dashboard.views import home
from dashboard.landing import landing
urlpatterns = [
       path("welcome/", landing, name="landing"),
    path("admin/", admin.site.urls),
    path("", home, name="dashboard_home"),
    path("", include("accounts.urls")),
    path("students/", include("students.urls")),
    path("trainers/", include("trainers.urls")),
    path("courses/", include("courses.urls")),
    path("batches/", include("batches.urls")),
    path("payments/", include("payments.urls")),
    path("certificates/", include("certificates.urls")),
    path("assignments/", include("assignments.urls")),
    path("my/", include("dashboard.portal_urls")),
    path("projects/", include("projects.urls")),
    path("notifications/", include("notifications.urls")),
    path("chat/", include("chat.urls")),
]

urlpatterns += [
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]