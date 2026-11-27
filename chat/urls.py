from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    # Messaging
    path('api/messages/<int:contact_id>/', views.get_chat_history, name='get_chat_history'),
    path('api/messages/upload/', views.upload_attachment, name='upload_attachment'),

    # Connections
    path('api/connect/', views.send_connection_request, name='send_connection_request'),
    path('api/connections/<int:request_id>/accept/', views.accept_connection_request, name='accept_connection_request'),
    path('api/connections/<int:request_id>/decline/', views.decline_connection_request, name='decline_connection_request'),
    path('api/connections/status/<str:username>/', views.get_connection_status, name='get_connection_status'),
    path('api/connections/pending/', views.get_pending_connections, name='get_pending_connections'),
]
