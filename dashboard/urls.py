from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/client/", views.client_dashboard, name="client_dashboard"),
    path("dashboard/freelancer/", views.freelancer_dashboard, name="freelancer_dashboard"),
    path("privacy/", views.privacy_policy, name="privacy_policy"),
    path("terms/", views.terms_and_services, name="terms_and_services"),
]