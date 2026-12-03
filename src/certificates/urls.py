from django.urls import path

from . import views

urlpatterns = [
    path("", views.certificate_list, name="certificate_list"),
    path("add/", views.certificate_add, name="certificate_add"),
    path("<int:pk>/pdf/", views.certificate_pdf, name="certificate_pdf"),
    path("<int:pk>/delete/", views.certificate_delete, name="certificate_delete"),
]
