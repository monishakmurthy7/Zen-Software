from django.urls import path

from . import portal

urlpatterns = [
    # student
    path("courses/", portal.my_courses, name="my_courses"),
    path("attendance/", portal.my_attendance, name="my_attendance"),
    path("payments/", portal.my_payments, name="my_payments"),
    path("certificates/", portal.my_certificates, name="my_certificates"),
    # trainer
    path("batches/", portal.trainer_batches, name="trainer_batches"),
    path("batches/<int:pk>/", portal.trainer_batch_detail, name="trainer_batch_detail"),
    path("mark-attendance/", portal.trainer_attendance, name="trainer_attendance"),
]
