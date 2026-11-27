from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('test/', views.test_checkout_view, name='test_checkout'),
    path('api/create-order/', views.create_order, name='create_order'),
    path('api/verify/', views.verify_payment, name='verify_payment'),
    path('api/history/', views.payment_history_api, name='payment_history'),
]
