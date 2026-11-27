from django.urls import path
from . import views

app_name = 'meetings'

urlpatterns = [
    path('create/', views.create_meeting, name='create_meeting'),
    path('api/projects-for-contact/', views.get_projects_for_contact, name='projects_for_contact'),
    path('<uuid:meeting_id>/', views.meeting_room_view, name='meeting_room'),
    path('<uuid:meeting_id>/end/', views.end_meeting, name='end_meeting'),
]
