from django.urls import path

from . import views

urlpatterns = [
    path("", views.trainer_list, name="trainer_list"),
    path("add/", views.trainer_add, name="trainer_add"),
    path("<int:pk>/edit/", views.trainer_edit, name="trainer_edit"),
    path("<int:pk>/delete/", views.trainer_delete, name="trainer_delete"),
]
