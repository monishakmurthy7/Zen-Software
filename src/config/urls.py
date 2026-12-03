from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from dashboard.views import home

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", home, name="dashboard_home"),
    path("", include("accounts.urls")),
    path("students/", include("students.urls")),
    path("trainers/", include("trainers.urls")),
    path("courses/", include("courses.urls")),
    path("batches/", include("batches.urls")),
    path("attendance/", include("attendance.urls")),
    path("payments/", include("payments.urls")),
    path("certificates/", include("certificates.urls")),
    path("assignments/", include("assignments.urls")),
    path("my/", include("dashboard.portal_urls")),
    path("projects/", include("projects.urls")),
    path("notifications/", include("notifications.urls")),
    path("chat/", include("chat.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
from django.conf import settings
from django.conf.urls.static import static

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
