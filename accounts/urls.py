from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("set-role-session/", views.set_role_session, name="set_role_session"),
    path("onboarding/freelancer/", views.freelancer_onboarding, name="freelancer_onboarding"),
    path("onboarding/freelancer/verify/", views.submit_identity_verification, name="submit_identity_verification"),
    path("freelancers/<str:username>/", views.freelancer_profile_view, name="freelancer_profile_view"),
    path("clients/<str:username>/", views.client_profile_view, name="client_profile_view"),
    path("settings/freelancer/update/", views.update_freelancer_profile, name="update_freelancer_profile"),
    path("onboarding/client/", views.client_onboarding, name="client_onboarding"),
    path("onboarding/client/payment/save/", views.save_client_payment_method, name="save_client_payment_method"),
]