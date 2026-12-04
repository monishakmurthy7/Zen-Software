from django.urls import path

from . import reminder_views, report_views, views

urlpatterns = [
    path("", views.notification_list, name="notification_list"),
    path("api/", views.notification_api, name="notification_api"),
    path("read-all/", views.notification_read_all, name="notification_read_all"),
    path("<int:pk>/open/", views.notification_open, name="notification_open"),
    path(
        "attendance/",
        reminder_views.attendance_overview,
        name="attendance_overview",
    ),
    path("dues/", reminder_views.payment_dues, name="dues_reminders"),
    path("reports/", report_views.reports, name="reports"),
]
