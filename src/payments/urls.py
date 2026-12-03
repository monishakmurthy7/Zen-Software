from django.urls import path

from . import views

urlpatterns = [
    path("", views.payment_list, name="payment_list"),
    path("add/", views.payment_add, name="payment_add"),
    path("dues/", views.payment_dues, name="payment_dues"),
    path("<int:pk>/receipt/", views.payment_receipt, name="payment_receipt"),
    path("<int:pk>/delete/", views.payment_delete, name="payment_delete"),
]
