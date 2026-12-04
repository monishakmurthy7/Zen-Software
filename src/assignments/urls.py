from django.urls import path

from . import views

urlpatterns = [
    path("", views.assignment_list, name="assignment_list"),
    path("add/", views.assignment_add, name="assignment_add"),
    path("<int:pk>/", views.assignment_detail, name="assignment_detail"),
    path("<int:pk>/edit/", views.assignment_edit, name="assignment_edit"),
    path("<int:pk>/delete/", views.assignment_delete, name="assignment_delete"),
    path("<int:pk>/submit/", views.assignment_submit, name="assignment_submit"),
    path("submissions/<int:pk>/grade/", views.submission_grade, name="submission_grade"),
    path("submissions/<int:pk>/file/", views.submission_file, name="submission_file"),
]