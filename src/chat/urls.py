from django.urls import path

from . import views

urlpatterns = [
    path("", views.chat_home, name="chat_home"),
    path("<int:user_id>/", views.chat_thread, name="chat_thread"),
    path("<int:user_id>/poll/", views.chat_poll, name="chat_poll"),
]
